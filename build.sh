#!/usr/bin/env bash
# 在不使用 Gradle 或 AndroidX 的情况下构建 Limitless。
# APK 是纯 framework Java + 矢量资源，因此整个构建流程为
# aapt2 -> javac -> d8 -> zip -> zipalign -> apksigner。
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

# 发布版本号的唯一真相源。
VERSION_FILE="$ROOT/version.properties"
if [[ ! -f "$VERSION_FILE" ]]; then
    echo "missing: $VERSION_FILE" >&2
    exit 1
fi
VERSION_CODE=""
VERSION_NAME=""
while IFS='=' read -r key value; do
    key="${key%%[[:space:]]*}"
    case "$key" in
        VERSION_CODE) VERSION_CODE="$value" ;;
        VERSION_NAME) VERSION_NAME="$value" ;;
    esac
done < "$VERSION_FILE"
if [[ ! "$VERSION_CODE" =~ ^[0-9]+$ || -z "$VERSION_NAME" ]]; then
    echo "invalid version.properties: VERSION_CODE / VERSION_NAME" >&2
    exit 1
fi

# Java 编译和 D8 使用真实的 API 35 平台 jar。由于此手机上的 Debian
# aapt2 2.19 无法解析 API 35 的 resources.arsc，资源链接步骤改用
# API 23 平台 jar。我们的资源不依赖较新的平台属性（自适应图标 XML
# 也会原样传递），因此这只影响构建工具链。
ANDROID_JAR="${ANDROID_JAR:-$ROOT/sdk/android-35/android.jar}"
COMPILE_PLATFORM_JAR="${COMPILE_PLATFORM_JAR:-/usr/lib/android-sdk/platforms/android-23/android.jar}"
D8_JAR="${D8_JAR:-$ROOT/sdk/build-tools/lib/d8.jar}"

KEYSTORE="${KEYSTORE:-$ROOT/signing/lapp-cert/lapp.pfx}"
KS_TYPE="${KS_TYPE:-PKCS12}"
KS_ALIAS="${KS_ALIAS:-1}"
KS_PASS_FILE="${KS_PASS_FILE:-$ROOT/signing/lapp-cert/keystore-password.txt}"
KEY_PASS_FILE="${KEY_PASS_FILE:-}"

BUILD="$ROOT/build"
DIST="$ROOT/dist"
APK_NAME="Limitless-${VERSION_NAME}.apk"

need_file() {
    if [[ ! -f "$1" ]]; then
        echo "missing: $1" >&2
        exit 1
    fi
}

need_file "$ANDROID_JAR"
need_file "$COMPILE_PLATFORM_JAR"
need_file "$D8_JAR"

rm -rf "$BUILD"
mkdir -p "$BUILD/gen" "$BUILD/classes" "$BUILD/dex" "$DIST"

echo "[1/6] aapt2 compile"
aapt2 compile --dir res -o "$BUILD/res.zip"

echo "[2/6] aapt2 link"
aapt2 link -o "$BUILD/unsigned.apk" \
    -I "$COMPILE_PLATFORM_JAR" \
    --manifest AndroidManifest.xml \
    -A "$ROOT/assets" \
    "$BUILD/res.zip" \
    --java "$BUILD/gen" \
    --min-sdk-version 26 \
    --target-sdk-version 34 \
    --version-code "$VERSION_CODE" \
    --version-name "$VERSION_NAME"

echo "[3/6] javac"
(cd "$ROOT" && find build/gen src -name '*.java' | sort) > "$BUILD/sources.txt"
javac --release 8 -encoding UTF-8 \
    -classpath "$ANDROID_JAR" \
    -d "$BUILD/classes" \
    @"$BUILD/sources.txt"

echo "[4/6] d8"
jar cf "$BUILD/app.jar" -C "$BUILD/classes" .
java -cp "$D8_JAR" com.android.tools.r8.D8 \
    --release \
    --lib "$ANDROID_JAR" \
    --min-api 26 \
    --output "$BUILD/dex" \
    "$BUILD/app.jar"

echo "[5/6] package + align"
cp "$BUILD/unsigned.apk" "$BUILD/app-unsigned.apk"
(cd "$BUILD/dex" && zip -q -j "$BUILD/app-unsigned.apk" classes.dex)
zipalign -f 4 "$BUILD/app-unsigned.apk" "$BUILD/aligned.apk"

echo "[6/6] sign"
if [[ -f "$KEYSTORE" ]]; then
    if [[ -z "${KS_PASS:-}" ]]; then
        if [[ ! -f "$KS_PASS_FILE" ]]; then
            echo "missing keystore password file: $KS_PASS_FILE" >&2
            exit 1
        fi
        KS_PASS="$(tr -d '\r\n' < "$KS_PASS_FILE")"
    fi
    if [[ -z "${KEY_PASS:-}" ]]; then
        if [[ -n "$KEY_PASS_FILE" && -f "$KEY_PASS_FILE" ]]; then
            KEY_PASS="$(tr -d '\r\n' < "$KEY_PASS_FILE")"
        else
            KEY_PASS="$KS_PASS"
        fi
    fi
    apksigner sign \
        --ks "$KEYSTORE" \
        --ks-type "$KS_TYPE" \
        --ks-key-alias "$KS_ALIAS" \
        --ks-pass "pass:$KS_PASS" \
        --key-pass "pass:$KEY_PASS" \
        --min-sdk-version 26 \
        --v1-signing-enabled false \
        --v2-signing-enabled true \
        --v3-signing-enabled true \
        --v4-signing-enabled false \
        --out "$DIST/$APK_NAME" \
        "$BUILD/aligned.apk"
    apksigner verify --verbose --print-certs "$DIST/$APK_NAME"
    echo "signed: $DIST/$APK_NAME"
else
    cp "$BUILD/aligned.apk" "$DIST/Limitless-${VERSION_NAME}-unsigned.apk"
    echo "keystore or password file missing; wrote unsigned APK:" >&2
    echo "  $DIST/Limitless-${VERSION_NAME}-unsigned.apk" >&2
fi

echo
ls -lh "$DIST"
