package astraltest;

import java.util.*;
import org.bukkit.*;
import org.bukkit.inventory.ItemStack;
import org.bukkit.plugin.java.JavaPlugin;

/** Ensayo local del arreglo del cursor de AstralMesa (huella del clic). Nunca va al server.
 *  Arma la huella que mandaria el cliente para un item decorado, la pasa por AstralMesaPaquetes.real
 *  y verifica que el server la toma como el item real (antes no, que es el problema). */
public final class MesaCursorProbe extends JavaPlugin {
    @Override public void onEnable() {
        Bukkit.getScheduler().runTaskLater(this, () -> {
            try { probar(); } catch (Throwable t) { getLogger().severe("CURSOR ERROR " + t); t.printStackTrace(); }
            Bukkit.shutdown();
        }, 60);
    }

    void probar() throws Exception {
        var mesa = Bukkit.getPluginManager().getPlugin("AstralMesa");
        var cl = mesa.getClass().getClassLoader();
        var paq = cl.loadClass("astral.AstralMesaPaquetes");
        var fPaq = mesa.getClass().getDeclaredField("oyente"); fPaq.setAccessible(true);
        Object q = fPaq.get(mesa);
        if (q == null) throw new IllegalStateException("AstralMesaPaquetes no esta activo");
        var ops = net.minecraft.server.MinecraftServer.getServer().registryAccess()
            .createSerializationContext(net.minecraft.util.HashOps.CRC32C_INSTANCE);
        net.minecraft.network.HashedPatchMap.HashGenerator h = c -> c.encodeValue(ops).getOrThrow().asInt();
        var decorar = mesa.getClass().getMethod("decorar", ItemStack.class, boolean.class, boolean.class, boolean.class);
        var anotar = paq.getDeclaredMethod("anotar", UUID.class, net.minecraft.network.HashedPatchMap.HashGenerator.class, ItemStack.class, ItemStack.class);
        anotar.setAccessible(true);
        var real = paq.getDeclaredMethod("real", Map.class, com.github.retrooper.packetevents.protocol.item.HashedStack.class);
        real.setAccessible(true);
        var fHuellas = paq.getDeclaredField("huellas"); fHuellas.setAccessible(true);
        UUID id = UUID.randomUUID();

        var items = new LinkedHashMap<String, ItemStack>();
        var espada = new ItemStack(Material.DIAMOND_SWORD);
        espada.addEnchantment(Registry.ENCHANTMENT.get(NamespacedKey.minecraft("sharpness")), 4);
        espada.addEnchantment(Registry.ENCHANTMENT.get(NamespacedKey.minecraft("unbreaking")), 3);
        items.put("espada", espada);
        var libro = new ItemStack(Material.ENCHANTED_BOOK);
        var lm = (org.bukkit.inventory.meta.EnchantmentStorageMeta) libro.getItemMeta();
        lm.addStoredEnchant(Registry.ENCHANTMENT.get(NamespacedKey.minecraft("protection")), 2, true);
        libro.setItemMeta(lm);
        items.put("libro", libro);
        var pala = new ItemStack(Material.IRON_SHOVEL);
        pala.addEnchantment(Registry.ENCHANTMENT.get(NamespacedKey.minecraft("efficiency")), 2);
        var pm = pala.getItemMeta(); pm.lore(List.of(net.kyori.adventure.text.Component.text("lore propio")));
        pala.setItemMeta(pm);
        items.put("pala_con_lore", pala);

        int ok = 0, mal = 0;
        for (var en : items.entrySet()) {
            ItemStack orig = en.getValue();
            ItemStack dec = (ItemStack) decorar.invoke(mesa, orig, false, false, false);
            if (dec == null) { getLogger().warning("CURSOR " + en.getKey() + ": decorar no cambio nada"); mal++; continue; }
            anotar.invoke(q, id, h, orig, dec);
            var nmsOrig = org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(orig);
            var nmsDec = org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(dec);
            // Lo que manda el cliente: la huella del item como lo ve (decorado).
            var cliente = net.minecraft.network.HashedPatchMap.create(nmsDec.getComponentsPatch(), h);
            boolean antes = cliente.matches(nmsOrig.getComponentsPatch(), h);
            var pe = new com.github.retrooper.packetevents.protocol.item.HashedStack(
                com.github.retrooper.packetevents.protocol.item.type.ItemTypes.getByName(
                    net.minecraft.core.registries.BuiltInRegistries.ITEM.getKey(nmsDec.getItem()).toString()),
                nmsDec.getCount(), aPE(cliente));
            var anotadas = ((Map<?, ?>) fHuellas.get(q)).get(id);
            var corregida = (com.github.retrooper.packetevents.protocol.item.HashedStack) real.invoke(null, anotadas, pe);
            boolean despues = corregida != null && aNMS(corregida.getComponents()).matches(nmsOrig.getComponentsPatch(), h);
            // Un item sin decorar (otro objeto cualquiera) no se toca.
            var otro = net.minecraft.network.HashedPatchMap.create(
                org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(new ItemStack(Material.STONE, 5)).getComponentsPatch(), h);
            var intacto = real.invoke(null, anotadas, new com.github.retrooper.packetevents.protocol.item.HashedStack(
                com.github.retrooper.packetevents.protocol.item.type.ItemTypes.getByName("minecraft:stone"), 5, aPE(otro)));
            boolean bien = !antes && despues && intacto == null;
            getLogger().info("CURSOR " + en.getKey() + ": antes_coincide=" + antes + " despues_coincide=" + despues
                + " otro_intacto=" + (intacto == null) + (bien ? " OK" : " FALLA"));
            if (bien) ok++; else mal++;
        }
        getLogger().info("CURSOR RESULTADO ok=" + ok + " fallas=" + mal);
    }

    static com.github.retrooper.packetevents.protocol.component.HashedComponentPatchMap aPE(net.minecraft.network.HashedPatchMap m) {
        var puestos = new HashMap<com.github.retrooper.packetevents.protocol.component.ComponentType<?>, Integer>();
        m.addedComponents().forEach((t, v) -> puestos.put(com.github.retrooper.packetevents.protocol.component.ComponentTypes.getByName(
            net.minecraft.core.registries.BuiltInRegistries.DATA_COMPONENT_TYPE.getKey(t).toString()), v));
        var sacados = new HashSet<com.github.retrooper.packetevents.protocol.component.ComponentType<?>>();
        m.removedComponents().forEach(t -> sacados.add(com.github.retrooper.packetevents.protocol.component.ComponentTypes.getByName(
            net.minecraft.core.registries.BuiltInRegistries.DATA_COMPONENT_TYPE.getKey(t).toString())));
        return new com.github.retrooper.packetevents.protocol.component.HashedComponentPatchMap(puestos, sacados);
    }

    static net.minecraft.network.HashedPatchMap aNMS(com.github.retrooper.packetevents.protocol.component.HashedComponentPatchMap m) {
        var reg = net.minecraft.core.registries.BuiltInRegistries.DATA_COMPONENT_TYPE;
        var puestos = new HashMap<net.minecraft.core.component.DataComponentType<?>, Integer>();
        m.getAddedComponents().forEach((t, v) -> puestos.put(reg.getValue(net.minecraft.resources.Identifier.parse(t.getName().toString())), v));
        var sacados = new HashSet<net.minecraft.core.component.DataComponentType<?>>();
        m.getRemovedComponents().forEach(t -> sacados.add(reg.getValue(net.minecraft.resources.Identifier.parse(t.getName().toString()))));
        return new net.minecraft.network.HashedPatchMap(puestos, sacados);
    }
}
