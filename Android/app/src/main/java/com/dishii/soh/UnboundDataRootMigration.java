package com.dishii.soh;

import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.nio.charset.StandardCharsets;

/** Rename the former default in place. Never merge two independent installations. */
final class UnboundDataRootMigration {
    static File migrate(File selected) throws IOException {
        if (!"Unbound-Preview".equals(selected.getName())) return selected;
        File target = new File(selected.getParentFile(), "Unbound");
        if (selected.exists()) {
            if (target.exists()) return selected;
            if (!selected.renameTo(target)) throw new IOException("Could not rename the legacy data folder");
        }
        // Also finishes an interrupted migration where the rename completed but preferences did not.
        repairSettings(selected, target);
        return target;
    }

    static String remapJsonPaths(String json, String source, String target) {
        // Match whole JSON path values or their children, never unrelated paths or ordinary labels.
        for (boolean escaped : new boolean[] {false, true}) {
            String from = escaped ? source.replace("/", "\\/") : source;
            String to = escaped ? target.replace("/", "\\/") : target;
            String slash = escaped ? "\\/" : "/";
            json = json.replace("\"" + from + "\"", "\"" + to + "\"")
                       .replace("\"" + from + slash, "\"" + to + slash);
        }
        return json;
    }

    private static void repairSettings(File source, File target) throws IOException {
        File config = new File(target, "shipofharkinian.json");
        File backup = new File(target, ".unbound-folder-config.bak");
        File pending = new File(target, ".unbound-folder-config.tmp");
        if (backup.exists()) {
            // A previous interruption may have left either the original or replacement present.
            if (config.exists() && !config.delete()) throw new IOException("Could not recover data-folder settings");
            if (!backup.renameTo(config)) throw new IOException("Could not restore data-folder settings");
        }
        if (!config.isFile()) return;
        ByteArrayOutputStream bytes = new ByteArrayOutputStream();
        try (FileInputStream in = new FileInputStream(config)) {
            byte[] buffer = new byte[65536];
            int count;
            while ((count = in.read(buffer)) != -1) bytes.write(buffer, 0, count);
        }
        String original = new String(bytes.toByteArray(), StandardCharsets.UTF_8);
        String updated = remapJsonPaths(original, source.getAbsolutePath(), target.getAbsolutePath());
        updated = remapJsonPaths(updated, source.getCanonicalPath(), target.getCanonicalPath());
        // Android exposes the internal storage root through both names.
        if (source.getCanonicalPath().startsWith("/storage/emulated/0/")) {
            updated = remapJsonPaths(updated, "/sdcard/Unbound-Preview", "/sdcard/Unbound");
        }
        if (original.equals(updated)) return;
        try (FileOutputStream out = new FileOutputStream(pending)) {
            out.write(updated.getBytes(StandardCharsets.UTF_8));
            out.getFD().sync();
        }
        if (!config.renameTo(backup)) throw new IOException("Could not back up data-folder settings");
        if (!pending.renameTo(config)) {
            backup.renameTo(config);
            throw new IOException("Could not update data-folder settings");
        }
        if (!backup.delete()) throw new IOException("Could not finish data-folder settings update");
    }

    private UnboundDataRootMigration() {}
}
