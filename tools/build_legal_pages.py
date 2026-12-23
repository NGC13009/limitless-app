#!/usr/bin/env python3
"""将 docs/ 下的协议 Markdown 编译为可离线加载的静态 HTML。

生成的页面写入 assets/legal/，由应用内置 WebView 直接读取：
  docs/user-agreement.md  -> assets/legal/user-agreement.html
  docs/privacy-policy.md  -> assets/legal/privacy.html

页面自行内联全部样式，不引用脚本、字体或外部图片，并遵循 limitless
网站的「浅灰底 + 白色圆角卡片 + 近黑描边」设计语言。
"""

import sys
from pathlib import Path

try:
    import markdown
except ImportError as exc:  # pragma: no cover - 仅在缺少依赖时触发
    sys.stderr.write(
        "缺少 Python-Markdown，请先执行: python -m pip install markdown\n")
    raise SystemExit(1) from exc

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
OUT = ROOT / "assets" / "legal"

PAGES = (
    ("user-agreement.md", "user-agreement.html"),
    ("privacy-policy.md", "privacy.html"),
)

STYLE = """
    :root {
      color-scheme: light;
    }
    * {
      box-sizing: border-box;
    }
    html {
      background: #efefef;
    }
    body {
      margin: 0;
      padding: 20px;
      background: #efefef;
      color: #1e1e1e;
      font-family: -apple-system, "PingFang SC", BlinkMacSystemFont,
        "Segoe UI", Roboto, Oxygen-Sans, Ubuntu, Cantarell,
        "Helvetica Neue", sans-serif;
      font-size: 1rem;
      line-height: 1.8;
      -webkit-text-size-adjust: 100%;
    }
    .container13009 {
      max-width: 768px;
      margin: 0 auto;
      padding: 24px 20px 26px;
      background: #fff;
      border: 1px solid #1e1e1e;
      border-radius: 10px;
      box-shadow: 0 0 4px rgb(18 18 18 / 15%);
    }
    .legal-doc h1 {
      margin: 0 0 16px;
      font-size: 1.714rem;
      line-height: 1.35;
      font-weight: 700;
    }
    .legal-doc h2 {
      margin: 28px 0 10px;
      padding-bottom: 6px;
      border-bottom: 1px solid #ccc;
      font-size: 1.286rem;
      line-height: 1.45;
      font-weight: 700;
    }
    .legal-doc h3 {
      margin: 20px 0 8px;
      font-size: 1.1rem;
      line-height: 1.5;
      font-weight: 700;
    }
    .legal-doc h4, .legal-doc h5, .legal-doc h6 {
      margin: 16px 0 6px;
      font-size: 1rem;
      font-weight: 700;
    }
    .legal-doc p {
      margin: 0 0 12px;
    }
    .legal-doc ul, .legal-doc ol {
      margin: 0 0 12px;
      padding-left: 1.5em;
    }
    .legal-doc li {
      margin: 4px 0;
    }
    .legal-doc li > p {
      margin: 4px 0;
    }
    .legal-doc blockquote {
      margin: 0 0 18px;
      padding: 4px 0 4px 14px;
      border-left: 4px solid #1e1e1e;
      color: #555;
    }
    .legal-doc blockquote p {
      margin: 2px 0;
    }
    .legal-doc a {
      color: #404040;
      text-decoration: none;
      border-bottom: 1px solid #ccc;
      transition: all .3s ease-in-out;
      word-break: break-word;
    }
    .legal-doc a:hover, .legal-doc a:focus, .legal-doc a:active {
      color: #0066ff;
      border-bottom-color: #0066ff;
    }
    .legal-doc strong {
      font-weight: 700;
    }
    .legal-doc code {
      padding: 1px 4px;
      background: #efefef;
      border: 1px solid #ccc;
      border-radius: 4px;
      font-family: monaco, consolas, "Andale Mono", "DejaVu Sans Mono",
        monospace;
      font-size: .92em;
      word-break: break-word;
    }
    .legal-doc pre {
      margin: 0 0 12px;
      padding: 12px;
      overflow-x: auto;
      background: #efefef;
      border: 1px solid #ccc;
      border-radius: 10px;
    }
    .legal-doc pre code {
      padding: 0;
      border: 0;
      background: transparent;
    }
    .legal-doc table {
      width: 100%;
      margin: 12px 0 18px;
      border-collapse: collapse;
      font-size: .95rem;
      line-height: 1.65;
    }
    .legal-doc th, .legal-doc td {
      padding: 8px 10px;
      border: 1px solid #ccc;
      text-align: left;
      vertical-align: top;
      word-break: break-word;
      overflow-wrap: anywhere;
    }
    .legal-doc th {
      background: #efefef;
      border-color: #1e1e1e;
      font-weight: 600;
    }
    .legal-doc hr {
      margin: 20px 0;
      border: 0;
      border-top: 1px solid #ccc;
    }
    .legal-footer {
      max-width: 768px;
      margin: 20px auto 0;
      padding: 12px 0 0;
      text-align: center;
      font-size: .78rem;
      line-height: 1.6;
      color: #888;
    }
    .legal-footer p {
      margin: 0;
    }
    .legal-footer a {
      color: #888;
      text-decoration: none;
    }
    @media (max-width: 600px) {
      body {
        padding: 12px;
      }
      .container13009 {
        padding: 20px 16px 22px;
      }
      .legal-doc h1 {
        font-size: 1.5rem;
      }
      .legal-doc h2 {
        font-size: 1.2rem;
      }
      .legal-doc th, .legal-doc td {
        padding: 6px 8px;
        font-size: .9rem;
      }
    }
""".strip("\n")

TEMPLATE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{title}</title>
<style>
{style}
</style>
</head>
<body>
<main class="container13009 legal-doc">
{body}
</main>
<footer class="legal-footer">
<p><a href="https://limitless.net.cn/">limitless © Copyright 2021~2027 All right reserved</a></p>
</footer>
</body>
</html>
"""


def convert(source: Path, target: Path) -> None:
    text = source.read_text(encoding="utf-8")
    md = markdown.Markdown(extensions=["tables", "sane_lists"])
    body = md.convert(text)
    title = text.splitlines()[0].lstrip("#").strip() if text else target.stem
    html = TEMPLATE.format(title=title, style=STYLE, body=body)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(html, encoding="utf-8", newline="\n")
    print("%s -> %s (%d bytes)" % (source.relative_to(ROOT), target.relative_to(ROOT),
                                  len(html.encode("utf-8"))))


def main() -> int:
    for source_name, target_name in PAGES:
        source = DOCS / source_name
        if not source.is_file():
            sys.stderr.write("missing: %s\n" % source)
            return 1
        convert(source, OUT / target_name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
