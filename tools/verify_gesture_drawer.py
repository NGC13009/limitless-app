#!/usr/bin/env python3
"""校验手势模式、抽屉菜单与设置文案、关于对话框、GPLv3 文件一致性与版本单一来源。

覆盖这些功能的用户可见变更及其依赖的单一真相源规则：

  * 滑动模式设置（网页前进/后退或拉出左侧抽屉）、页面没有后退历史时回退到打开抽屉，以及实时横滑提示叠层（进度与取消/提交动画）；
  * 新的抽屉菜单顺序与文案、正文中的设置入口、右上角齿轮移除、关于入口移除、logo 连续点击 5 次自转彩蛋；
  * 关于对话框的标题与内容、内置 GPLv3 文本（与 LICENSE 一致）、组件列表、URL 复制、关闭按钮；设置页页脚版权；
  * 菜单默认值 25% / 30 dp / 70%、开屏与隐私说明的变更、悬浮按钮区块名称与说明以及加粗选项标签；
  * 版本单一真相源（version.properties -> build.sh -> 打包 APK）以及共享的版权/URL/标题资源来源。

构建完成后在项目根目录运行：
    python3 tools/verify_gesture_drawer.py
"""

import hashlib
import re
import sys
from pathlib import Path

from verify_common import read_version

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src" / "cn" / "net" / "limitless"
MAIN = SRC / "MainActivity.java"
SETTINGS = SRC / "SettingsActivity.java"
APP_SETTINGS = SRC / "AppSettings.java"
WEBVIEW = SRC / "ScrollAwareWebView.java"
ABOUT = SRC / "AboutDialog.java"
APP_INFO = SRC / "AppInfo.java"
MANIFEST = ROOT / "AndroidManifest.xml"
BUILD = ROOT / "build.sh"
STRINGS = ROOT / "res" / "values" / "strings.xml"
MAIN_LAYOUT = ROOT / "res" / "layout" / "activity_main.xml"
SETTINGS_LAYOUT = ROOT / "res" / "layout" / "activity_settings.xml"
LICENSE = ROOT / "LICENSE"
RAW_GPL = ROOT / "res" / "raw" / "gpl3.txt"

# 从 https://www.gnu.org/licenses/gpl-3.0.txt 获取的 GNU GPLv3 标准文本的 SHA-256 值（35149 字节）。
GPL3_SHA256 = "3972dc9744f6499f0f9b2dbf76696f2ae7ad8af9b23dde66d6af86c9dfb36986"

CHECKS = []


def check(name, condition, detail=""):
    CHECKS.append((name, bool(condition), detail))


def read(path):
    return path.read_text(encoding="utf-8")


def strip_comments(text):
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    return re.sub(r"//[^\n]*", "", text)


def string_value(name):
    text = read(STRINGS)
    match = re.search(r'<string name="%s">(.*?)</string>' % re.escape(name), text, re.S)
    return match.group(1) if match else None


