package com.dishii.soh;

import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import org.json.*;
import java.io.*;
import java.net.*;
import java.nio.*;
import java.nio.charset.StandardCharsets;
import java.security.*;
import java.util.*;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.zip.*;
import javax.net.ssl.HttpsURLConnection;

/** Optional, user-initiated artwork import. No artwork is shipped with the application. */
final class MissingLinkHd {
    static final String ASSET = "ml-hd-download.json";
    static final String DIRECTORY = ".downloaded-mods/missinglink";
    static final String REPOSITORY = "GhostlyDark/OoT-Reloaded";
    interface Progress { void update(String stage, int completed, int total, long received, long bytes); }
    interface Fetch { void download(URL url, File destination, long size, AtomicBoolean cancel,
                                    Progress progress, int done, int total, long before, long bytes) throws IOException; }
    static final class Cancelled extends IOException { Cancelled() { super("Download cancelled"); } }
    static final class Plan {
        final JSONObject json; final String id, revision;
        final JSONArray artwork, resources; final JSONObject aliases;
        final long downloadBytes, requiredSpace;
        Plan(byte[] bytes) throws IOException {
            try {
                json = new JSONObject(new String(bytes, StandardCharsets.UTF_8));
                if (json.getInt("schema") != 1 || json.getInt("converter") != 1 ||
                    !REPOSITORY.equals(json.getString("repository"))) throw new IOException("Unsupported texture recipe");
                revision = json.getString("revision");
                if (!revision.matches("[0-9a-f]{40}")) throw new IOException("Invalid source revision");
                id = digest("SHA-256", bytes); artwork = json.getJSONArray("artwork");
                resources = json.getJSONArray("resources"); aliases = json.getJSONObject("aliases");
                if (artwork.length() < 1 || artwork.length() > 500 || resources.length() > 1000 || aliases.length() > 3000)
                    throw new IOException("Invalid texture recipe size");
                Set<String> ids = new HashSet<>(), paths = new HashSet<>(); long total = 0, output = 0;
                for (int i=0;i<artwork.length();i++) {
                    JSONObject a=artwork.getJSONObject(i); String key=a.getString("id"), path=a.getString("path");
                    if (!key.matches("[0-9a-f]{40}") || !ids.add(key) ||
                        !a.getString("sha256").matches("[0-9a-f]{64}") || !path.startsWith("THE LEGEND OF ZELDA/") ||
                        !path.endsWith(".png") || path.contains("\\") || Arrays.asList(path.split("/")).contains("..") ||
                        a.getLong("bytes") < 1 || a.getLong("bytes") > 32*1024*1024 ||
                        a.getInt("width") < 1 || a.getInt("height") < 1 ||
                        (long)a.getInt("width")*a.getInt("height") > 16777216)
                        throw new IOException("Invalid artwork source");
                    total += a.getLong("bytes");
                }
                for (int i=0;i<resources.length();i++) {
                    JSONObject r=resources.getJSONObject(i); String path=r.getString("path");
                    if (!path.matches("alt/missinglink(?:-reloaded|-characters|/graphics)/[A-Za-z0-9_./-]+") ||
                        path.contains("..") || !paths.add(path) || !ids.contains(r.getString("artwork")) ||
                        r.getInt("type")<1 || r.getInt("type")>9 || r.getInt("type")==3 || r.getInt("type")==4 ||
                        r.getInt("width")<1 || r.getInt("height")<1 ||
                        r.getInt("width")>1024 || r.getInt("height")>1024 ||
                        !(r.getDouble("horizontal")>0 && r.getDouble("horizontal")<=128) ||
                        !(r.getDouble("vertical")>0 && r.getDouble("vertical")<=8))
                        throw new IOException("Invalid output texture");
                    output += (long)r.getInt("width")*r.getInt("height")*4+92;
                }
                Iterator<String> keys=aliases.keys();
                while(keys.hasNext()) {
                    String path=keys.next();
                    if (!path.matches("alt/(objects|scenes|textures/ml_titlecard)/[A-Za-z0-9_./-]+\\.meta") || path.contains("..") ||
                        !paths.contains(aliases.getString(path)) || !paths.add(path)) throw new IOException("Invalid texture mapping");
                }
                downloadBytes=total; requiredSpace=total+output+64L*1024*1024;
            } catch (JSONException e) { throw new IOException("Invalid texture recipe", e); }
        }
        String filename() { return "MissingLink-Downloaded-HD-"+id+".o2r"; }
        URL url(JSONObject a) throws IOException {
            try {
                return new URI("https", "raw.githubusercontent.com", "/"+REPOSITORY+"/"+revision+"/"+a.getString("path"), null).toURL();
            } catch (JSONException|URISyntaxException e) { throw new IOException(e); }
        }
    }
    static byte[] read(InputStream input) throws IOException {
        try(InputStream in=input; ByteArrayOutputStream out=new ByteArrayOutputStream()) {
            byte[] b=new byte[32768];int n;
            while((n=in.read(b))!=-1) { if(out.size()+n>1024*1024)throw new IOException("Texture recipe too large");out.write(b,0,n); }
            return out.toByteArray();
        }
    }
    private static String hex(byte[] bytes) {
        char[] chars="0123456789abcdef".toCharArray();StringBuilder s=new StringBuilder(bytes.length*2);
        for(byte b:bytes)s.append(chars[(b&255)>>>4]).append(chars[b&15]);return s.toString();
    }
    static String digest(String type,byte[] bytes) throws IOException {
        try{return hex(MessageDigest.getInstance(type).digest(bytes));}catch(NoSuchAlgorithmException e){throw new IOException(e);}
    }
    static void check(AtomicBoolean cancel) throws Cancelled { if(cancel.get() || Thread.currentThread().isInterrupted())throw new Cancelled(); }
    static File inside(File root,String path) throws IOException {
        File f=new File(root,path);
        if(!f.getCanonicalPath().startsWith(root.getCanonicalPath()+File.separator))throw new IOException("Texture path escapes data folder");
        return f;
    }
    private static boolean verified(File f,JSONObject a) throws IOException,JSONException {
        return f.isFile() && f.length()==a.getLong("bytes") && BundledMlAssets.hash(f).equals(a.getString("sha256"));
    }
    /** Only complete, content-addressed packs are returned to the engine. */
    static String installed(File root,Plan p) {
        try {
            File pack=inside(root,DIRECTORY+"/"+p.filename()), marker=inside(root,DIRECTORY+"/"+p.id+".sha256");
            if(!pack.isFile() || !marker.isFile())return "";
            String hash=new String(read(new FileInputStream(marker)),StandardCharsets.US_ASCII).trim();
            return hash.matches("[0-9a-f]{64}") && BundledMlAssets.hash(pack).equals(hash)?pack.getAbsolutePath():"";
        } catch(IOException e){return "";}
    }
    static final Fetch HTTPS = (url,dest,size,cancel,progress,done,total,before,bytes) -> {
        if(!url.getProtocol().equals("https") || !url.getHost().equals("raw.githubusercontent.com") || url.getPort()!=-1)
            throw new IOException("Unexpected artwork host");
        HttpsURLConnection connection=(HttpsURLConnection)url.openConnection();
        connection.setInstanceFollowRedirects(false);connection.setConnectTimeout(15000);connection.setReadTimeout(15000);
        connection.setRequestProperty("Accept-Encoding","identity");connection.setRequestProperty("User-Agent","Unbound-Android-Texture-Importer");
        try {
            check(cancel);
            if(connection.getResponseCode()!=200)throw new IOException("GitHub returned HTTP "+connection.getResponseCode());
            long length=connection.getContentLengthLong();
            if(length!=-1 && length!=size)throw new IOException("Artwork download size changed");
            try(InputStream in=connection.getInputStream();FileOutputStream out=new FileOutputStream(dest)) {
                byte[] b=new byte[65536];long received=0,last=0;int n;
                while((n=in.read(b))!=-1) {
                    check(cancel);received+=n;if(received>size)throw new IOException("Artwork exceeds expected size");out.write(b,0,n);
                    long now=System.nanoTime();if(now-last>200000000){progress.update("Downloading artwork",done,total,before+received,bytes);last=now;}
                }
                if(received!=size)throw new IOException("Artwork download was incomplete");out.getFD().sync();
            }
        } finally { connection.disconnect(); }
    };
    static synchronized File build(File root,Plan p,AtomicBoolean cancel,Progress progress,Fetch fetch) throws IOException {
        check(cancel);String existing=installed(root,p);if(!existing.isEmpty())return new File(existing);
        File dir=inside(root,DIRECTORY),cache=inside(root,DIRECTORY+"/cache");
        if(!cache.isDirectory() && !cache.mkdirs())throw new IOException("Cannot create texture download folder");
        // Verified files from an interrupted attempt count toward both progress and free-space allowance.
        long cached=0;
        try { for(int i=0;i<p.artwork.length();i++) {JSONObject a=p.artwork.getJSONObject(i);if(verified(inside(cache,a.getString("id")+".png"),a))cached+=a.getLong("bytes");} }
        catch(JSONException e){throw new IOException(e);}
        if(root.getUsableSpace()<p.requiredSpace-cached)throw new IOException("Not enough storage. Free at least "+((p.requiredSpace-cached)/1048576+1)+" MB and retry.");
        File pack=inside(dir,p.filename()),temporary=inside(dir,p.filename()+".part"),marker=inside(dir,p.id+".sha256");
        long received=0;
        try {
            for(int i=0;i<p.artwork.length();i++) {
                check(cancel);JSONObject a=p.artwork.getJSONObject(i);File png=inside(cache,a.getString("id")+".png");
                if(!verified(png,a)) {
                    File part=inside(cache,a.getString("id")+".part");
                    try {
                        for(int attempt=0;;attempt++) {
                            try {
                                fetch.download(p.url(a),part,a.getLong("bytes"),cancel,progress,i,p.artwork.length(),received,p.downloadBytes);
                                if(!verified(part,a))throw new IOException("Artwork checksum verification failed");
                                break;
                            } catch(IOException e) {
                                check(cancel);if(attempt==2)throw e;
                            }
                        }
                        if(!part.renameTo(png))throw new IOException("Cannot save verified artwork");
                    } finally { if(part.exists())part.delete(); }
                }
                received+=a.getLong("bytes");progress.update("Downloading artwork",i+1,p.artwork.length(),received,p.downloadBytes);
            }
            check(cancel);
            try(FileOutputStream file=new FileOutputStream(temporary);ZipOutputStream zip=new ZipOutputStream(new BufferedOutputStream(file))) {
                zip.setLevel(6);int completed=0;
                for(int i=0;i<p.artwork.length();i++) {
                    check(cancel);JSONObject a=p.artwork.getJSONObject(i);
                    BitmapFactory.Options options=new BitmapFactory.Options();options.inScaled=false;options.inPremultiplied=false;
                    options.inPreferredConfig=Bitmap.Config.ARGB_8888;
                    Bitmap bitmap=BitmapFactory.decodeFile(inside(cache,a.getString("id")+".png").getPath(),options);
                    if(bitmap==null)throw new IOException("Cannot decode verified artwork");
                    try {
                        if(bitmap.getWidth()!=a.getInt("width") || bitmap.getHeight()!=a.getInt("height"))throw new IOException("Artwork dimensions changed");
                        for(int j=0;j<p.resources.length();j++) {
                            JSONObject r=p.resources.getJSONObject(j);if(!r.getString("artwork").equals(a.getString("id")))continue;
                            check(cancel);int width=r.getInt("width"),height=r.getInt("height");
                            int[] pixels=Lanczos.resize(bitmap,width,height,cancel);
                            zip.putNextEntry(new ZipEntry(r.getString("path")));
                            ByteBuffer header=ByteBuffer.allocate(92).order(ByteOrder.LITTLE_ENDIAN);
                            header.putInt(256).putInt(0x4F544558).putInt(1).putLong(0xDEADBEEFDEADBEEFL);header.position(64);
                            header.putInt(r.getInt("type")).putInt(width).putInt(height).putInt(1)
                                  .putFloat((float)r.getDouble("horizontal")).putFloat((float)r.getDouble("vertical")).putInt(width*height*4);
                            zip.write(header.array());byte[] row=new byte[width*4];
                            for(int y=0;y<height;y++) {
                                check(cancel);for(int x=0;x<width;x++) {int pixel=pixels[y*width+x],k=x*4;
                                    row[k]=(byte)(pixel>>>16);row[k+1]=(byte)(pixel>>>8);row[k+2]=(byte)pixel;row[k+3]=(byte)(pixel>>>24);}
                                zip.write(row);
                            }
                            zip.closeEntry();progress.update("Building compatibility pack",++completed,p.resources.length(),received,p.downloadBytes);
                        }
                    } finally { bitmap.recycle(); }
                }
                Iterator<String> keys=p.aliases.keys();
                while(keys.hasNext()) {check(cancel);String key=keys.next();JSONObject meta=new JSONObject();
                    meta.put("path",p.aliases.getString(key)).put("format","Binary").put("type","Texture").put("version",1).put("isCustom",true);
                    entry(zip,key,(meta.toString()+"\0").getBytes(StandardCharsets.UTF_8));
                }
                JSONObject info=new JSONObject().put("name","MissingLink-Downloaded-HD").put("author","GhostlyDark and OoT Reloaded contributors; compatibility by Linkzenic")
                    .put("version","1").put("recipe",p.id).put("source",REPOSITORY).put("revision",p.revision);
                entry(zip,"manifest.json",info.toString().getBytes(StandardCharsets.UTF_8));
                entry(zip,"CREDITS.txt",("Artwork downloaded directly from https://github.com/"+REPOSITORY+"\nRevision: "+p.revision+
                    "\nConverted locally by Unbound. Not included in the APK.\n").getBytes(StandardCharsets.UTF_8));
                zip.finish();zip.flush();file.getFD().sync();
            }
            check(cancel);
            try(ZipFile verify=new ZipFile(temporary)) {
                if(verify.size()!=p.resources.length()+p.aliases.length()+2)throw new IOException("Incomplete compatibility pack");
                byte[] b=new byte[65536];Enumeration<? extends ZipEntry> entries=verify.entries();
                while(entries.hasMoreElements()){check(cancel);try(InputStream input=verify.getInputStream(entries.nextElement())){while(input.read(b)!=-1)check(cancel);}}
            }
            String hash=BundledMlAssets.hash(temporary);
            if(!temporary.renameTo(pack))throw new IOException("Cannot install completed compatibility pack");
            File markPart=inside(dir,p.id+".sha256.part");
            try {
                try(FileOutputStream output=new FileOutputStream(markPart)){output.write((hash+"\n").getBytes(StandardCharsets.US_ASCII));output.getFD().sync();}
                if(!markPart.renameTo(marker))throw new IOException("Cannot finish compatibility pack installation");
            } finally {if(markPart.exists())markPart.delete();}
            // Only importer-owned source files are disposable. User graphics, settings and saves are untouched.
            for(int i=0;i<p.artwork.length();i++)inside(cache,p.artwork.getJSONObject(i).getString("id")+".png").delete();
            cache.delete();progress.update("Ready — reopen Unbound to load the textures",p.resources.length(),p.resources.length(),received,p.downloadBytes);
            return pack;
        } catch(JSONException e){throw new IOException("Invalid texture recipe",e);}
        finally {if(temporary.exists())temporary.delete();}
    }
    private static void entry(ZipOutputStream zip,String path,byte[] bytes)throws IOException{zip.putNextEntry(new ZipEntry(path));zip.write(bytes);zip.closeEntry();}

