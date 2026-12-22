package cn.net.limitless;

import android.webkit.JavascriptInterface;

/**
 * 持久注册到 WebView 的离线缓存 JS 桥入口。
 *
 * Android WebView 规定 addJavascriptInterface / removeJavascriptInterface
 * 只对之后新加载的页面生效；在已加载页面上临时注入对象，页面里的 JS 看不到，
 * 会导致脚本第一行取不到 bridge 而直接退出、页面不滚动也不开始缓存。
 * 因此本对象在 configureWebView 里、网页加载前一次性注册，具体抓取时再通过
 * setActive 挂接本次捕获的 OfflineSnapshotBridge，结束后置空。
 *
 * 未激活时所有可能联网或写文件的入口都直接拒绝，只返回安全默认值，
 * 页面脚本无法借它在普通浏览期间发起抓取或改写缓存文件。
 */
public final class OfflineBridgeHost {

    private volatile OfflineSnapshotBridge active;

    void setActive(OfflineSnapshotBridge bridge) {
        this.active = bridge;
    }

    @JavascriptInterface
    public void prefetch(String itemsJson) {
        OfflineSnapshotBridge bridge = active;
        if (bridge != null) {
            bridge.prefetch(itemsJson);
        }
    }

    @JavascriptInterface
    public String fetchDataUrl(String url, String referer) {
        OfflineSnapshotBridge bridge = active;
        if (bridge == null) {
            return OfflineSnapshotBridge.ERROR_SENTINEL;
        }
        return bridge.fetchDataUrl(url, referer);
    }

    @JavascriptInterface
    public String fetchText(String url, String referer) {
        OfflineSnapshotBridge bridge = active;
        if (bridge == null) {
            return OfflineSnapshotBridge.ERROR_SENTINEL;
        }
        return bridge.fetchText(url, referer);
    }

    @JavascriptInterface
    public boolean writeChunk(String chunk) {
        OfflineSnapshotBridge bridge = active;
        return bridge != null && bridge.writeChunk(chunk);
    }

    @JavascriptInterface
    public void finishHtml() {
        OfflineSnapshotBridge bridge = active;
        if (bridge != null) {
            bridge.finishHtml();
        }
    }

    @JavascriptInterface
    public void fail(int code, int detail) {
        OfflineSnapshotBridge bridge = active;
        if (bridge != null) {
            bridge.fail(code, detail);
        }
    }

    @JavascriptInterface
    public boolean isCancelled() {
        OfflineSnapshotBridge bridge = active;
        return bridge == null || bridge.isCancelled();
    }

    @JavascriptInterface
    public boolean isTooLarge() {
        OfflineSnapshotBridge bridge = active;
        return bridge != null && bridge.isTooLarge();
    }
}
