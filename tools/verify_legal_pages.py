#!/usr/bin/env python3
"""校验应用内置的用户协议与隐私协议文档及原生渲染集成。

覆盖：
  * docs/ 源 Markdown 与 res/raw/ 打包副本同步存在（走「关于」页同款 openRawResource，
    不使用 assets/），且不再有遗留 HTML 页面或 assets 目录；
  * 协议正文包含必要条款、权限表与在线版本链接；
  * 首次启动对话框与设置「其他」栏都提供用户协议、隐私协议两个入口；
  * PrivacyActivity 完全使用原生 TextView 渲染 Markdown，不创建 WebView、不联网；
    协议中的本站链接通过 MainActivity 在应用内 WebView 打开，站外链接与 mailto
    通过 ACTION_VIEW 交给系统浏览器打开；
  * LegalMarkdown 解析器在宿主机上通过 javac/java 测试（含两份真实协议）；
  * build.sh 通过 res 打包 raw 资源。

在项目根目录运行：
    python3 tools/build_legal_pages.py
    python3 tools/verify_legal_pages.py
"""

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
RAW = ROOT / "res" / "raw"
SRC = ROOT / "src" / "cn" / "net" / "limitless"
STRINGS = ROOT / "res" / "values" / "strings.xml"
SETTINGS_LAYOUT = ROOT / "res" / "layout" / "activity_settings.xml"
DIALOG_LAYOUT = ROOT / "res" / "layout" / "dialog_privacy.xml"
READER_LAYOUT = ROOT / "res" / "layout" / "activity_privacy.xml"
PARSER = SRC / "LegalMarkdown.java"
PARSER_TEST = ROOT / "tools" / "LegalMarkdownTest.java"

CHECKS = []


def check(name, condition, detail=""):
    CHECKS.append((name, bool(condition), detail))


def read(path):
    return path.read_text(encoding="utf-8")


def string_value(text, name):
    match = re.search(r'<string name="%s">(.*?)</string>' % re.escape(name),
                      text, re.S)
    return match.group(1) if match else ""


