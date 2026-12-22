package cn.net.limitless;

import android.content.Context;

import java.io.File;
import java.io.File;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;

/**
 * 离线单文件页面的存储与内部访问地址。
 *
 * 每个离线收藏对应一个自包含 HTML 文件，文件名由原始 URL 的 SHA-256 派生；
 * 离线查看时使用独立的合成 HTTPS 地址，由 WebViewClient 拦截并直接读取该文件，
 * 因此不会与正常联网浏览同一 URL 混淆。
 */
final class OfflineStore {

    private static final String DIR_NAME = "offline_pages";
    private static final String VIEW_PREFIX = "https://offline.limitless.local/snapshot/";
    private static final int ID_LENGTH = 64;

    private OfflineStore() {
    }

    static String snapshotId(String url) {
        String value = url == null ? "" : url.trim();
        try {
            MessageDigest digest = MessageDigest.getInstance("SHA-256");
            byte[] bytes = digest.digest(value.getBytes(java.nio.charset.StandardCharsets.UTF_8));
            StringBuilder out = new StringBuilder(bytes.length * 2);
            for (byte b : bytes) {
                out.append(Character.forDigit((b >> 4) & 0xF, 16));
                out.append(Character.forDigit(b & 0xF, 16));
            }
            return out.toString();
        } catch (NoSuchAlgorithmException e) {
            // SHA-256 是 Java 平台强制提供的算法，这里只做不会执行的兜底。
            throw new IllegalStateException(e);
        }
    }

    static String viewUrl(String originalUrl) {
        return VIEW_PREFIX + snapshotId(originalUrl);
    }

    /**
     * 合成地址允许带同文档的 #fragment 或查询串（页内锚点、历史记录）。
     * 只接受完整的 64 位十六进制快照 ID，防止路径穿越。
     */
    static boolean isOfflineViewUrl(String url) {
        return idFromViewUrl(url) != null;
    }

    static String idFromViewUrl(String url) {
        if (url == null || !url.startsWith(VIEW_PREFIX)) {
            return null;
        }
        String rest = url.substring(VIEW_PREFIX.length());
        int end = rest.length();
        int hash = rest.indexOf('#');
        if (hash >= 0 && hash < end) {
            end = hash;
        }
        int query = rest.indexOf('?');
        if (query >= 0 && query < end) {
            end = query;
        }
        String id = rest.substring(0, end);
        if (id.length() != ID_LENGTH) {
            return null;
        }
        for (int i = 0; i < id.length(); i++) {
            char c = id.charAt(i);
            boolean hex = (c >= '0' && c <= '9')
                    || (c >= 'a' && c <= 'f');
            if (!hex) {
                return null;
            }
        }
        return id;
    }

    static File directory(Context context) {
        File dir = new File(context.getApplicationContext().getFilesDir(), DIR_NAME);
        //noinspection ResultOfMethodCallIgnored
        if (!dir.exists()) {
            dir.mkdirs();
        }
        return dir;
    }

    static File snapshotFileForUrl(Context context, String originalUrl) {
        return new File(directory(context), snapshotId(originalUrl) + ".html");
    }

    static File snapshotFileForId(Context context, String id) {
        if (id == null || id.length() != ID_LENGTH) {
            return null;
        }
        for (int i = 0; i < id.length(); i++) {
            char c = id.charAt(i);
            boolean hex = (c >= '0' && c <= '9') || (c >= 'a' && c <= 'f');
            if (!hex) {
                return null;
            }
        }
        return new File(directory(context), id + ".html");
    }

    static File tempFileForUrl(Context context, String originalUrl) {
        return new File(directory(context), snapshotId(originalUrl) + ".html.part");
    }

    static boolean hasSnapshot(Context context, String originalUrl) {
        File file = snapshotFileForUrl(context, originalUrl);
        return file.isFile() && file.length() > 0L;
    }

    static boolean deleteSnapshot(Context context, String originalUrl) {
        File file = snapshotFileForUrl(context, originalUrl);
        File temp = tempFileForUrl(context, originalUrl);
        boolean deleted = !file.exists() || file.delete();
        if (temp.exists()) {
            //noinspection ResultOfMethodCallIgnored
            temp.delete();
        }
        return deleted;
    }
}
