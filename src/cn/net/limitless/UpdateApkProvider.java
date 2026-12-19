package cn.net.limitless;

import android.content.ContentProvider;
import android.content.ContentValues;
import android.content.Context;
import android.database.Cursor;
import android.database.MatrixCursor;
import android.net.Uri;
import android.os.ParcelFileDescriptor;
import android.provider.OpenableColumns;

import java.io.File;
import java.io.FileNotFoundException;

/**
 * 用于已下载更新 APK 的只读内容提供器。
 *
 * Android 7+ 禁止跨应用使用 file:// URI，因此包安装器会获得指向应用私有缓存中
 * 单个文件的 content:// URI。该提供器不导出；只有安装 Intent 上的临时 URI 授权
 * 才能读取它。不存在任意路径访问。
 */
public final class UpdateApkProvider extends ContentProvider {

    static final String AUTHORITY = "cn.net.limitless.updates";
    static final String MIME_TYPE = "application/vnd.android.package-archive";
    private static final String UPDATE_DIR = "updates";
    private static final String APK_NAME = "update.apk";
    private static final String[] DEFAULT_PROJECTION = {
            OpenableColumns.DISPLAY_NAME,
            OpenableColumns.SIZE,
    };

    static Uri contentUri() {
        return new Uri.Builder()
                .scheme("content")
                .authority(AUTHORITY)
                .appendPath(APK_NAME)
                .build();
    }

    static File apkFile(Context context) {
        return new File(new File(context.getCacheDir(), UPDATE_DIR), APK_NAME);
    }

    @Override
    public boolean onCreate() {
        return true;
    }

    @Override
    public String getType(Uri uri) {
        return matches(uri) ? MIME_TYPE : null;
    }

    @Override
    public Cursor query(Uri uri, String[] projection, String selection,
                        String[] selectionArgs, String sortOrder) {
        if (!matches(uri)) {
            return null;
        }
        String[] columns = projection != null ? projection : DEFAULT_PROJECTION;
        MatrixCursor cursor = new MatrixCursor(columns, 1);
        Object[] row = new Object[columns.length];
        File file = apkFile(getContext());
        for (int i = 0; i < columns.length; i++) {
            if (OpenableColumns.DISPLAY_NAME.equals(columns[i])) {
                row[i] = APK_NAME;
            } else if (OpenableColumns.SIZE.equals(columns[i])) {
                row[i] = file.exists() ? file.length() : 0L;
            }
        }
        cursor.addRow(row);
        return cursor;
    }

    @Override
    public ParcelFileDescriptor openFile(Uri uri, String mode)
            throws FileNotFoundException {
        if (!matches(uri)) {
            throw new FileNotFoundException("unknown update file");
        }
        if (!"r".equals(mode)) {
            throw new SecurityException("update package is read-only");
        }
        File file = apkFile(getContext());
        if (!file.exists()) {
            throw new FileNotFoundException("update package missing");
        }
        return ParcelFileDescriptor.open(file, ParcelFileDescriptor.MODE_READ_ONLY);
    }

    @Override
    public Uri insert(Uri uri, ContentValues values) {
        return null;
    }

    @Override
    public int update(Uri uri, ContentValues values, String selection,
                      String[] selectionArgs) {
        return 0;
    }

    @Override
    public int delete(Uri uri, String selection, String[] selectionArgs) {
        return 0;
    }

    private static boolean matches(Uri uri) {
        return uri != null && AUTHORITY.equals(uri.getAuthority())
                && APK_NAME.equals(uri.getLastPathSegment());
    }
}