def main():
    app_settings = read(APP_SETTINGS)
    main_java = read(MAIN)
    settings_java = read(SETTINGS)
    string_xml = read(STRINGS)
    main_layout = read(MAIN_LAYOUT)
    settings_layout = read(SETTINGS_LAYOUT)
    build_sh = read(BUILD)
    manifest = read(MANIFEST)

    # --- 版本单一真相源 --------------------------------------------------
    version_code, version_name = read_version(ROOT)
    check("version.properties defines numeric VERSION_CODE and VERSION_NAME",
          version_code is not None and version_name is not None,
          "code=%r name=%r" % (version_code, version_name))
    check("AndroidManifest no longer hardcodes a second version",
          "android:versionCode" not in manifest
          and "android:versionName" not in manifest)
    check("build.sh reads version.properties and passes both values to aapt2",
          "version.properties" in build_sh
          and "VERSION_CODE)" in build_sh
          and 'VERSION_NAME) VERSION_NAME="$value"' in build_sh
          and '--version-code "$VERSION_CODE"' in build_sh
          and '--version-name "$VERSION_NAME"' in build_sh)
    if version_name:
        check("build.sh does not hardcode the release version name",
              version_name not in build_sh,
              "leaked=%s" % version_name)
        check("manifest does not hardcode the release version name",
              version_name not in manifest)
        leaked = []
        version_pattern = re.compile(
            r"(?<![0-9A-Za-z.])%s(?![0-9A-Za-z.])" % re.escape(version_name))
        for path in list(SRC.glob("*.java")) + list((ROOT / "res").rglob("*.xml")):
            if version_pattern.search(strip_comments(read(path))):
                leaked.append(str(path.relative_to(ROOT)))
        check("Java/resources do not hardcode the release version",
              not leaked, "leaked=%s" % leaked)
    check("AppInfo reads the packaged manifest versionName",
          APP_INFO.exists()
          and "getPackageInfo" in read(APP_INFO)
          and "versionName" in read(APP_INFO))
    check("AboutDialog shows the version via AppInfo",
          ABOUT.exists() and "AppInfo.versionName(activity)" in read(ABOUT)
          and "about_version" in read(ABOUT))
    check("settings footer has no runtime version lookup",
          "showVersionInFooter" not in settings_java
          and "getPackageInfo" not in settings_java)

    # --- 默认值 -----------------------------------------------------------
    check("menu defaults are 25% opacity, 30 dp blur, 70% width",
          "DEFAULT_MENU_OPACITY = 25;" in app_settings
          and "DEFAULT_MENU_BLUR_DP = 30;" in app_settings
          and "DEFAULT_MENU_WIDTH = 70;" in app_settings)
    check("gesture mode has a persistent setting with web-navigation default",
          'KEY_GESTURE_MODE = "gesture_mode"' in app_settings
          and "GESTURE_WEB_NAVIGATION = 0;" in app_settings
          and "GESTURE_DRAWER = 1;" in app_settings
          and "DEFAULT_GESTURE_MODE = GESTURE_WEB_NAVIGATION;" in app_settings
          and "getGestureMode" in app_settings
          and "setGestureMode" in app_settings)

    # --- 横滑处理 ---------------------------------------------------------
    webview = read(WEBVIEW)
    check("ScrollAwareWebView exposes a horizontal swipe listener and consumes handled swipes",
          "interface OnHorizontalSwipeListener" in webview
          and "boolean onHorizontalSwipe(int direction)" in webview
          and "setOnHorizontalSwipeListener" in webview
          and "dispatchTouchEvent(MotionEvent event)" in webview
          and "SWIPE_DISTANCE_DP = 56f" in webview
          and "SWIPE_DIRECTION_RATIO = 1.5f" in webview
          and "action == MotionEvent.ACTION_POINTER_DOWN" in webview
          and "super.dispatchTouchEvent(cancel);" in webview)
    check("MainActivity implements the swipe listener and registers it on the WebView",
          "implements ScrollAwareWebView.OnHorizontalSwipeListener" in main_java
          and "webView.setOnHorizontalSwipeListener(this);" in main_java)
    swipe_start = main_java.find("private int resolveSwipeAction")
    swipe_end = main_java.find("// 侧边抽屉", swipe_start)
    swipe_body = main_java[swipe_start:swipe_end] if swipe_start >= 0 else ""
    check("left-to-right swipe goes back when history exists, otherwise opens the drawer",
          "if (direction > 0)" in swipe_body
          and "webView.canGoBack()" in swipe_body
          and "webView.goBack();" in swipe_body
          and 0 < swipe_body.find("webView.canGoBack()")
          < swipe_body.find("openDrawer();", swipe_body.find("webView.canGoBack()")))
    check("right-to-left swipe goes forward only in web-navigation mode",
          "AppSettings.GESTURE_WEB_NAVIGATION" in swipe_body
          and "webView.canGoForward()" in swipe_body
          and "webView.goForward();" in swipe_body)
    check("drawer mode gives right swipe to the drawer and does not navigate forward",
          "mode == AppSettings.GESTURE_DRAWER" in swipe_body
          and "return false;" in swipe_body)
    check("ScrollAwareWebView reports live progress and fires the action only on ACTION_UP",
          "boolean onHorizontalSwipeProgress(int direction, float progress);" in webview
          and "void onHorizontalSwipeReleased();" in webview
          and "void onHorizontalSwipeCancel();" in webview
          and "SWIPE_PREVIEW_DP = 16f" in webview
          and "swipeArmed = true;" in webview
          and "if (available && absX >= swipeDistancePx) {" in webview
          and "if (action == MotionEvent.ACTION_UP) {" in webview
          and webview.count("horizontalSwipeListener.onHorizontalSwipe(direction)") == 1
          and 0 < webview.find("if (action == MotionEvent.ACTION_UP) {")
          < webview.find("horizontalSwipeListener.onHorizontalSwipe(direction);")
          < webview.find("horizontalSwipeListener.onHorizontalSwipeReleased();"))
    check("MainActivity draws a moving swipe hint while dragging and holds 0.5 s after release",
          "SWIPE_ACTION_BACK = 1;" in main_java
          and "SWIPE_ACTION_FORWARD = 2;" in main_java
          and "SWIPE_ACTION_MENU = 3;" in main_java
          and "SWIPE_HINT_HOLD_MS = 500L;" in main_java
          and "SWIPE_HINT_FADE_MS = 180L;" in main_java
          and "boolean onHorizontalSwipeProgress(int direction, float progress)" in main_java
          and "void onHorizontalSwipeReleased()" in main_java
          and "onHorizontalSwipeCancel()" in main_java
          and "showSwipeHint(action, direction, progress);" in main_java
          and "showSwipeHint(action, direction, 1f);" in main_java
          and "holdSwipeHintAfterRelease();" in main_java
          and "mainHandler.postDelayed(new Runnable()" in main_java
          and "}, SWIPE_HINT_HOLD_MS);" in main_java
          and "finishSwipeHint" not in main_java
          and "hideSwipeHint(true);" in main_java
          and "hideSwipeHint(false);" in main_java
          and "swipeHint.setVisibility(View.VISIBLE);" in main_java
          and "swipeHint.setAlpha(0.35f + 0.65f * p);" in main_java
          and "swipeHint.setTranslationX(direction * dp(SWIPE_HINT_SHIFT_DP) * p);" in main_java
          and "swipeHintIcon.setRotation(180f);" in main_java
          and ".setDuration(SWIPE_HINT_FADE_MS)" in main_java
          and ".setDuration(120L)" in main_java)
    commit_start = main_java.find("public boolean onHorizontalSwipe(int direction)")
    commit_end = main_java.find("private void showSwipeHint", commit_start)
    commit_body = main_java[commit_start:commit_end] if commit_start >= 0 else ""
    check("committed swipe executes immediately and leaves the hint for the delayed release hide",
          "showSwipeHint(action, direction, 1f);" in commit_body
          and "webView.goBack();" in commit_body
          and "webView.goForward();" in commit_body
          and "openDrawer();" in commit_body
          and "finishSwipeHint" not in commit_body
          and "holdSwipeHintAfterRelease" not in commit_body)
    hint_start = main_layout.find('android:id="@+id/page_layer"')
    hint_view = main_layout.find('android:id="@+id/swipe_hint"')
    hint_splash = main_layout.find('android:id="@+id/splash"')
    check("swipe hint is a non-interactive overlay between page and splash",
          hint_start >= 0 and hint_start < hint_view < hint_splash
          and 'android:id="@+id/swipe_hint_icon"' in main_layout
          and 'android:id="@+id/swipe_hint_text"' in main_layout
          and 'android:background="@drawable/swipe_hint_bg"' in main_layout
          and 'android:clickable="false"' in main_layout
          and 'android:focusable="false"' in main_layout
          and 'android:visibility="invisible"' in main_layout
          and 'android:importantForAccessibility="no"' in main_layout
          and (ROOT / "res" / "drawable" / "swipe_hint_bg.xml").exists())
    check("swipe hint keeps clear of the bottom safe inset",
          "SWIPE_HINT_BOTTOM_DP = 72f" in main_java
          and "int hintBottom = bottom + dp(SWIPE_HINT_BOTTOM_DP);" in main_java)
    check("swipe hint labels describe the three actions",
          string_value("swipe_hint_back") == "后退"
          and string_value("swipe_hint_forward") == "前进"
          and string_value("swipe_hint_menu") == "打开菜单")

    # --- 设置页 -----------------------------------------------------------
    check("gesture mode is selectable in settings with both radios",
          "gesture_mode_group" in settings_layout
          and "gesture_mode_web" in settings_layout
          and "gesture_mode_drawer" in settings_layout
          and "gestureModeGroup.check(" in settings_java
          and "AppSettings.setGestureMode" in settings_java)
    check("gesture option labels explain the modes (bold leading labels)",
          (string_value("settings_gesture_web") or "").startswith("<b>网页前进/后退</b>：")
          and "当在最初页面时，右滑打开左侧菜单。" in (string_value("settings_gesture_web") or "")
          and "无法后退时右滑打开左侧菜单" not in (string_value("settings_gesture_web") or "")
          and (string_value("settings_gesture_drawer") or "").startswith("<b>拉出左侧菜单</b>：")
          and "不响应网页前进/后退" in (string_value("settings_gesture_drawer") or ""))

    check("floating button section is renamed APP悬浮操作按钮",
          string_value("settings_section_ball") == "APP悬浮操作按钮"
          and "@string/settings_section_ball" in settings_layout)
    check("floating button section adds the requested description text",
          string_value("settings_ball_desc")
          == "这个按钮是limitless APP的操作按钮，用于打开左侧菜单栏"
          and "@string/settings_ball_desc" in settings_layout)
    check("floating button options carry concise bold explanations",
          string_value("settings_ball_visibility_show")
          == "<b>默认显示</b>：进入页面时显示，向下滑动后隐藏，向上滑动后显示"
          and string_value("settings_ball_visibility_hide")
          == "<b>默认隐藏</b>：进入页面时隐藏，向上滑动后显示，向下滑动后隐藏"
          and string_value("settings_ball_visibility_always")
          == "<b>持续显示</b>：始终显示，不随滚动隐藏"
          and "settings_ball_visibility_desc" not in string_xml
          and "settings_ball_visibility_desc" not in settings_layout)
    check("splash explanation no longer mentions the privacy prompt",
          "关闭后启动时直接进入网页" in (string_value("settings_splash_animation_desc") or "")
          and "隐私提示" not in (string_value("settings_splash_animation_desc") or ""))
    check("privacy row has no small explanatory text",
          "settings_privacy_desc" not in string_xml
          and "settings_privacy_desc" not in settings_layout)

    # --- 抽屉及其菜单项 ---------------------------------------------------
    check("top-right settings gear is removed from the drawer header",
          "drawer_settings" not in main_layout
          and "drawerSettingsButton" not in main_java
          and "menu_settings_desc" not in string_xml)
    check("drawer texts are updated",
          string_value("menu_share") == "分享此页（系统内置）"
          and string_value("menu_copy_link") == "复制此页访问链接"
          and string_value("menu_browser") == "使用系统内置浏览器打开此页")
    setup_start = main_java.find("private void setupDrawer()")
    setup_end = main_java.find("private void addDrawerItem", setup_start)
    setup_body = main_java[setup_start:setup_end] if setup_start >= 0 else ""
    browser_item = setup_body.find("R.string.menu_browser")
    settings_item = setup_body.find("R.string.settings_title")
    exit_item = setup_body.find("R.string.menu_exit")
    check("Settings is a regular drawer row between browser and exit",
          browser_item >= 0 and settings_item > browser_item
          and exit_item > settings_item
          and "R.drawable.ic_settings, R.string.settings_title" in setup_body
          and "startSettings();" in setup_body[settings_item:exit_item])
    check("About is removed from the drawer",
          "menu_about" not in string_xml
          and "showAbout" not in main_java
          and "R.string.menu_about" not in setup_body)
    check("drawer logo starts spinning after 5 consecutive taps",
          "LOGO_EASTER_EGG_TAPS = 5" in main_java
          and "LOGO_EASTER_EGG_WINDOW_MS" in main_java
          and "drawerLogo.setOnClickListener" in setup_body
          and "registerDrawerLogoClick();" in setup_body
          and "ObjectAnimator.ofFloat(drawerLogo, View.ROTATION, 0f, 360f)" in main_java
          and "ValueAnimator.INFINITE" in main_java
          and "new LinearInterpolator()" in main_java
          and "resetDrawerLogoSpin();" in main_java)

    # --- 关于对话框、许可证与共享页脚资源 --------------------------------
    check("About title is 关于 limitless APP and shared by row and dialog",
          string_value("about_title") == "关于 limitless APP"
          and "@string/about_title" in settings_layout
          and 'setTitle(R.string.about_title)' in read(ABOUT)
          and "settings_about" not in string_xml)
    check("About content lines match the requested text",
          string_value("about_version") == "版本：v%1$s"
          and string_value("about_intro") == "超轻量，小巧，开源的 limitless APP"
          and string_value("about_developed") == "由limitless在安卓设备上开发"
          and string_value("about_freedom") == "自由，免费，无广告，尊重用户的设备和隐私"
          and string_value("about_license_prefix") == "源码许可："
          and string_value("license_gpl3_title") == "GPLv3"
          and string_value("about_components_prefix")
          == "此应用使用的组件遵循其自己的协议. "
          and string_value("about_components_title") == "组件列表"
          and string_value("about_components_empty") == "无"
          and string_value("about_close") == "关闭"
          and string_value("about_url_copied") == "已复制网址链接文本"
          and string_value("about_official_prefix") == "此应用的官网："
          and string_value("about_official_url")
          == "https://limitless.net.cn/?p=4960")
    about_java = read(ABOUT)
    dialog_java = read(SRC / "LimitlessDialog.java")
    check("About dialog links are clickable without underlines",
          "setUnderlineText(false)" in about_java
          and "message instanceof Spanned" in dialog_java
          and "LinkMovementMethod.getInstance()" in dialog_java
          and "ClickableSpan" in about_java
          and "new LimitlessDialog.Builder(activity)" in about_java
          and "showGpl3(activity)" in about_java
          and "showComponents(activity)" in about_java
          and "copyWebsiteUrl(activity)" in about_java
          and "openExternal(activity," in about_java
          and "new Intent(Intent.ACTION_VIEW, Uri.parse(url))" in about_java)
    check("components list dialog shows 无 and closes with 关闭",
          "R.string.about_components_empty" in about_java
          and "R.string.about_components_title" in about_java
          and about_java.count("R.string.about_close") >= 3)
    check("website link copies app_url and shows the requested toast",
          "R.string.app_url" in about_java
          and "R.string.about_url_copied" in about_java
          and "ClipData.newPlainText" in about_java
          and "Toast.makeText" in about_java)
    check("GPLv3 text is bundled as raw resource and read as UTF-8 text",
          "R.raw.gpl3" in about_java
          and "StandardCharsets.UTF_8" in about_java
          and RAW_GPL.exists())
    check("settings footer uses the shared copyright string",
          "@string/app_copyright" in settings_layout
          and string_value("settings_footer") is None
          and "showVersionInFooter" not in settings_java)
    check("website URL is a shared string resource",
          string_value("app_url") == "https://limitless.net.cn/"
          and "HOME_URL" not in main_java
          and "R.string.app_url" in main_java)
    check("copyright is one shared resource used by About and footer",
          string_value("app_copyright")
          == "limitless © Copyright 2021~2027 All rights reserved"
          and "R.string.app_copyright" in about_java)

    # --- GPLv3 源文件与内嵌副本 --------------------------------------------
    license_exists = LICENSE.exists() and RAW_GPL.exists()
    check("LICENSE and res/raw/gpl3.txt both exist", license_exists)
    if license_exists:
        license_bytes = LICENSE.read_bytes()
        raw_bytes = RAW_GPL.read_bytes()
        digest = hashlib.sha256(license_bytes).hexdigest()
        check("LICENSE is the exact GPLv3 text (674 lines, 35149 bytes, canonical sha256)",
              digest == GPL3_SHA256
              and len(license_bytes) == 35149
              and license_bytes.count(b"\n") == 674
              and license_bytes.startswith(b"                    GNU GENERAL PUBLIC LICENSE\n")
              and license_bytes.rstrip().endswith(
                  b"<https://www.gnu.org/licenses/why-not-lgpl.html>."),
              "sha256=%s size=%d" % (digest, len(license_bytes)))
        check("embedded GPLv3 resource is byte-identical to LICENSE",
              license_bytes == raw_bytes)

    # --- 报告 --------------------------------------------------------------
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
