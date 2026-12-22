package cn.net.limitless;

import android.content.Context;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import android.util.Base64;
import android.util.Log;
import android.webkit.CookieManager;
import android.webkit.JavascriptInterface;
import android.webkit.MimeTypeMap;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStreamWriter;
import java.io.Writer;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.Charset;
import java.nio.charset.StandardCharsets;
import java.util.Locale;
import java.util.Map;
import java.util.concurrent.CancellationException;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.RejectedExecutionException;
import java.util.concurrent.ThreadFactory;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.concurrent.atomic.AtomicLong;
import java.util.zip.GZIPInputStream;

/**
 * 离线快照抓取与分块写入的原生桥。
 *
 * 保存期间临时注入到 WebView（结束后移除）。页面脚本负责等待渲染完成、
 * 冻结 DOM 和改写 CSS；此桥负责用 WebView 的 Cookie / UA / Referer
 * 并发下载资源（返回 data URL 或 CSS 文本），并把最终单文件 HTML
 * 分块写入应用私有目录，避免通过 evaluateJavascript 传递超大字符串。
 */
public final class OfflineSnapshotBridge {

    public static final String JS_NAME = "LimitlessOffline";
    public static final String ERROR_SENTINEL = "\u0001LIMITLESS_OFFLINE_ERROR";

    public static final int CODE_CANCELLED = 1;
    public static final int CODE_INCOMPLETE = 2;
    public static final int CODE_ERROR = 3;
    public static final int CODE_TOO_LARGE = 4;
    public static final int CODE_TIMEOUT = 5;
    public static final int CODE_RENDER = 6;
    public static final int CODE_BUSY = 7;

    interface Listener {
        void onOfflineCaptureSucceeded();

        void onOfflineCaptureFailed(int code, int detail);
    }

    private static final String TAG = "Limitless";
    private static final int MAX_SINGLE_BYTES = 16 * 1024 * 1024;
    private static final long MAX_TOTAL_BYTES = 32L * 1024 * 1024;
    private static final long FETCH_TIMEOUT_MS = 35000L;
    private static final int CONNECT_TIMEOUT_MS = 10000;
    private static final int READ_TIMEOUT_MS = 20000;
    private static final int FETCH_THREADS = 4;

    private static final class Resource {
        final int status;
        final byte[] bytes;
        final String mime;
        final String charset;
        final String finalUrl;

        Resource(int status, byte[] bytes, String mime, String charset, String finalUrl) {
            this.status = status;
            this.bytes = bytes;
            this.mime = mime;
            this.charset = charset;
            this.finalUrl = finalUrl;
        }
    }

    private final Context context;
    private final String pageUrl;
    private final String userAgent;
    private final String tempPath;
    private final String targetPath;
    private final Handler mainHandler = new Handler(Looper.getMainLooper());
    private final Listener listener;
    private final ExecutorService executor;
    private final Map<String, Future<Resource>> cache = new ConcurrentHashMap<>();
    private final AtomicBoolean cancelled = new AtomicBoolean(false);
    private final AtomicBoolean completed = new AtomicBoolean(false);
    private final AtomicBoolean tooLarge = new AtomicBoolean(false);
    private final AtomicLong totalBytes = new AtomicLong(0L);
    private final Object lock = new Object();

    private File tempFile;
    private File targetFile;
    private Writer writer;
    private boolean writeFailed;

    OfflineSnapshotBridge(Context context, String pageUrl, String userAgent, Listener listener) {
        this.context = context.getApplicationContext();
        this.pageUrl = pageUrl == null ? "" : pageUrl.trim();
        this.userAgent = userAgent == null ? "" : userAgent;
        this.listener = listener;
        this.tempPath = OfflineStore.tempFileForUrl(this.context, this.pageUrl).getAbsolutePath();
        this.targetPath = OfflineStore.snapshotFileForUrl(this.context, this.pageUrl).getAbsolutePath();
        final AtomicInteger threadIndex = new AtomicInteger(1);
        this.executor = Executors.newFixedThreadPool(FETCH_THREADS, new ThreadFactory() {
            @Override
            public Thread newThread(Runnable runnable) {
                Thread thread = new Thread(runnable,
                        "LimitlessOfflineFetch-" + threadIndex.getAndIncrement());
                thread.setDaemon(true);
                return thread;
            }
        });
    }

