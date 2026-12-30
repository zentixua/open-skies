#!/usr/bin/env python3
"""Boot the pack in a fresh location: server to "Done", client to world entry. CI step (the second form) and manual check.

  python3 tools/boot_check.py server run/boot/server
  python3 tools/boot_check.py client run/boot/client --server run/boot/server --keys \
      [--wrap 'xvfb-run -a -s "-screen 0 1280x720x24" {cmd}']
  python3 tools/boot_check.py client run/boot/single --world run/boot/server/world [--wrap …]

Everything is installed from scratch, just as for a player and on the server: NeoForge versions from pack.toml
(server: NeoForge installer; client: portablemc installs Minecraft, Mojang libraries and assets), mods and config/
via packwiz-installer from pack/, served over HTTP on 127.0.0.1 (server: `-s server`, client: `-s client`; optional
mods follow their default checkbox). The directory must be new: do not mix with an earlier set of mods. Only a --server
directory may hold an installed check server; if it is new, the server is installed and booted while the client downloads.

The server listens only on 127.0.0.1, with account verification disabled; after "Done", it receives `stop` and must
exit with code 0. The client enters --world (copied into saves/) through Quick Play and must stay there for --stay
seconds without crashing; then its process is terminated. With --server, the client joins the dedicated check
server (installed there if the directory is new) and stays --stay seconds next to a sleeping villager (SLEEPER), whose
sounds client mods play. This checks what singleplayer cannot: server registries, joining with the server mods'
channels, and client mods whose registry entries the server must know. The client needs a window: on a headless
machine, use --wrap with xvfb-run (as CI does) or any other wrapper (`{cmdq}` passes the command as one argument).
The client should not open an audio device (CI has none).

A loading crash (a mod rejects NeoForge or another mod, "Mod loading has failed", a RegisterEvent error) exits
with code 1 and prints the log tail and crash report at the end. With --keys, the client also loads the check-only mod
tools/keydump (compiled here against the client's libraries), which lists every registered key, and
tools/check_keys.py compares that list with the pack's key layout. Requirements: Java 21 JDK (JAVA_HOME or java in PATH);
for the client, portablemc 5 (PORTABLEMC or portablemc in PATH).
"""
import argparse
import atexit
import concurrent.futures
import functools
import http.server
import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
import threading
import time
import tomllib
import urllib.request
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACK = os.path.join(ROOT, "pack")
USER_AGENT = "zentixua/open-skies tools/boot_check.py"
# Pin both packwiz-installer's bootstrap and the installer: their releases must not change the check automatically.
BOOTSTRAP = "https://github.com/packwiz/packwiz-installer-bootstrap/releases/download/v0.0.3/packwiz-installer-bootstrap.jar"
INSTALLER = "https://github.com/packwiz/packwiz-installer/releases/download/v0.5.14/packwiz-installer.jar"
NEOFORGE = "https://maven.neoforged.net/releases/net/neoforged/neoforge/{v}/neoforge-{v}-installer.jar"
# Server scene before the client joins: the player spawns on a platform in the sky next to a sleeping villager
# (no AI, so it sleeps throughout the check). Client mods play sleep sounds there (Subtle Effects snoring).
SLEEPER = (
    "forceload add -16 -16 15 15", "gamerule doDaylightCycle false", "gamerule doMobSpawning false",
    "gamerule spawnRadius 0", "time set 18000", "defaultgamemode creative",
    "fill -4 199 -4 4 199 4 stone",
    "setblock 0 200 0 red_bed[facing=north,part=foot]", "setblock 0 200 -1 red_bed[facing=north,part=head]",
    "summon villager 0 200.5625 -1 {NoAI:1b,SleepingX:0,SleepingY:200,SleepingZ:-1}",
    "setworldspawn 2 200 2",
)
SUMMONED = re.compile(r"\]: Summoned new ")
DONE = re.compile(r"\]: Done \([0-9.]+s\)!")
JOINED = re.compile(r"\]: (\S+) joined the game")
LEFT = re.compile(r"\]: \S+ lost connection: (.*)")
# "Unreported exception thrown!": client crash outside the main loop (another thread); the report comes later.
FAILED = re.compile(r"Mod loading has failed|Loading errors encountered|Preparing crash report|Crash report saved to|"
                    r"Missing or unsupported mandatory dependencies|"
                    r"Failed to start the minecraft server|Unreported exception thrown!")


