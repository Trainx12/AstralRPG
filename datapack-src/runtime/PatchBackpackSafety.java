package astral.build;

import java.nio.file.Files;
import java.nio.file.Path;
import org.objectweb.asm.*;

/** Build tool only. Patches a single method, preserving all other upstream classes. */
public final class PatchBackpackSafety {
    public static void main(String[] args) throws Exception {
        ClassReader reader = new ClassReader(Files.readAllBytes(Path.of(args[0])));
        ClassWriter writer = new ClassWriter(reader, ClassWriter.COMPUTE_MAXS);
        int[] patched = {0};
        reader.accept(new ClassVisitor(Opcodes.ASM9, writer) {
            @Override public MethodVisitor visitMethod(int access, String name, String desc,
                                                       String signature, String[] exceptions) {
                MethodVisitor next = super.visitMethod(access, name, desc, signature, exceptions);
                if (!name.equals("getInventory") || !desc.equals(
                    "(Ljava/util/UUID;Ljava/lang/String;I)Lorg/bukkit/inventory/Inventory;")) return next;
                patched[0]++;
                return new MethodVisitor(Opcodes.ASM9, next) {
                    @Override public void visitCode() {
                        super.visitCode();
                        visitVarInsn(Opcodes.ALOAD, 1);
                        visitVarInsn(Opcodes.ILOAD, 3);
                        visitVarInsn(Opcodes.ALOAD, 0);
                        visitFieldInsn(Opcodes.GETFIELD, reader.getClassName(), "loadedInventories", "Ljava/util/Map;");
                        visitVarInsn(Opcodes.ALOAD, 0);
                        visitFieldInsn(Opcodes.GETFIELD, reader.getClassName(), "backpacksConfig",
                            "Lorg/bukkit/configuration/file/YamlConfiguration;");
                        visitMethodInsn(Opcodes.INVOKESTATIC, "astral/backpacks/BackpackSafety", "preserve",
                            "(Ljava/util/UUID;ILjava/util/Map;Lorg/bukkit/configuration/file/YamlConfiguration;)I", false);
                        visitVarInsn(Opcodes.ISTORE, 3);
                    }
                };
            }
        }, 0);
        if (patched[0] != 1) throw new IllegalStateException("Se esperaba un solo getInventory: " + patched[0]);
        Files.write(Path.of(args[1]), writer.toByteArray());
    }
}