    // ---------------------------------------------------------------------
    // JS 桥接口
    // ---------------------------------------------------------------------

    @JavascriptInterface
    public void prefetch(String itemsJson) {
        if (cancelled.get() || itemsJson == null) {
            return;
        }
        try {
            JSONArray items = new JSONArray(itemsJson);
            for (int i = 0; i < items.length(); i++) {
                JSONObject item = items.optJSONObject(i);
                if (item == null) {
                    continue;
                }
                submit(item.optString("u", ""), item.optString("r", ""));
            }
        } catch (Exception e) {
            Log.w(TAG, "offline prefetch list invalid", e);
        }
    }

    @JavascriptInterface
    public String fetchDataUrl(String url, String referer) {
        Resource resource = awaitResource(url, referer);
        if (resource == null) {
            return ERROR_SENTINEL;
        }
        if (isPermanentMissing(resource.status)) {
            return "";
        }
        if (resource.status != HttpURLConnection.HTTP_OK || resource.bytes == null) {
            return ERROR_SENTINEL;
        }
        if (resource.bytes.length == 0) {
            return "";
        }
        String mime = sanitizeMime(resource.mime);
        return "data:" + mime + ";base64,"
                + Base64.encodeToString(resource.bytes, Base64.NO_WRAP);
    }

    @JavascriptInterface
    public String fetchText(String url, String referer) {
        Resource resource = awaitResource(url, referer);
        if (resource == null) {
            return ERROR_SENTINEL;
        }
        if (isPermanentMissing(resource.status)) {
            return "";
        }
        if (resource.status != HttpURLConnection.HTTP_OK || resource.bytes == null) {
            return ERROR_SENTINEL;
        }
        Charset charset = StandardCharsets.UTF_8;
        if (resource.charset != null && !resource.charset.isEmpty()) {
            try {
                charset = Charset.forName(resource.charset);
            } catch (Exception ignored) {
                charset = StandardCharsets.UTF_8;
            }
        }
        String text = new String(resource.bytes, charset);
        if (text.startsWith("\uFEFF")) {
            text = text.substring(1);
        }
        return text;
    }

    @JavascriptInterface
    public boolean writeChunk(String chunk) {
        if (chunk == null) {
            return false;
        }
        synchronized (lock) {
            if (cancelled.get() || completed.get()) {
                return false;
            }
            try {
                if (writer == null) {
                    tempFile = new File(tempPath);
                    targetFile = new File(targetPath);
                    File dir = tempFile.getParentFile();
                    if (dir != null && !dir.exists()) {
                        dir.mkdirs();
                    }
                    if (tempFile.exists()) {
                        //noinspection ResultOfMethodCallIgnored
                        tempFile.delete();
                    }
                    writer = new OutputStreamWriter(new FileOutputStream(tempFile),
                            StandardCharsets.UTF_8);
                }
                writer.write(chunk);
                return true;
            } catch (Exception e) {
                Log.w(TAG, "offline snapshot write failed", e);
                writeFailed = true;
                return false;
            }
        }
    }

    @JavascriptInterface
    public void finishHtml() {
        boolean finished = false;
        boolean success = false;
        synchronized (lock) {
            if (cancelled.get() || completed.get()) {
                return;
            }
            if (!completed.compareAndSet(false, true)) {
                return;
            }
            finished = true;
            try {
                if (writer == null) {
                    throw new IOException("no snapshot data");
                }
                writer.flush();
                writer.close();
                writer = null;
                if (writeFailed || tempFile == null || !tempFile.isFile()
                        || tempFile.length() == 0L) {
                    throw new IOException("empty snapshot");
                }
                if (targetFile == null) {
                    targetFile = new File(targetPath);
                }
                // 优先原子替换旧快照；若不支持覆盖再退回复制。
                if (!tempFile.renameTo(targetFile)) {
                    copyFile(tempFile, targetFile);
                    //noinspection ResultOfMethodCallIgnored
                    tempFile.delete();
                }
                success = targetFile.isFile() && targetFile.length() > 0L;
            } catch (Exception e) {
                Log.w(TAG, "offline snapshot finalize failed", e);
            }
            cancelled.set(true);
            if (!success) {
                closeWriterLocked();
                deleteQuietly(tempFile);
            }
        }
        if (!finished) {
            return;
        }
        shutdownResources();
        final boolean ok = success;
        mainHandler.post(new Runnable() {
            @Override
            public void run() {
                if (ok) {
                    listener.onOfflineCaptureSucceeded();
                } else {
                    listener.onOfflineCaptureFailed(CODE_ERROR, 0);
                }
            }
        });
    }

