package com.dishii.soh;

import android.graphics.*;
import org.json.*;
import java.io.*;
import java.nio.*;
import java.nio.charset.StandardCharsets;
import java.util.*;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.zip.*;

/** Runs in an isolated app_process on Android; never touches the game's data folder. */
public final class AndroidCheck {
    static void require(boolean value,String message){if(!value)throw new AssertionError(message);}
    static JSONObject artwork(String key,byte[] bytes)throws Exception {
        return new JSONObject().put("id",key).put("path","THE LEGEND OF ZELDA/Hacks/The Missing Link/test #1.png")
            .put("sha256",MissingLinkHd.digest("SHA-256",bytes)).put("bytes",bytes.length).put("width",8).put("height",8);
    }
    static byte[] png(int color)throws Exception {
        Bitmap image=Bitmap.createBitmap(8,8,Bitmap.Config.ARGB_8888);image.eraseColor(color);
        ByteArrayOutputStream out=new ByteArrayOutputStream();image.compress(Bitmap.CompressFormat.PNG,100,out);image.recycle();return out.toByteArray();
    }
    static void write(File file,byte[] bytes)throws Exception{try(FileOutputStream out=new FileOutputStream(file)){out.write(bytes);}}
    static void fixtures(File root)throws Exception {
        Bitmap edge=Bitmap.createBitmap(8,8,Bitmap.Config.ARGB_8888);edge.setPremultiplied(false);
        for(int y=0;y<8;y++)for(int x=0;x<8;x++)edge.setPixel(x,y,x<4?0xffff0000:0x000000ff);
        int[] filtered=MissingLinkHd.Lanczos.resize(edge,4,4,new AtomicBoolean());edge.recycle();
        boolean partial=false;
        for(int c:filtered){int a=c>>>24;if(a>0){require((c&0xffff)==0 && (c>>>16&255)==255,"Transparent-edge color halo");if(a<255)partial=true;}}
        require(partial,"Antialiased alpha edge lost");
        byte[] red=png(0xffff0000),blue=png(0xff0000ff);String id1="1111111111111111111111111111111111111111",id2="2222222222222222222222222222222222222222";
        JSONArray art=new JSONArray().put(artwork(id1,red)).put(artwork(id2,blue));JSONArray resources=new JSONArray();
        for(String key:new String[]{id1,id2})resources.put(new JSONObject().put("path","alt/missinglink-reloaded/textures/"+key).put("artwork",key)
            .put("type",1).put("width",4).put("height",4).put("horizontal",2).put("vertical",2));
        JSONObject recipe=new JSONObject().put("schema",1).put("converter",1).put("repository",MissingLinkHd.REPOSITORY)
            .put("revision","2340c033932f5ea0a9e62ce0eb2edb7baf680fc4").put("artwork",art).put("resources",resources)
            .put("aliases",new JSONObject().put("alt/objects/object_ml_test/icon.meta","alt/missinglink-reloaded/textures/"+id1));
        MissingLinkHd.Plan p=new MissingLinkHd.Plan(recipe.toString().getBytes(StandardCharsets.UTF_8));
        require(p.url(art.getJSONObject(0)).toString().contains("%23"),"PNG # must be encoded, not a fragment");
        AtomicBoolean cancel=new AtomicBoolean();MissingLinkHd.Progress quiet=(s,d,t,r,b)->{};int[] calls={0};
        MissingLinkHd.Fetch interrupted=(u,d,s,c,pr,done,total,before,bytes)->{
            calls[0]++;if(done==1){c.set(true);throw new MissingLinkHd.Cancelled();}
            try{write(d,red);}catch(Exception e){throw new IOException(e);}
        };
        try{MissingLinkHd.build(root,p,cancel,quiet,interrupted);throw new AssertionError("Cancellation ignored");}catch(MissingLinkHd.Cancelled expected){}
        require(MissingLinkHd.installed(root,p).isEmpty(),"Partial pack became active");
        require(new File(root,MissingLinkHd.DIRECTORY+"/cache/"+id1+".png").isFile(),"Verified cache lost");
        cancel.set(false);calls[0]=0;
        MissingLinkHd.Fetch resume=(u,d,s,c,pr,done,total,before,bytes)->{require(done==1,"Did not reuse verified download");calls[0]++;try{write(d,blue);}catch(Exception e){throw new IOException(e);}};
        File result=MissingLinkHd.build(root,p,cancel,quiet,resume);require(calls[0]==1,"Wrong resumed download count");
        require(!MissingLinkHd.installed(root,p).isEmpty(),"Finished pack missing");
        try(ZipFile zip=new ZipFile(result)){
            require(zip.size()==5,"Wrong ZIP entry count");
            byte[] data=new byte[156];try(InputStream input=zip.getInputStream(zip.getEntry("alt/missinglink-reloaded/textures/"+id1))){int at=0,n;while((n=input.read(data,at,data.length-at))>0)at+=n;require(at==data.length,"Wrong resource length");}
            ByteBuffer b=ByteBuffer.wrap(data).order(ByteOrder.LITTLE_ENDIAN);require(b.getInt(4)==0x4F544558 && b.getInt(8)==1,"Wrong resource header");
            require(b.getInt(64)==1 && b.getInt(68)==4 && b.getInt(72)==4 && b.getInt(76)==1 && b.getFloat(80)==2 && b.getFloat(84)==2,"Wrong sampling metadata");
            for(int i=92;i<data.length;i+=4)require((data[i]&255)==255 && data[i+1]==0 && data[i+2]==0 && (data[i+3]&255)==255,"Incorrect converted pixels");
        }
        MissingLinkHd.build(root,p,cancel,quiet,(u,d,s,c,pr,done,total,before,bytes)->{throw new AssertionError("Idempotent build downloaded again");});
        require(!new File(root,MissingLinkHd.DIRECTORY+"/cache").exists(),"Successful build left PNG staging copies");
        try(RandomAccessFile corrupt=new RandomAccessFile(result,"rw")){corrupt.seek(25);corrupt.write(99);}
        require(MissingLinkHd.installed(root,p).isEmpty(),"Corrupt pack accepted");String before=BundledMlAssets.hash(result);calls[0]=0;
        try{MissingLinkHd.build(root,p,cancel,quiet,(u,d,s,c,pr,done,total,received,bytes)->{calls[0]++;try{write(d,new byte[]{1,2,3});}catch(Exception e){throw new IOException(e);}});throw new AssertionError("Corrupt download accepted");}catch(IOException expected){}
        require(calls[0]==3,"Checksum failure was not retried");require(before.equals(BundledMlAssets.hash(result)),"Failed replacement changed existing pack");
        require(!new File(root,MissingLinkHd.DIRECTORY+"/"+p.filename()+".part").exists(),"Failed build left partial pack");
        recipe.getJSONObject("aliases").put("alt/objects/../escape.meta","alt/missinglink-reloaded/textures/"+id1);
        try{new MissingLinkHd.Plan(recipe.toString().getBytes(StandardCharsets.UTF_8));throw new AssertionError("Traversal accepted");}catch(IOException expected){}
        System.out.println("ML_HD_FIXTURES passed: encoded URLs, cancellation, cache resume, exact RGBA/header/scales, aliases, idempotence, corruption, retry, atomic replacement, cleanup, traversal");
    }
    public static void main(String[] args) {
        try { run(args); } catch(Throwable e) { e.printStackTrace();System.exit(1); }
    }
    static void run(String[] args)throws Exception {
        File root=new File(args[0]);if(!root.isDirectory() && !root.mkdirs())throw new IOException("Cannot create test folder");
        if(args.length==1){fixtures(root);return;}
        MissingLinkHd.Plan plan=new MissingLinkHd.Plan(MissingLinkHd.read(new FileInputStream(args[1])));
        final long[] last={0};
        File pack=MissingLinkHd.build(root,plan,new AtomicBoolean(),(s,d,t,r,b)->{
            long now=System.nanoTime();if(now-last[0]>5000000000L || d==t){System.out.println("ML_HD_PROGRESS "+s+" "+d+"/"+t+" "+r+"/"+b);last[0]=now;}
        },MissingLinkHd.HTTPS);
        require(!MissingLinkHd.installed(root,plan).isEmpty(),"Network pack failed integrity check");
        System.out.println("ML_HD_NETWORK passed "+pack.getAbsolutePath()+" "+pack.length()+" "+BundledMlAssets.hash(pack));
    }
}
