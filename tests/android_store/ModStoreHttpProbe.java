package com.dishii.soh;

import java.io.*;
import java.nio.file.*;
import java.security.*;
import org.json.JSONObject;

/** Run under dalvikvm, using the real Android HTTPS implementation off the main thread. */
public final class ModStoreHttpProbe {
    public static void main(String[] args) throws Exception {
        final String[] error = new String[1];
        Thread worker = new Thread(() -> error[0] = ModStoreHttp.download(args[0], args[1], Long.parseLong(args[2]),
                (received,total) -> true), "StoreProbe");
        worker.start();worker.join();
        if(error[0] != null) throw new IOException(error[0]);
        byte[] data=Files.readAllBytes(Paths.get(args[1]));
        MessageDigest hash=MessageDigest.getInstance("SHA-256");
        StringBuilder hex=new StringBuilder();for(byte b:hash.digest(data))hex.append(String.format("%02x",b&255));
        System.out.println("ANDROID_HTTPS bytes="+data.length+" sha256="+hex);
        if(args.length>3 && args[3].equals("catalog")) {
            JSONObject envelope=new JSONObject(new String(data,"UTF-8"));
            JSONObject payload=new JSONObject(envelope.getString("payload"));
            System.out.println("ANDROID_STORE_CATALOG mods="+payload.getJSONObject("mods").length());
        }
    }
}