    @JavascriptInterface
    public void fail(final int code, final int detail) {
        completeFailure(code, detail);
    }

    @JavascriptInterface
    public boolean isCancelled() {
        return cancelled.get();
    }

    @JavascriptInterface
    public boolean isTooLarge() {
        return tooLarge.get();
    }

    // ---------------------------------------------------------------------
    // 主线程控制
    // ---------------------------------------------------------------------

    void cancel(int code) {
        completeFailure(code, 0);
    }

    private void completeFailure(final int code, final int detail) {
        if (!completed.compareAndSet(false, true)) {
            return;
        }
        cancelled.set(true);
        synchronized (lock) {
            closeWriterLocked();
            deleteQuietly(tempFile);
        }
        shutdownResources();
        mainHandler.post(new Runnable() {
            @Override
            public void run() {
                listener.onOfflineCaptureFailed(code, detail);
            }
        });
    }

    private void shutdownResources() {
        cache.clear();
        executor.shutdownNow();
    }

    private void closeWriterLocked() {
        if (writer != null) {
            try {
                writer.close();
            } catch (IOException ignored) {
            }
            writer = null;
        }
    }

    private static void deleteQuietly(File file) {
        if (file != null && file.exists()) {
            //noinspection ResultOfMethodCallIgnored
            file.delete();
        }
    }

    private static void copyFile(File from, File to) throws IOException {
        try (InputStream in = new FileInputStream(from);
             FileOutputStream out = new FileOutputStream(to)) {
            byte[] buffer = new byte[16384];
            int read;
            while ((read = in.read(buffer)) != -1) {
                out.write(buffer, 0, read);
            }
            out.flush();
        }
    }

    // ---------------------------------------------------------------------
    // 资源下载
    // ---------------------------------------------------------------------

    private Future<Resource> submit(String rawUrl, String referer) {
        if (rawUrl == null) {
            return null;
        }
        final String url = rawUrl.trim();
        if (!isHttpUrl(url)) {
            return null;
        }
        final String safeReferer = referer == null ? "" : referer;
        synchronized (lock) {
            if (cancelled.get() || completed.get()) {
                return null;
            }
            Future<Resource> existing = cache.get(url);
            if (existing != null) {
                return existing;
            }
            try {
                Future<Resource> future = executor.submit(new java.util.concurrent.Callable<Resource>() {
                    @Override
                    public Resource call() {
                        return fetchResource(url, safeReferer);
                    }
                });
                cache.put(url, future);
                return future;
            } catch (RejectedExecutionException e) {
                return null;
            }
        }
    }

    private Resource awaitResource(String rawUrl, String referer) {
        if (rawUrl == null) {
            return null;
        }
        String url = rawUrl.trim();
        Future<Resource> future = submit(url, referer);
        if (future == null) {
            return null;
        }
        long deadline = SystemClock.uptimeMillis() + FETCH_TIMEOUT_MS;
        while (true) {
            if (cancelled.get() || tooLarge.get()) {
                return null;
            }
            long remaining = deadline - SystemClock.uptimeMillis();
            if (remaining <= 0L) {
                return null;
            }
            try {
                return future.get(Math.min(remaining, 150L), TimeUnit.MILLISECONDS);
            } catch (TimeoutException e) {
                // 短轮询让取消/超限能及时中断等待。
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
                return null;
            } catch (ExecutionException e) {
                return null;
            } catch (CancellationException e) {
                return null;
            }
        }
    }

