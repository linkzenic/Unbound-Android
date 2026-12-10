package com.dishii.soh;

import java.io.*;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.*;

/** Installs app-owned ML support without changing saves, preferences or user archives. */
final class BundledMlAssets {
    static final String DIRECTORY = ".bundled-mods";
    static final String INDEX = DIRECTORY + "/installed.tsv";
    static final String MANIFEST = "unbound-ml/bundle.tsv";
    interface Source { InputStream open(String path) throws IOException; }
    static final class Entry {
        final int priority; final String kind, name, file, sha; final long size; final Set<String> legacy;
        Entry(String[] v) throws IOException {
            if (v.length != 7) throw new IOException("Invalid bundled ML entry");
            try { priority=Integer.parseInt(v[0]); size=Long.parseLong(v[5]); }
            catch (NumberFormatException e) { throw new IOException("Invalid bundled ML size/order",e); }
            kind=v[1]; name=v[2]; file=name+".o2r"; sha=v[4];
            if (!name.matches("[A-Za-z0-9_-]+") || !v[3].equals(file) ||
                    !(kind.equals("graphics") || kind.equals("code")) || size<=0 || !sha.matches("[0-9a-f]{64}"))
                throw new IOException("Invalid bundled ML resource");
            legacy=new HashSet<>();
            if (!v[6].isEmpty()) for (String hash:v[6].split(",")) {
                if (!hash.matches("[0-9a-f]{64}")) throw new IOException("Invalid legacy ML fingerprint");
                legacy.add(hash);
            }
        }
    }
    static final class Manifest {
        final String header; final List<Entry> entries;
        Manifest(InputStream stream) throws IOException {
            try (BufferedReader reader=new BufferedReader(new InputStreamReader(stream,StandardCharsets.UTF_8))) {
                header=reader.readLine();
                if (header==null || !header.matches("unbound-ml-v1\\t[0-9a-f]{64}")) throw new IOException("Invalid bundled ML revision");
                entries=new ArrayList<>(); Set<String> names=new HashSet<>(); String line;
                while ((line=reader.readLine())!=null) {
                    if (line.isEmpty()) continue;
                    Entry e=new Entry(line.split("\\t",-1));
                    if (!names.add(e.name)) throw new IOException("Duplicate bundled ML resource");
                    entries.add(e);
                }
                if (entries.isEmpty()) throw new IOException("Empty bundled ML manifest");
                Collections.sort(entries,(a,b)->Integer.compare(a.priority,b.priority));
            }
        }
    }
    private static File inside(File root,String relative) throws IOException {
        File f=new File(root,relative);
        if (!f.getCanonicalPath().startsWith(root.getCanonicalPath()+File.separator))
            throw new IOException("Bundled ML path escapes the data folder");
        return f;
    }
    static String hash(File file) throws IOException {
        try (InputStream input=new FileInputStream(file)) { return hash(input); }
    }
    static String hash(InputStream input) throws IOException {
        try {
            MessageDigest digest=MessageDigest.getInstance("SHA-256");byte[] bytes=new byte[65536];int count;
            while ((count=input.read(bytes))!=-1) digest.update(bytes,0,count);
            StringBuilder result=new StringBuilder();for(byte b:digest.digest())result.append(String.format(Locale.ROOT,"%02x",b&255));
            return result.toString();
        } catch(NoSuchAlgorithmException e) { throw new IOException(e); }
    }
    private static List<String[]> installed(File root) throws IOException {
        List<String[]> result=new ArrayList<>();
        File index=inside(root,INDEX);
        if (!index.isFile()) return result;
        try (BufferedReader reader=new BufferedReader(new InputStreamReader(new FileInputStream(index),StandardCharsets.UTF_8))) {
            String line;while((line=reader.readLine())!=null)result.add(line.split("\\t",-1));
        }
        return result;
    }
    static boolean isCurrent(File root,Manifest manifest) {
        try {
            List<String[]> rows=installed(root);
            if (rows.size()!=manifest.entries.size()+1 || rows.get(0).length!=2 || !(rows.get(0)[0]+"\t"+rows.get(0)[1]).equals(manifest.header)) return false;
            Map<String,Entry> expected=new HashMap<>();for(Entry e:manifest.entries)expected.put(e.name,e);
            Set<String> seen=new HashSet<>();
            for(int i=1;i<rows.size();i++) {
                String[] row=rows.get(i);if(row.length!=7)return false;
                Entry e=expected.get(row[2]);if(e==null || !seen.add(e.name) || !row[0].equals(""+e.priority) || !row[1].equals(e.kind))return false;
                boolean user=row[6].equals("user");
                if(!(user || row[6].equals("reused") || row[6].matches("bundled(:[0-9a-f]{64})?")))return false;
                String ownPath="mods/"+e.file,managedPath=DIRECTORY+"/packs/"+e.sha+"/"+e.file;
                if(!row[3].equals(ownPath) && !row[3].equals(managedPath))return false;
                if(!row[6].startsWith("bundled") && !row[3].equals(ownPath))return false;
                if(!user && !row[4].equals(e.sha))return false;
                File file=inside(root,row[3]);
                if(!file.isFile() || file.length()!=Long.parseLong(row[5]) || !hash(file).equals(row[4]))return false;
                if(!user && file.length()!=e.size)return false;
                // A new local override added after initial setup must also be adopted.
                File own=inside(root,"mods/"+e.file);
                if(own.isFile() && !own.getCanonicalPath().equals(file.getCanonicalPath())) {
                    String ownHash=hash(own);
                    String ignored=row[6].startsWith("bundled:")?row[6].substring(8):"";
                    if(!ownHash.equals(ignored) && (ownHash.equals(e.sha) || !e.legacy.contains(ownHash)))return false;
                }
            }
            return true;
        } catch(IOException|RuntimeException e) { return false; }
    }
    static void install(File root,Manifest manifest,Source source) throws IOException {
        List<String[]> previous=installed(root);StringBuilder state=new StringBuilder(manifest.header).append('\n');
        Set<String> active=new HashSet<>();
        for(Entry e:manifest.entries) {
            String relative=null,origin="bundled",actual=e.sha;long size=e.size;
            File own=inside(root,"mods/"+e.file);
            if(own.isFile()) {
                String ownHash=hash(own);
                boolean knownOld=e.legacy.contains(ownHash);
                for(int i=1;i<previous.size();i++) {
                    String[] row=previous.get(i);
                    if(row.length==7 && row[2].equals(e.name) &&
                            (row[6].equals("reused") || row[6].matches("bundled(:[0-9a-f]{64})?")) &&
                            (ownHash.equals(row[4]) || row[6].equals("bundled:"+ownHash)))knownOld=true;
                }
                if(ownHash.equals(e.sha) || !knownOld) {
                    relative="mods/"+e.file;actual=ownHash;size=own.length();origin=ownHash.equals(e.sha)?"reused":"user";
                } else {
                    origin="bundled:"+ownHash;
                }
            }
            if(relative==null) {
                relative=DIRECTORY+"/packs/"+e.sha+"/"+e.file;
                File target=inside(root,relative);
                if(!target.isFile() || target.length()!=e.size || !hash(target).equals(e.sha)) {
                    if(!target.getParentFile().isDirectory() && !target.getParentFile().mkdirs())throw new IOException("Cannot create bundled ML folder");
                    File temporary=inside(root,relative+".tmp");
                    try {
                        try(InputStream input=source.open("unbound-ml/"+e.file);FileOutputStream output=new FileOutputStream(temporary)) {
                            byte[] bytes=new byte[65536];long total=0;int count;
                            while((count=input.read(bytes))!=-1) {
                                total+=count;if(total>e.size)throw new IOException("Bundled ML file exceeds expected size");output.write(bytes,0,count);
                            }
                            output.getFD().sync();
                        }
                        if(temporary.length()!=e.size || !hash(temporary).equals(e.sha))throw new IOException("Bundled ML verification failed: "+e.name);
                        if(!temporary.renameTo(target))throw new IOException("Cannot commit bundled ML resource");
                    } finally { if(temporary.exists())temporary.delete(); }
                }
            }
            active.add(relative);state.append(e.priority).append('\t').append(e.kind).append('\t').append(e.name).append('\t')
                    .append(relative).append('\t').append(actual).append('\t').append(size).append('\t').append(origin).append('\n');
        }
        File index=inside(root,INDEX);if(!index.getParentFile().isDirectory()&&!index.getParentFile().mkdirs())throw new IOException("Cannot create bundled ML index folder");
        File temporary=inside(root,INDEX+".tmp");
        try(FileOutputStream output=new FileOutputStream(temporary)) { output.write(state.toString().getBytes(StandardCharsets.UTF_8));output.getFD().sync(); }
        if(!temporary.renameTo(index))throw new IOException("Cannot commit bundled ML index");
        // Retire only unchanged files the previous installer owned. Never delete a user replacement.
        for(int i=1;i<previous.size();i++) {
            String[] row=previous.get(i);
            if(row.length!=7 || !row[6].matches("bundled(:[0-9a-f]{64})?") || active.contains(row[3]) ||
                    !row[3].matches("\\.bundled-mods/packs/[0-9a-f]{64}/[A-Za-z0-9_-]+\\.o2r"))continue;
            File old=inside(root,row[3]);
            if(old.isFile() && hash(old).equals(row[4]) && old.delete())old.getParentFile().delete();
        }
    }
}
