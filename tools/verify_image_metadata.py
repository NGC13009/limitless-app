#!/usr/bin/env python3
"""校验（并可修复）入库图片中的文本 / EXIF / XMP 元数据。

PNG 允许自动去除文本与元数据块（tEXt、zTXt、iTXt、eXIf、tIME），保留
IHDR/PLTE/IDAT/IEND 以及色彩、透明度、物理分辨率等渲染相关块，像素不变。
GIF 的注释 / 非循环应用扩展、JPEG 的 EXIF/XMP/COM 元数据只报告，不自动改写。

用法（项目根目录）：
    python3 tools/verify_image_metadata.py          # 校验 git 跟踪的图片
    python3 tools/verify_image_metadata.py --fix    # 就地清理 PNG 元数据后重新校验
"""

import io
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
IMAGE_SUFFIXES = {".png", ".gif", ".jpg", ".jpeg"}
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
# 仅这些 PNG 块属于文本 / 时间 / 元数据，可无损剥离。
PNG_META_CHUNKS = {b"tEXt", b"zTXt", b"iTXt", b"eXIf", b"tIME"}
# GIF 的循环扩展允许保留；其余应用扩展（XMP 等）都视为元数据。
GIF_SAFE_APP_PREFIXES = (b"NETSCAPE2.0", b"ANIMEXTS1.0")

CHECKS = []


def check(name, condition, detail=""):
    CHECKS.append((name, bool(condition), detail))


def tracked_images():
    output = subprocess.check_output(
        ["git", "-C", str(ROOT), "ls-files", "-z"])
    paths = []
    for raw in output.split(b"\0"):
        if not raw:
            continue
        rel = raw.decode("utf-8")
        if Path(rel).suffix.lower() in IMAGE_SUFFIXES:
            paths.append(rel)
    return paths


def png_meta_chunks(data):
    """返回 (元数据块列表, 剥离后的数据)；非 PNG 返回 (None, data)。"""
    if not data.startswith(PNG_SIGNATURE):
        return None, data
    chunks = []
    kept = [PNG_SIGNATURE]
    pos = 8
    while pos + 8 <= len(data):
        length, kind = struct.unpack(">I4s", data[pos:pos + 8])
        end = pos + 12 + length
        if end > len(data):
            chunks.append((kind, length))
            kept.append(data[pos:])
            pos = len(data)
            break
        payload = data[pos + 8:pos + 8 + length]
        if kind in PNG_META_CHUNKS:
            chunks.append((kind, length, payload))
        else:
            kept.append(data[pos:end])
        pos = end
        if kind == b"IEND":
            break
    if pos < len(data):
        kept.append(data[pos:])
    return chunks, b"".join(kept)


def gif_metadata(data):
    if data[:6] not in (b"GIF87a", b"GIF89a") or len(data) < 13:
        return []
    found = []
    flags = data[10]
    pos = 13
    if flags & 0x80:
        pos += 3 * (2 ** ((flags & 7) + 1))
    while pos < len(data):
        marker = data[pos]
        if marker == 0x3B:
            break
        if marker == 0x21:
            if pos + 2 > len(data):
                break
            label = data[pos + 1]
            pos += 2
            payload = bytearray()
            while pos < len(data) and data[pos] != 0:
                span = data[pos]
                payload.extend(data[pos + 1:pos + 1 + span])
                pos += 1 + span
            pos += 1
            if label == 0xFE:
                found.append(("comment", bytes(payload[:80])))
            elif label == 0x01:
                found.append(("plain-text", bytes(payload[:80])))
            elif label == 0xFF and not bytes(payload).startswith(
                    GIF_SAFE_APP_PREFIXES):
                found.append(("application", bytes(payload[:80])))
            continue
        if marker == 0x2C:
            if pos + 10 > len(data):
                break
            local_flags = data[pos + 9]
            pos += 10
            if local_flags & 0x80:
                pos += 3 * (2 ** ((local_flags & 7) + 1))
            pos += 1  # LZW 最小码长
            while pos < len(data) and data[pos] != 0:
                pos += 1 + data[pos]
            pos += 1
            continue
        break
    return found


