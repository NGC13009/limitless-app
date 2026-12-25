#!/usr/bin/env python3
"""校验抽屉可见性与收藏功能的回归检查。

覆盖：
  * 七个可隐藏抽屉命令（刷新 / 分享 / 复制链接 / 收藏此页面 / 离线缓存当前页 / 内置浏览器 / 退出）的逐按钮可见性设置，而主页和设置没有可见性开关，始终会被重建到抽屉中；
  * 有序 URL 快捷方式收藏列表：在共享偏好文件中以 JSON 持久化、仅在键不存在时写入默认项（精确的标题/URL）、从当前页添加（重复/非法地址防护）、经现有 URL 路由打开、重命名对话框、移除，以及仅在存在收藏时才显示的分隔符；
  * 长按收藏项排序（触摸状态机、拖动视觉位移/让位、目标索引、REORDER_TICK、松手保存）以及原地长按上下文菜单（重命名/移除）；
  * 设置页与 FloatingBallView 中可配置的 500..2000 ms 悬浮按钮收藏长按时间（默认 1000 ms，步进 100 ms）；
  * 侧栏“收藏此页面”命令与长按悬浮菜单按钮两种收藏入口（都打开预填且可编辑的标题/URL 确认对话框；抽屉功能行本身不再通过长按添加收藏）；
  * 三个新语义触感效果及其原生/回退映射；
  * 侧栏 logo 彩蛋点击使用专门的满量程 LOGO_TAP / LOGO_SPIN 效果，仅跳过首选的系统原生常量（该路径不乘强度档位），使原语/波形播放达到当前配置档位允许的最强反馈（轻柔 0.60 / 标准 0.85 / 强劲 1.00），同时保留原生手势/点击和预定义回退在波形之前，确保没有原语的设备不会退化成普通震动；
  * 每个侧栏行（功能命令与收藏）共用同一个固定满量程 DRAWER_TAP 效果，达到所设档位最大值，并保持原语组合（原生 LRA 效果）优先，原生/预定义回退位于波形之前；
  * 修正后的隐私开屏文案与手势说明；
  * 执行 ./build.sh 后存在编译产物和 APK 相关资源。

构建完成后在项目根目录运行：
    python3 tools/verify_drawer_favorites.py
"""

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
HAPTICS = SRC / "Haptics.java"
BALL = SRC / "FloatingBallView.java"
STRINGS = ROOT / "res" / "values" / "strings.xml"
MAIN_LAYOUT = ROOT / "res" / "layout" / "activity_main.xml"
SETTINGS_LAYOUT = ROOT / "res" / "layout" / "activity_settings.xml"
ITEM_LAYOUT = ROOT / "res" / "layout" / "item_drawer_menu.xml"
RENAME_LAYOUT = ROOT / "res" / "layout" / "dialog_rename_favorite.xml"
BOOKMARK = ROOT / "res" / "drawable" / "ic_menu_bookmark.xml"
ADD_LAYOUT = ROOT / "res" / "layout" / "dialog_add_favorite.xml"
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


