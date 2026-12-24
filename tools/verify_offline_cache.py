#!/usr/bin/env python3
"""校验离线缓存当前页面（单文件 HTML）功能。

覆盖：
  * 侧栏“离线缓存当前页”命令、设置页显示开关与离线收藏图标；
  * 收藏模型 offline 标记的持久化、重命名保留与移除时自动删除快照；
  * 渲染完成后自动滚动/等待 MathJax、Mermaid、字体与图片，再冻结 DOM 并内联全部资源；
  * 临时原生桥的并发下载、Cookie/UA/Referer、资源大小上限、分块写入与原子替换；
  * 合成离线 URL 的本地拦截、离线页内链接拦截、错误页与返回/刷新行为；
  * 宿主机 Java 测试校验快照 ID 与合成 URL 的安全解析。

构建完成后在项目根目录运行：
    python3 tools/verify_offline_cache.py
"""

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from verify_common import current_apk, read_version

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src" / "cn" / "net" / "limitless"
MAIN = SRC / "MainActivity.java"
SETTINGS = SRC / "SettingsActivity.java"
APP_SETTINGS = SRC / "AppSettings.java"
FAVORITES = SRC / "DrawerFavorites.java"
STORE = SRC / "OfflineStore.java"
BRIDGE = SRC / "OfflineSnapshotBridge.java"
SCRIPT_JAVA = SRC / "OfflineSnapshotScript.java"
SCRIPT_JS = ROOT / "res" / "raw" / "offline_snapshot.js"
STRINGS = ROOT / "res" / "values" / "strings.xml"
MAIN_LAYOUT = ROOT / "res" / "layout" / "activity_main.xml"
SETTINGS_LAYOUT = ROOT / "res" / "layout" / "activity_settings.xml"
DIALOG_LAYOUT = ROOT / "res" / "layout" / "dialog_offline_cache.xml"
OFFLINE_ICON = ROOT / "res" / "drawable" / "ic_menu_offline.xml"
MANIFEST = ROOT / "AndroidManifest.xml"
STORE_TEST = ROOT / "tools" / "OfflineStoreTest.java"
ANDROID_JAR = ROOT / "sdk" / "android-35" / "android.jar"
CLASSES = ROOT / "build" / "classes"

CHECKS = []


def check(name, condition, detail=""):
    CHECKS.append((name, bool(condition), detail))


def read(path):
    return path.read_text(encoding="utf-8")


def strip_comments(text):
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    return re.sub(r"//[^\n]*", "", text)


def method_body(text, name, signature_contains=None):
    pattern = r"\b%s\s*\([^)]*\)\s*(?:throws[^{]+)?\{" % re.escape(name)
    for match in re.finditer(pattern, text):
        if signature_contains is not None and signature_contains not in match.group(0):
            continue
        start = text.find("{", match.start())
        depth = 0
        for i in range(start, len(text)):
            if text[i] == "{":
                depth += 1
            elif text[i] == "}":
                depth -= 1
                if depth == 0:
                    return text[start + 1:i]
    return ""


def string_value(name):
    text = read(STRINGS)
    match = re.search(r'<string name="%s">(.*?)</string>' % re.escape(name),
                      text, re.S)
    return match.group(1) if match else None


def flatten(text):
    return re.sub(r"\s+", " ", text)