def jpeg_metadata(data):
    if not data.startswith(b"\xff\xd8"):
        return []
    found = []
    pos = 2
    while pos + 2 <= len(data):
        if data[pos] != 0xFF:
            pos += 1
            continue
        while pos < len(data) and data[pos] == 0xFF:
            pos += 1
        if pos >= len(data):
            break
        marker = data[pos]
        pos += 1
        if marker in (0xD8, 0xD9) or 0xD0 <= marker <= 0xD7:
            continue
        if pos + 2 > len(data):
            break
        length = struct.unpack(">H", data[pos:pos + 2])[0]
        payload = data[pos + 2:pos + length]
        if marker == 0xFE:
            found.append(("comment", payload[:80]))
        elif marker in (0xE1, 0xED):
            # APP1（EXIF/XMP）与 APP13（IPTC/IRB）都可能是带元数据的段。
            found.append(("app%d" % (marker - 0xE0), payload[:80]))
        pos += length
        if marker == 0xDA:
            break
    return found


def inspect(path):
    data = path.read_bytes()
    suffix = path.suffix.lower()
    if suffix == ".png":
        chunks, cleaned = png_meta_chunks(data)
        if chunks is None:
            return [("invalid-png", b"")], data
        return [(kind.decode("latin1"), payload[:80])
                for kind, _ln, payload in chunks], cleaned
    if suffix == ".gif":
        return gif_metadata(data), data
    if suffix in (".jpg", ".jpeg"):
        return jpeg_metadata(data), data
    return [], data


def describe(kind, payload):
    text = payload.decode("utf-8", "replace").replace("\n", " ")
    text = "".join(ch if ch.isprintable() else " " for ch in text)
    return "%s: %s" % (kind, text[:72])


def png_pixels(data):
    """用 Pillow 解码 PNG 为 RGBA 像素，用于清理前后逐像素比对。"""
    from PIL import Image
    with Image.open(io.BytesIO(data)) as image:
        return image.mode, image.size, image.convert("RGBA").tobytes()


def main():
    fix = "--fix" in sys.argv[1:]
    images = tracked_images()
    check("tracked image files found", bool(images), "count=%d" % len(images))

    cleaned_files = []
    pixel_mismatches = []
    bad_files = []
    for rel in images:
        path = ROOT / rel
        if not path.exists():
            continue
        original = path.read_bytes()
        problems, cleaned = inspect(path)
        if problems and fix and path.suffix.lower() == ".png":
            try:
                before = png_pixels(original)
                after = png_pixels(cleaned)
            except ImportError:
                print("Pillow is required for --fix pixel verification")
                return 2
            if before != after:
                pixel_mismatches.append(rel)
            else:
                path.write_bytes(cleaned)
                cleaned_files.append(rel)
            problems, _ = inspect(path)
        for kind, payload in problems:
            bad_files.append((rel, describe(kind, payload)))

    for rel, detail in bad_files:
        print("METADATA %s -> %s" % (rel, detail))
    if cleaned_files:
        print("cleaned: " + ", ".join(cleaned_files))

    check("all tracked images are free of text/EXIF/XMP/time metadata",
          not bad_files,
          "images=%d cleaned=%d problems=%d"
          % (len(images), len(cleaned_files), len(bad_files)))
    check("cleaned PNG images keep identical decoded RGBA pixels",
          not pixel_mismatches if fix else True,
          "cleaned=%d mismatches=%d" % (len(cleaned_files),
                                        len(pixel_mismatches)))

    failed = 0
    for name, ok, detail in CHECKS:
        print("%s %s%s" % ("PASS" if ok else "FAIL", name,
                           " (" + detail + ")" if detail else ""))
        if not ok:
            failed += 1
    print("%d PASS / %d FAIL" % (len(CHECKS) - failed, failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
