#!/usr/bin/env python3
"""verify_*.py 回归校验共用的版本读取与当前 APK 定位工具。

所有校验都以 version.properties 为唯一版本来源，不写死发布版本号；
升级版本只需要改 version.properties，无需同步修改校验脚本。
"""

import re
from pathlib import Path


def read_version(root):
    """读取 version.properties，返回 (version_code, version_name)；非法时返回 (None, None)。"""
    text = (Path(root) / "version.properties").read_text(encoding="utf-8")
    code_match = re.search(r"^VERSION_CODE=(\d+)\s*$", text, re.M)
    name_match = re.search(r"^VERSION_NAME=(\S+)\s*$", text, re.M)
    if not code_match or not name_match:
        return None, None
    return code_match.group(1), name_match.group(1)


def current_apk(root, version_name):
    """返回 build.sh 按当前版本名生成的 dist/Limitless-<version_name>.apk 路径。"""
    return Path(root) / "dist" / ("Limitless-%s.apk" % version_name)


def badging_matches_version(badging, version_code, version_name):
    """校验 aapt2 dump badging 输出中的 versionCode / versionName 与 version.properties 一致。"""
    return (
        version_code is not None
        and version_name is not None
        and "versionCode='%s'" % version_code in badging
        and "versionName='%s'" % version_name in badging
    )
