package cn.net.limitless;

import android.content.Context;
import android.os.SystemClock;
import android.webkit.JavascriptInterface;
import android.webkit.WebView;

/**
 * 将页面内的链接/按钮点击桥接到原生触感。站点是网页，因此其链接和按钮
 * 永远到不了 Android View 的点击监听器；一段很小的捕获阶段点击脚本会改为
 * 向桥接请求 LINK 或 TAP 效果。每次文档加载后脚本都会重新安装（新文档会丢失
 * 监听器），并用带应用前缀的 window 标记自我保护，使同一文档上的重复安装
 * 成为无操作。
 *
 * 桥接只暴露两个无参方法，播放固定的触感效果，忽略合成点击，并对调用限频，
 * 防止页面将其变成持续的马达消耗。
 */
final class WebHaptics {

    private static final String BRIDGE_NAME = "__limitlessHapticsBridge";
    private static final long THROTTLE_MS = 45L;

    static final String SCRIPT =
            "(function(){"
                    + "try{"
                    + "if(window.__limitlessHapticsClickBound)return;"
                    + "window.__limitlessHapticsClickBound=true;"
                    + "document.addEventListener('click',function(e){"
                    + "try{"
                    + "if(e&&e.isTrusted===false)return;"
                    + "var t=e&&e.target;"
                    + "if(!t||!t.closest)return;"
                    + "var b=window." + BRIDGE_NAME + ";"
                    + "if(!b)return;"
                    + "if(t.closest(\"a[href],[role='link']\")){b.linkTap();return;}"
                    + "if(t.closest(\"button,input,select,textarea,label,summary,"
                    + "[role='button'],[onclick]\")){b.buttonTap();}"
                    + "}catch(err){}"
                    + "},true);"
                    + "}catch(e){}"
                    + "})();";

    private WebHaptics() {
    }

    static void attach(WebView webView, Context context) {
        if (webView == null || context == null) {
            return;
        }
        try {
            webView.addJavascriptInterface(
                    new Bridge(context.getApplicationContext()), BRIDGE_NAME);
        } catch (RuntimeException e) {
            // 没有桥接时，原生交互仍然有触感。
        }
    }

    static void install(WebView webView) {
        if (webView == null) {
            return;
        }
        try {
            webView.evaluateJavascript(SCRIPT, null);
        } catch (RuntimeException e) {
            // 注入失败时，页面只是没有页内点击触感。
        }
    }

    private static final class Bridge {
        private final Context context;
        private long lastPlayedAt;

        Bridge(Context context) {
            this.context = context;
        }

        @JavascriptInterface
        public void linkTap() {
            play(Haptics.LINK);
        }

        @JavascriptInterface
        public void buttonTap() {
            play(Haptics.TAP);
        }

        private void play(int effect) {
            long now = SystemClock.uptimeMillis();
            if (now - lastPlayedAt < THROTTLE_MS) {
                return;
            }
            lastPlayedAt = now;
            Haptics.play(context, effect);
        }
    }
}
