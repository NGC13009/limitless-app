package cn.net.limitless;

import android.content.Context;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;

/**
 * 离线快照脚本从 raw 资源读取，避免把大段 JavaScript 转义进 Java 字符串。
 */
final class OfflineSnapshotScript {

    private static volatile String cached;

    private OfflineSnapshotScript() {
    }

    static String build(Context context) {
        String script = cached;
        if (script != null) {
            return script;
        }
        synchronized (OfflineSnapshotScript.class) {
            script = cached;
            if (script == null) {
                try (InputStream in = context.getResources().openRawResource(R.raw.offline_snapshot)) {
                    ByteArrayOutputStream out = new ByteArrayOutputStream();
                    byte[] buffer = new byte[8192];
                    int read;
                    while ((read = in.read(buffer)) != -1) {
                        out.write(buffer, 0, read);
                    }
                    script = new String(out.toByteArray(), StandardCharsets.UTF_8);
                    cached = script;
                } catch (IOException e) {
                    throw new IllegalStateException("missing offline snapshot script", e);
                }
            }
        }
        return script;
    }
}
