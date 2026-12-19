#!/usr/bin/env python3
"""校验自动更新功能的回归检查。

覆盖：
  * 发布版本文件（v10.0 / test.apk / 更新说明）的解析与按数字段比较版本，使用 tools/UpdateInfoTest.java 在宿主机上执行；
  * 启动时自动检查（在隐私确认/开屏之后）、自动更新开关、忽略版本、手动检查与失败提示；
  * 版本对话框：当前版本/最新版本、可复制的下载链接、可选更新说明，以及更新/忽略/关闭操作；
  * 在后台下载到应用私有缓存并显示进度，通过非导出只读的 UpdateApkProvider 安装，以及 Android 8+ 上“安装未知应用”权限的往返流程；
  * 设置页开关的确认流程（未二次确认前绝不能关闭）与手动检查按钮；
  * 清单权限/provider、编译产物与发布 APK。

构建完成后在项目根目录运行：
    python3 tools/verify_update.py
"""

import re
import shutil
import subprocess
import sys
from pathlib import Path

from verify_common import badging_matches_version, current_apk, read_version

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src" / "cn" / "net" / "limitless"
MAIN = SRC / "MainActivity.java"
SETTINGS = SRC / "SettingsActivity.java"
APP_SETTINGS = SRC / "AppSettings.java"
UPDATE_INFO = SRC / "UpdateInfo.java"
UPDATE_MANAGER = SRC / "UpdateManager.java"
UPDATE_DIALOG = SRC / "UpdateDialog.java"
UPDATE_PROVIDER = SRC / "UpdateApkProvider.java"
UPDATE_INFO_TEST = ROOT / "tools" / "UpdateInfoTest.java"
MANIFEST = ROOT / "AndroidManifest.xml"
STRINGS = ROOT / "res" / "values" / "strings.xml"
SETTINGS_LAYOUT = ROOT / "res" / "layout" / "activity_settings.xml"
UPDATE_LAYOUT = ROOT / "res" / "layout" / "dialog_update.xml"
CLASSES = ROOT / "build" / "classes"

CHECKS = []


def check(name, condition, detail=""):
    CHECKS.append((name, bool(condition), detail))


def read(path):
    return path.read_text(encoding="utf-8")


def strip_comments(text):
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    return re.sub(r"//[^\n]*", "", text)


