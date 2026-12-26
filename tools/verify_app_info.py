#!/usr/bin/env python3
"""校验应用备案信息、关于链接加粗、版本单一来源与 APK 签名的回归检查。

覆盖：
  * version.properties 定义有效的 VERSION_CODE / VERSION_NAME，以及按当前版本名构建的发布 APK；
  * APK 使用最新的 LAPPCERT 证书签名；
  * “设置 -> 其他”中新增的“应用备案信息”行位于“隐私协议”下方、“关于”上方，点击后打开标题为“应用备案信息”的对话框，内容包含“ICP备案信息：陕ICP备2026018470号-2A”与“公安备案状态：已备案”，其中备案号为加粗可点击链接，点击后用 ACTION_VIEW 打开 https://beian.miit.gov.cn/；
  * 关于对话框中的链接（GPLv3、组件列表、网站 URL）加粗，让用户能看出它们可以点击。

构建完成后在项目根目录运行：
    python3 tools/verify_app_info.py
"""

import re
import shutil
import subprocess
import sys
from pathlib import Path

from verify_common import badging_matches_version, current_apk, read_version

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src" / "cn" / "net" / "limitless"
SETTINGS = SRC / "SettingsActivity.java"
ABOUT = SRC / "AboutDialog.java"
DIALOG = SRC / "LimitlessDialog.java"
BUILD = ROOT / "build.sh"
STRINGS = ROOT / "res" / "values" / "strings.xml"
SETTINGS_LAYOUT = ROOT / "res" / "layout" / "activity_settings.xml"
LAPPCERT_SHA256 = (
    "892d6ac9164e7692be0d78b77efaf90f3a7946888bfe09c9fdca2284cf0eea9d"
)

CHECKS = []


def check(name, condition, detail=""):
    CHECKS.append((name, bool(condition), detail))


def read(path):
    return path.read_text(encoding="utf-8")


def string_value(name):
    text = read(STRINGS)
    match = re.search(r'<string name="%s">(.*?)</string>' % re.escape(name),
                      text, re.S)
    return match.group(1) if match else None


def main():
    version_code, version_name = read_version(ROOT)
    build_sh = read(BUILD)
    settings_java = read(SETTINGS)
    about_java = read(ABOUT)
    dialog_java = read(DIALOG)
    settings_layout = read(SETTINGS_LAYOUT)

    # --- 版本与签名密钥 --------------------------------------------------
    check("version.properties defines numeric VERSION_CODE and VERSION_NAME",
          version_code is not None and version_name is not None,
          "code=%r name=%r" % (version_code, version_name))
    check("build.sh defaults to the newest LAPPCERT keystore",
          "signing/lapp-cert/lapp.pfx" in build_sh
          and 'KS_ALIAS="${KS_ALIAS:-1}"' in build_sh
          and "signing/lapp-cert/keystore-password.txt" in build_sh)

    # --- 设置 -> 其他 -> 应用备案信息 ------------------------------------
    check("new strings define the filing row, ICP number and police status",
          string_value("settings_app_filing") == "应用备案信息"
          and string_value("settings_app_filing_icp_label") == "ICP备案信息："
          and string_value("settings_app_filing_icp_number")
          == "陕ICP备2026018470号-2A"
          and string_value("settings_app_filing_icp_url")
          == "https://beian.miit.gov.cn/"
          and string_value("settings_app_filing_police")
          == "公安备案状态：已备案")
    other = settings_layout.find('android:text="@string/settings_section_other"')
    row = settings_layout.find('android:id="@+id/settings_app_filing_row"')
    user_agreement = settings_layout.find(
        'android:id="@+id/settings_user_agreement_row"')
    privacy = settings_layout.find('android:id="@+id/settings_privacy_row"')
    about_row = settings_layout.find('android:id="@+id/settings_about_row"')
    check("filing row is placed above about and below user agreement and privacy in the Other section",
          other >= 0 and user_agreement > other and privacy > user_agreement
          and row > privacy and about_row > row
          and 'android:text="@string/settings_app_filing"' in settings_layout)
    check("filing row opens a TAP-haptic dialog with the filing content",
          "R.id.settings_app_filing_row" in settings_java
          and "showAppFilingDialog();" in settings_java
          and "setTitle(R.string.settings_app_filing)" in settings_java
          and "R.string.settings_app_filing_icp_label" in settings_java
          and "R.string.settings_app_filing_icp_number" in settings_java
          and "R.string.settings_app_filing_police" in settings_java
          and "R.string.about_close" in settings_java)
    check("ICP filing number is a bold clickable link opening the browser",
          "new StyleSpan(Typeface.BOLD)" in settings_java
          and "new ClickableSpan()" in settings_java
          and "message instanceof Spanned" in dialog_java
          and "setMovementMethod(LinkMovementMethod.getInstance())"
          in dialog_java
          and "new LimitlessDialog.Builder(this)" in settings_java
          and "Haptics.LINK" in settings_java
          and "R.string.settings_app_filing_icp_url" in settings_java
          and "new Intent(Intent.ACTION_VIEW, Uri.parse(url))" in settings_java
          and "R.string.no_app_for_link" in settings_java)

    # --- 关于对话框链接加粗 ----------------------------------------------
    check("About dialog bolds every clickable link",
          "import android.graphics.Typeface;" in about_java
          and "import android.text.style.StyleSpan;" in about_java
          and "new StyleSpan(Typeface.BOLD)" in about_java
          and about_java.count("appendLink(content,") == 4
          and "R.string.license_gpl3_title" in about_java
          and "R.string.about_components_title" in about_java
          and "R.string.app_url" in about_java
          and string_value("about_official_prefix") == "此应用的官网："
          and string_value("about_official_url")
          == "https://limitless.net.cn/?p=4960"
          and "R.string.about_official_prefix" in about_java
          and "R.string.about_official_url" in about_java
          and "new Intent(Intent.ACTION_VIEW, Uri.parse(url))" in about_java
          and about_java.find("R.string.about_components_title")
          < about_java.find("R.string.about_official_prefix")
          < about_java.find("R.string.app_copyright"))

    # --- 构建并签名的 APK ------------------------------------------------
    apk = current_apk(ROOT, version_name or "")
    if shutil.which("aapt2") and apk.exists():
        result = subprocess.run(
            ["aapt2", "dump", "badging", str(apk)],
            cwd=str(ROOT), capture_output=True, text=True)
        badging = result.stdout
        check("APK reports the version from version.properties",
              result.returncode == 0
              and badging_matches_version(badging, version_code, version_name),
              badging[:300])
    else:
        check("APK reports the version from version.properties", False,
              "aapt2 or APK missing")

    if shutil.which("apksigner") and apk.exists():
        result = subprocess.run(
            ["apksigner", "verify", "--verbose", "--print-certs", str(apk)],
            cwd=str(ROOT), capture_output=True, text=True)
        output = result.stdout + result.stderr
        check("APK is signed with v2/v3 by LAPPCERT",
              result.returncode == 0
              and "Verified using v2 scheme (APK Signature Scheme v2): true"
              in output
              and "Verified using v3 scheme (APK Signature Scheme v3): true"
              in output
              and LAPPCERT_SHA256 in output,
              output[-300:])
    else:
        check("APK is signed with v2/v3 by LAPPCERT", False,
              "apksigner or APK missing")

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