    /** Lanczos3 downsampling in premultiplied color avoids transparent-edge halos. Row reads bound peak memory. */
    static final class Lanczos {
        static final class Weights {
            final int[][] index;final float[][] value;
            Weights(int source,int dest) {
                index=new int[dest][];value=new float[dest][];double ratio=(double)source/dest,filter=Math.max(1,ratio),support=3*filter;
                for(int d=0;d<dest;d++) {
                    double center=(d+.5)*ratio;int start=Math.max(0,(int)Math.ceil(center-support-.5)),end=Math.min(source-1,(int)Math.floor(center+support-.5));
                    index[d]=new int[end-start+1];value[d]=new float[end-start+1];double sum=0;
                    for(int s=start;s<=end;s++){double x=(s+.5-center)/filter;double w=Math.abs(x)<1e-9?1:Math.abs(x)>=3?0:Math.sin(Math.PI*x)*Math.sin(Math.PI*x/3)/(Math.PI*Math.PI*x*x/3);
                        index[d][s-start]=s;value[d][s-start]=(float)w;sum+=w;}
                    for(int i=0;i<value[d].length;i++)value[d][i]/=(float)sum;
                }
            }
        }
        static int clamp(float n){return Math.max(0,Math.min(255,Math.round(n)));}
        static int[] resize(Bitmap source,int width,int height,AtomicBoolean cancel)throws IOException {
            int sw=source.getWidth(),sh=source.getHeight();int[] row=new int[sw],result=new int[width*height];
            if(sw==width && sh==height){source.getPixels(result,0,width,0,0,width,height);return result;}
            if(sw<width || sh<height)throw new IOException("Artwork would require upscaling");
            Weights horizontal=new Weights(sw,width),vertical=new Weights(sh,height);
            float[] temp=new float[width*sh*4];
            for(int y=0;y<sh;y++){check(cancel);source.getPixels(row,0,sw,0,y,sw,1);
                for(int x=0;x<width;x++){int offset=(y*width+x)*4;
                    for(int k=0;k<horizontal.index[x].length;k++){int c=row[horizontal.index[x][k]];float w=horizontal.value[x][k],a=(c>>>24)/255f;
                        temp[offset]+=(c>>>16&255)*a*w;temp[offset+1]+=(c>>>8&255)*a*w;temp[offset+2]+=(c&255)*a*w;temp[offset+3]+=(c>>>24)*w;}
                }
            }
            for(int y=0;y<height;y++){check(cancel);
                for(int x=0;x<width;x++){float r=0,g=0,b=0,a=0;
                    for(int k=0;k<vertical.index[y].length;k++){int offset=(vertical.index[y][k]*width+x)*4;float w=vertical.value[y][k];r+=temp[offset]*w;g+=temp[offset+1]*w;b+=temp[offset+2]*w;a+=temp[offset+3]*w;}
                    int alpha=clamp(a);float factor=a>0?255/a:0;
                    result[y*width+x]=alpha<<24|clamp(r*factor)<<16|clamp(g*factor)<<8|clamp(b*factor);
                }
            }
            return result;
        }
    }
    private MissingLinkHd() {}
}
