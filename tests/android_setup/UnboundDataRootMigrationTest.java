package com.dishii.soh;

import java.io.File;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.charset.StandardCharsets;
import java.util.Arrays;

public final class UnboundDataRootMigrationTest {
    private static void check(boolean value) { if (!value) throw new AssertionError(); }
    private static void write(File file, String text) throws IOException {
        file.getParentFile().mkdirs(); Files.write(file.toPath(), text.getBytes(StandardCharsets.UTF_8));
    }
    private static String read(File file) throws IOException {
        return new String(Files.readAllBytes(file.toPath()), StandardCharsets.UTF_8);
    }
    public static void main(String[] args) throws Exception {
        File fixture = new File(args[0]); fixture.mkdirs();
        File old = new File(fixture, "normal/Unbound-Preview"), target = new File(old.getParentFile(), "Unbound");
        write(new File(old, "Save/file1.sav"), "fresh save");
        write(new File(old, "mods/graphics.o2r"), "original asset bytes");
        String json = "{\"local\":\"" + old + "/mods\",\"external\":\"/external/SoH/mods\",\"other\":\"" + old + "-other/mods\"}";
        write(new File(old, "shipofharkinian.json"), json);
        Object inode = Files.getAttribute(new File(old, "mods/graphics.o2r").toPath(), "unix:ino");
        check(UnboundDataRootMigration.migrate(old).equals(target)); check(!old.exists());
        check(read(new File(target, "Save/file1.sav")).equals("fresh save"));
        check(Files.getAttribute(new File(target, "mods/graphics.o2r").toPath(), "unix:ino").equals(inode));
        String updated = read(new File(target, "shipofharkinian.json"));
        check(updated.contains("\"local\":\"" + target + "/mods\""));
        check(updated.contains("/external/SoH/mods") && updated.contains(old + "-other/mods"));
        check(UnboundDataRootMigration.migrate(old).equals(target)); // Interrupted preference commit.
        check(UnboundDataRootMigration.migrate(target).equals(target)); // Idempotent.

        File collision = new File(fixture, "collision/Unbound-Preview");
        File existing = new File(collision.getParentFile(), "Unbound");
        write(new File(collision, "Save/file1.sav"), "active"); write(new File(existing, "Save/file1.sav"), "independent");
        check(UnboundDataRootMigration.migrate(collision).equals(collision));
        check(read(new File(collision, "Save/file1.sav")).equals("active"));
        check(read(new File(existing, "Save/file1.sav")).equals("independent"));

        File custom = new File(fixture, "MyGames"); custom.mkdirs();
        check(UnboundDataRootMigration.migrate(custom).equals(custom));
        File missing = new File(fixture, "missing/Unbound-Preview");
        check(UnboundDataRootMigration.migrate(missing).getName().equals("Unbound"));

        File interrupted = new File(fixture, "recovery/Unbound-Preview");
        File recovered = new File(interrupted.getParentFile(), "Unbound");
        String recovery = "{\"root\":\"" + interrupted + "\"}";
        write(new File(recovered, ".unbound-folder-config.bak"), recovery);
        write(new File(recovered, "shipofharkinian.json"), "interrupted replacement");
        check(UnboundDataRootMigration.migrate(interrupted).equals(recovered));
        check(read(new File(recovered, "shipofharkinian.json")).contains(recovered.toString()));
        check(!new File(recovered, ".unbound-folder-config.bak").exists());

        String escaped = "{\"root\":\"\\/sdcard\\/Unbound-Preview\\/mods\",\"label\":\"Unbound-Preview\"}";
        check(UnboundDataRootMigration.remapJsonPaths(escaped, "/sdcard/Unbound-Preview", "/sdcard/Unbound")
                .equals("{\"root\":\"\\/sdcard\\/Unbound\\/mods\",\"label\":\"Unbound-Preview\"}"));
        File failureParent = new File(fixture, "failure"); failureParent.mkdirs();
        File failure = new File(failureParent, "Unbound-Preview") {
            @Override public boolean renameTo(File destination) { return false; }
        };
        failure.mkdir();
        boolean failed = false;
        try { UnboundDataRootMigration.migrate(failure); } catch(IOException e) { failed = true; }
        check(failed && failure.isDirectory() && !new File(failureParent, "Unbound").exists());
        System.out.println("PASS: in-place rename preserves saves/assets, settings paths, custom roots, collisions and interrupted migrations");
    }
}
