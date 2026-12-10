package com.dishii.soh;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.util.*;
import java.util.zip.ZipFile;

/** Runs production installer code on Android in an isolated test folder, using APK assets. */
public final class BundleApkProbe {
    static void require(boolean ok,String message){if(!ok)throw new AssertionError(message);}
    public static void main(String[] args)throws Exception{
        File root=new File(args[1]);require(!root.exists(),"Test folder already exists");require(root.mkdirs(),"Cannot create test folder");
        try(ZipFile apk=new ZipFile(args[0])){
            final int[] opens={0};
            BundledMlAssets.Source source=path->{opens[0]++;return apk.getInputStream(apk.getEntry("assets/"+path));};
            BundledMlAssets.Manifest manifest=new BundledMlAssets.Manifest(source.open(BundledMlAssets.MANIFEST));
            byte[] save="bundle-test-save".getBytes(StandardCharsets.UTF_8),settings="{\"personal-setting\":true}".getBytes(StandardCharsets.UTF_8);
            new File(root,"Save").mkdirs();Files.write(new File(root,"Save/file1.sav").toPath(),save);Files.write(new File(root,"shipofharkinian.json").toPath(),settings);
            opens[0]=0;BundledMlAssets.install(root,manifest,source);require(opens[0]==manifest.entries.size()&&BundledMlAssets.isCurrent(root,manifest),"Fresh APK bundle setup failed");
            opens[0]=0;BundledMlAssets.install(root,manifest,source);require(opens[0]==0,"Repeated setup recopied payloads");
            BundledMlAssets.Entry small=Collections.min(manifest.entries,(a,b)->Long.compare(a.size,b.size));
            File corrupt=new File(root,".bundled-mods/packs/"+small.sha+"/"+small.file);
            try(RandomAccessFile f=new RandomAccessFile(corrupt,"rw")){int first=f.read();f.seek(0);f.write(first^1);}
            require(!BundledMlAssets.isCurrent(root,manifest),"Corruption not detected on Android");opens[0]=0;BundledMlAssets.install(root,manifest,source);require(opens[0]==1&&BundledMlAssets.isCurrent(root,manifest),"Corruption repair failed");
            // Simulate existing preview packs without duplicating the large archive.
            new File(root,"mods").mkdirs();
            for(BundledMlAssets.Entry e:manifest.entries){File managed=new File(root,".bundled-mods/packs/"+e.sha+"/"+e.file);require(managed.renameTo(new File(root,"mods/"+e.file)),"Cannot stage existing pack");}
            opens[0]=0;BundledMlAssets.install(root,manifest,source);require(opens[0]==0&&BundledMlAssets.isCurrent(root,manifest),"Existing preview packs were not reused");
            String index=new String(Files.readAllBytes(new File(root,BundledMlAssets.INDEX).toPath()),StandardCharsets.UTF_8);require(!index.contains("\tbundled\n"),"Unexpected duplicate bundle copy");
            require(Arrays.equals(save,Files.readAllBytes(new File(root,"Save/file1.sav").toPath())),"Save changed");require(Arrays.equals(settings,Files.readAllBytes(new File(root,"shipofharkinian.json").toPath())),"Settings changed");
            System.out.println("ML_BUNDLE_ANDROID_APK passed: all actual APK payloads, fresh setup, repeat/no recopy, corruption repair, existing-pack reuse, settings/save preservation");
        }
    }
}
