package keydump;

import java.io.IOException;
import java.io.PrintWriter;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.common.NeoForge;

/**
 * Check-only mod (tools/boot_check.py --keys): on the first client tick, when every mod has registered its keys,
 * writes keydump.tsv to the game directory, one line per key: name, category, default key, default modifier,
 * conflict context class and value, current key, current modifier. Not part of the pack.
 */
@Mod("keydump")
public final class KeyDump {
    private boolean done;

    public KeyDump() {
        NeoForge.EVENT_BUS.addListener(ClientTickEvent.Post.class, e -> dump());
    }

    private void dump() {
        if (done) return;
        done = true;
        Minecraft mc = Minecraft.getInstance();
        Path out = mc.gameDirectory.toPath().resolve("keydump.tsv");
        Path tmp = out.resolveSibling("keydump.tsv.tmp");
        try (PrintWriter w = new PrintWriter(Files.newBufferedWriter(tmp))) {
            for (KeyMapping k : mc.options.keyMappings) {
                Object ctx = k.getKeyConflictContext();
                w.println(String.join("\t", k.getName(), k.getCategory(), k.getDefaultKey().getName(),
                        k.getDefaultKeyModifier().name(), ctx.getClass().getName(), String.valueOf(ctx),
                        k.getKey().getName(), k.getKeyModifier().name()));
            }
        } catch (IOException ex) {
            throw new RuntimeException(ex);
        }
        try {
            Files.move(tmp, out, StandardCopyOption.REPLACE_EXISTING);
        } catch (IOException ex) {
            throw new RuntimeException(ex);
        }
    }
}
