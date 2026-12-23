#!/usr/bin/env python3
"""校验应用内置的用户协议与隐私协议静态页面及集成。

覆盖：
  * docs/ 源 Markdown 与 assets/legal/ 编译后的自包含 HTML 同步存在；
  * 静态页面使用 limitless 卡片风格（#efefef 背景、白色圆角卡片、#1e1e1e 边框），
    不引用外部脚本、样式表或图片，可完全离线打开；
  * 首次启动对话框与设置「其他」栏都提供用户协议、隐私协议两个入口；
  * PrivacyActivity 通过合成 HTTPS 地址加载，并在 shouldInterceptRequest 中
    从 assets/legal/ 返回页面内容，不依赖 file:// 策略也不跳转网页；
  * build.sh 将 assets 目录打包进 APK。

在项目根目录运行：
    python3 tools/build_legal_pages.py
    python3 tools/verify_legal_pages.py
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
LEGAL = ROOT / "assets" / "legal"
SRC = ROOT / "src" / "cn" / "net" / "limitless"
STRINGS = ROOT / "res" / "values" / "strings.xml"
SETTINGS_LAYOUT = ROOT / "res" / "layout" / "activity_settings.xml"
DIALOG_LAYOUT = ROOT / "res" / "layout" / "dialog_privacy.xml"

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
    pages = {
        "privacy": LEGAL / "privacy.html",
        "user_agreement": LEGAL / "user-agreement.html",
    }

    check("docs markdown sources exist for both agreements",
          all(path.is_file() for path in docs.values()))
    check("compiled offline HTML assets exist for both agreements",
          all(path.is_file() for path in pages.values()))

    for key, path in pages.items():
        html = read(path) if path.is_file() else ""
        check("%s page is self-contained and offline" % key,
              "<!DOCTYPE html>" in html
              and 'name="viewport"' in html
              and "<script" not in html.lower()
              and "<link" not in html.lower()
              and not re.search(r'(?i)<img\s', html)
              and "stylesheet" not in html)
        check("%s page follows limitless card style" % key,
              "background: #efefef" in html
              and "background: #fff" in html
              and "border: 1px solid #1e1e1e" in html
              and "border-radius: 10px" in html
              and "box-shadow: 0 0 4px rgb(18 18 18 / 15%)" in html
              and "max-width: 768px" in html
              and "container13009" in html)
        check("%s page has a title and footer copyright" % key,
              "<h1>" in html
              and "limitless © Copyright 2021~2027 All right reserved" in html)

    privacy_html = read(pages["privacy"]) if pages["privacy"].is_file() else ""
    user_html = read(pages["user_agreement"]) if pages["user_agreement"].is_file() else ""
    check("privacy page renders all required sections and permission table",
          "limitless APP 隐私协议" in privacy_html
          and "一、开发者身份与联系方式" in privacy_html
          and "二、我们收集的信息" in privacy_html
          and "三、权限调用清单" in privacy_html
          and "<table>" in privacy_html
          and "INTERNET" in privacy_html and "VIBRATE" in privacy_html
          and "REQUEST_INSTALL_PACKAGES" in privacy_html
          and "五、第三方 SDK 与第三方服务" in privacy_html
          and "180 天" in privacy_html
          and "最后更新日期" in privacy_html
          and "生效日期" in privacy_html)
    check("user agreement page renders all required clauses",
          "limitless APP 用户协议" in user_html
          and "一、服务说明" in user_html
          and "二、使用规则" in user_html
          and "三、免责声明" in user_html
          and "四、知识产权" in user_html
          and "五、协议变更与终止" in user_html
          and "六、联系方式" in user_html
          and "GPLv3" in user_html)
    check("nested privacy lists render as real list items",
          "<li>\n<p>当您访问本站时" in privacy_html
          and "<li>\n<p>本应用仅在您的设备本地保存以下数据" in privacy_html
          and "5. 本应用仅在您的设备本地保存" not in privacy_html)
    check("each agreement links to its online version",
          'href="https://limitless.net.cn/?p=4959"' in privacy_html
          and 'href="https://limitless.net.cn/?p=4961"' in user_html)
    check("both agreements state the in-app version prevails",
          "以应用内版本为准" in privacy_html
          and "以应用内版本为准" in user_html
          and "以本应用内展示的版本为准" in privacy_html
          and "以本应用内展示的版本为准" in user_html)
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
    build_sh = read(ROOT / "build.sh")

    check("strings define both agreement titles and links",
          string_value(strings, "privacy_title") == "隐私协议"
          and string_value(strings, "user_agreement_title") == "用户协议"
          and string_value(strings, "legal_prompt_title") == "用户协议与隐私协议"
          and string_value(strings, "privacy_link") == "查看完整《隐私协议》"
          and string_value(strings, "user_agreement_link") == "查看完整《用户协议》"
          and "请阅读并同意《用户协议》和《隐私协议》"
          in string_value(strings, "privacy_body"))

    check("settings Other section has user agreement row then privacy row",
          'android:id="@+id/settings_user_agreement_row"' in settings_layout
          and 'android:id="@+id/settings_privacy_row"' in settings_layout
          and settings_layout.find('settings_app_filing_row')
          < settings_layout.find('settings_user_agreement_row')
          < settings_layout.find('settings_privacy_row')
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

    check("legal reader serves bundled asset pages through synthetic HTTPS URLs",
          "https://legal.limitless.local/privacy.html" in privacy_java
          and "https://legal.limitless.local/user-agreement.html" in privacy_java
          and '"legal/privacy.html"' in privacy_java
          and '"legal/user-agreement.html"' in privacy_java
          and "shouldInterceptRequest" in privacy_java
          and "getAssets().open(assetPath)" in privacy_java
          and 'headers.put("Cache-Control", "no-store")' in privacy_java
          and 'new WebResourceResponse("text/html", "utf-8", 200, "OK"' in privacy_java
          and "assetPathForUrl(uri) != null" in privacy_java
          and "file:///" not in privacy_java
          and "limitless.net.cn/?p=37" not in privacy_java
          and "DOCUMENT_USER_AGREEMENT" in privacy_java
          and "setTitle(titleRes)" in privacy_java)
    check("online agreement links open inside the in-app reader",
          "isSiteHost(uri.getHost())" in privacy_java
          and "view.loadUrl(target);" in privacy_java
          and 'host.equals("limitless.net.cn")' in privacy_java
          and "openExternal(url);" in privacy_java)
    check("build.sh packages the assets directory",
          '-A "$ROOT/assets"' in build_sh)

    failed = [item for item in CHECKS if not item[1]]
    for name, ok, detail in CHECKS:
        print("%s %s%s" % ("PASS" if ok else "FAIL", name,
                           (" :: " + detail) if detail and not ok else ""))
    print("\n%d/%d checks passed" % (len(CHECKS) - len(failed), len(CHECKS)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
