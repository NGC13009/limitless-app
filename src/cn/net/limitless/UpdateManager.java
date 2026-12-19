package cn.net.limitless;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.ActivityNotFoundException;
import android.content.Context;
import android.content.Intent;
import android.net.Uri;
import android.os.Build;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import android.provider.Settings;
import android.util.Log;
import android.widget.Toast;

import java.io.BufferedInputStream;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/**
 * 检查已发布的版本文件，并下载/安装其中的 APK。
 *
 * 所有网络操作都在单个后台线程中运行；所有 UI 工作（对话框、Toast、安装提示）
 * 都会回传到主线程。自动检查受 AppSettings.isAutoUpdateEnabled 控制；
 * 设置页的手动检查始终执行，并且也会重新显示已被忽略的版本。
 */
final class UpdateManager {

    private static final String TAG = "LimitlessUpdate";
    private static final int CONNECT_TIMEOUT_MS = 10000;
    private static final int READ_TIMEOUT_MS = 15000;
    private static final int MAX_VERSION_BYTES = 64 * 1024;
    private static final int BUFFER_SIZE = 8192;
    private static final long PROGRESS_INTERVAL_MS = 100L;

    private static final ExecutorService WORKER =
            Executors.newSingleThreadExecutor(runnable -> {
                Thread thread = new Thread(runnable, "limitless-update");
                thread.setDaemon(true);
                return thread;
            });
    private static final Handler MAIN = new Handler(Looper.getMainLooper());

    private static boolean checkInFlight;
    private static boolean downloadInFlight;
    private static File pendingInstallFile;
    private static boolean waitingForInstallPermission;

    /**
     * 回调始终在主线程中派发。{@code errorRes} 在下载成功时为 0，
     * 否则为字符串资源 id。
     */
    interface DownloadCallback {
        void onProgress(long downloaded, long total);

        void onFinished(File apk, int errorRes);
    }

    private UpdateManager() {
    }

    static void checkForUpdate(final Activity activity, final boolean manual) {
        if (activity == null || activity.isFinishing() || activity.isDestroyed()) {
            return;
        }
        if (!manual && !AppSettings.isAutoUpdateEnabled(activity)) {
            return;
        }
        synchronized (UpdateManager.class) {
            if (checkInFlight) {
                if (manual) {
                    toast(activity, R.string.update_checking);
                }
                return;
            }
            checkInFlight = true;
        }
        if (manual) {
            toast(activity, R.string.update_checking);
        }
        final Context app = activity.getApplicationContext();
        final String currentVersion = AppInfo.versionName(app);
        WORKER.execute(new Runnable() {
            @Override
            public void run() {
                UpdateInfo info = null;
                try {
                    info = fetchInfo(app);
                } catch (Exception e) {
                    Log.w(TAG, "check update failed", e);
                }
                final UpdateInfo result = info;
                MAIN.post(new Runnable() {
                    @Override
                    public void run() {
                        synchronized (UpdateManager.class) {
                            checkInFlight = false;
                        }
                        if (activity.isFinishing() || activity.isDestroyed()) {
                            return;
                        }
                        if (result == null) {
                            if (manual) {
                                toast(activity, R.string.update_check_failed);
                            }
                            return;
                        }
                        if (UpdateInfo.compareVersions(result.version,
                                currentVersion) > 0) {
                            String ignored =
                                    AppSettings.getIgnoredUpdateVersion(activity);
                            if (manual || !result.version.equals(ignored)) {
                                UpdateDialog.show(activity, result);
                            }
                        } else if (manual) {
                            toast(activity, R.string.update_up_to_date);
                        }
                    }
                });
            }
        });
    }