def java():
    home = os.environ.get("JAVA_HOME")
    exe = os.path.join(home, "bin", "java") if home else shutil.which("java")
    if not exe or not os.path.exists(exe):
        sys.exit("Java 21 not found: JAVA_HOME or java in PATH")
    return exe


DOWNLOADING = threading.Lock()  # The server and the client are installed at once and share the cache.


def download(url, dest) -> str:
    with DOWNLOADING:
        return download_new(url, dest)


def download_new(url, dest) -> str:
    if os.path.isfile(dest):
        return dest
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=120) as r, open(dest + ".part", "wb") as out:
                shutil.copyfileobj(r, out)
            os.replace(dest + ".part", dest)
            return dest
        except OSError as e:
            if attempt == 3:
                sys.exit(f"cannot download {url}: {e}")
            time.sleep(2 << attempt)
    raise AssertionError("unreachable")


def pack_versions():
    with open(os.path.join(PACK, "pack.toml"), "rb") as f:
        pack = tomllib.load(f)
    return pack["version"], pack["versions"]["minecraft"], pack["versions"]["neoforge"]


@functools.cache
def serve_pack():
    """Serve pack/ over HTTP on 127.0.0.1: pack.toml URL for packwiz-installer (like raw.githubusercontent.com for players)."""
    handler = functools.partial(QuietHandler, directory=PACK)
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{httpd.server_address[1]}/pack.toml"


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format, *args):  # noqa: A002 — parameter name matches BaseHTTPRequestHandler.
        pass


def install_pack(dest, side, cache):
    """Headless packwiz-installer (-g) installs pack/ into dest: mods for side and config/."""
    jar = os.path.join(dest, "packwiz-installer-bootstrap.jar")
    shutil.copyfile(download(BOOTSTRAP, os.path.join(cache, "packwiz-installer-bootstrap-0.0.3.jar")), jar)
    shutil.copyfile(download(INSTALLER, os.path.join(cache, "packwiz-installer-0.5.14.jar")),
                    os.path.join(dest, "packwiz-installer.jar"))
    run([java(), "-jar", jar, "--bootstrap-no-update", "-g", "-s", side, serve_pack()], dest, "packwiz-installer")
    mods = sorted(f for f in os.listdir(os.path.join(dest, "mods")) if f.endswith(".jar"))
    print(f"packwiz-installer ({side}): {len(mods)} mods")
    return mods


# A download stage (portablemc, packwiz-installer) can stall on a connection that never answers; without a limit the
# CI job waits out its whole timeout and leaves no log. Each stage gets RUN_TIMEOUT seconds and, as a stall or a refused
# download is a network fault, one more attempt (both stages resume what they already downloaded).
RUN_TIMEOUT = 180


def run(argv, cwd, what):
    for attempt in range(2):
        try:
            p = subprocess.run(argv, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                               timeout=RUN_TIMEOUT)
        except subprocess.TimeoutExpired as e:
            out = e.output.decode(errors="replace") if isinstance(e.output, bytes) else (e.output or "")
            print(out[-4000:])
            print(f"{what}: no exit after {RUN_TIMEOUT} s (attempt {attempt + 1} of 2)", flush=True)
            continue
        if p.returncode == 0:
            return p.stdout
        print(p.stdout[-4000:])
        print(f"{what}: exit code {p.returncode} (attempt {attempt + 1} of 2)", flush=True)
    sys.exit(f"{what}: failed twice")


def fresh(dest):
    dest = os.path.abspath(dest)
    if os.path.isdir(os.path.join(dest, "mods")):
        sys.exit(f"{dest} already contains mods/ — a new directory is required")
    os.makedirs(dest, exist_ok=True)
    return dest


def report(dest, log):
    """Print the log tail and crash report in the check output (the step log in CI)."""
    if os.path.isfile(log):
        with open(log, errors="replace") as f:
            lines = f.readlines()
        print("".join(lines[-80:]))
    crashes = os.path.join(dest, "crash-reports")
    if os.path.isdir(crashes):
        for name in sorted(os.listdir(crashes)):
            with open(os.path.join(crashes, name), errors="replace") as f:
                print(f"==== {name}\n" + f.read()[:12000])