def main():
    main_java = read(MAIN)
    settings_java = read(SETTINGS)
    app_settings = read(APP_SETTINGS)
    favorites_java = read(FAVORITES)
    haptics = read(HAPTICS)
    ball = read(BALL)
    settings_layout = read(SETTINGS_LAYOUT)
    version_code, version_name = read_version(ROOT)

    # --- 版本 --------------------------------------------------------------
    check("version.properties defines numeric VERSION_CODE and VERSION_NAME",
          version_code is not None and version_name is not None,
          "code=%r name=%r" % (version_code, version_name))

    # --- 抽屉按钮可见性设置 ----------------------------------------------
    check("AppSettings defines the seven hideable drawer ids and shared keys",
          'KEY_FAVORITES = "drawer_favorites_v1"' in app_settings
          and 'KEY_DRAWER_ITEM_HIDDEN_PREFIX = "drawer_item_hidden_"' in app_settings
          and all(('DRAWER_ITEM_%s = "%s"' % pair) in app_settings
                  for pair in (
                      ("REFRESH", "refresh"),
                      ("SHARE", "share"),
                      ("COPY_LINK", "copy_link"),
                      ("FAVORITE", "favorite"),
                      ("OFFLINE_CACHE", "offline_cache"),
                      ("BROWSER", "browser"),
                      ("EXIT", "exit"),
                  ))
          and "HIDEABLE_DRAWER_ITEMS = {" in app_settings
          and "DRAWER_ITEM_REFRESH," in app_settings
          and "DRAWER_ITEM_SHARE," in app_settings
          and "DRAWER_ITEM_COPY_LINK," in app_settings
          and "DRAWER_ITEM_FAVORITE," in app_settings
          and "DRAWER_ITEM_OFFLINE_CACHE," in app_settings
          and "DRAWER_ITEM_BROWSER," in app_settings
          and "DRAWER_ITEM_EXIT," in app_settings)
    is_hideable = method_body(strip_comments(app_settings), "isHideableDrawerItem")
    visible_body = method_body(strip_comments(app_settings), "isDrawerItemVisible")
    set_visible_body = method_body(strip_comments(app_settings), "setDrawerItemVisible")
    visible_flat = re.sub(r"\s+", " ", visible_body)
    set_visible_flat = re.sub(r"\s+", " ", set_visible_body)
    check("hideable list excludes Home and Settings; non-hideable ids stay visible",
          "if (itemId == null)" in is_hideable
          and "for (String id : HIDEABLE_DRAWER_ITEMS)" in is_hideable
          and "if (!isHideableDrawerItem(itemId))" in visible_body
          and "return true;" in visible_body
          and "getBoolean(KEY_DRAWER_ITEM_HIDDEN_PREFIX + itemId, false)"
          in visible_flat
          and "putBoolean(KEY_DRAWER_ITEM_HIDDEN_PREFIX + itemId, !visible)"
          in set_visible_flat
          and "if (!isHideableDrawerItem(itemId))" in set_visible_body)
    long_press_get = method_body(strip_comments(app_settings), "getFavoriteLongPressMs")
    long_press_set = method_body(strip_comments(app_settings), "setFavoriteLongPressMs")
    check("favorite long-press setting is 500..2000 ms, default 1000 ms, clamped",
          'KEY_FAVORITE_LONG_PRESS_MS = "favorite_long_press_ms"' in app_settings
          and "MIN_FAVORITE_LONG_PRESS_MS = 500;" in app_settings
          and "MAX_FAVORITE_LONG_PRESS_MS = 2000;" in app_settings
          and "DEFAULT_FAVORITE_LONG_PRESS_MS = 1000;" in app_settings
          and "FAVORITE_LONG_PRESS_STEP_MS = 100;" in app_settings
          and "getInt(KEY_FAVORITE_LONG_PRESS_MS," in long_press_get
          and "DEFAULT_FAVORITE_LONG_PRESS_MS" in long_press_get
          and "clamp(" in long_press_get
          and "MIN_FAVORITE_LONG_PRESS_MS" in long_press_get
          and "MAX_FAVORITE_LONG_PRESS_MS" in long_press_get
          and "putInt(KEY_FAVORITE_LONG_PRESS_MS," in long_press_set
          and "clamp(" in long_press_set
          and "MIN_FAVORITE_LONG_PRESS_MS" in long_press_set
          and "MAX_FAVORITE_LONG_PRESS_MS" in long_press_set)

    # --- 设置界面 ----------------------------------------------------------
    switch_ids = ("refresh", "share", "copy", "favorite", "offline_cache", "browser", "exit")
    check("settings layout contains switches for exactly the seven hideable commands",
          all(('android:id="@+id/drawer_visible_%s"' % suffix) in settings_layout
              for suffix in switch_ids)
          and "drawer_visible_home" not in settings_layout
          and "drawer_visible_settings" not in settings_layout
          and settings_layout.count('android:id="@+id/drawer_visible_') == 7
          and '@string/menu_refresh' in settings_layout
          and '@string/menu_share' in settings_layout
          and '@string/menu_copy_link' in settings_layout
          and '@string/menu_favorite' in settings_layout
          and '@string/menu_offline_cache' in settings_layout
          and '@string/menu_browser' in settings_layout
          and '@string/menu_exit' in settings_layout
          and '@string/settings_drawer_items' in settings_layout
          and '@string/settings_drawer_items_note' in settings_layout)
    check("settings section copy tells the user about hiding and both favorite entries",
          string_value("settings_drawer_items") == "显示的功能按钮"
          and "主页和设置始终显示" in (string_value("settings_drawer_items_note") or "")
          and "点击侧栏“收藏此页面”或长按 APP 悬浮操作按钮可收藏当前页面"
          in (string_value("settings_drawer_items_note") or "")
          and "长按任意功能按钮" not in (string_value("settings_drawer_items_note") or "")
          and "拖动排序" in (string_value("settings_drawer_items_note") or "")
          and "重命名或移除" in (string_value("settings_drawer_items_note") or ""))
    check("SettingsActivity binds visibility switches to the shared hideable ids",
          "DRAWER_VISIBILITY_SWITCH_IDS" in settings_java
          and "drawer_visible_refresh" in settings_java
          and "drawer_visible_share" in settings_java
          and "drawer_visible_copy" in settings_java
          and "drawer_visible_favorite" in settings_java
          and "drawer_visible_offline_cache" in settings_java
          and "drawer_visible_browser" in settings_java
          and "drawer_visible_exit" in settings_java
          and "AppSettings.isDrawerItemVisible(this," in settings_java
          and "AppSettings.setDrawerItemVisible(SettingsActivity.this, itemId, isChecked);"
          in settings_java
          and "AppSettings.HIDEABLE_DRAWER_ITEMS[i]" in settings_java)
    load_body = method_body(strip_comments(settings_java), "loadValues")
    bind_body = method_body(strip_comments(settings_java), "bindValueListeners")
    check("settings loads switch state before attaching toggle haptics",
          "toggle.setChecked(AppSettings.isDrawerItemVisible" in load_body
          and "toggle.setOnCheckedChangeListener" in bind_body
          and "isChecked ? Haptics.TOGGLE_ON : Haptics.TOGGLE_OFF" in bind_body)
    check("settings layout has the long-press slider and note in the floating button card",
          'android:id="@+id/favorite_long_press_seek"' in settings_layout
          and 'android:id="@+id/favorite_long_press_value"' in settings_layout
          and 'android:max="15"' in settings_layout
          and '@string/settings_favorite_long_press' in settings_layout
          and '@string/settings_favorite_long_press_note' in settings_layout
          and '@string/settings_ball_desc' in settings_layout
          and string_value("settings_value_ms") == "%1$d 毫秒"
          and "settings_value_ms" in settings_java
          and string_value("settings_favorite_long_press") == "长按时间"
          and "500–2000 毫秒" in (string_value("settings_favorite_long_press_note") or "")
          and "默认 1000 毫秒" in (string_value("settings_favorite_long_press_note") or "")
          and "悬浮操作按钮" in (string_value("settings_favorite_long_press_note") or ""))
    check("SettingsActivity loads, saves and labels the favorite long-press slider",
          "favoriteLongPressSeek = findViewById(R.id.favorite_long_press_seek);" in settings_java
          and "favoriteLongPressValue = findViewById(R.id.favorite_long_press_value);" in settings_java
          and "favoriteLongPressSeek.setMax(" in settings_java
          and "AppSettings.FAVORITE_LONG_PRESS_STEP_MS" in settings_java
          and "AppSettings.getFavoriteLongPressMs(this)" in settings_java
          and "AppSettings.setFavoriteLongPressMs(SettingsActivity.this, value);"
          in settings_java
          and "favoriteLongPressSeek.setOnSeekBarChangeListener(new SimpleSeekListener()"
          in settings_java
          and "if (fromUser)" in settings_java
          and "updateValueLabels();" in settings_java)

    # --- 抽屉命令过滤 / 重建 ----------------------------------------------
    setup_start = main_java.find("private void setupDrawer()")
    setup_end = main_java.find("private void addDrawerItem", setup_start)
    setup_body = main_java[setup_start:setup_end] if setup_start >= 0 else ""
    for icon, title, item_id in (
            ("ic_menu_refresh", "menu_refresh", "DRAWER_ITEM_REFRESH"),
            ("ic_menu_share", "menu_share", "DRAWER_ITEM_SHARE"),
            ("ic_menu_copy", "menu_copy_link", "DRAWER_ITEM_COPY_LINK"),
            ("ic_menu_favorite_add", "menu_favorite", "DRAWER_ITEM_FAVORITE"),
            ("ic_menu_offline", "menu_offline_cache", "DRAWER_ITEM_OFFLINE_CACHE"),
            ("ic_menu_browser", "menu_browser", "DRAWER_ITEM_BROWSER"),
            ("ic_menu_exit", "menu_exit", "DRAWER_ITEM_EXIT")):
        pattern = (r"addDrawerItem\(R\.drawable\.%s, R\.string\.%s,\s*"
                   r"AppSettings\.%s," % (icon, title, item_id))
        check("setupDrawer registers %s with its visibility id" % item_id,
              re.search(pattern, setup_body) is not None)
    copy_pos = setup_body.find("R.string.menu_copy_link")
    favorite_pos = setup_body.find("R.string.menu_favorite")
    offline_pos = setup_body.find("R.string.menu_offline_cache")
    favorite_block = (setup_body[favorite_pos:offline_pos]
                      if 0 <= favorite_pos < offline_pos else "")
    check("sidebar favorite-current-page row invokes the shared favorite dialog flow",
          string_value("menu_favorite") == "收藏此页面"
          and copy_pos >= 0 and 0 <= copy_pos < favorite_pos < offline_pos
          and "AppSettings.DRAWER_ITEM_FAVORITE" in favorite_block
          and "addCurrentPageToFavorites();" in favorite_block
          and "setOnLongClickListener" not in favorite_block)
    home_call = re.search(
        r"addDrawerItem\(R\.drawable\.ic_menu_home, R\.string\.menu_home,\s*"
        r"null,\s*new Runnable\(\)", setup_body)
    settings_call = re.search(
        r"addDrawerItem\(R\.drawable\.ic_settings, R\.string\.settings_title,\s*"
        r"null,\s*new Runnable\(\)", setup_body)
    check("Home and Settings are registered without a hideable id",
          home_call is not None and settings_call is not None
          and "DRAWER_ITEM" not in (home_call.group(0) if home_call else "")
          and "DRAWER_ITEM" not in (settings_call.group(0) if settings_call else ""))
    add_body = method_body(strip_comments(main_java), "addDrawerItem",
                           "String itemId")
    check("addDrawerItem stores a command descriptor instead of adding a view",
          "drawerCommands.add(new DrawerCommand(" in add_body
          and "hapticEffect" not in add_body
          and "inflate(" not in add_body)
    rebuild_body = method_body(strip_comments(main_java), "rebuildDrawerMenu")
    check("rebuildDrawerMenu filters commands through AppSettings and rebuilds rows",
          "favorites = DrawerFavorites.load(this);" in rebuild_body
          and "AppSettings.isDrawerItemVisible(this, command.itemId)" in rebuild_body
          and "drawerMenu.removeAllViews();" in rebuild_body
          and "drawerRows.clear();" in rebuild_body
          and "favoriteRows.clear();" in rebuild_body
          and "createDrawerRow(command.iconRes, command.titleRes," in rebuild_body
          and "Haptics.play" not in rebuild_body)
    check("favorites separator is added only when the list is non-empty",
          re.search(r"if \(hasFavorites\) \{", rebuild_body) is not None
          and "favoritesSeparator = new View(this);" in rebuild_body
          and "drawerMenu.addView(favoritesSeparator);" in rebuild_body
          and "for (DrawerFavorites.Favorite favorite : favorites)" in rebuild_body
          and "addFavoriteRow(favorite);" in rebuild_body
          and "if (hasFavorites && i == visibleCommands.size() - 1)" in rebuild_body
          and "row.divider.setVisibility(View.GONE);" in rebuild_body)
    create_body = method_body(strip_comments(main_java), "createDrawerRow")
    check("function rows are single-tap actions and do not favorite on long press",
          "Haptics.play(MainActivity.this, Haptics.DRAWER_TAP);" in create_body
          and "hapticEffect" not in main_java
          and "closeDrawer(action);" in create_body
          and "setOnLongClickListener" not in create_body
          and "addCurrentPageToFavorites" not in create_body)
    floating_body = method_body(strip_comments(main_java), "setupFloatingBall")
    check("floating menu button long-press also favorites the current page",
          "menuButton.setOnClickListener" in floating_body
          and "Haptics.play(MainActivity.this, Haptics.DRAWER_OPEN);" in floating_body
          and "openDrawer();" in floating_body
          and "menuButton.setOnLongPressListener(new FloatingBallView.OnLongPressListener()"
          in floating_body
          and "addCurrentPageToFavorites();" in floating_body
          and "drawerOpen || drawerOpening || drawerClosing" in floating_body)
    ball_touch = method_body(strip_comments(ball), "onTouchEvent")
    ball_detach = method_body(strip_comments(ball), "onDetachedFromWindow")
    ball_touch_flat = re.sub(r"\s+", " ", ball_touch)
    check("FloatingBallView long-press timer is separate from click and drag",
          "public interface OnLongPressListener" in ball
          and "public void setOnLongPressListener(OnLongPressListener listener)" in ball
          and "postDelayed(longPressRunnable, "
              "AppSettings.getFavoriteLongPressMs(getContext()));"
          in ball_touch_flat
          and "ViewConfiguration.getLongPressTimeout()" not in ball_touch
          and "if (longPressed || moved || dragging || !isPressed()" in ball
          and "longPressed = true;" in ball
          and "longPressListener.onLongPress(FloatingBallView.this);" in ball
          and "removeCallbacks(longPressRunnable);" in ball_detach
          and ball.count("removeCallbacks(longPressRunnable);") >= 5
          and "if (longPressed) {" in ball_touch
          and "setPressed(false);" in ball_touch
          and "performLongClick" not in ball
          and "setOnLongClickListener" not in ball
          and "performClick();" in ball_touch)
    tone_body = method_body(strip_comments(main_java), "updateDrawerTone")
    check("drawer tone also covers the favorites separator",
          "favoritesSeparator.setBackgroundColor(dividerColor);" in tone_body)
    check("applyAppearance refreshes the drawer menu on return from settings",
          "rebuildDrawerMenu();" in method_body(strip_comments(main_java),
                                                "applyAppearance")
          and "rebuildDrawerMenu();" in setup_body)

    # --- 收藏存储 / 默认项 --------------------------------------------------
    check("default favorite strings match the requested titles and URLs",
          string_value("favorite_default_lhome_title") == "Lhome"
          and string_value("favorite_default_lhome_url")
          == "https://limitless.net.cn/home/index.html"
          and string_value("favorite_default_fault_title") == "故障自助排除"
          and string_value("favorite_default_fault_url")
          == "https://limitless.net.cn/when_fault.html"
          and string_value("favorite_default_tools_title") == "小工具"
          and string_value("favorite_default_tools_url")
          == "https://limitless.net.cn/wyb/")
    defaults_body = method_body(strip_comments(favorites_java), "defaults")
    default_refs = re.findall(r"R\.string\.([a-z0-9_]+)", defaults_body)
    check("defaults() adds the three favorites in the requested order",
          default_refs == [
              "favorite_default_lhome_title", "favorite_default_lhome_url",
              "favorite_default_fault_title", "favorite_default_fault_url",
              "favorite_default_tools_title", "favorite_default_tools_url",
          ])
    load_fav_body = method_body(strip_comments(favorites_java), "load")
    save_fav_body = method_body(strip_comments(favorites_java), "save")
    parse_body = method_body(strip_comments(favorites_java), "parse")
    supported_body = method_body(strip_comments(favorites_java), "isSupportedUrl")
    clean_title_body = method_body(strip_comments(favorites_java), "cleanTitle")
    check("favorites seed defaults only while the key is absent (empty list stays empty)",
          "if (!prefs.contains(AppSettings.KEY_FAVORITES))" in load_fav_body
          and "List<Favorite> defaults = defaults(context);" in load_fav_body
          and "save(context, defaults);" in load_fav_body
          and "return defaults;" in load_fav_body
          and "parse(prefs.getString(AppSettings.KEY_FAVORITES, null))" in load_fav_body)
    check("favorites persist an ordered JSON array with title, url and offline flag",
          "new JSONArray()" in save_fav_body
          and 'item.put(JSON_TITLE, cleanTitle(favorite.title, favorite.url));'
          in save_fav_body
          and "item.put(JSON_URL, favorite.url);" in save_fav_body
          and "if (favorite.offline) {" in save_fav_body
          and "item.put(JSON_OFFLINE, true);" in save_fav_body
          and "array.put(item);" in save_fav_body
          and "putString(AppSettings.KEY_FAVORITES, array.toString())" in save_fav_body
          and "optJSONObject(i)" in parse_body
          and "isSupportedUrl(url)" in parse_body
          and "optBoolean(JSON_OFFLINE, false)" in parse_body
          and "new Favorite(title, url, offline)" in parse_body)
    check("favorites accept only http/https URLs and keep valid titles",
          '"http".equalsIgnoreCase(scheme)' in supported_body
          and '"https".equalsIgnoreCase(scheme)' in supported_body
          and "title.trim()" in clean_title_body
          and "getHost()" in clean_title_body
          and "MAX_TITLE_LENGTH" in clean_title_body
          and 'JSONException' in favorites_java)
    privacy = string_value("privacy_body") or ""
    check("privacy intro says 欢迎使用 limitless APP and asks for both agreements",
          privacy.startswith("欢迎使用 limitless APP。\\n\\n打开网页后，limitless.net.cn")
          and "轻量客户端" not in privacy
          and "第三方 SDK" not in privacy
          and "不接入广告" not in privacy
          and "继续前，请阅读并同意《用户协议》和《隐私协议》。" in privacy)
    check("web navigation gesture explanation uses the initial-page sentence",
          string_value("settings_gesture_web")
          == "<b>网页前进/后退</b>：左滑前进、右滑后退；当在最初页面时，右滑打开左侧菜单。")
    check("favorites rows render underline-free titles with bookmark icon and open on tap",
          (ROOT / "res" / "drawable" / "ic_menu_bookmark.xml").exists()
          and "android:ellipsize=\"end\"" in read(ITEM_LAYOUT)
          and "android:maxLines=\"1\"" in read(ITEM_LAYOUT))
    fav_row_body = method_body(strip_comments(main_java), "addFavoriteRow")
    check("favorite row picks bookmark/offline icon, shared DRAWER_TAP cue, custom touch and close-then-open",
          "R.drawable.ic_menu_bookmark" in fav_row_body
          and "R.drawable.ic_menu_offline" in fav_row_body
          and "favorite.offline" in fav_row_body
          and "Haptics.play(MainActivity.this, Haptics.DRAWER_TAP);" in fav_row_body
          and "closeDrawer(new Runnable()" in fav_row_body
          and "openFavoriteUrl(favorite);" in fav_row_body
          and "handleFavoriteTouch(entry, v, event)" in fav_row_body
          and "setOnTouchListener" in fav_row_body
          and "favorite.title" in fav_row_body)
    open_body = method_body(strip_comments(main_java), "openFavoriteUrl")
    open_offline_body = method_body(strip_comments(main_java), "openOfflineFavorite")
    check("opening a favorite reuses handleUrl for normal entries and local snapshot for offline entries",
          "DrawerFavorites.isSupportedUrl(favorite.url)" in open_body
          and "if (favorite.offline) {" in open_body
          and "openOfflineFavorite(favorite);" in open_body
          and "handleUrl(webView, favorite.url, true)" in open_body
          and "webView.loadUrl(favorite.url);" in open_body
          and "OfflineStore.hasSnapshot(this, favorite.url)" in open_offline_body
          and "OfflineStore.viewUrl(favorite.url)" in open_offline_body
          and "webView.loadUrl(OfflineStore.viewUrl(favorite.url));" in open_offline_body)

    # --- 添加 / 去重 / 重命名 / 移除 ---------------------------------------
    add_fav_body = method_body(strip_comments(main_java), "addCurrentPageToFavorites")
    dialog_add_body = method_body(strip_comments(main_java), "showAddFavoriteDialog")
    check("long-press opens a prefilled editable favorite confirmation dialog",
          "String url = currentUrl();" in add_fav_body
          and "url = url.trim();" in add_fav_body
          and "DrawerFavorites.cleanTitle(currentTitle(), initialUrl)" in add_fav_body
          and "Haptics.play(this, Haptics.SELECT);" in add_fav_body
          and "showAddFavoriteDialog(initialTitle, initialUrl);" in add_fav_body
          and "DrawerFavorites.save" not in add_fav_body)
    check("add favorite dialog prefills editable title and URL, validates and saves on confirm",
          "R.layout.dialog_add_favorite" in dialog_add_body
          and "R.id.favorite_add_title_input" in dialog_add_body
          and "R.id.favorite_add_url_input" in dialog_add_body
          and "titleInput.setText(initialTitle);" in dialog_add_body
          and "urlInput.setText(initialUrl);" in dialog_add_body
          and "setSelection(" in dialog_add_body
          and "R.string.favorite_add_title" in dialog_add_body
          and "R.string.favorite_add_confirm" in dialog_add_body
          and "R.string.favorite_cancel" in dialog_add_body
          and "title.isEmpty()" in dialog_add_body
          and "Haptics.play(MainActivity.this, Haptics.ERROR);" in dialog_add_body
          and "getString(R.string.favorite_title_empty)" in dialog_add_body
          and "!DrawerFavorites.isSupportedUrl(url)" in dialog_add_body
          and "getString(R.string.favorite_url_invalid)" in dialog_add_body
          and "DrawerFavorites.indexOfUrl(current, url) >= 0" in dialog_add_body
          and "getString(R.string.favorite_url_exists)" in dialog_add_body
          and "new DrawerFavorites.Favorite(" in dialog_add_body
          and "DrawerFavorites.cleanTitle(title, url)" in dialog_add_body
          and "DrawerFavorites.save(MainActivity.this, current);" in dialog_add_body
          and "Haptics.play(MainActivity.this, Haptics.FAVORITE_ADD);" in dialog_add_body
          and "rebuildDrawerMenu();" in dialog_add_body
          and "Toast.makeText(MainActivity.this," in dialog_add_body
          and "R.string.favorite_added" in dialog_add_body
          and "alert.dismiss();" in dialog_add_body
          and "SOFT_INPUT_STATE_ALWAYS_VISIBLE" in dialog_add_body
          and ADD_LAYOUT.exists()
          and 'android:id="@+id/favorite_add_title_input"' in read(ADD_LAYOUT)
          and 'android:id="@+id/favorite_add_url_input"' in read(ADD_LAYOUT)
          and 'android:inputType="textUri"' in read(ADD_LAYOUT)
          and 'android:maxLength="80"' in read(ADD_LAYOUT))
    check("favorite action strings cover rename/remove/add/duplicate and defaults",
          string_value("favorite_rename") == "重命名"
          and string_value("favorite_remove") == "移除"
          and string_value("favorite_rename_title") == "重命名收藏"
          and string_value("favorite_rename_confirm") == "保存"
          and string_value("favorite_cancel") == "取消"
          and string_value("favorite_title_hint") == "收藏标题"
          and string_value("favorite_title_empty") == "标题不能为空"
          and string_value("favorite_added") == "已收藏当前页面"
          and string_value("favorite_exists") == "当前页面已在收藏中"
          and string_value("favorite_add_failed") == "当前页面无法收藏"
          and string_value("favorite_removed") == "已移除收藏"
          and string_value("favorite_add_title") == "确认收藏"
          and string_value("favorite_add_confirm") == "添加"
          and string_value("favorite_title_label") == "标题"
          and string_value("favorite_url_label") == "URL"
          and string_value("favorite_url_hint") == "https://"
          and string_value("favorite_url_invalid") == "请输入 http 或 https 开头的链接"
          and string_value("favorite_url_exists") == "该链接已在收藏中")
    menu_body = method_body(strip_comments(main_java), "showFavoriteMenu")
    rename_dialog = method_body(strip_comments(main_java),
                                "showRenameFavoriteDialog")
    rename_body = method_body(strip_comments(main_java), "renameFavorite")
    remove_body = method_body(strip_comments(main_java), "removeFavorite")
    check("stationary long-press opens a PopupMenu with rename and remove",
          "new PopupMenu(this, entry.row.item)" in menu_body
          and "R.string.favorite_rename" in menu_body
          and "R.string.favorite_remove" in menu_body
          and "FAVORITE_MENU_RENAME" in menu_body
          and "FAVORITE_MENU_REMOVE" in menu_body
          and "showRenameFavoriteDialog(url);" in menu_body
          and "removeFavorite(url);" in menu_body)
    check("rename dialog validates a non-empty title, saves, plays SUCCESS and rebuilds",
          "R.layout.dialog_rename_favorite" in rename_dialog
          and "R.id.favorite_rename_input" in rename_dialog
          and "text.isEmpty()" in rename_dialog
          and "Haptics.ERROR" in rename_dialog
          and "setError(getString(R.string.favorite_title_empty))" in rename_dialog
          and "renameFavorite(url, text);" in rename_dialog
          and "withTitle(newTitle)" in rename_body
          and "DrawerFavorites.save(this, current);" in rename_body
          and "Haptics.play(this, Haptics.SUCCESS);" in rename_body
          and "rebuildDrawerMenu();" in rename_body
          and (ROOT / "res" / "layout" / "dialog_rename_favorite.xml").exists()
          and 'android:maxLength="80"' in read(RENAME_LAYOUT)
          and 'android:id="@+id/favorite_rename_input"' in read(RENAME_LAYOUT))
    check("remove saves the shortened list, deletes offline snapshot, plays FAVORITE_REMOVE and rebuilds",
          "DrawerFavorites.load(this)" in remove_body
          and "current.remove(index);" in remove_body
          and "DrawerFavorites.save(this, current);" in remove_body
          and "if (removed.offline) {" in remove_body
          and "OfflineStore.deleteSnapshot(this, removed.url);" in remove_body
          and "Haptics.play(this, Haptics.FAVORITE_REMOVE);" in remove_body
          and "rebuildDrawerMenu();" in remove_body)

    # --- 长按拖动排序 -------------------------------------------------------
    touch_body = method_body(strip_comments(main_java), "handleFavoriteTouch")
    begin_body = method_body(strip_comments(main_java), "beginFavoriteDrag")
    update_body = method_body(strip_comments(main_java), "updateFavoriteDrag")
    offsets_body = method_body(strip_comments(main_java), "applyFavoriteDragOffsets")
    drop_index_body = method_body(strip_comments(main_java),
                                  "computeFavoriteDropIndex")
    finish_body = method_body(strip_comments(main_java), "finishFavoriteDrag")
    cancel_body = method_body(strip_comments(main_java), "cancelFavoriteInteraction")
    check("favorite touches use a custom long-press timer and slop cancellation",
          "ViewConfiguration.getLongPressTimeout()" in touch_body
          and "mainHandler.postDelayed(favoriteLongPressRunnable" in touch_body
          and "getScaledTouchSlop()" in touch_body
          and "favoritePressMoved = true;" in touch_body
          and "cancelFavoriteLongPress();" in touch_body
          and "view.performClick();" in touch_body
          and "ACTION_CANCEL" in touch_body
          and "favoriteDragRow == entry" in touch_body
          and "ACTION_UP" in touch_body)
    check("drag start lifts the row, blocks parent scrolling and plays DRAG_START",
          "favoriteDragStartIndex = favoriteRows.indexOf(entry);" in begin_body
          and "favoriteDragTargetIndex = favoriteDragStartIndex;" in begin_body
          and "favoriteDragStartScrollY" in begin_body
          and "requestDisallowInterceptTouchEvent(true)" in begin_body
          and "setScaleX(FAVORITE_DRAG_SCALE)" in begin_body
          and "setAlpha(FAVORITE_DRAG_ALPHA)" in begin_body
          and "Haptics.play(this, Haptics.DRAG_START);" in begin_body)
    check("dragging translates the row, shifts a gap and ticks on target changes",
          "view.setTranslationY(deltaY + scrollDelta);" in update_body
          and "autoScrollFavoriteDrag(rawY);" in update_body
          and "computeFavoriteDropIndex(entry, rawY)" in update_body
          and "applyFavoriteDragOffsets();" in update_body
          and "Haptics.play(this, Haptics.REORDER_TICK);" in update_body
          and "target > draggedIndex && i > draggedIndex && i <= target" in offsets_body
          and "offset = -shift;" in offsets_body
          and "target < draggedIndex && i >= target && i < draggedIndex"
          in offsets_body
          and "offset = shift;" in offsets_body
          and "row.row.item.getTop()" in drop_index_body
          and "drawerMenu.getLocationOnScreen(menuLocation);" in drop_index_body)
    check("release without movement opens the menu; drag drop persists and plays SNAP",
          "if (!moved) {" in finish_body
          and "showFavoriteMenu(entry);" in finish_body
          and "Haptics.play(this, Haptics.SNAP);" in finish_body
          and "moveListItem(favorites, from, to);" in finish_body
          and "moveListItem(favoriteRows, from, to);" in finish_body
          and "DrawerFavorites.save(this, favorites);" in finish_body
          and "rebuildDrawerMenu();" in finish_body
          and "if (!commit) {" in finish_body
          and "resetFavoriteDragVisual(view);" in finish_body
          and "resetFavoriteDragOffsets();" in finish_body)
    check("cancel and onPause cleanly release drag state",
          "cancelFavoriteInteraction();" in method_body(
              strip_comments(main_java), "onPause")
          and "cancelFavoriteInteraction();" in method_body(
              strip_comments(main_java), "closeDrawer", "Runnable after")
          and "resetFavoriteDragVisual(favoriteDragRow.row.item);" in cancel_body
          and "resetFavoriteDragOffsets();" in cancel_body
          and "favoritePressRow.row.item.setPressed(false);" in cancel_body)
    check("auto-scroll stays inside the drawer scroll viewport",
          "drawerScroll.getLocationOnScreen(location);" in method_body(
              strip_comments(main_java), "autoScrollFavoriteDrag")
          and "drawerScroll.scrollBy(0, dy);" in method_body(
              strip_comments(main_java), "autoScrollFavoriteDrag"))

    # --- 触感 ---------------------------------------------------------------
    check("Haptics defines the three new semantic effects",
          "FAVORITE_ADD = 20;" in haptics
          and "FAVORITE_REMOVE = 21;" in haptics
          and "REORDER_TICK = 22;" in haptics
          and all(("E_%s = {" % name) in haptics
                  for name in ("FAVORITE_ADD", "FAVORITE_REMOVE", "REORDER_TICK")))
    spec_body = method_body(strip_comments(haptics), "spec")
    preferred_body = method_body(strip_comments(haptics),
                                 "preferredNativeFeedback")
    fallback_body = method_body(strip_comments(haptics),
                                "fallbackNativeFeedback")
    check("new effects have spec cases, native maps and fallbacks",
          all(("case %s: return E_%s;" % (name, name)) in spec_body
              for name in ("FAVORITE_ADD", "FAVORITE_REMOVE", "REORDER_TICK"))
          and "case FAVORITE_ADD:" in preferred_body
          and "HapticFeedbackConstants.CONFIRM" in preferred_body
          and "HapticFeedbackConstants.TOGGLE_OFF" in preferred_body
          and "HapticFeedbackConstants.SEGMENT_TICK" in preferred_body
          and "case REORDER_TICK:" in preferred_body
          and "case FAVORITE_REMOVE:" in fallback_body
          and "case REORDER_TICK:" in fallback_body)
    main_java_for_logo = read(MAIN)
    logo_click_body = method_body(strip_comments(main_java_for_logo),
                                  "registerDrawerLogoClick")
    logo_spin_body = method_body(strip_comments(main_java_for_logo),
                                 "startDrawerLogoSpin")
    predefined_body = method_body(strip_comments(haptics),
                                  "predefinedForEffect")
    logo_rows = re.findall(
        r"step\(P_[A-Z_]+, ([0-9.]+)f, \d+, \d+, (\d+)\)",
        "\n".join(re.findall(r"E_LOGO_(?:TAP|SPIN)\s*=\s*\{.*?\};",
                             haptics, re.S)))
    check("logo taps/spin use LOGO_TAP/LOGO_SPIN at full scale",
          "LOGO_TAP = 23;" in haptics
          and "LOGO_SPIN = 24;" in haptics
          and "case LOGO_TAP: return E_LOGO_TAP;" in spec_body
          and "case LOGO_SPIN: return E_LOGO_SPIN;" in spec_body
          and "Haptics.play(this, Haptics.LOGO_TAP);" in logo_click_body
          and "Haptics.play(this, Haptics.LOGO_SPIN);" in logo_spin_body
          and logo_spin_body.find("animator.start();")
          < logo_spin_body.find("Haptics.LOGO_SPIN")
          and len(logo_rows) >= 2
          and all(float(scale) == 1.0 and int(amplitude) == 255
                  for scale, amplitude in logo_rows))
    check("logo effects skip only preferred native and keep native/predefined fallbacks",
          all(("case %s:" % name) not in preferred_body
              and ("case %s:" % name) in fallback_body
              and ("case %s:" % name) in predefined_body
              and ("case %s: return E_%s;" % (name, name)) in spec_body
              for name in ("LOGO_TAP", "LOGO_SPIN")))
    drawer_spec_match = re.search(
        r"E_DRAWER_TAP\s*=\s*\{(.*?)\};", haptics, re.S)
    drawer_rows = re.findall(
        r"step\(P_[A-Z_]+, ([0-9.]+)f, \d+, \d+, (\d+)\)",
        drawer_spec_match.group(1) if drawer_spec_match else "")
    check("all sidebar rows share one full-scale DRAWER_TAP at the tier max",
          "DRAWER_TAP = 25;" in haptics
          and "case DRAWER_TAP: return E_DRAWER_TAP;" in spec_body
          and "case DRAWER_TAP:" not in preferred_body
          and len(drawer_rows) >= 1
          and all(float(scale) == 1.0 and int(amplitude) == 255
                  for scale, amplitude in drawer_rows)
          and "Haptics.play(MainActivity.this, Haptics.DRAWER_TAP);" in create_body
          and "Haptics.play(MainActivity.this, Haptics.DRAWER_TAP);" in fav_row_body
          and "hapticEffect" not in main_java)
    check("DRAWER_TAP keeps native/predefined fallbacks ahead of the waveform",
          "case DRAWER_TAP:" in fallback_body
          and "HapticFeedbackConstants.CONFIRM" in fallback_body
          and "HapticFeedbackConstants.CONTEXT_CLICK" in fallback_body
          and "NATIVE_CONFIRM_API" in fallback_body
          and "case DRAWER_TAP:" in predefined_body
          and "PREDEFINED_HEAVY_CLICK" in predefined_body)
    if ANDROID_JAR.exists() and shutil.which("javap"):
        out = subprocess.check_output(
            ["javap", "-constants", "-classpath", str(ANDROID_JAR),
             "android.view.HapticFeedbackConstants"],
            stderr=subprocess.STDOUT).decode("utf-8", "replace")
        consts = dict((m.group(1), int(m.group(2))) for m in
                      re.finditer(r"public static final int ([A-Z_]+) = (-?\d+);", out))
        check("new native constants match the compile SDK",
              consts.get("CONFIRM") == 16 and consts.get("TOGGLE_OFF") == 22
              and consts.get("SEGMENT_TICK") == 26)
    else:
        check("new native constants match the compile SDK", False,
              "android.jar or javap missing")

    # --- 构建产物 -----------------------------------------------------------
    compiled = CLASSES / "cn" / "net" / "limitless"
    check("new classes compiled",
          (compiled / "DrawerFavorites.class").exists()
          and (compiled / "DrawerFavorites$Favorite.class").exists()
          and (compiled / "MainActivity$DrawerCommand.class").exists()
          and (compiled / "MainActivity$FavoriteRow.class").exists()
          and (compiled / "FloatingBallView$OnLongPressListener.class").exists())
    if shutil.which("javap") and (compiled / "MainActivity.class").exists():
        methods = subprocess.check_output(
            ["javap", "-p", "-classpath", str(CLASSES),
             "cn.net.limitless.MainActivity"],
            stderr=subprocess.STDOUT).decode("utf-8", "replace")
        check("compiled MainActivity exposes the drawer rebuild and favorite handlers",
              all((" %s(" % name) in methods for name in (
                  "rebuildDrawerMenu",
                  "addFavoriteRow",
                  "handleFavoriteTouch",
                  "beginFavoriteDrag",
                  "updateFavoriteDrag",
                  "finishFavoriteDrag",
                  "showFavoriteMenu",
                  "showRenameFavoriteDialog",
                  "showAddFavoriteDialog",
                  "renameFavorite",
                  "removeFavorite",
                  "addCurrentPageToFavorites",
                  "openFavoriteUrl",
              )))
    else:
        check("compiled MainActivity exposes the drawer rebuild and favorite handlers",
              False, "build/classes or javap missing; run ./build.sh first")
    apk = current_apk(ROOT, version_name or "")
    check("release APK and bookmark/rename resources are present",
          version_name is not None
          and apk.exists()
          and BOOKMARK.exists()
          and RENAME_LAYOUT.exists()
          and ADD_LAYOUT.exists())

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
