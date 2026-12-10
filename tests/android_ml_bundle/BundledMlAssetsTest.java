package com.dishii.soh;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;

public final class BundledMlAssetsTest {
    static final String GRAPHICS="MissingLink-Reloaded-HD", CODE="missinglink";
    static int opened;
    static byte[] bytes(String value){return value.getBytes(StandardCharsets.UTF_8);}
    static String sha(byte[] data)throws IOException{return BundledMlAssets.hash(new ByteArrayInputStream(data));}
    static byte[] payload(String name,int version){return bytes(name+"-payload-"+version);}
    static BundledMlAssets.Manifest manifest(int version)throws IOException{
        StringBuilder s=new StringBuilder("unbound-ml-v1\t").append(sha(bytes("revision-"+version))).append('\n');
        for(String name:new String[]{GRAPHICS,CODE}){
            byte[] data=payload(name,version);s.append(name.equals(CODE)?50:10).append('\t').append(name.equals(CODE)?"code":"graphics").append('\t').append(name).append('\t').append(name).append(".o2r\t").append(sha(data)).append('\t').append(data.length).append('\t').append(version>1?sha(payload(name,1)):"").append('\n');
        }
        return new BundledMlAssets.Manifest(new ByteArrayInputStream(bytes(s.toString())));
    }
    static BundledMlAssets.Source source(final int version){return path->{opened++;String name=path.substring(path.lastIndexOf('/')+1).replace(".o2r","");return new ByteArrayInputStream(payload(name,version));};}
    static void write(File root,String path,byte[] data)throws IOException{File f=new File(root,path);f.getParentFile().mkdirs();Files.write(f.toPath(),data);}
    static byte[] read(File root,String path)throws IOException{return Files.readAllBytes(new File(root,path).toPath());}
    static String state(File root)throws IOException{return new String(read(root,BundledMlAssets.INDEX),StandardCharsets.UTF_8);}
    static void check(boolean value,String message){if(!value)throw new AssertionError(message);}
    static String managed(String name,int version)throws IOException{return ".bundled-mods/packs/"+sha(payload(name,version))+"/"+name+".o2r";}
    public static void main(String[] args)throws Exception{
        Path directory=Files.createTempDirectory(Paths.get(args[0]),"ml-bundle-unit-");
        try{
            File root=directory.resolve("fresh").toFile();root.mkdirs();byte[] save=bytes("personal save"),config=bytes("personal settings");write(root,"Save/file1.sav",save);write(root,"shipofharkinian.json",config);
            BundledMlAssets.Manifest one=manifest(1),two=manifest(2),three=manifest(3);
            check(!BundledMlAssets.isCurrent(root,one),"fresh state incorrectly current");opened=0;BundledMlAssets.install(root,one,source(1));check(opened==2&&BundledMlAssets.isCurrent(root,one),"fresh install");
            opened=0;BundledMlAssets.install(root,one,source(1));check(opened==0,"unchanged files recopied");
            check(Arrays.equals(save,read(root,"Save/file1.sav"))&&Arrays.equals(config,read(root,"shipofharkinian.json")),"personal files changed");
            String old=managed(GRAPHICS,1);write(root,old,bytes("corrupt-same-length"));check(!BundledMlAssets.isCurrent(root,one),"corruption undetected");BundledMlAssets.install(root,one,source(1));check(BundledMlAssets.isCurrent(root,one),"corruption not repaired");
            BundledMlAssets.install(root,two,source(2));check(BundledMlAssets.isCurrent(root,two)&&!new File(root,old).exists(),"upgrade or owned cleanup failed");
            byte[] oldIndex=read(root,BundledMlAssets.INDEX);
            try{BundledMlAssets.install(root,three,path->{throw new IOException("interrupted copy");});throw new AssertionError("failure swallowed");}catch(IOException expected){}
            check(Arrays.equals(oldIndex,read(root,BundledMlAssets.INDEX))&&BundledMlAssets.isCurrent(root,two),"interruption committed partial state");
            try{BundledMlAssets.install(root,three,path->new ByteArrayInputStream(bytes("bad")));throw new AssertionError("bad payload accepted");}catch(IOException expected){}
            check(Arrays.equals(oldIndex,read(root,BundledMlAssets.INDEX)),"bad payload changed marker");
            BundledMlAssets.install(root,three,source(3));check(BundledMlAssets.isCurrent(root,three),"retry failed");
            write(root,managed(GRAPHICS,3),bytes("unique user edit"));BundledMlAssets.install(root,manifest(4),source(4));check(new File(root,managed(GRAPHICS,3)).isFile(),"modified old data deleted");
            File reused=directory.resolve("reused").toFile();write(reused,"mods/"+GRAPHICS+".o2r",payload(GRAPHICS,2));write(reused,"mods/"+CODE+".o2r",payload(CODE,2));opened=0;BundledMlAssets.install(reused,two,source(2));check(opened==0&&state(reused).contains("\treused\n"),"identical local copies not reused");
            BundledMlAssets.Manifest upgrade=manifest(3);for(BundledMlAssets.Entry e:upgrade.entries)e.legacy.clear();
            BundledMlAssets.install(reused,upgrade,source(3));check(BundledMlAssets.isCurrent(reused,upgrade)&&state(reused).contains(managed(CODE,3)),"previously reused bundle failed automatic upgrade");
            BundledMlAssets.Manifest later=manifest(4);for(BundledMlAssets.Entry e:later.entries)e.legacy.clear();
            BundledMlAssets.install(reused,later,source(4));check(BundledMlAssets.isCurrent(reused,later),"old legacy copy was incorrectly adopted on a later upgrade");
            File custom=directory.resolve("custom").toFile();byte[] art=bytes("custom replacement");write(custom,"mods/"+GRAPHICS+".o2r",art);write(custom,"mods/"+CODE+".o2r",payload(CODE,1));BundledMlAssets.install(custom,two,source(2));check(Arrays.equals(art,read(custom,"mods/"+GRAPHICS+".o2r"))&&state(custom).contains("\tuser\n"),"custom replacement overwritten");check(state(custom).contains(managed(CODE,2)),"known old code mod not upgraded");check(BundledMlAssets.isCurrent(custom,two),"custom/legacy state invalid");
            File added=directory.resolve("added").toFile();BundledMlAssets.install(added,one,source(1));write(added,"mods/"+GRAPHICS+".o2r",art);check(!BundledMlAssets.isCurrent(added,one),"new local override not detected");BundledMlAssets.install(added,one,source(1));check(state(added).contains("mods/"+GRAPHICS+".o2r")&&!new File(added,managed(GRAPHICS,1)).exists(),"new override not adopted");
            String bad=state(added).replace("mods/"+GRAPHICS+".o2r","Save/file1.sav");write(added,BundledMlAssets.INDEX,bytes(bad));check(!BundledMlAssets.isCurrent(added,one),"invalid installed path accepted");
            try{new BundledMlAssets.Manifest(new ByteArrayInputStream(bytes("unbound-ml-v1\t"+sha(bytes("x"))+"\n10\tgraphics\t../escape\t../escape.o2r\t"+sha(bytes("x"))+"\t1\t\n")));throw new AssertionError("unsafe manifest accepted");}catch(IOException expected){}
            System.out.println("ML_BUNDLE_JAVA passed: fresh/upgrade/idempotence/reuse/custom overrides/corruption/interruption/retry/cleanup/path validation; settings and saves preserved");
        }finally{
            try(java.util.stream.Stream<Path> paths=Files.walk(directory)){paths.sorted(Comparator.reverseOrder()).forEach(path->{try{Files.delete(path);}catch(IOException e){throw new UncheckedIOException(e);}});}
        }
    }
}