def wait_for(proc, log, pattern, timeout, own_log=None):
    """Wait for pattern in the log while the process is alive; None on exit, timeout or loading failure.

    own_log is the process's own log when the pattern appears in another one (a client joining the server)."""
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if own_log and os.path.isfile(own_log):
            with open(own_log, errors="replace") as f:
                if FAILED.search(f.read()):
                    return None
        if os.path.isfile(log):
            with open(log, errors="replace") as f:
                text = f.read()
            if FAILED.search(text):
                return None
            m = pattern.search(text)
            if m:
                return m
        if proc.poll() is not None:
            return None
        time.sleep(1)
    return None


def stop_group(proc):
    """Send TERM to the process and its children (wrapper, JVM), then KILL after 20 s."""
    for sig, wait in ((signal.SIGTERM, 20), (signal.SIGKILL, 10)):
        try:
            os.killpg(proc.pid, sig)
        except ProcessLookupError:
            return
        try:
            proc.wait(wait)
            return
        except subprocess.TimeoutExpired:
            pass


def install_server(dest, a):
    """Install the check server into the new directory dest, listening on a free loopback port."""
    dest = fresh(dest)
    version, mc, neo = pack_versions()
    print(f"Open Skies {version}: server, Minecraft {mc}, NeoForge {neo} → {dest}")
    installer = download(NEOFORGE.format(v=neo), os.path.join(a.cache, f"neoforge-{neo}-installer.jar"))
    run([java(), "-jar", installer, "--install-server", dest], dest, "NeoForge installer")
    install_pack(dest, "server", a.cache)
    with open(os.path.join(dest, "eula.txt"), "w") as f:
        f.write("eula=true\n")
    # Loopback only; the server does not accept port 0, so ask the OS for a free port.
    import socket
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    with open(os.path.join(dest, "server.properties"), "w") as f:
        f.write(f"server-ip=127.0.0.1\nserver-port={port}\nonline-mode=false\nlevel-seed={a.seed}\n"
                "spawn-protection=0\nmotd=Open Skies boot check\n")
    return dest


def server(a):
    dest = install_server(a.dir, a)
    neo = pack_versions()[2]
    proc, log = start_server(dest, neo, a.memory, a.timeout)
    stop_server(proc, dest, log, a.timeout)


def start_server(dest, neo, memory, timeout):
    """Boot the installed check server to "Done"; return its process with console stdin and the log path."""
    args = os.path.join("libraries", "net", "neoforged", "neoforge", neo, "unix_args.txt")
    argv = [java(), f"-Xmx{memory}", f"@{args}", "nogui"]
    log = os.path.join(dest, "logs", "latest.log")
    # The previous run's log (server check before --server) already says "Done": move it aside to wait for a new one.
    if os.path.isfile(log):
        os.replace(log, os.path.join(dest, "logs", "previous-run.log"))
    started = time.monotonic()
    with open(os.path.join(dest, "console.log"), "a") as out:
        proc = subprocess.Popen(argv, cwd=dest, stdin=subprocess.PIPE, stdout=out, stderr=subprocess.STDOUT,
                                text=True, start_new_session=True)
    atexit.register(stop_group, proc)  # Whatever fails later, no server is left running.
    done = wait_for(proc, log, DONE, timeout)
    if not done:
        stop_group(proc)
        report(dest, log)
        sys.exit(f"server did not reach 'Done' (exit code {proc.returncode}, {time.monotonic() - started:.0f} s)")
    print(f"server: 'Done' {time.monotonic() - started:.0f} s after launch")
    return proc, log


def start_scene(a):
    """Boot the check server (installed first if its directory is new) and set up the villager scene."""
    srv = os.path.abspath(a.server)
    if not os.path.isdir(os.path.join(srv, "mods")):
        install_server(srv, a)
    proc, log = start_server(srv, pack_versions()[2], a.server_memory, a.timeout)
    console(proc, *SLEEPER)
    if not wait_for(proc, log, SUMMONED, 60):
        report(srv, log)
        sys.exit("server did not set up the sleeping villager scene")
    return srv, proc, log


