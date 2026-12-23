#!/usr/bin/env python3
"""将 docs/ 下的协议 Markdown 同步为 APK 内置的 assets 资源。

应用原生 TextView 直接读取并解析这些 Markdown 文件，不再编译 HTML：
  docs/user-agreement.md  -> assets/legal/user-agreement.md
  docs/privacy-policy.md  -> assets/legal/privacy.md

docs/ 是协议正文的唯一真相源；修改协议后运行本脚本同步 assets，再运行
tools/verify_legal_pages.py 校验。
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
OUT = ROOT / "assets" / "legal"

PAGES = (
    ("user-agreement.md", "user-agreement.md"),
    ("privacy-policy.md", "privacy.md"),
)


def sync(source: Path, target: Path) -> None:
    text = source.read_text(encoding="utf-8")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8", newline="\n")
    print("%s -> %s (%d bytes)" % (source.relative_to(ROOT),
                                   target.relative_to(ROOT),
                                   len(text.encode("utf-8"))))


def main() -> int:
    for source_name, target_name in PAGES:
        source = DOCS / source_name
        if not source.is_file():
            sys.stderr.write("missing: %s\n" % source)
            return 1
        sync(source, OUT / target_name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