    static void downloadApk(final Context context, final UpdateInfo info,
                            final DownloadCallback callback) {
        if (context == null || info == null) {
            return;
        }
        synchronized (UpdateManager.class) {
            if (downloadInFlight) {
                MAIN.post(new Runnable() {
                    @Override
                    public void run() {
                        if (callback != null) {
                            callback.onFinished(null, R.string.update_download_busy);
                        }
                    }
                });
                return;
            }
            downloadInFlight = true;
        }
        final Context app = context.getApplicationContext();
        WORKER.execute(new Runnable() {
            @Override
            public void run() {
                File result = null;
                int errorRes = 0;
                final File target = UpdateApkProvider.apkFile(app);
                final File dir = target.getParentFile();
                final File temp = new File(dir, target.getName() + ".part");
                HttpURLConnection connection = null;
                try {
                    if (dir == null || (!dir.exists() && !dir.mkdirs())) {
                        throw new IOException("cannot create update directory");
                    }
                    if (temp.exists() && !temp.delete()) {
                        throw new IOException("cannot clear partial download");
                    }
                    URL url = new URL(info.apkUrl);
                    connection = (HttpURLConnection) url.openConnection();
                    connection.setConnectTimeout(CONNECT_TIMEOUT_MS);
                    connection.setReadTimeout(READ_TIMEOUT_MS);
                    connection.setUseCaches(false);
                    connection.setRequestProperty("Cache-Control", "no-cache");
                    connection.setRequestProperty("Pragma", "no-cache");
                    connection.setRequestProperty("Accept-Encoding", "identity");
                    connection.setRequestProperty("User-Agent",
                            "Limitless/" + AppInfo.versionName(app));
                    int code = connection.getResponseCode();
                    if (code != HttpURLConnection.HTTP_OK) {
                        throw new IOException("HTTP " + code);
                    }
                    if (!"https".equalsIgnoreCase(
                            connection.getURL().getProtocol())) {
                        throw new IOException("unexpected protocol");
                    }
                    long total = connection.getContentLengthLong();
                    long downloaded = 0;
                    long lastReport = 0;
                    try (InputStream input = new BufferedInputStream(
                            connection.getInputStream());
                         FileOutputStream output = new FileOutputStream(temp)) {
                        byte[] buffer = new byte[BUFFER_SIZE];
                        int read;
                        while ((read = input.read(buffer)) != -1) {
                            output.write(buffer, 0, read);
                            downloaded += read;
                            long now = SystemClock.uptimeMillis();
                            if (now - lastReport >= PROGRESS_INTERVAL_MS) {
                                lastReport = now;
                                postProgress(callback, downloaded, total);
                            }
                        }
                        output.flush();
                    }
                    if (total >= 0 && downloaded != total) {
                        throw new IOException("incomplete download");
                    }
                    postProgress(callback, downloaded, total);
                    if (!temp.renameTo(target)) {
                        if (!target.delete() || !temp.renameTo(target)) {
                            throw new IOException("cannot store update package");
                        }
                    }
                    result = target;
                } catch (Exception e) {
                    Log.w(TAG, "download update failed", e);
                    errorRes = R.string.update_download_failed;
                    if (temp.exists()) {
                        //noinspection ResultOfMethodCallIgnored
                        temp.delete();
                    }
                    result = null;
                } finally {
                    if (connection != null) {
                        connection.disconnect();
                    }
                }
                final File apk = result;
                final int finalError = errorRes;
                synchronized (UpdateManager.class) {
                    downloadInFlight = false;
                }
                MAIN.post(new Runnable() {
                    @Override
                    public void run() {
                        if (callback != null) {
                            callback.onFinished(apk, finalError);
                        }
                    }
                });
            }
        });
    }

    private static UpdateInfo fetchInfo(Context context) throws IOException {
        HttpURLConnection connection = null;
        try {
            URL url = new URL(UpdateInfo.VERSION_URL);
            connection = (HttpURLConnection) url.openConnection();
            connection.setConnectTimeout(CONNECT_TIMEOUT_MS);
            connection.setReadTimeout(READ_TIMEOUT_MS);
            connection.setUseCaches(false);
            connection.setRequestProperty("Cache-Control", "no-cache");
            connection.setRequestProperty("Pragma", "no-cache");
            connection.setRequestProperty("Accept-Encoding", "identity");
            connection.setRequestProperty("User-Agent",
                    "Limitless/" + AppInfo.versionName(context));
            int code = connection.getResponseCode();
            if (code != HttpURLConnection.HTTP_OK) {
                throw new IOException("HTTP " + code);
            }
            if (!"https".equalsIgnoreCase(connection.getURL().getProtocol())) {
                throw new IOException("unexpected protocol");
            }
            byte[] data;
            try (InputStream input = connection.getInputStream()) {
                data = readLimited(input, MAX_VERSION_BYTES);
            }
            UpdateInfo info = UpdateInfo.parse(
                    new String(data, StandardCharsets.UTF_8));
            if (info == null) {
                throw new IOException("malformed version file");
            }
            return info;
        } finally {
            if (connection != null) {
                connection.disconnect();
            }
        }
    }

