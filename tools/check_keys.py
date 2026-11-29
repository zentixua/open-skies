#!/usr/bin/env python3
"""Check the pack's key layout against the keys the game actually registers.

  python3 tools/check_keys.py keydump.tsv pack/config/defaultoptions/keybindings.txt

keydump.tsv comes from a client with the whole pack (tools/boot_check.py client … --keys). The layout must:
- list every registered key except JEI's (JEI's keys work only in its own screens and stay as JEI ships them), so a
  mod update with new defaults cannot move a key, and a new mod's keys get a place in the layout;
- list no key the game does not register (a removed or renamed mod);
- be what a fresh instance actually holds (a misspelled key or modifier, or Default Options not applying the file);
- give no two actions the same key and modifier where both can fire at once, except the groups in SHARED below,
  each of which is one meaning in different situations. NeoForge fires every binding on a pressed key whose context
  is active, so such a pair acts together. A binding whose context is a screen (GUI) only fires there.
"""
import collections
import sys

UNBOUND = "key.keyboard.unknown"
SKIP_PREFIXES = ("key.jei.",)

# Keys shared on purpose: the same key means the same thing in different situations, and the situations exclude each
# other (one vehicle, one item in hand). A group must be listed in full; a new action on one of these keys fails.
SHARED = {
    ("key.mouse.left", "NONE"): ({"key.attack", "key.createbigcannons.fire_controlled_cannon", "key.incoming.fire"},
                                 "attack; fire from a cannon mount; launch in Incoming's binoculars"),
    ("key.keyboard.left.shift", "NONE"): ({"key.sneak", "create.keyinfo.shift_modifier", "key.jade.show_details",
                                           "key.aeroworks.joystick.free_camera"},
                                          "Shift as in Minecraft; Create, Jade and Aeroworks read it as a modifier"),
    ("key.keyboard.left.control", "NONE"): ({"key.sprint", "key.immersive_aircraft.boost",
                                             "create.keyinfo.ctrl_modifier"}, "faster: sprint, aircraft boost"),
    ("key.keyboard.left.alt", "NONE"): ({"create.keyinfo.toolmenu", "create.keyinfo.toolbelt",
                                         "create.keyinfo.alt_modifier"}, "Create's own Alt"),
    ("key.keyboard.a", "NONE"): ({"key.left", "key.do_a_barrel_roll.yaw_left"}, "left; on elytra: yaw left"),
    ("key.keyboard.d", "NONE"): ({"key.right", "key.do_a_barrel_roll.yaw_right"}, "right; on elytra: yaw right"),
    ("key.keyboard.w", "NONE"): ({"key.forward", "key.ponder.ponder"}, "Ponder: hold W over an item in a screen"),
    ("key.keyboard.x", "NONE"): ({"create_tweaked_controllers.keybind.controller_exit",
                                  "key.immersive_aircraft.dismount"}, "leave: a controller or an aircraft"),
    ("key.keyboard.h", "NONE"): ({"create_tweaked_controllers.keybind.mouse_focus",
                                  "key.immersive_aircraft.free_look"}, "mouse looks around: controller, aircraft"),
    ("key.keyboard.grave.accent", "NONE"): ({"key.createbigcannons.pitch_mode",
                                             "key.immersive_aircraft.mouse_control"},
                                            "mouse steers: cannon mount, aircraft"),
    ("key.keyboard.r", "NONE"): ({"key.pointblack.reload", "create_tweaked_controllers.keybind.mouse_reset"},
                                 "reload a gun in hand; recenter a controller in hand"),
    ("key.keyboard.tab", "NONE"): ({"key.playerlist", "simulated.keyinfo.rotate_mode"},
                                   "the creative physics staff's tooltip says Tab"),
}


def screen_only(context_class, context):
    """Contexts that fire only inside a screen: vanilla GUI and mods' screen contexts."""
    return context == "GUI" or "Screen" in context_class or "Gui" in context_class


def main(dump_path, layout_path):
    dump = {}
    for line in open(dump_path, encoding="utf-8"):
        f = line.rstrip("\n").split("\t")
        dump[f[0]] = {"context_class": f[4], "context": f[5], "current": (f[6], f[7])}
    layout = {}
    for n, line in enumerate(open(layout_path, encoding="utf-8"), 1):
        line = line.rstrip("\n")
        if not line.startswith("key_"):
            sys.exit(f"{layout_path}:{n}: not a key line: {line!r}")
        name, rest = line[4:].split(":", 1)
        key, modifier = rest.rsplit(":", 1)
        if name in layout:
            sys.exit(f"{layout_path}:{n}: {name} listed twice")
        layout[name] = (key, modifier or "NONE")
    errors = []
    for name in sorted(dump):
        if name not in layout and not name.startswith(SKIP_PREFIXES):
            errors.append(f"missing from the layout: {name}")
    for name in sorted(layout):
        if name not in dump:
            errors.append(f"not registered by any mod in the pack: {name}")
    for name in sorted(set(layout) & set(dump)):
        # A fresh instance must hold exactly the layout: catches misspelled keys or modifiers and Default Options
        # not applying the file.
        if dump[name]["current"] != layout[name]:
            errors.append(f"{name}: the game has {':'.join(dump[name]['current'])}, the layout says "
                          f"{':'.join(layout[name])}")
    groups = collections.defaultdict(set)
    for name, binding in layout.items():
        info = dump.get(name)
        if binding[0] == UNBOUND or info is None or screen_only(info["context_class"], info["context"]):
            continue
        groups[binding].add(name)
    for binding, names in sorted(groups.items()):
        if len(names) < 2:
            continue
        allowed = SHARED.get(binding, (set(), ""))[0]
        if names != allowed:
            errors.append(f"{binding[0]}" + (f"+{binding[1]}" if binding[1] != "NONE" else "")
                          + f" fires together: {', '.join(sorted(names))}")
    for binding, (names, _) in SHARED.items():
        if len(groups.get(binding, ())) < 2:
            errors.append(f"SHARED lists {binding[0]} for {', '.join(sorted(names))}, which no longer share it")
    for e in errors:
        print(e)
    print(f"keys: {len(dump)} registered, {len(layout)} in the layout, {len(errors)} problems")
    return 1 if errors else 0


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1], sys.argv[2]))