def main():
    main_java = read(MAIN)
    settings_java = read(SETTINGS)
    app_settings = read(APP_SETTINGS)
    favorites_java = read(FAVORITES)
    store_java = read(STORE)
    bridge_java = read(BRIDGE)
    script_java = read(SCRIPT_JAVA)
    script_js = read(SCRIPT_JS)
    strings_xml = read(STRINGS)
    settings_layout = read(SETTINGS_LAYOUT)
    dialog_layout = read(DIALOG_LAYOUT)
    manifest = read(MANIFEST)
    version_code, version_name = read_version(ROOT)

    # --- 入口、设置与资源 ---------------------------------------------------
    check("strings define offline cache commands, progress and errors",
          string_value("menu_offline_cache") == "离线缓存当前页"
          and string_value("offline_cache_title") == "离线缓存"
          and string_value("offline_cache_cancel") == "取消"
          and string_value("offline_cache_saved") == "已保存离线页面"
          and string_value("offline_cache_updated") == "已更新离线缓存"
          and string_value("offline_cache_incomplete") == "部分页面资源未能缓存，未保存离线页面"
          and string_value("offline_cache_too_large") == "页面资源过大，未保存离线页面"
          and string_value("offline_link_blocked") == "离线页面仅支持页内跳转")
    check("offline drawer item is the seventh hideable command and has its own switch",
          'DRAWER_ITEM_OFFLINE_CACHE = "offline_cache"' in app_settings
          and "DRAWER_ITEM_OFFLINE_CACHE," in app_settings
          and 'android:id="@+id/drawer_visible_offline_cache"' in settings_layout
          and "@string/menu_offline_cache" in settings_layout
          and "R.id.drawer_visible_offline_cache," in settings_java
          and settings_layout.count('android:id="@+id/drawer_visible_') == 7)
    check("offline drawer icon, dialog layout and raw script resources exist",
          OFFLINE_ICON.exists()
          and "<vector" in read(OFFLINE_ICON)
          and DIALOG_LAYOUT.exists()
          and "ProgressBar" in dialog_layout
          and "@string/offline_cache_message" in dialog_layout
          and "offline_cache_cancel" not in dialog_layout
          and SCRIPT_JS.exists()
          and "R.raw.offline_snapshot" in script_java)
    check("no new permissions are added",
          manifest.count("<uses-permission") == 3
          and "android.permission.INTERNET" in manifest
          and "android.permission.VIBRATE" in manifest
          and "android.permission.REQUEST_INSTALL_PACKAGES" in manifest
          and "WRITE_EXTERNAL_STORAGE" not in manifest
          and "READ_EXTERNAL_STORAGE" not in manifest)

    # --- 收藏模型 -----------------------------------------------------------
    check("favorite model persists and preserves the offline flag",
          'JSON_OFFLINE = "offline"' in favorites_java
          and "final boolean offline;" in favorites_java
          and "Favorite(String title, String url, boolean offline)" in favorites_java
          and "return new Favorite(cleanTitle(newTitle, url), url, offline);"
          in favorites_java
          and "return new Favorite(title, url, value);" in favorites_java
          and "item.put(JSON_OFFLINE, true);" in favorites_java
          and "item.optBoolean(JSON_OFFLINE, false)" in favorites_java)
    setup_body = method_body(strip_comments(main_java), "setupDrawer")
    fav_row_body = method_body(strip_comments(main_java), "addFavoriteRow")
    remove_body = method_body(strip_comments(main_java), "removeFavorite")
    check("drawer registers offline cache and offline favorites use the special icon",
          "R.drawable.ic_menu_offline, R.string.menu_offline_cache" in setup_body
          and "AppSettings.DRAWER_ITEM_OFFLINE_CACHE" in setup_body
          and "cacheCurrentPageOffline();" in setup_body
          and "favorite.offline" in fav_row_body
          and "R.drawable.ic_menu_offline : R.drawable.ic_menu_bookmark"
          in flatten(fav_row_body))
    check("removing an offline favorite deletes its snapshot file",
          "DrawerFavorites.Favorite removed = current.remove(index);" in remove_body
          and "DrawerFavorites.save(this, current);" in remove_body
          and "if (removed.offline) {" in remove_body
          and "OfflineStore.deleteSnapshot(this, removed.url);" in remove_body
          and "Haptics.play(this, Haptics.FAVORITE_REMOVE);" in remove_body)

    # --- 快照存储 -----------------------------------------------------------
    check("OfflineStore hashes URLs and uses a guarded synthetic URL/file name",
          'VIEW_PREFIX = "https://offline.limitless.local/snapshot/"' in store_java
          and 'MessageDigest.getInstance("SHA-256")' in store_java
          and "ID_LENGTH = 64" in store_java
          and '".html"' in store_java
          and '".html.part"' in store_java
          and "idFromViewUrl" in store_java
          and "isOfflineViewUrl" in store_java
          and "snapshotFileForId" in store_java)

    # --- 页面脚本 -----------------------------------------------------------
    node_available = shutil.which("node") is not None
    if node_available:
        syntax = subprocess.run(["node", "--check", str(SCRIPT_JS)],
                                capture_output=True, text=True)
        check("offline snapshot script passes node --check",
              syntax.returncode == 0, syntax.stderr[-400:])
    else:
        check("offline snapshot script passes node --check", False, "node missing")

    js_flat = flatten(script_js)
    check("script auto-scrolls once from top to bottom and restores scroll",
          "scrollToPosition(0, 0)" in js_flat
          and "doc.documentElement.scrollHeight" in js_flat
          and "scrollToPosition(0, y);" in js_flat
          and "function scrollToPosition(x, y)" in js_flat
          and "window.scrollTo(x, y);" in js_flat
          and "root.scrollTop = y;" in js_flat
          and "document.documentElement.scrollTop = y;" in js_flat
          and "scrollBehavior = 'auto'" in js_flat
          and "var startY" in script_js
          and "restoreScroll();" in js_flat
          and "images[i].loading = 'eager'" in js_flat)
    check("script waits for images, fonts, MathJax and Mermaid before freezing",
          "doc.fonts.ready" in js_flat
          and "MathJax.startup.promise" in js_flat
          and "pendingMermaidNodes" in script_js
          and "mermaid.run" in js_flat
          and "CODE_RENDER" in script_js
          and "throw failObj(CODE_RENDER" in js_flat)
    check("script freezes rendered DOM and strips active/external-loading markup",
          "documentElement.cloneNode(true)" in js_flat
          and "querySelectorAll('script')" in js_flat
          and "querySelectorAll('iframe')" in js_flat
          and "removeAttribute('src');" in js_flat
          and "removeAttribute('srcdoc');" in js_flat
          and "querySelectorAll('video, audio')" in js_flat
          and "querySelectorAll('source, track')" in js_flat
          and "querySelectorAll('object, embed')" in js_flat
          and "attrName.indexOf('on') === 0" in js_flat
          and "attrName === 'integrity'" in js_flat
          and "attrName === 'target'" in js_flat
          and "content-security-policy" in js_flat
          and "querySelectorAll('base')" in js_flat
          and "removeAttribute('href')" in js_flat)
    check("script converts canvas to images, drops WebGL background and normalizes images",
          "toDataURL('image/png')" in js_flat
          and "isWebGLCanvas" in js_flat
          and "chooseImageUrl" in js_flat
          and "img.currentSrc" in js_flat
          and "data-src" in js_flat
          and "removeAttribute('srcset')" in js_flat
          and "removeAttribute('loading')" in js_flat
          and "TRANSPARENT_GIF" in js_flat
          and "cloneImgs" in js_flat)
    check("script inlines CSS, nested imports, style attributes and SVG/video resources",
          "cssImportRegex" in js_flat
          and "cssUrlRegex" in js_flat
          and "inlineCss(" in js_flat
          and "rewriteCssUrls" in js_flat
          and "@import" in js_flat
          and "styleEl.textContent = css" in js_flat
          and "setAttribute('style', rewritten)" in js_flat
          and "querySelectorAll('input[type=\"image\"][src]')" in script_js
          and "querySelectorAll('video[poster]')" in script_js
          and "querySelectorAll('image')" in script_js
          and "dataUrlCache" in script_js
          and "prefetchBatch" in script_js)
    check("script writes chunked UTF-8 HTML and reports native bridge status",
          "bridge.fetchDataUrl" in script_js
          and "bridge.fetchText" in script_js
          and "bridge.prefetch" in script_js
          and "bridge.writeChunk" in script_js
          and "bridge.finishHtml()" in script_js
          and "bridge.fail(" in script_js
          and "bridge.isCancelled()" in script_js
          and "bridge.isTooLarge()" in script_js
          and "chunkSize = 512 * 1024" in script_js
          and "charCodeAt(end - 1)" in script_js
          and "0xD800" in script_js
          and "CODE_INCOMPLETE = 2" in script_js
          and "CODE_TOO_LARGE = 4" in script_js
          and "isBridgeError" in script_js)

    # --- 原生桥 -------------------------------------------------------------
    bridge_flat = flatten(bridge_java)
    host_java = read(SRC / "OfflineBridgeHost.java")
    host_flat = flatten(host_java)
    check("persistent JS host exposes annotated methods and guards inactive calls",
          "@JavascriptInterface public void prefetch" in host_flat
          and "@JavascriptInterface public String fetchDataUrl" in host_flat
          and "@JavascriptInterface public String fetchText" in host_flat
          and "@JavascriptInterface public boolean writeChunk" in host_flat
          and "@JavascriptInterface public void finishHtml" in host_flat
          and "@JavascriptInterface public void fail" in host_flat
          and "@JavascriptInterface public boolean isCancelled" in host_flat
          and "@JavascriptInterface public boolean isTooLarge" in host_flat
          and "private volatile OfflineSnapshotBridge active;" in host_java
          and "bridge == null" in host_java
          and 'JS_NAME = "LimitlessOffline"' in bridge_java
          and "ERROR_SENTINEL" in bridge_java)
    check("bridge downloads only http/https with WebView cookies, UA and Referer",
          '!"http".equalsIgnoreCase(protocol)' in bridge_java
          and '!"https".equalsIgnoreCase(protocol)' in bridge_java
          and "CookieManager.getInstance().getCookie(url)" in bridge_java
          and "connection.setRequestProperty(\"Cookie\", cookies)" in bridge_java
          and "connection.setRequestProperty(\"User-Agent\"" in bridge_java
          and "connection.setRequestProperty(\"Referer\"" in bridge_java
          and "Accept-Encoding" in bridge_java
          and "setConnectTimeout" in bridge_java
          and "setReadTimeout" in bridge_java
          and "newFixedThreadPool" in bridge_java)
    check("bridge enforces resource limits, strips MIME parameters and handles 404 separately",
          "MAX_SINGLE_BYTES = 16 * 1024 * 1024" in bridge_java
          and "MAX_TOTAL_BYTES = 32L * 1024 * 1024" in bridge_java
          and "tooLarge.set(true)" in bridge_java
          and "Base64.NO_WRAP" in bridge_java
          and "sanitizeMime" in bridge_java
          and "status == 404 || status == 410 || status == 204" in bridge_java
          and "fetchDataUrl" in bridge_java
          and "fetchText" in bridge_java)
    check("bridge chunks to a temp file, atomically replaces and cleans up on failure/cancel",
          "OutputStreamWriter(new FileOutputStream(tempFile)" in bridge_flat
          and "tempFile.renameTo(targetFile)" in bridge_java
          and "tempFile.length() == 0L" in bridge_java
          and "deleteQuietly(tempFile)" in bridge_java
          and "completeFailure" in bridge_java
          and "executor.shutdownNow()" in bridge_java
          and "cancelled.get()" in bridge_java
          and "completed.compareAndSet(false, true)" in bridge_java)
    check("OfflineSnapshotScript reads the raw JS resource as UTF-8",
          "openRawResource(R.raw.offline_snapshot)" in script_java
          and "StandardCharsets.UTF_8" in script_java)

    # --- MainActivity：捕获/取消/收藏提交 ----------------------------------
    capture_body = method_body(strip_comments(main_java), "cacheCurrentPageOffline")
    start_body = method_body(strip_comments(main_java), "startOfflineCapture")
    cancel_body = method_body(strip_comments(main_java), "cancelOfflineCapture")
    cleanup_body = method_body(strip_comments(main_java), "cleanupOfflineCaptureUi")
    success_body = method_body(strip_comments(main_java), "handleOfflineCaptureSucceeded")
    failure_body = method_body(strip_comments(main_java), "handleOfflineCaptureFailed")
    configure_webview = method_body(strip_comments(main_java), "configureWebView")
    check("capture command guards offline view/error/busy and starts native bridge",
          "offlineCaptureRunning" in capture_body
          and "OfflineStore.isOfflineViewUrl(viewUrl)" in capture_body
          and "errorView.getVisibility() == View.VISIBLE" in capture_body
          and "isSiteHost(uri.getHost())" in capture_body
          and "startOfflineCapture(url, title);" in capture_body
          and "offlineBridgeHost = new OfflineBridgeHost();" in configure_webview
          and "webView.addJavascriptInterface(offlineBridgeHost, OfflineSnapshotBridge.JS_NAME);"
          in configure_webview
          and "R.layout.dialog_offline_cache" in start_body
          and "R.string.offline_cache_cancel" in start_body
          and "setNegativeButton(" in start_body
          and "new OfflineSnapshotBridge(this, url," in start_body
          and "offlineBridgeHost.setActive(bridge);" in start_body
          and "addJavascriptInterface" not in start_body
          and "webView.evaluateJavascript(OfflineSnapshotScript.build(this), null);"
          in start_body
          and "OFFLINE_CAPTURE_TIMEOUT_MS" in start_body)
    check("capture cancellation cleans the UI/active bridge without touching favorites",
          "bridge.cancel(OfflineSnapshotBridge.CODE_CANCELLED);" in cancel_body
          and "offlineBridgeHost.setActive(null);" in cleanup_body
          and "removeJavascriptInterface" not in cleanup_body
          and "mainHandler.removeCallbacks(offlineCaptureTimeout);" in cleanup_body
          and "offlineCaptureToken++;" in cleanup_body
          and "cancelOfflineCapture();" in method_body(strip_comments(main_java), "onPause")
          and "cancelOfflineCapture();" in method_body(strip_comments(main_java), "onDestroy"))
    check("successful capture upgrades/appends an offline favorite and preserves its title",
          "cleanupOfflineCaptureUi();" in success_body
          and "int index = DrawerFavorites.indexOfUrl(current, url);" in success_body
          and "existing.withOffline(true)" in success_body
          and "new DrawerFavorites.Favorite(" in success_body
          and "DrawerFavorites.cleanTitle(title, url), url, true" in success_body
          and "DrawerFavorites.save(this, current);" in success_body
          and "Haptics.play(this, Haptics.SUCCESS);" in success_body
          and "rebuildDrawerMenu();" in success_body)
    check("failure codes map to explicit messages and cancellation is silent",
          "if (code == OfflineSnapshotBridge.CODE_CANCELLED)" in failure_body
          and "OfflineSnapshotBridge.CODE_INCOMPLETE" in failure_body
          and "OfflineSnapshotBridge.CODE_TOO_LARGE" in failure_body
          and "OfflineSnapshotBridge.CODE_RENDER" in failure_body
          and "OfflineSnapshotBridge.CODE_TIMEOUT" in failure_body
          and "R.string.offline_cache_timeout" in failure_body
          and "Haptics.play(this, Haptics.ERROR);" in failure_body)

    # --- 离线查看/拦截 ------------------------------------------------------
    open_fav_body = method_body(strip_comments(main_java), "openFavoriteUrl")
    open_offline_body = method_body(strip_comments(main_java), "openOfflineFavorite")
    resolve_body = method_body(strip_comments(main_java), "resolveOfflineOriginalUrl")
    current_url_body = method_body(strip_comments(main_java), "currentUrl")
    check("offline favorites always open the synthetic local snapshot, not the network",
          "if (favorite.offline) {" in open_fav_body
          and "openOfflineFavorite(favorite);" in open_fav_body
          and "OfflineStore.hasSnapshot(this, favorite.url)" in open_offline_body
          and "withOffline(false)" in open_offline_body
          and "OfflineStore.viewUrl(favorite.url)" in open_offline_body
          and "webView.loadUrl(OfflineStore.viewUrl(favorite.url));" in open_offline_body
          and "offlinePageActive = true;" in open_offline_body
          and "id.equals(OfflineStore.snapshotId(activeOfflineOriginalUrl))" in resolve_body
          and "id.equals(OfflineStore.snapshotId(favorite.url))" in resolve_body
          and "OfflineStore.isOfflineViewUrl(url)" in current_url_body
          and "resolveOfflineOriginalUrl(url)" in current_url_body)
    client_body = main_java[main_java.find("private class LimitlessClient"):
                           main_java.find("private class LimitlessChrome")]
    intercept_body = method_body(strip_comments(client_body), "shouldInterceptRequest")
    override_body = method_body(strip_comments(client_body), "shouldOverrideUrlLoading")
    page_started_body = method_body(strip_comments(client_body), "onPageStarted")
    error_body = method_body(strip_comments(client_body), "onReceivedError")
    check("offline snapshots are served locally with no network fallback",
          "OfflineStore.isOfflineViewUrl(requestUrl)" in intercept_body
          and "OfflineStore.snapshotFileForId(MainActivity.this, id)" in intercept_body
          and "new FileInputStream(file)" in intercept_body
          and "WebResourceResponse(\"text/html\", \"utf-8\", 200, \"OK\"" in intercept_body
          and "headers.put(\"Cache-Control\", \"no-store\");" in intercept_body
          and "offlinePageActive && !request.isForMainFrame()" in intercept_body
          and "404, \"Not Found\"" in intercept_body)
    check("offline page only allows page-local navigation and clears mode on normal pages",
          "OfflineStore.isOfflineViewUrl(target)" in override_body
          and "OfflineStore.isOfflineViewUrl(current) || offlinePageActive" in override_body
          and "R.string.offline_link_blocked" in override_body
          and "offlinePageActive = offlineView;" in page_started_body
          and "OfflineStore.isOfflineViewUrl(url)" in page_started_body
          and "activeOfflineOriginalUrl = null;" in page_started_body
          and "if (offlinePageActive) {" in method_body(strip_comments(main_java),
                                                        "routePopupUrl")
          and "R.string.offline_link_blocked" in method_body(strip_comments(main_java),
                                                             "routePopupUrl"))
    check("missing offline snapshot shows a dedicated error instead of network error",
          "if (OfflineStore.isOfflineViewUrl(failedUrl)) {" in error_body
          and "R.string.offline_error_title" in error_body
          and "R.string.offline_cache_missing" in error_body)

    # --- 宿主机测试 ---------------------------------------------------------
    if shutil.which("javac") and shutil.which("java") and ANDROID_JAR.exists():
        out_dir = ROOT / "scratch" / "verify_offline"
        if out_dir.exists():
            shutil.rmtree(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        compile_result = subprocess.run(
            ["javac", "-encoding", "UTF-8", "-classpath", str(ANDROID_JAR),
             "-d", str(out_dir), str(STORE), str(STORE_TEST)],
            capture_output=True, text=True)
        check("OfflineStore host test compiles", compile_result.returncode == 0,
              compile_result.stderr[-400:])
        if compile_result.returncode == 0:
            classpath = str(out_dir) + os.pathsep + str(ANDROID_JAR)
            test_result = subprocess.run(
                ["java", "-classpath", classpath, "cn.net.limitless.OfflineStoreTest"],
                capture_output=True, text=True)
            for line in test_result.stdout.splitlines():
                if line.startswith("PASS  "):
                    check("OfflineStoreTest: " + line[6:], True)
                elif line.startswith("FAIL  "):
                    check("OfflineStoreTest: " + line[6:], False)
            check("OfflineStoreTest exits successfully",
                  test_result.returncode == 0 and "FAIL" not in test_result.stdout,
                  (test_result.stdout + test_result.stderr)[-400:])
    else:
        check("OfflineStore host test runs", False, "javac/java/android.jar missing")

    # --- 编译产物 -----------------------------------------------------------
    compiled = CLASSES / "cn" / "net" / "limitless"
    check("offline classes compiled",
          (compiled / "OfflineStore.class").exists()
          and (compiled / "OfflineSnapshotBridge.class").exists()
          and (compiled / "OfflineBridgeHost.class").exists()
          and (compiled / "OfflineSnapshotScript.class").exists()
          and (compiled / "MainActivity$LimitlessClient.class").exists())
    apk = current_apk(ROOT, version_name or "")
    check("release APK exists with offline raw script resource",
          version_name is not None and apk.exists() and apk.stat().st_size > 0)
    if shutil.which("javap") and (compiled / "OfflineBridgeHost.class").exists():
        methods = subprocess.check_output(
            ["javap", "-p", "-classpath", str(CLASSES),
             "cn.net.limitless.OfflineBridgeHost"],
            stderr=subprocess.STDOUT).decode("utf-8", "replace")
        check("compiled persistent host exposes the JS-facing methods",
              all((" %s(" % name) in methods for name in (
                  "prefetch", "fetchDataUrl", "fetchText", "writeChunk",
                  "finishHtml", "fail", "isCancelled", "isTooLarge")))
    else:
        check("compiled persistent host exposes the JS-facing methods", False,
              "javap/classes missing")

    failed = 0
    for name, ok, detail in CHECKS:
        print(("PASS  " if ok else "FAIL  ") + name
              + ((" — " + detail) if (detail and not ok) else ""))
        if not ok:
            failed += 1
    print()
    print("%d/%d PASS" % (len(CHECKS) - failed, len(CHECKS)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
