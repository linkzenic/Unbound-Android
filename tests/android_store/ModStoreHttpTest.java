package com.dishii.soh;

import javax.net.ssl.*;
import java.io.*;
import java.net.*;
import java.nio.file.*;
import java.security.cert.Certificate;
import java.util.*;

public final class ModStoreHttpTest {
    static final Queue<Fake> responses = new ArrayDeque<>();
    static class Fake extends HttpsURLConnection {
        int status=200; long length=-1; String location; byte[] bytes={1,2,3}; boolean disconnected;
        IOException failure;
        Fake() throws Exception { super(new URL("https://test.invalid/")); }
        public int getResponseCode() throws IOException { if(failure!=null)throw failure; return status; }
        public long getContentLengthLong(){ return length; }
        public String getHeaderField(String name){ return "Location".equals(name)?location:null; }
        public InputStream getInputStream(){ return new ByteArrayInputStream(bytes); }
        public void disconnect(){disconnected=true;}
        public boolean usingProxy(){return false;}
        public void connect(){}
        public String getCipherSuite(){return "test";}
        public Certificate[] getLocalCertificates(){return null;}
        public Certificate[] getServerCertificates(){return new Certificate[0];}
    }
    static void check(boolean value){if(!value)throw new AssertionError();}
    static Fake next() throws Exception {Fake f=new Fake();responses.add(f);return f;}
    static String get(Path output,long limit,ModStoreHttp.Progress progress){
        return ModStoreHttp.download("https://test.invalid/start",output.toString(),limit,progress);
    }
    public static void main(String[] args)throws Exception {
        URL.setURLStreamHandlerFactory(protocol->"https".equals(protocol)?new URLStreamHandler(){
            protected URLConnection openConnection(URL url)throws IOException{
                Fake result=responses.poll();if(result==null)throw new IOException("Unexpected request");return result;
            }
        }:null);
        Path dir=Files.createTempDirectory(Paths.get(args[0]),"store-http-test-");Path output=dir.resolve("download.part");
        try {
            Fake f=next();f.length=3;check(get(output,3,null)==null);check(Arrays.equals(Files.readAllBytes(output),f.bytes));check(f.disconnected);Files.delete(output);
            Fake redirect=next();redirect.status=302;redirect.location="/final";next();check(get(output,3,null)==null);check(redirect.disconnected);Files.delete(output);
            next().length=100;check(get(output,3,null).contains("larger"));check(!Files.exists(output));
            next();check(get(output,2,null).contains("larger"));check(!Files.exists(output));
            next().length=5;check(get(output,10,null).contains("interrupted"));check(!Files.exists(output));
            next().status=404;check(get(output,10,null).contains("404"));check(!Files.exists(output));
            redirect=next();redirect.status=302;redirect.location="http://test.invalid/plain";check(get(output,10,null).contains("HTTPS"));check(!Files.exists(output));
            next().failure=new SSLHandshakeException("Untrusted certificate");check(get(output,10,null).contains("Untrusted"));check(!Files.exists(output));
            next().failure=new SocketTimeoutException("Read timed out");check(get(output,10,null).contains("timed out"));check(!Files.exists(output));
            next();check(get(output,10,(received,total)->received==0).contains("cancelled"));check(!Files.exists(output));
            next();check(get(output,10,(received,total)->{ModStoreHttp.cancel();return true;}).contains("cancelled"));check(!Files.exists(output));responses.clear();
            for(int n=0;n<11;n++){redirect=next();redirect.status=307;redirect.location="/loop";}
            check(get(output,10,null).contains("redirects"));check(!Files.exists(output));
            check(ModStoreHttp.download("file:///etc/hosts",output.toString(),10,null).contains("HTTPS"));
            check(ModStoreHttp.download("https://user:password@test.invalid/",output.toString(),10,null).contains("credentials"));
            check(get(output,0,null).contains("size limit"));
            next();check(get(output,3,null)==null);Files.delete(output);check(responses.isEmpty());
            System.out.println("STORE_HTTP passed: streaming, relative HTTPS redirects, limits, truncation, HTTP errors, TLS failure, timeout, cancellation/cleanup and retry");
        } finally {Files.deleteIfExists(output);Files.delete(dir);}
    }
}
