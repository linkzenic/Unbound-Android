package com.dishii.soh;

import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.net.URL;
import java.util.concurrent.atomic.AtomicBoolean;
import javax.net.ssl.HttpsURLConnection;

/** Blocking transport used only by the native store worker. TLS uses Android's trust store. */
public final class ModStoreHttp {
    public interface Progress { boolean update(long received, long total); }
    private static final AtomicBoolean cancelled = new AtomicBoolean();
    private static volatile HttpsURLConnection active;

    public static void cancel() {
        cancelled.set(true);
        HttpsURLConnection connection = active;
        if (connection != null) {
            // Some implementations serialize disconnect with a blocking read.
            // Keep the renderer/UI caller responsive while it is interrupted.
            Thread closer = new Thread(connection::disconnect, "StoreDownloadCancel");
            closer.setDaemon(true);
            closer.start();
        }
    }

    public static String download(String address, String destination, long maxBytes, Progress progress) {
        File output = new File(destination);
        cancelled.set(false);
        boolean success = false;
        try {
            if (maxBytes <= 0) throw new IOException("Invalid download size limit");
            URL url = new URL(address);
            for (int redirects = 0; ; redirects++) {
                if (!"https".equalsIgnoreCase(url.getProtocol()) || url.getUserInfo() != null) {
                    throw new IOException("Only HTTPS downloads without embedded credentials are supported");
                }
                checkProgress(progress, 0, 0);
                HttpsURLConnection connection = (HttpsURLConnection) url.openConnection();
                active = connection;
                connection.setConnectTimeout(20000);
                connection.setReadTimeout(30000);
                connection.setInstanceFollowRedirects(false);
                connection.setRequestProperty("User-Agent", "Unbound-ModStore");
                connection.setRequestProperty("Accept-Encoding", "identity");
                try {
                    int status = connection.getResponseCode();
                    if (status == 301 || status == 302 || status == 303 || status == 307 || status == 308) {
                        String location = connection.getHeaderField("Location");
                        if (redirects >= 10 || location == null || location.isEmpty()) {
                            throw new IOException("Invalid or excessive download redirects");
                        }
                        url = new URL(url, location);
                        continue;
                    }
                    if (status != 200) throw new IOException("HTTP " + status);
                    long expected = connection.getContentLengthLong();
                    if (expected > maxBytes) throw new IOException("Download is larger than expected");
                    checkProgress(progress, 0, expected);
                    try (InputStream input = connection.getInputStream();
                         FileOutputStream stream = new FileOutputStream(output)) {
                        byte[] buffer = new byte[64 * 1024];
                        long received = 0;
                        int count;
                        while ((count = input.read(buffer)) != -1) {
                            if (count > maxBytes - received) throw new IOException("Download is larger than expected");
                            checkProgress(progress, received, expected);
                            stream.write(buffer, 0, count);
                            received += count;
                            checkProgress(progress, received, expected);
                        }
                        if (expected >= 0 && received != expected) throw new IOException("Download was interrupted");
                        stream.getFD().sync();
                    }
                    success = true;
                    return null;
                } finally {
                    connection.disconnect();
                    active = null;
                }
            }
        } catch (IOException | RuntimeException exception) {
            if (cancelled.get()) return "Download cancelled";
            String message = exception.getMessage();
            return message == null ? exception.getClass().getSimpleName() : message;
        } finally {
            if (!success) output.delete();
        }
    }

    private static void checkProgress(Progress progress, long received, long total) throws IOException {
        if (cancelled.get() || (progress != null && !progress.update(received, total))) {
            throw new IOException("Download cancelled");
        }
    }

    private ModStoreHttp() {}
}