def squeeze(text):
    return re.sub(r"\s+", " ", strip_comments(text))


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
    update_info = read(UPDATE_INFO)
    update_manager = read(UPDATE_MANAGER)
    update_dialog = read(UPDATE_DIALOG)
    provider = read(UPDATE_PROVIDER)
    manifest = read(MANIFEST)
    version_code, version_name = read_version(ROOT)
    settings_layout = read(SETTINGS_LAYOUT)
    update_layout = read(UPDATE_LAYOUT)

    # --- 版本 / 清单 ------------------------------------------------------
    check("version.properties defines numeric VERSION_CODE and VERSION_NAME",
          version_code is not None and version_name is not None,
          "code=%r name=%r" % (version_code, version_name))
    check("manifest adds REQUEST_INSTALL_PACKAGES and keeps three permissions",
          'android:name="android.permission.INTERNET"' in manifest
          and 'android:name="android.permission.VIBRATE"' in manifest
          and 'android:name="android.permission.REQUEST_INSTALL_PACKAGES"'
          in manifest
          and len(re.findall(r"<uses-permission\b", manifest)) == 3)
    provider_block = re.search(r"<provider\b.*?/>", manifest, re.S)
    check("manifest registers the non-exported, grant-only update provider",
          provider_block is not None
          and 'android:name=".UpdateApkProvider"' in provider_block.group(0)
          and 'android:authorities="cn.net.limitless.updates"'
          in provider_block.group(0)
          and 'android:exported="false"' in provider_block.group(0)
          and 'android:grantUriPermissions="true"' in provider_block.group(0))

    # --- 版本文件解析器 ---------------------------------------------------
    check("UpdateInfo uses the requested version file and APK base URL",
          '"https://limitless.net.cn/forDown/LAPP/version"' in update_info
          and '"https://limitless.net.cn/forDown/LAPP/"' in update_info)
    info_flat = squeeze(update_info)
    check("UpdateInfo reads line 1 version, line 2 APK name and remaining notes",
          "lines.length < 2" in info_flat
          and "normalizeVersion(lines[0])" in info_flat
          and "apkName = lines[1].trim()" in info_flat
          and "for (int i = 2; i < lines.length; i++)" in info_flat
          and "this.apkUrl = APK_BASE_URL + apkName" in info_flat
          and "\"\\uFEFF\"" in info_flat)
    check("version comparison is numeric and handles the v prefix",
          "compareVersions(String latest, String current)" in info_flat
          and "startsWith(\"v\")" in info_flat
          and "VERSION_PATTERN" in info_flat
          and "compareNumber(leftPart, rightPart)" in info_flat
          and "stripLeadingZeros" in info_flat)

    out_dir = ROOT / "scratch" / "verify_update"
    shutil.rmtree(out_dir, ignore_errors=True)
    out_dir.mkdir(parents=True, exist_ok=True)
    compiled = subprocess.run(
        ["javac", "-encoding", "UTF-8", "-d", str(out_dir),
         str(UPDATE_INFO), str(UPDATE_INFO_TEST)],
        cwd=str(ROOT), capture_output=True, text=True)
    test_output = ""
    if compiled.returncode == 0:
        result = subprocess.run(
            ["java", "-cp", str(out_dir), "cn.net.limitless.UpdateInfoTest"],
            cwd=str(ROOT), capture_output=True, text=True)
        test_output = result.stdout + result.stderr
        check("UpdateInfo host tests pass (parser / numeric comparison / notes)",
              result.returncode == 0 and "ALL PASS" in result.stdout,
              test_output[-400:])
    else:
        check("UpdateInfo host tests pass (parser / numeric comparison / notes)",
              False, compiled.stderr[-400:])

    # --- 设置键 -----------------------------------------------------------
    check("AppSettings stores the auto-update switch and ignored version",
          'KEY_AUTO_UPDATE = "auto_update_enabled"' in app_settings
          and 'KEY_IGNORED_UPDATE_VERSION = "update_ignored_version"'
          in app_settings
          and "DEFAULT_AUTO_UPDATE = true" in app_settings
          and "isAutoUpdateEnabled(Context context)" in app_settings
          and "setAutoUpdateEnabled(Context context, boolean enabled)"
          in app_settings
          and "getIgnoredUpdateVersion(Context context)" in app_settings
          and "setIgnoredUpdateVersion(Context context, String version)"
          in app_settings)
    auto_get = method_body(strip_comments(app_settings),
                           "isAutoUpdateEnabled")
    auto_set = method_body(strip_comments(app_settings),
                           "setAutoUpdateEnabled")
    check("auto-update defaults on and writes immediately",
          "getBoolean(KEY_AUTO_UPDATE, DEFAULT_AUTO_UPDATE)" in auto_get
          and "putBoolean(KEY_AUTO_UPDATE, enabled)" in auto_set)

    # --- 检查 / 下载 / 安装 -----------------------------------------------
    manager_flat = squeeze(update_manager)
    check("UpdateManager checks the file in UTF-8 on a background thread",
          "new URL(UpdateInfo.VERSION_URL)" in manager_flat
          and "HttpURLConnection" in manager_flat
          and "StandardCharsets.UTF_8" in manager_flat
          and "setConnectTimeout(CONNECT_TIMEOUT_MS)" in manager_flat
          and "setReadTimeout(READ_TIMEOUT_MS)" in manager_flat
          and "Executors.newSingleThreadExecutor" in manager_flat
          and "new Handler(Looper.getMainLooper())" in manager_flat
          and "WORKER.execute" in manager_flat
          and "MAIN.post" in manager_flat)
    check_body = squeeze(method_body(strip_comments(update_manager),
                                     "checkForUpdate"))
    check("automatic checks obey the switch; manual checks bypass it/ignore",
          "static void checkForUpdate(final Activity activity, final boolean manual)"
          in manager_flat
          and "if (!manual && !AppSettings.isAutoUpdateEnabled(activity))"
          in check_body
          and "UpdateInfo.compareVersions(result.version, currentVersion) > 0"
          in check_body
          and "if (manual || !result.version.equals(ignored))" in check_body
          and "R.string.update_up_to_date" in check_body
          and "R.string.update_check_failed" in check_body
          and "AppInfo.versionName(app)" in check_body)
    download_body = squeeze(method_body(strip_comments(update_manager),
                                        "downloadApk"))
    check("download writes a partial file, handles progress and renames atomically",
          "new URL(info.apkUrl)" in download_body
          and "UpdateApkProvider.apkFile(app)" in download_body
          and 'target.getName() + ".part"' in download_body
          and "FileOutputStream(temp)" in download_body
          and "connection.getContentLengthLong()" in download_body
          and "incomplete download" in download_body
          and "temp.renameTo(target)" in download_body
          and "R.string.update_download_failed" in download_body
          and "callback.onProgress" in manager_flat
          and "callback.onFinished(apk, finalError)" in download_body)
    install_body = squeeze(method_body(strip_comments(update_manager),
                                       "installApk"))
    resume_body = squeeze(method_body(strip_comments(update_manager),
                                      "resumePendingInstall"))
    check("install uses the content URI, APK MIME and read grant",
          "UpdateApkProvider.contentUri()" in manager_flat
          and "UpdateApkProvider.MIME_TYPE" in manager_flat
          and "FLAG_GRANT_READ_URI_PERMISSION" in manager_flat
          and "Intent.ACTION_VIEW" in manager_flat)
    check("Android 8+ unknown-apps permission is requested then resumed",
          "Build.VERSION.SDK_INT >= 26" in install_body
          and "canRequestPackageInstalls()" in install_body
          and "ACTION_MANAGE_UNKNOWN_APP_SOURCES" in manager_flat
          and "waitingForInstallPermission" in manager_flat
          and "resumePendingInstall(Activity activity)" in manager_flat
          and "R.string.update_install_denied" in resume_body
          and "R.string.update_install_permission_message" in manager_flat)
    all_java = "\n".join(read(path) for path in SRC.glob("*.java"))
    check("no file:// URI is exposed across apps",
          re.search(r"Uri\.fromFile|file://", strip_comments(all_java))
          is None)

    # --- 提供器 -----------------------------------------------------------
    provider_flat = squeeze(provider)
    check("UpdateApkProvider serves only the cached APK read-only",
          "extends ContentProvider" in provider_flat
          and 'AUTHORITY = "cn.net.limitless.updates"' in provider_flat
          and 'MIME_TYPE = "application/vnd.android.package-archive"'
          in provider_flat
          and "new File(new File(context.getCacheDir(), UPDATE_DIR), APK_NAME)"
          in provider_flat
          and 'if (!"r".equals(mode))' in provider_flat
          and "ParcelFileDescriptor.MODE_READ_ONLY" in provider_flat
          and "OpenableColumns.DISPLAY_NAME" in provider_flat
          and "OpenableColumns.SIZE" in provider_flat
          and "return null;" in provider_flat
          and "return 0;" in provider_flat)

    # --- 更新对话框 -------------------------------------------------------
    dialog_flat = squeeze(update_dialog)
    check("dialog shows current / latest versions, URL, optional notes",
          "R.string.update_current_version" in dialog_flat
          and "AppInfo.versionName(activity)" in dialog_flat
          and "R.string.update_latest_version" in dialog_flat
          and "info.apkUrl" in dialog_flat
          and "info.notes == null || info.notes.isEmpty()" in dialog_flat
          and "setVisibility(View.GONE)" in dialog_flat
          and "R.id.update_notes_label" in dialog_flat
          and "R.id.update_notes" in dialog_flat
          and "R.layout.dialog_update" in dialog_flat)
    check("download URL click copies the URL and confirms with a toast",
          "ClipData.newPlainText" in dialog_flat
          and "clipboard.setPrimaryClip" in dialog_flat
          and "R.string.update_url_copied" in dialog_flat
          and "setPaintFlags" in dialog_flat)
    check("dialog has the requested update / ignore / close buttons",
          string_value("update_button_update") == "更新"
          and string_value("update_button_ignore") == "忽略这次更新"
          and string_value("update_button_close") == "关闭"
          and "setPositiveButton(R.string.update_button_update"
          in dialog_flat
          and "setNeutralButton(R.string.update_button_ignore"
          in dialog_flat
          and "setNegativeButton(R.string.update_button_close"
          in dialog_flat)
    check("ignore persists this version; close only dismisses",
          "AppSettings.setIgnoredUpdateVersion(activity, info.version)"
          in dialog_flat
          and "R.string.update_ignored" in dialog_flat
          and 'closeButton.setOnClickListener' in dialog_flat)
    check("update downloads with progress then attempts installation",
          "UpdateManager.downloadApk(activity, info" in dialog_flat
          and "updateButton.setEnabled(false)" in dialog_flat
          and "progress.setVisibility(View.VISIBLE)" in dialog_flat
          and "UpdateManager.installApk(activity, apk)" in dialog_flat
          and "R.string.update_download_failed" in dialog_flat
          and "R.string.update_downloading_percent" in dialog_flat)
    check("dialog layout exposes versions, copyable URL, notes and progress",
          all(('android:id="@+id/%s"' % view_id) in update_layout
              for view_id in (
                  "update_current_version", "update_latest_version",
                  "update_download_url", "update_notes_label", "update_notes",
                  "update_progress", "update_status"))
          and 'android:clickable="true"' in update_layout
          and '@string/update_download_link' in update_layout
          and '@string/update_notes_title' in update_layout)

    # --- 主界面接线 -------------------------------------------------------
    load_body = squeeze(method_body(strip_comments(main_java),
                                    "loadInitialPage"))
    resume_main = squeeze(method_body(strip_comments(main_java), "onResume"))
    check("launch-time check runs in loadInitialPage (after privacy/splash)",
          "UpdateManager.checkForUpdate(this, false)" in load_body
          and main_java.count("UpdateManager.checkForUpdate") == 1
          and "loadInitialPage();" in strip_comments(main_java))
    check("main screen resumes an install after the permission screen",
          "UpdateManager.resumePendingInstall(this)" in resume_main)

    # --- 设置页 -----------------------------------------------------------
    check("settings layout adds the update section, switch and manual button",
          '@string/settings_section_update' in settings_layout
          and 'android:id="@+id/auto_update_switch"' in settings_layout
          and 'android:id="@+id/settings_check_update"' in settings_layout
          and '@string/settings_auto_update' in settings_layout
          and '@string/settings_check_update' in settings_layout)
    settings_load = squeeze(method_body(strip_comments(settings_java),
                                        "loadValues"))
    settings_bind = squeeze(method_body(strip_comments(settings_java),
                                        "bindValueListeners"))
    confirm_body = squeeze(method_body(strip_comments(settings_java),
                                       "confirmDisableAutoUpdate"))
    settings_resume = squeeze(method_body(strip_comments(settings_java),
                                          "onResume"))
    check("auto-update switch loads before its listener",
          "autoUpdateSwitch = findViewById(R.id.auto_update_switch);"
          in squeeze(settings_java)
          and "autoUpdateSwitch.setChecked(AppSettings.isAutoUpdateEnabled(this));"
          in settings_load
          and "autoUpdateSwitch.setOnCheckedChangeListener" in settings_bind)
    check("turning auto-update off requires a confirmation and reverts the switch",
          "autoUpdateListenerSuppressed = true" in settings_bind
          and "buttonView.setChecked(true)" in settings_bind
          and "confirmDisableAutoUpdate();" in settings_bind
          and re.search(r"AppSettings\.setAutoUpdateEnabled\(\s*"
                        r"SettingsActivity\.this, false\)", confirm_body)
          is not None
          and "autoUpdateSwitch.setChecked(false)" in confirm_body
          and "Haptics.TOGGLE_OFF" in confirm_body
          and "Haptics.TOGGLE_ON" in settings_bind)
    off_message = string_value("settings_auto_update_off_message") or ""
    check("confirmation warns and reminds the user to turn it back on",
          string_value("settings_auto_update_off_title") == "关闭自动更新"
          and "不再自动检查更新" in off_message
          and "记得在设置中重新打开自动更新开关" in off_message
          and "检查更新" in off_message
          and string_value("settings_auto_update_off_confirm") == "关闭自动更新")
    check("manual check button calls the manual update check",
          "UpdateManager.checkForUpdate(SettingsActivity.this, true)"
          in squeeze(settings_java))
    check("settings resumes a pending install after the permission screen",
          "UpdateManager.resumePendingInstall(this)" in settings_resume)

    # --- 文案字符串 -------------------------------------------------------
    check("update strings use plain Chinese labels and UTF-8 notes",
          string_value("update_dialog_title") == "发现新版本"
          and string_value("update_current_version") == "当前版本：v%1$s"
          and string_value("update_latest_version") == "最新版本：v%1$s"
          and string_value("update_download_link") == "下载链接（点击复制）"
          and string_value("update_notes_title") == "更新说明"
          and string_value("update_up_to_date") == "当前已是最新版本"
          and string_value("update_download_failed") is not None)

    # --- 构建产物 ---------------------------------------------------------
    classes = CLASSES / "cn" / "net" / "limitless"
    check("update classes compiled",
          (classes / "UpdateInfo.class").exists()
          and (classes / "UpdateManager.class").exists()
          and (classes / "UpdateDialog.class").exists()
          and (classes / "UpdateApkProvider.class").exists())
    apk = current_apk(ROOT, version_name or "")
    check("release APK and update dialog layout are present",
          version_name is not None and apk.exists() and UPDATE_LAYOUT.exists())
    if shutil.which("aapt2") and apk.exists():
        result = subprocess.run(
            ["aapt2", "dump", "badging", str(apk)],
            cwd=str(ROOT), capture_output=True, text=True)
        badging = result.stdout
        check("built APK matches version.properties and has the install permission",
              result.returncode == 0
              and badging_matches_version(badging, version_code, version_name)
              and "android.permission.REQUEST_INSTALL_PACKAGES" in badging,
              badging[:300])
    else:
        check("built APK matches version.properties and has the install permission",
              False, "aapt2 or APK missing")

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
