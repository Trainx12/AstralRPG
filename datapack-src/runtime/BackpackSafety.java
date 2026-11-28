package astral.backpacks;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.inventory.Inventory;

/** Guard injected into the installed BackpackManager without replacing its other fixes. */
public final class BackpackSafety {
    private BackpackSafety() {}

    public static int preserve(UUID id, int requested, Map<UUID, Inventory> loaded,
                               YamlConfiguration saved) {
        Inventory cached = loaded.get(id);
        Object contents = saved.get(id + ".contents");
        int diskSize = contents instanceof List<?> list ? list.size() : 0;
        int size = Math.max(requested, Math.max(diskSize, cached == null ? 0 : cached.getSize()));
        if (size < 9 || size > 54 || size % 9 != 0) {
            // Fail before the upstream code can overwrite malformed/oversized storage.
            throw new IllegalStateException("Tamano de mochila inseguro: " + id + " (" + size + ")");
        }
        if (cached != null && size > cached.getSize()) {
            // Close the old view while it is still the canonical cached inventory.
            // Otherwise another viewer can keep editing an orphaned inventory after an upgrade.
            for (var viewer : new ArrayList<>(cached.getViewers())) viewer.closeInventory();
        }
        return size;
    }
}