def console(proc, *commands):
    assert proc.stdin is not None
    for c in commands:
        proc.stdin.write(c + "\n")
        proc.stdin.flush()


def stop_server(proc, dest, log, timeout):
    console(proc, "stop")
    try:
        code = proc.wait(timeout)
    except subprocess.TimeoutExpired:
        stop_group(proc)
        report(dest, log)
        sys.exit("server did not shut down after stop")
    if code != 0:
        report(dest, log)
        sys.exit(f"server exited with code {code}")
    print("server: stopped, exit code 0")


def client(a):
    dest = fresh(a.dir)
    version, mc, neo = pack_versions()
    print(f"Open Skies {version}: client, Minecraft {mc}, NeoForge {neo} → {dest}")
    pmc = os.environ.get("PORTABLEMC") or shutil.which("portablemc")
    if not pmc:
        sys.exit("portablemc 5 not found (pip install portablemc): PORTABLEMC or portablemc in PATH")
    main_dir = os.path.abspath(os.path.join(a.cache, "minecraft"))
    # The server boots while the client downloads.
    scene = concurrent.futures.ThreadPoolExecutor(1).submit(start_scene, a) if a.server else None
    base = [pmc, "--main-dir", main_dir, "--output", "machine", "start", "--jvm", java(), f"neoforge::{neo}"]
    run(base[:5] + ["start", "--dry"] + base[6:], dest, "portablemc: Minecraft and NeoForge")
    install_pack(dest, "client", a.cache)
    if a.keys:
        build_keydump(main_dir, os.path.join(dest, "mods", "keydump.jar"))
    # Skip the welcome screen (otherwise Quick Play waits behind it forever) and pausing when the window loses focus.
    options = "onboardAccessibility:false\npauseOnLostFocus:false\nsoundCategory_master:0.0\n"
    if a.server:
        # Skip the "online play is not controlled by Mojang" warning (otherwise joining waits behind it forever).
        options += "skipMultiplayerWarning:true\n"
    with open(os.path.join(dest, "options.txt"), "w") as f:
        f.write(options)
    srv = server_proc = server_log = None
    if scene:
        srv, server_proc, server_log = scene.result()
        with open(os.path.join(srv, "server.properties")) as f:
            port = re.search(r"^server-port=(\d+)$", f.read(), re.M).group(1)
        target = ["--join-server", "127.0.0.1", "--join-server-port", port]
        where = "on the check server"
    else:
        world = os.path.basename(os.path.normpath(a.world))
        shutil.copytree(a.world, os.path.join(dest, "saves", world))
        target = ["--join-world", world]
        where = f"in world '{world}'"
    argv = base[:-1] + ["--mc-dir", dest, "--username", a.user, "--resolution", "1280x720", *target,
                        f"--jvm-arg=-Xmx{a.memory}", base[-1]]
    cmd = shlex.join(argv)
    if a.wrap:
        cmd = a.wrap.replace("{cmdq}", shlex.quote(cmd)).replace("{cmd}", cmd)
    # The same command for a manual rerun (same directory, same world or server).
    with open(os.path.join(dest, "launch.sh"), "w") as f:
        f.write(f"#!/bin/sh\ncd {shlex.quote(dest)} && exec {cmd}\n")
    os.chmod(os.path.join(dest, "launch.sh"), 0o755)
    log = os.path.join(dest, "logs", "latest.log")
    started = time.monotonic()
    try:
        with open(os.path.join(dest, "console.log"), "w") as out:
            proc = subprocess.Popen(cmd, shell=True, cwd=dest, stdout=out, stderr=subprocess.STDOUT,
                                    start_new_session=True)
        try:
            # Joining appears in the world host's log: the client in singleplayer, otherwise the server.
            joined = wait_for(proc, server_log or log, JOINED, a.timeout, log)
            if not joined:
                stop_group(proc)
                report(dest, log)
                sys.exit(f"client did not join (exit code {proc.returncode}, {time.monotonic() - started:.0f} s)")
            print(f"client: {joined.group(1)} {where} {time.monotonic() - started:.0f} s after launch")
            # Stay in the world for --stay more seconds: render chunks and start mods that need a loaded world.
            end = time.monotonic() + a.stay
            while time.monotonic() < end:
                with open(log, errors="replace") as f:
                    text = f.read()
                crashed = FAILED.search(text)
                if server_log:
                    with open(server_log, errors="replace") as f:
                        left = LEFT.search(f.read())
                    if left:
                        stop_group(proc)
                        report(dest, log)
                        sys.exit(f"client disconnected from the server: {left.group(1)}")
                if crashed or proc.poll() is not None:
                    stop_group(proc)
                    report(dest, log)
                    sys.exit(f"client crashed {where} (exit code {proc.returncode})")
                time.sleep(1)
        finally:
            stop_group(proc)
    finally:
        if server_proc:
            stop_server(server_proc, srv, server_log, a.timeout)
    print(f"client: {a.stay} s {where} without crashing")
    if a.keys:
        dump = os.path.join(dest, "keydump.tsv")
        if not os.path.exists(dump):
            sys.exit("client did not write keydump.tsv (tools/keydump)")
        layout = os.path.join(PACK, "config", "defaultoptions", "keybindings.txt")
        if subprocess.run([sys.executable, os.path.join(ROOT, "tools", "check_keys.py"), dump, layout]).returncode:
            sys.exit("key layout check failed")