    private Resource fetchResource(String url, String referer) {
        if (cancelled.get() || tooLarge.get()) {
            return null;
        }
        HttpURLConnection connection = null;
        InputStream in = null;
        try {
            URL target = new URL(url);
            String protocol = target.getProtocol();
            if (!"http".equalsIgnoreCase(protocol) && !"https".equalsIgnoreCase(protocol)) {
                return new Resource(400, null, null, null, url);
            }
            connection = (HttpURLConnection) target.openConnection();
            connection.setConnectTimeout(CONNECT_TIMEOUT_MS);
            connection.setReadTimeout(READ_TIMEOUT_MS);
            connection.setInstanceFollowRedirects(true);
            connection.setUseCaches(false);
            connection.setRequestMethod("GET");
            connection.setRequestProperty("User-Agent",
                    userAgent.isEmpty() ? "Mozilla/5.0" : userAgent);
            connection.setRequestProperty("Accept", "*/*");
            connection.setRequestProperty("Accept-Encoding", "identity");
            String effectiveReferer = isHttpUrl(referer) ? referer : pageUrl;
            if (isHttpUrl(effectiveReferer)) {
                connection.setRequestProperty("Referer", effectiveReferer);
            }
            String cookies = cookieFor(url);
            if (cookies != null && !cookies.isEmpty()) {
                connection.setRequestProperty("Cookie", cookies);
            }
            int status = connection.getResponseCode();
            if (status != HttpURLConnection.HTTP_OK) {
                URL finalUrl = connection.getURL();
                return new Resource(status, null, null, null,
                        finalUrl != null ? finalUrl.toString() : url);
            }
            String contentType = connection.getContentType();
            String encoding = connection.getContentEncoding();
            InputStream raw = connection.getInputStream();
            if (raw == null) {
                return new Resource(status, null, null, null, url);
            }
            in = encoding != null
                    && encoding.toLowerCase(Locale.ROOT).contains("gzip")
                    ? new GZIPInputStream(raw) : raw;
            ByteArrayOutputStream out = new ByteArrayOutputStream(4096);
            byte[] buffer = new byte[16384];
            int read;
            int size = 0;
            while ((read = in.read(buffer)) != -1) {
                if (cancelled.get() || tooLarge.get()) {
                    return null;
                }
                size += read;
                if (size > MAX_SINGLE_BYTES
                        || totalBytes.addAndGet(read) > MAX_TOTAL_BYTES) {
                    tooLarge.set(true);
                    return null;
                }
                out.write(buffer, 0, read);
            }
            if (cancelled.get()) {
                return null;
            }
            MimeInfo mimeInfo = parseMimeInfo(contentType, url);
            URL finalUrl = connection.getURL();
            return new Resource(status, out.toByteArray(), mimeInfo.mime,
                    mimeInfo.charset, finalUrl != null ? finalUrl.toString() : url);
        } catch (Exception e) {
            if (!cancelled.get()) {
                Log.w(TAG, "offline resource fetch failed: " + url, e);
            }
            return null;
        } finally {
            if (in != null) {
                try {
                    in.close();
                } catch (IOException ignored) {
                }
            }
            if (connection != null) {
                connection.disconnect();
            }
        }
    }

    private String cookieFor(String url) {
        try {
            if (Looper.myLooper() == Looper.getMainLooper()) {
                return CookieManager.getInstance().getCookie(url);
            }
            // CookieManager 在不同 WebView 版本上对调用线程的要求不完全一致；
            // 统一切回主线程读取，避免在抓取线程抛异常。
            final String[] holder = new String[1];
            final CountDownLatch latch = new CountDownLatch(1);
            boolean posted = mainHandler.post(new Runnable() {
                @Override
                public void run() {
                    try {
                        holder[0] = CookieManager.getInstance().getCookie(url);
                    } catch (Exception ignored) {
                    } finally {
                        latch.countDown();
                    }
                }
            });
            if (!posted || !latch.await(1500L, TimeUnit.MILLISECONDS)) {
                return null;
            }
            return holder[0];
        } catch (Exception e) {
            return null;
        }
    }