def main():
    docs = {
        "privacy": DOCS / "privacy-policy.md",
        "user_agreement": DOCS / "user-agreement.md",
    }
    raw_docs = {
        "privacy": RAW / "legal_privacy.txt",
        "user_agreement": RAW / "legal_user_agreement.txt",
    }

    check("docs markdown sources exist for both agreements",
          all(path.is_file() for path in docs.values()))
    check("bundled raw markdown resources exist for both agreements",
          all(path.is_file() for path in raw_docs.values()))
    check("bundled raw markdown resources match docs sources",
          all(raw_docs[key].is_file() and docs[key].is_file()
              and raw_docs[key].read_bytes() == docs[key].read_bytes()
              for key in docs))
    check("assets/legal HTML and markdown copies are removed",
          not (ROOT / "assets").exists())

    privacy_md = read(docs["privacy"]) if docs["privacy"].is_file() else ""
    user_md = read(docs["user_agreement"]) if docs["user_agreement"].is_file() else ""
    check("privacy document covers required sections and permission table",
          "limitless APP 隐私协议" in privacy_md
          and "一、开发者身份与联系方式" in privacy_md
          and "二、我们收集的信息" in privacy_md
          and "三、权限调用清单" in privacy_md
          and "| 权限 | 名称 | 使用场景与目的 | 是否必需 |" in privacy_md
          and "INTERNET" in privacy_md and "VIBRATE" in privacy_md
          and "REQUEST_INSTALL_PACKAGES" in privacy_md
          and "五、第三方 SDK 与第三方服务" in privacy_md
          and "180 天" in privacy_md
          and "最后更新日期" in privacy_md
          and "生效日期" in privacy_md)
    check("user agreement document covers all required clauses",
          "limitless APP 用户协议" in user_md
          and "一、服务说明" in user_md
          and "二、使用规则" in user_md
          and "三、免责声明" in user_md
          and "四、知识产权" in user_md
          and "五、协议变更与终止" in user_md
          and "六、联系方式" in user_md
          and "GPLv3" in user_md)
    check("each agreement links to its online version",
          "https://limitless.net.cn/?p=4959" in privacy_md
          and "https://limitless.net.cn/?p=4961" in user_md)
    check("both agreements state the in-app version prevails",
          "以应用内版本为准" in privacy_md
          and "以应用内版本为准" in user_md
          and "以本应用内展示的版本为准" in privacy_md
          and "以本应用内展示的版本为准" in user_md)

    readme = read(ROOT / "README.md")
    check("README links to its online version and both agreements",
          "https://limitless.net.cn/?p=4960" in readme
          and "https://limitless.net.cn/?p=4961" in readme
          and "https://limitless.net.cn/?p=4959" in readme)

    strings = read(STRINGS)
    settings_layout = read(SETTINGS_LAYOUT)
    dialog_layout = read(DIALOG_LAYOUT)
    settings_java = read(SRC / "SettingsActivity.java")
    main_java = read(SRC / "MainActivity.java")
    privacy_java = read(SRC / "PrivacyActivity.java")
    reader_layout = read(READER_LAYOUT)
    parser_java = read(PARSER) if PARSER.is_file() else ""
    build_sh = read(ROOT / "build.sh")

    check("strings define both agreement titles and links",
          string_value(strings, "privacy_title") == "隐私协议"
          and string_value(strings, "user_agreement_title") == "用户协议"
          and string_value(strings, "legal_prompt_title") == "用户协议与隐私协议"
          and string_value(strings, "privacy_link") == "查看完整《隐私协议》"
          and string_value(strings, "user_agreement_link") == "查看完整《用户协议》"
          and "请阅读并同意《用户协议》和《隐私协议》"
          in string_value(strings, "privacy_body")
          and string_value(strings, "legal_content_unavailable") != "")

    check("settings Other section has user agreement, privacy, filing then about rows",
          'android:id="@+id/settings_user_agreement_row"' in settings_layout
          and 'android:id="@+id/settings_privacy_row"' in settings_layout
          and settings_layout.find('settings_user_agreement_row')
          < settings_layout.find('settings_privacy_row')
          < settings_layout.find('settings_app_filing_row')
          < settings_layout.find('settings_about_row')
          and 'android:text="@string/user_agreement_title"' in settings_layout)
    check("settings opens both native legal pages",
          "R.id.settings_user_agreement_row" in settings_java
          and "openUserAgreementPage();" in settings_java
          and "PrivacyActivity.DOCUMENT_USER_AGREEMENT" in settings_java
          and "R.id.settings_privacy_row" in settings_java
          and "openPrivacyPage();" in settings_java
          and "PrivacyActivity.DOCUMENT_PRIVACY" in settings_java)

    check("first-launch dialog shows both agreement links",
          'android:text="@string/legal_prompt_title"' in dialog_layout
          and 'android:id="@+id/user_agreement_link"' in dialog_layout
          and 'android:id="@+id/privacy_link"' in dialog_layout
          and 'android:text="@string/user_agreement_link"' in dialog_layout
          and 'android:text="@string/privacy_link"' in dialog_layout)
    check("first-launch dialog opens both offline legal pages",
          "R.id.user_agreement_link" in main_java
          and "openUserAgreementPage();" in main_java
          and "R.id.privacy_link" in main_java
          and "openPrivacyPage();" in main_java
          and "PrivacyActivity.DOCUMENT_USER_AGREEMENT" in main_java
          and "PrivacyActivity.DOCUMENT_PRIVACY" in main_java
          and "UNDERLINE_TEXT_FLAG" in main_java)

    check("legal reader renders bundled raw markdown natively without WebView",
          "R.raw.legal_privacy" in privacy_java
          and "R.raw.legal_user_agreement" in privacy_java
          and "getResources().openRawResource(resId)" in privacy_java
          and "getAssets()" not in privacy_java
          and "StandardCharsets.UTF_8" in privacy_java
          and "LegalMarkdown.parse(markdown)" in privacy_java
          and "SpannableStringBuilder" in privacy_java
          and "import android.webkit." not in privacy_java
          and "webView" not in privacy_java
          and "loadUrl" not in privacy_java
          and "shouldInterceptRequest" not in privacy_java
          and "https://legal.limitless.local" not in privacy_java
          and "DOCUMENT_USER_AGREEMENT" in privacy_java
          and "setTitle(titleRes)" in privacy_java)
    check("legal links open the system browser with haptics",
          "LinkMovementMethod.getInstance()" in privacy_java
          and "setLinksClickable(true)" in privacy_java
          and "ClickableSpan" in privacy_java
          and "Haptics.play(PrivacyActivity.this, Haptics.LINK);" in privacy_java
          and "new Intent(Intent.ACTION_VIEW, uri)" in privacy_java
          and "openExternal(url);" in privacy_java
          and '"http".equals(scheme)' in privacy_java
          and '"https".equals(scheme)' in privacy_java
          and '"mailto".equals(scheme)' in privacy_java)
    check("own-site legal links open in the in-app WebView via MainActivity",
          "openLink(url);" in privacy_java
          and "MainActivity.normalizeSiteUrl(url)" in privacy_java
          and "MainActivity.openUrlInApp(this, siteUrl)" in privacy_java
          and "isSiteHost" not in privacy_java
          and 'static final String EXTRA_OPEN_URL = "open_url"' in main_java
          and "static void openUrlInApp(Activity activity, String url)" in main_java
          and "FLAG_ACTIVITY_CLEAR_TOP | Intent.FLAG_ACTIVITY_SINGLE_TOP"
          in main_java
          and "private static String takeOpenUrl(Intent intent)" in main_java
          and "static String normalizeSiteUrl(String url)" in main_java
          and "String requested = takeOpenUrl(getIntent());" in main_java
          and "protected void onNewIntent(Intent intent)" in main_java
          and "setIntent(intent);" in main_java
          and "webView.loadUrl(target);" in main_java
          and "!AppSettings.isPrivacyAgreed(this) || !pageLoadStarted"
          in main_java
          and 'host.equals("limitless.net.cn")'
          in main_java
          and 'host.endsWith(".limitless.net.cn")' in main_java)
    check("legal reader back button plays navigation haptic",
          "Haptics.play(this, Haptics.NAV_BACK);" in privacy_java
          and "finish();" in privacy_java)
    check("legal reader layout shows native scrollable text instead of WebView",
          'android:id="@+id/privacy_content"' in reader_layout
          and "<TextView" in reader_layout
          and "<ScrollView" in reader_layout
          and "privacy_webview" not in reader_layout
          and "privacy_error" not in reader_layout
          and "privacy_progress" not in reader_layout
          and "WebView" not in reader_layout)
    check("LegalMarkdown parser covers headings, quotes, lists, tables and links",
          "enum BlockType" in parser_java
          and "HEADING" in parser_java and "QUOTE" in parser_java
          and "LIST_ITEM" in parser_java and "TABLE_ROW" in parser_java
          and "extractAttribute(tag, \"href\")" in parser_java
          and "parseInline" in parser_java
          and "import android." not in parser_java)
    check("build.sh compiles res raw resources without assets directory",
          'aapt2 compile --dir res' in build_sh
          and '-A "$ROOT/assets"' not in build_sh)

    # --- 宿主机解析器测试 ---------------------------------------------------
    if shutil.which("javac") and shutil.which("java"):
        out_dir = ROOT / "scratch" / "verify_legal"
        shutil.rmtree(out_dir, ignore_errors=True)
        out_dir.mkdir(parents=True, exist_ok=True)
        compile_result = subprocess.run(
            ["javac", "-encoding", "UTF-8", "-d", str(out_dir),
             str(PARSER), str(PARSER_TEST)],
            cwd=str(ROOT), capture_output=True, text=True)
        check("LegalMarkdown host test compiles",
              compile_result.returncode == 0, compile_result.stderr[-400:])
        if compile_result.returncode == 0:
            result = subprocess.run(
                ["java", "-cp", str(out_dir),
                 "cn.net.limitless.LegalMarkdownTest",
                 str(docs["user_agreement"]), str(docs["privacy"])],
                cwd=str(ROOT), capture_output=True, text=True)
            for line in result.stdout.splitlines():
                if line.startswith("PASS  "):
                    check("LegalMarkdownTest: " + line[6:], True)
                elif line.startswith("FAIL  "):
                    check("LegalMarkdownTest: " + line[6:], False)
            check("LegalMarkdownTest exits successfully",
                  result.returncode == 0 and "ALL PASS" in result.stdout,
                  (result.stdout + result.stderr)[-400:])
    else:
        check("LegalMarkdown host test runs", False, "javac/java missing")

    failed = [item for item in CHECKS if not item[1]]
    for name, ok, detail in CHECKS:
        print("%s %s%s" % ("PASS" if ok else "FAIL", name,
                           (" :: " + detail) if detail and not ok else ""))
    print("\n%d/%d checks passed" % (len(CHECKS) - len(failed), len(CHECKS)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