def build_keydump(main_dir, jar):
    """Compile tools/keydump against the client's Minecraft and NeoForge libraries into a check-only mod jar."""
    src = os.path.join(ROOT, "tools", "keydump")
    libs = [os.path.join(d, f) for d, _, files in os.walk(os.path.join(main_dir, "libraries")) for f in files
            if f.endswith(".jar")]
    # NeoForge's patched client classes (KeyMapping with conflict contexts) must come before Minecraft's own jars.
    libs.sort(key=lambda j: not os.path.basename(j).startswith("neoforge-"))
    javac = os.path.join(os.path.dirname(java()), "javac")
    classes = os.path.join(os.path.dirname(jar), "..", "keydump-classes")
    run([javac, "-nowarn", "--release", "21", "-cp", os.pathsep.join(libs), "-d", classes,
         os.path.join(src, "keydump", "KeyDump.java")], src, "javac: key dump mod")
    with zipfile.ZipFile(jar, "w") as z:
        z.write(os.path.join(src, "META-INF", "neoforge.mods.toml"), "META-INF/neoforge.mods.toml")
        for d, _, files in os.walk(classes):
            for f in files:
                z.write(os.path.join(d, f), os.path.relpath(os.path.join(d, f), classes))


def main():
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    sub = ap.add_subparsers(dest="what", required=True)
    for name in ("server", "client"):
        p = sub.add_parser(name)
        p.add_argument("dir", help="directory (new)")
        p.add_argument("--cache", default=os.path.join(ROOT, "run", "boot-cache"),
                       help="downloads: installers and client Minecraft (not downloaded again)")
        p.add_argument("--timeout", type=int, default=400, help="seconds allowed for startup")
        p.add_argument("--memory", default="4G", help="-Xmx")
        p.add_argument("--seed", default="open-skies", help="check world seed")
    c = sub.choices["client"]
    where = c.add_mutually_exclusive_group(required=True)
    where.add_argument("--world", help="world directory (e.g. the check server's world): singleplayer")
    where.add_argument("--server", help="check server directory: the client joins it "
                                        "next to a sleeping villager")
    c.add_argument("--server-memory", default="3G", help="server -Xmx with --server")
    c.add_argument("--user", default="BootCheck")
    c.add_argument("--stay", type=int, default=30, help="seconds in the world after joining")
    c.add_argument("--keys", action="store_true",
                   help="also check the key layout: tools/keydump lists every registered key, tools/check_keys.py "
                        "compares it with pack/config/defaultoptions/keybindings.txt")
    c.add_argument("--wrap", help="launch wrapper: {cmd} is the command, {cmdq} is the same command as one argument")
    a = ap.parse_args()
    a.cache = os.path.abspath(a.cache)
    (server if a.what == "server" else client)(a)


if __name__ == "__main__":
    main()
