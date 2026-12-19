# sdk 构建工具校验清单

本文件是 Limitless 构建工具版本与 jar 校验和的唯一清单，也是 `sdk/` 下唯一入库的文件；其余 `sdk/` 内容由 `.gitignore` 忽略。工具安装和恢复步骤见根目录 [`README.md`](../README.md) 的「构建工具恢复」。

## 自维护要求（强制）

- 本文件由改动人主动维护：只要替换或升级了构建工具 / jar，或改动了 `build.sh` 的默认路径及 `ANDROID_JAR`、`COMPILE_PLATFORM_JAR`、`D8_JAR` 指向的文件，就必须在同一变更中同步更新下面的版本、字节数和 SHA-256。
- 提交前运行「校验」命令；只能为了**确认可信**的新工具更新本文件，不得为来源不明的 jar 放行。新增必需工具或 jar 时补行，删除时同步删行。
- 路径或工具列表变化时同步更新根目录 `README.md`；不要在本文件记录密钥、密码或二进制内容。

## 工具版本

| 工具 | 版本 / 要求 | 来源 |
| --- | --- | --- |
| JDK | 17+（`javac` / `java` / `jar`） | Debian/Ubuntu 包 `openjdk-17-jdk-headless` |
| aapt2 | 2.19 | Debian/Ubuntu 包 `aapt`（提供 `/usr/bin/aapt2`） |
| zip | Info-ZIP `zip` | Debian/Ubuntu 包 `zip` |
| zipalign | Android build-tools（Ubuntu 24.04 包 `1:10.0.0+r36-1ubuntu2`） | Debian/Ubuntu 包 `zipalign` |
| apksigner | 支持 v2/v3 签名（Ubuntu 24.04 包 `31.0.2-1ubuntu1`） | Debian/Ubuntu 包 `apksigner` |
| D8 | 8.6.2（`D8 --version` 实测 `D8 8.6.2-dev`） | `sdk/build-tools/lib/d8.jar` |

## jar 校验和

| 路径 | 版本 / 来源 | 字节数 | SHA-256 |
| --- | --- | ---: | --- |
| `sdk/android-35/android.jar` | API 35 平台 jar（`javac` 与 D8） | 27092450 | `4566663c3876e022b4fa4ced8c8697c4ab1688267f090114fd92d027b32e619b` |
| `sdk/build-tools/lib/d8.jar` | D8 8.6.2 | 16614740 | `305622ad00535684534eb8f742cbf5e628a9abc09d8ea4d39d1babb95bf0cee5` |
| `/usr/lib/android-sdk/platforms/android-23/android.jar` | `libandroid-23-java` 6.0.1+r72-6（`aapt2 link`，Debian 11 / Ubuntu 22.04） | 15627253 | `4475aa3fe1fc28bdb87ae6351d6ccff58f344a1b9e2fe685f7a6fee41ba68613` |

> Ubuntu 24.04 仓库的 `libandroid-23-java` 为重建版 `6.0.1+r72-6ubuntu2`（15642807 字节，SHA-256 `72dce7c69cf1619a5cb928e7a86961ceb540d55bc1e8bb344cd2ae96e90dff74`）；在该环境首次建立工具链后，按「更新」步骤把上表同步为该包的实际值。

## 校验

在仓库根目录运行，输出应与上表逐项一致：

```sh
sha256sum sdk/android-35/android.jar sdk/build-tools/lib/d8.jar /usr/lib/android-sdk/platforms/android-23/android.jar
wc -c sdk/android-35/android.jar sdk/build-tools/lib/d8.jar /usr/lib/android-sdk/platforms/android-23/android.jar
```

## 更新

替换工具或 jar 后重新计算，并把版本、字节数和 SHA-256 一起写回上表：

```sh
sha256sum sdk/android-35/android.jar sdk/build-tools/lib/d8.jar /usr/lib/android-sdk/platforms/android-23/android.jar
wc -c sdk/android-35/android.jar sdk/build-tools/lib/d8.jar /usr/lib/android-sdk/platforms/android-23/android.jar
java -cp sdk/build-tools/lib/d8.jar com.android.tools.r8.D8 --version
aapt2 version
```