    private static final class MimeInfo {
        final String mime;
        final String charset;

        MimeInfo(String mime, String charset) {
            this.mime = mime;
            this.charset = charset;
        }
    }

    private static MimeInfo parseMimeInfo(String contentType, String url) {
        String mime = "";
        String charset = "";
        if (contentType != null) {
            String[] parts = contentType.split(";");
            if (parts.length > 0) {
                mime = parts[0].trim().toLowerCase(Locale.ROOT);
            }
            for (int i = 1; i < parts.length; i++) {
                String part = parts[i].trim();
                int eq = part.indexOf('=');
                if (eq > 0 && "charset".equalsIgnoreCase(part.substring(0, eq).trim())) {
                    charset = part.substring(eq + 1).trim();
                    if (charset.length() >= 2 && charset.startsWith("\"")
                            && charset.endsWith("\"")) {
                        charset = charset.substring(1, charset.length() - 1);
                    }
                }
            }
        }
        if (mime.isEmpty() || "application/octet-stream".equals(mime)) {
            String guessed = guessMime(url);
            if (!guessed.isEmpty()) {
                mime = guessed;
            }
        }
        if (mime.isEmpty()) {
            mime = "application/octet-stream";
        }
        if (charset.isEmpty()) {
            charset = "UTF-8";
        }
        return new MimeInfo(mime, charset);
    }

    private static String guessMime(String url) {
        if (url == null) {
            return "";
        }
        String path = url;
        int cut = path.indexOf('#');
        if (cut >= 0) {
            path = path.substring(0, cut);
        }
        cut = path.indexOf('?');
        if (cut >= 0) {
            path = path.substring(0, cut);
        }
        int slash = path.lastIndexOf('/');
        int dot = path.lastIndexOf('.');
        if (dot <= slash || dot + 1 >= path.length()) {
            return "";
        }
        String ext = path.substring(dot + 1).toLowerCase(Locale.ROOT);
        String known;
        switch (ext) {
            case "jpg":
            case "jpeg":
                known = "image/jpeg";
                break;
            case "png":
                known = "image/png";
                break;
            case "gif":
                known = "image/gif";
                break;
            case "webp":
                known = "image/webp";
                break;
            case "svg":
            case "svgz":
                known = "image/svg+xml";
                break;
            case "ico":
                known = "image/x-icon";
                break;
            case "bmp":
                known = "image/bmp";
                break;
            case "avif":
                known = "image/avif";
                break;
            case "woff":
                known = "font/woff";
                break;
            case "woff2":
                known = "font/woff2";
                break;
            case "ttf":
                known = "font/ttf";
                break;
            case "otf":
                known = "font/otf";
                break;
            case "eot":
                known = "application/vnd.ms-fontobject";
                break;
            case "css":
                known = "text/css";
                break;
            case "js":
                known = "application/javascript";
                break;
            case "json":
                known = "application/json";
                break;
            case "xml":
                known = "application/xml";
                break;
            default:
                known = MimeTypeMap.getSingleton().getMimeTypeFromExtension(ext);
                break;
        }
        return known == null ? "" : known;
    }

    private static String sanitizeMime(String mime) {
        if (mime == null) {
            return "application/octet-stream";
        }
        String value = mime.trim().toLowerCase(Locale.ROOT);
        if (value.isEmpty()) {
            return "application/octet-stream";
        }
        StringBuilder out = new StringBuilder(value.length());
        for (int i = 0; i < value.length(); i++) {
            char c = value.charAt(i);
            if ((c >= 'a' && c <= 'z') || (c >= '0' && c <= '9')
                    || c == '/' || c == '+' || c == '-' || c == '.') {
                out.append(c);
            }
        }
        return out.length() == 0 ? "application/octet-stream" : out.toString();
    }

    private static boolean isPermanentMissing(int status) {
        return status == 404 || status == 410 || status == 204;
    }

    private static boolean isHttpUrl(String url) {
        if (url == null) {
            return false;
        }
        String lower = url.trim().toLowerCase(Locale.ROOT);
        return lower.startsWith("http://") || lower.startsWith("https://");
    }
}