    private static byte[] readLimited(InputStream input, int limit)
            throws IOException {
        ByteArrayOutputStream output = new ByteArrayOutputStream();
        byte[] buffer = new byte[BUFFER_SIZE];
        int total = 0;
        int read;
        while ((read = input.read(buffer)) != -1) {
            total += read;
            if (total > limit) {
                throw new IOException("version file too large");
            }
            output.write(buffer, 0, read);
        }
        return output.toByteArray();
    }

    private static void postProgress(final DownloadCallback callback,
                                     final long downloaded, final long total) {
        if (callback == null) {
            return;
        }
        MAIN.post(new Runnable() {
            @Override
            public void run() {
                callback.onProgress(downloaded, total);
            }
        });
    }

    /**
     * 尝试将已下载的 APK 交给系统安装器。在 Android 8+ 上，用户必须先允许
     * 此应用安装未知来源应用；该流程会打开系统设置，返回时由
     * resumePendingInstall() 重试。
     */
    static void installApk(final Activity activity, File apk) {
        if (activity == null || activity.isFinishing() || activity.isDestroyed()) {
            return;
        }
        if (apk == null || !apk.exists()) {
            toast(activity, R.string.update_file_missing);
            return;
        }
        if (Build.VERSION.SDK_INT >= 26
                && !activity.getPackageManager().canRequestPackageInstalls()) {
            pendingInstallFile = apk;
            waitingForInstallPermission = false;
            showInstallPermissionDialog(activity);
            return;
        }
        pendingInstallFile = null;
        waitingForInstallPermission = false;
        launchInstaller(activity);
    }

    /** 从未知应用安装设置页返回后，在 Activity.onResume 中调用。 */
    static void resumePendingInstall(Activity activity) {
        if (activity == null || activity.isFinishing() || activity.isDestroyed()) {
            return;
        }
        if (pendingInstallFile == null || !waitingForInstallPermission) {
            return;
        }
        waitingForInstallPermission = false;
        File apk = pendingInstallFile;
        pendingInstallFile = null;
        if (Build.VERSION.SDK_INT >= 26
                && !activity.getPackageManager().canRequestPackageInstalls()) {
            toast(activity, R.string.update_install_denied);
            return;
        }
        if (!apk.exists()) {
            toast(activity, R.string.update_file_missing);
            return;
        }
        launchInstaller(activity);
    }

    private static void showInstallPermissionDialog(final Activity activity) {
        new AlertDialog.Builder(activity)
                .setTitle(R.string.update_install_permission_title)
                .setMessage(R.string.update_install_permission_message)
                .setNegativeButton(R.string.update_cancel,
                        (dialog, which) -> {
                            pendingInstallFile = null;
                            waitingForInstallPermission = false;
                            Haptics.play(activity, Haptics.TAP);
                        })
                .setPositiveButton(R.string.update_install_permission_go,
                        (dialog, which) -> {
                            Haptics.play(activity, Haptics.TAP);
                            waitingForInstallPermission = true;
                            openInstallPermissionSettings(activity);
                        })
                .setOnCancelListener(dialog -> {
                    pendingInstallFile = null;
                    waitingForInstallPermission = false;
                })
                .show();
    }

    private static void openInstallPermissionSettings(Activity activity) {
        Intent intent = new Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES,
                Uri.parse("package:" + activity.getPackageName()));
        try {
            activity.startActivity(intent);
        } catch (ActivityNotFoundException e) {
            pendingInstallFile = null;
            waitingForInstallPermission = false;
            toast(activity, R.string.update_install_unavailable);
        }
    }

    private static void launchInstaller(Activity activity) {
        Intent intent = new Intent(Intent.ACTION_VIEW);
        intent.setDataAndType(UpdateApkProvider.contentUri(),
                UpdateApkProvider.MIME_TYPE);
        intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
        try {
            activity.startActivity(intent);
        } catch (ActivityNotFoundException e) {
            toast(activity, R.string.update_install_unavailable);
        }
    }

    private static void toast(Activity activity, int messageRes) {
        if (activity == null || activity.isFinishing() || activity.isDestroyed()) {
            return;
        }
        Toast.makeText(activity, messageRes, Toast.LENGTH_SHORT).show();
    }
}
