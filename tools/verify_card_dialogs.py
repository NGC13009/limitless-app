#!/usr/bin/env python3
"""校验 Limitless 卡片风格弹窗与侧栏收藏入口的样式约束。

覆盖：
  * 弹窗卡片背景 `bg_dialog`：14dp 圆角、#FFFFFF 填充、1dp ink 描边（对齐设置页卡片样式说明）；
  * 所有应用弹窗统一走 `LimitlessDialog`，不再使用原生 `AlertDialog`；正文可滚动且有最大高度，
    富文本正文自动应用 `LinkMovementMethod`，底部为深色实心圆角按钮（#1E1E1E 底、#EFEFEF 字）；
  * 首次启动隐私弹窗同步使用 `bg_dialog` 卡片背景，更新/收藏/离线缓存对话框布局不再自带宽边距；
  * 侧栏“收藏此页面”入口与悬浮按钮长按共用预填确认对话框。

构建完成后在项目根目录运行：
    python3 tools/verify_card_dialogs.py
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src" / "cn" / "net" / "limitless"
RES = ROOT / "res"
LAYOUT = RES / "layout"
DRAWABLE = RES / "drawable"
VALUES = RES / "values"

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
    text = read(VALUES / "strings.xml")
    match = re.search(r'<string name="%s">(.*?)</string>' % re.escape(name),
                      text, re.S)
    return match.group(1) if match else None


def main():
    bg_dialog = read(DRAWABLE / "bg_dialog.xml")
    bg_button_dark = read(DRAWABLE / "bg_button_dark.xml")
    dialog_card = read(LAYOUT / "dialog_card.xml")
    styles = read(VALUES / "styles.xml")
    colors = read(VALUES / "colors.xml")
    about_java = read(SRC / "AboutDialog.java")
    update_dialog = read(SRC / "UpdateDialog.java")
    update_manager = read(SRC / "UpdateManager.java")
    settings_java = read(SRC / "SettingsActivity.java")
    main_java = read(SRC / "MainActivity.java")
    dialog_java = read(SRC / "LimitlessDialog.java")
    max_scroll_java = read(SRC / "MaxHeightScrollView.java")
    privacy_layout = read(LAYOUT / "dialog_privacy.xml")
    update_layout = read(LAYOUT / "dialog_update.xml")

    # --- 卡片背景与按钮 ---------------------------------------------------
    check("dialog background matches the Limitless card style (14dp, card_bg, 1dp ink)",
          not (DRAWABLE / "dialog_bg.xml").exists()
          and 'name="dialog_bg"' not in colors
          and '<corners android:radius="14dp" />' in bg_dialog
          and 'android:color="@color/card_bg"' in bg_dialog
          and 'android:width="1dp"' in bg_dialog
          and 'android:color="@color/ink"' in bg_dialog)
    dark_style_start = styles.find('<style name="Limitless.Button.Dark"')
    dark_style_end = styles.find('</style>', dark_style_start)
    dark_style = styles[dark_style_start:dark_style_end]
    check("dialog buttons reuse the dark filled style with #1E1E1E background and #EFEFEF text",
          'android:color="@color/button_dark_bg"' in bg_button_dark
          and 'android:color="@color/button_dark_border"' in bg_button_dark
          and 'android:radius="14dp"' in bg_button_dark
          and 'name="button_dark_bg">#1E1E1E<' in colors
          and 'name="button_dark_text">#EFEFEF<' in colors
          and not (DRAWABLE / "bg_dialog_button.xml").exists()
          and dark_style_start >= 0
          and 'android:background">@drawable/bg_button_dark' in dark_style
          and 'android:textColor">@color/button_dark_text' in dark_style
          and '<style name="Limitless.DialogButton" parent="Limitless.Button.Dark">' in styles
          and 'android:minHeight">44dp' in styles)
    check("dialog button row keeps 10dp gaps and stacks three actions vertically",
          "BUTTON_GAP_DP = 10" in dialog_java
          and "visibleCount > 2" in dialog_java
          and "LinearLayout.VERTICAL" in dialog_java
          and "setMarginStart(first ? 0 : gap)" in dialog_java
          and "params.topMargin = first ? 0 : gap" in dialog_java
          and 'android:layout_marginTop="16dp"' in dialog_card
          and 'android:paddingBottom="20dp"' in dialog_card)
    check("first-launch privacy dialog uses the shared card background",
          'android:background="@drawable/bg_dialog"' in privacy_layout)

    # --- 通用弹窗组件 -----------------------------------------------------
    check("dialog_card layout provides title, capped scroll body and flat button row",
          'android:background="@drawable/bg_dialog"' in dialog_card
          and 'android:id="@+id/dialog_card_title"' in dialog_card
          and 'cn.net.limitless.MaxHeightScrollView' in dialog_card
          and 'android:id="@+id/dialog_card_message"' in dialog_card
          and 'android:id="@+id/dialog_card_content"' in dialog_card
          and 'android:id="@+id/dialog_card_buttons"' in dialog_card
          and all(('android:id="@+id/dialog_card_%s"' % button) in dialog_card
                  for button in ("neutral", "negative", "positive"))
          and dialog_card.count('@style/Limitless.DialogButton') == 3)
    check("MaxHeightScrollView caps tall bodies without forcing short ones to fill",
          "extends ScrollView" in max_scroll_java
          and "MeasureSpec.AT_MOST" in max_scroll_java
          and "setMaxHeight" in max_scroll_java)
    check("LimitlessDialog presents a transparent card window with dim and width rules",
          "ColorDrawable(Color.TRANSPARENT)" in dialog_java
          and "FLAG_DIM_BEHIND" in dialog_java
          and "WINDOW_WIDTH_RATIO = 0.92f" in dialog_java
          and "MAX_BODY_HEIGHT_RATIO = 0.62f" in dialog_java
          and "window.setLayout(" in dialog_java
          and "R.layout.dialog_card" in dialog_java)
    check("LimitlessDialog handles spanned body links and auto-dismissing buttons",
          "message instanceof Spanned" in dialog_java
          and "setMovementMethod(LinkMovementMethod.getInstance())" in dialog_java
          and "setHighlightColor(Color.TRANSPARENT)" in dialog_java
          and "if (listener != null)" in dialog_java
          and "dialog.dismiss();" in dialog_java
          and "setCanceledOnTouchOutside" in dialog_java)

    # --- 全应用迁移：不再使用原生 AlertDialog ------------------------------
    java_sources = {path.name: read(path) for path in SRC.glob("*.java")}
    alert_users = []
    for name, text in java_sources.items():
        clean = strip_comments(text)
        if "android.app.AlertDialog" in clean or "AlertDialog" in clean:
            alert_users.append(name)
    check("no source file uses native AlertDialog outside comments",
          not alert_users, "users=%s" % alert_users)
    check("About dialogs, update dialog, update permission, settings confirms and filing use LimitlessDialog",
          about_java.count("new LimitlessDialog.Builder(activity)") >= 3
          and "new LimitlessDialog.Builder(activity)" in update_dialog
          and "new LimitlessDialog.Builder(activity)" in update_manager
          and settings_java.count("new LimitlessDialog.Builder(this)") >= 3
          and "R.layout.dialog_update" in update_dialog
          and "R.id.update_progress" in update_dialog)
    main_clean = strip_comments(main_java)
    menu_body = method_body(main_clean, "setupDrawer")
    add_body = method_body(main_clean, "showAddFavoriteDialog")
    rename_body = method_body(main_clean, "showRenameFavoriteDialog")
    offline_body = method_body(main_clean, "startOfflineCapture")
    check("MainActivity add/rename/offline dialogs use LimitlessDialog",
          "R.layout.dialog_add_favorite" in add_body
          and "new LimitlessDialog.Builder(this)" in add_body
          and "R.layout.dialog_rename_favorite" in rename_body
          and "new LimitlessDialog.Builder(this)" in rename_body
          and "R.layout.dialog_offline_cache" in offline_body
          and "new LimitlessDialog.Builder(this)" in offline_body
          and "offline_cache_cancel" not in read(LAYOUT / "dialog_offline_cache.xml"))
    check("sidebar exposes 收藏此页面 wired to the shared favorite dialog",
          string_value("menu_favorite") == "收藏此页面"
          and "R.string.menu_favorite" in menu_body
          and "AppSettings.DRAWER_ITEM_FAVORITE" in menu_body
          and "addCurrentPageToFavorites();" in menu_body
          and "收藏此页面" in (string_value("settings_drawer_items_note") or ""))

    # --- 自定义内容布局不再重复自带 24dp 卡片内边距 --------------------------
    check("dialog content layouts let the card supply horizontal padding",
          all(('paddingStart="24dp"' not in read(LAYOUT / name))
              for name in (
                  "dialog_update.xml",
                  "dialog_add_favorite.xml",
                  "dialog_rename_favorite.xml",
                  "dialog_offline_cache.xml",
              ))
          and "<ScrollView" not in update_layout
          and "@string/update_download_link" in update_layout)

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
