# Limitless 系 App 开发说明书（基准文档）

本文档以当前仓库的 Limitless APP 为基准，给要开发**另一个 Limitless 系 App** 的项目提供可执行的技术基准、风格控制规范、环境说明与注意事项。

它不是 API 手册，也不替代仓库内另外三份文档：

- [`README.md`](README.md)：功能说明、构建与测试命令、发布流程。
- [`AGENTS.md`](AGENTS.md)：维护红线与逐模块踩坑细节（**基于当前仓库改代码前必须先读**）。
- [`DEVNOTES.md`](DEVNOTES.md)：历史版本、验证数据、排障记录与设计取舍。
- [`.agents/SKILLS/limitless网站样式设计风格说明.md`](.agents/SKILLS/limitless网站样式设计风格说明.md)：limitless 网站（网页侧）的视觉规范，本 App 的原生风格与它同源。

> 适用范围：新 App 与当前项目同属 Android 原生 WebView 壳，面向 limitless 站点或同风格站点。若新 App 是 iOS/桌面/服务端项目，只需参考其中的产品原则、设计令牌与质量流程，「开发环境」「架构基准」两节不适用。

---

## 1. 产品基线与设计原则

### 1.1 产品定位（基准）

- **是什么**：limitless 站点（`limitless.net.cn`）的轻量 Android 网页壳客户端，纯 Android framework Java + 原生 WebView。
- **不是什么**：不是混合框架应用，不引入 AndroidX、Kotlin 标准库、Gradle 或任何第三方 SDK；APK 约 300 KB。
- **核心能力**：开屏手绘动画 + 串行加载、全面屏 WebView、模糊快照侧栏与可排序收藏、手势与悬浮球、线性马达触感、离线缓存当前页为自包含单文件 HTML、自动更新、内置原生协议页。
- **价值观红线**：
  1. 零遥测、无广告、不扫描用户文件、不做用户画像。
  2. 最小权限：仅 `INTERNET`、`VIBRATE`、`REQUEST_INSTALL_PACKAGES`；其中震动与安装权限仅服务触感和自更新。
  3. 用户同意隐私协议之前**零网络请求**；不加载首屏、不自动检查更新。
  4. 默认值保守、设置可关：触感可关、自动更新可关、开屏动画可关、页面数据只落在应用私有目录/SharedPreferences。
  5. 轻量优先：能用平台 API 解决不引库；每加一个依赖都要证明它值得增加体积与维护面。

### 1.2 平台与语言基线

| 项 | 基准值 |
| --- | --- |
| 最低系统 | Android 7.0（API 24） |
| targetSdk | 34 |
| 编译语言 | Java 8（`javac --release 8`，无 Kotlin） |
| 编译 classpath | API 35 `android.jar`（`sdk/android-35/`） |
| 资源链接 | API 23 `android.jar`（规避 Debian `aapt2` 2.19 无法解析 API 35 `resources.arsc` 的问题） |
| 构建系统 | 无 Gradle，`build.sh` 手写流水线 |
| 资源 | 原生 `res/`：XML 布局、纯 vector drawable、位图、raw 文本与 JS |

### 1.3 单一真相源（SSOT）约定

新项目请沿用同一套「写入口唯一」规则：

| 关注点 | 唯一真相源 | 派生/读取方 |
| --- | --- | --- |
| 版本号 | `version.properties`（`VERSION_CODE` / `VERSION_NAME`） | `build.sh` 传给 `aapt2`；应用内用 `AppInfo.versionName(context)` 从 PackageManager 读；`AndroidManifest.xml` 不写版本 |
| 用户设置键与默认值 | `AppSettings` | 所有 Activity / View 只通过 getter/setter 读写，范围在 getter/setter 两端 clamp |
| 颜色 / 字体 / 尺寸 | `res/values/colors.xml`、`styles.xml` | 布局与代码引用资源，不在代码里另存一份色值 |
| 触感效果表 | `Haptics` 的常量、`E_*` 表与 `spec()` | 所有调用点只传语义常量，不直接调 `Vibrator` / `performHapticFeedback` |
| 协议正文 | `docs/*.md` | `tools/build_legal_pages.py` 同步为 `res/raw/legal_*.txt`，`PrivacyActivity` 用 `openRawResource` 原生渲染 |
| 构建工具版本 | `sdk/README.md` | `build.sh` 默认路径与此清单一致 |
| 页面留白脚本 | `PageInsetScript.java` | `MainActivity` 注入；`tools/verify_edge_to_edge.py` 校验 |

---

## 2. 风格控制

风格控制分三层：**视觉令牌**、**交互与动效**、**工程风格**。新 App 可以换品牌色与资产，但建议保留同一套克制原则。

### 2.1 总体视觉语言

一句话：**浅灰纸面 `#EFEFEF` 上悬浮白色圆角卡片，近黑 `#1E1E1E` 细描边 + 柔和阴影，黑白翻转反馈，蓝色只做网页侧点缀。**

- App 原生界面是**单色系**：`#EFEFEF` / `#FFFFFF` / `#1E1E1E`，辅以 `#666666` 次级文字、`#F9F9F9` 卡片底、`#CCCCCC` 边框或深色按钮描边。
- 强调靠**黑白反转**（近黑底 + 浅色字）而不是彩色高亮；彩色（网站规范里的蓝 `#0066FF`、红 `#FF3333`、琥珀 `#DE9701`、绿 `#42A66C`、洋红 `#E6007E`、黄 `#FFD100`）留给网页内容和极端状态提示，不在原生控件上大面积铺。
- 禁止使用 Material 默认紫色/蓝色主题色、禁止默认按钮阴影和 `textAllCaps`。

#### 色板（基准 `res/values/colors.xml`）

| 令牌 | 值 | 用途 |
| --- | --- | --- |
| `splash_bg` / `icon_bg` | `#EFEFEF` | 窗口背景、开屏底、图标底 |
| `white` | `#FFFFFF` | 卡片/反白文字 |
| `ink` / `accent` | `#1E1E1E` | 主文字、主强调、控件激活色 |
| `ink_soft` | `#666666` | 次级文字、分区标题、未激活控件 |
| `ink_light` | `#F7F7F7` | 浅色文字/浅底 |
| `card_bg` | `#FFFFFF` | 卡片 / `bg_dialog` 弹窗底 |
| `ink_muted` | `#999999` | 页脚提示 |
| `preview_bg` | `#E5E5E5` | 预览/占位底 |
| `button_ripple` | `#261E1E1E` | 浅色按钮水波纹 |
| `fab_ripple` | `#331E1E1E` | 悬浮按钮水波纹 |
| `button_dark_bg` / `button_dark_text` / `button_dark_border` | `#1E1E1E` / `#EFEFEF` / `#CCCCCC` | 深色按钮（反白强调） |
| `drawer_scrim` | `#24000000` | 抽屉遮罩 |
| `drawer_divider` | `#1F1E1E1E` | 1 dp 分隔线、收藏分隔 |

网页侧卡片四要素（供新 App 内嵌页面或说明页参考）：白底 `#fff`、圆角 `10px`、边框 `1px solid #1e1e1e`、阴影 `0 0 4px rgb(18 18 18 / 15%)`；嵌套层用 `#efefef` / `#fff` 交替；控件边框 `#ccc`；hover/active 黑白翻转、过渡 `0.3s`。

### 2.2 原生组件规范（基准 `styles.xml`）

| 组件 | 规范 |
| --- | --- |
| 主题 | `android:Theme.Material.Light.NoActionBar`；`windowBackground=@color/splash_bg`、primary/accent=`@color/ink`；主界面随后 runtime 设系统栏透明（见 §5.4） |
| 按钮 `Limitless.Button` | 高 44 dp；`sans-serif-medium`；14 sp；左右 padding 10 dp；`textAllCaps=false`；`minWidth/minHeight=0`；清除 `backgroundTint` 与 `stateListAnimator` |
| 按钮变体 | `.Outline`（浅底 + 近黑描边 + 近黑字）、`.Dark`（近黑底 + `#EFEFEF` 字）、`.Filled`（近黑底 + 白字） |
| 卡片 `Limitless.Card` | 竖排、`match_parent`/`wrap_content`、`card_bg` 圆角背景、padding 16 dp |
| 分区标题 `Limitless.Section` | 13 sp、`sans-serif-medium`、`letterSpacing=0.08`、`ink_soft`、上 18 dp / 下 8 dp |
| 标签 / 说明 | Label：15 sp `sans-serif-medium` `ink`；Value：13 sp `ink_soft` |
| 分隔线 | 1 dp、`drawer_divider` |
| 抽屉默认外观 | 不透明度 25%、磨砂 30 dp、宽度 70%（可调 0–100% / 0–30 dp / 60–90%），颜色默认 `#FFEFEFEF` |
| 悬浮按钮 | 圆形、边缘吸附；显示模式：默认显示（上滑出现/下滑隐藏）、默认隐藏、持续显示 |
| 对话框 | 统一 `LimitlessDialog` 卡片弹窗（`res/layout/dialog_card.xml` + `MaxHeightScrollView`）：`bg_dialog`（`#FFFFFF`、14dp 圆角、1dp `ink` 描边）、可滚动正文（最大 62% 屏高）、底部深色实心圆角按钮 `Limitless.DialogButton`（继承 `Limitless.Button.Dark`，`#1E1E1E` 底、`#EFEFEF` 字、14dp 圆角、44dp 高，1–2 个横向等宽、3 个纵向整行，按钮间距 10dp）；禁止使用原生 `AlertDialog` 外观 |
| 富文本 | 需要粗体标签的文案用字符串资源里的 `<b>...</b>`（aapt2 编译成 styled string），不要在 Java 里拼 Spannable 富文本 |

### 2.3 文案与资源风格

- 所有用户可见文案放 `res/values/strings.xml`，一个语义一个键；错误提示文案唯一（例如收藏标题空/URL 非法/重复各一条）。
- 注释、文档、默认交互语言用中文；代码标识符用英文。
- 注释/说明里**不要写具体版本号**来标记当前行为或历史来源；需要引用历史时用「旧速度/旧基线/历史快照」或 git tag。
- 图标优先手写/生成的 vector drawable（`ic_menu_*.xml`、`ic_*.xml`），线宽与端帽统一；位图资产放 `assets-src/` 留源文件。
- 写入仓库的 PNG/GIF/JPEG 不得携带文本/EXIF/XMP/时间元数据；外源图先跑 `python3 tools/verify_image_metadata.py --fix`，提交前再跑一次确认全 PASS。

### 2.4 交互与动效规范

- **触感是风格的一部分**：点按、链接、开关、滑块刻度、手势阈值、抽屉开关、收藏增删、开屏笔画与加载旋转都有语义化触感；没有「无反馈的裸点击」。
- **动效克制**：除了开屏墨迹动画外，界面动画以淡入淡出、位移动画为主；不堆叠多层同时动画；抽屉开关关闭后立即复位状态。
- **开屏签名**：手写「∞」+ 手写词 + 划线，1750 ms 后进入加载态（∞ 滑到屏幕中心、缩小到 0.92、1500 ms/圈旋转），页面就绪或 12 s 兜底后 420 ms 淡出。品牌资产可换，节奏方法论可复用（见 §5.1）。
- **手势反馈**：横滑 16 dp 起报进度、56 dp 武装（arm）并补发 `ACTION_CANCEL`，**松手时才执行动作**；拖动中底部胶囊提示，松手后停留 500 ms 再 180 ms 淡出，中途转纵向取消则 120 ms 快速淡出；提示位置避让 `insetBottom + 72 dp`。
- **触感强度**：三档 轻柔 0.60 / 标准 0.85（默认）/ 强劲 1.00；系统原生触感不加成强度。

### 2.5 触感引擎风格约束（`Haptics`）

- 唯一入口 `Haptics.play(context, EFFECT[, intensity])`；后台线程（如 JS bridge 线程）必须由 `Haptics` 内部 post 回主线程。
- 每个有触感的 Activity 在 `onResume` 调 `Haptics.setAnchor(getWindow().getDecorView())`；锚点用 `WeakReference<View>`。
- 派发顺序不可改：
  1. `preferredNativeFeedback`（系统原生常量，OEM 调校）→
  2. `tryComposition`（API 31+ 线性马达原语组合，逐原语回退）→
  3. `fallbackNativeFeedback`（旧系统用 `GESTURE_START/END`、`CONTEXT_CLICK`、`CLOCK_TICK`、`VIRTUAL_KEY` 兜底）→
  4. `tryPredefined`（`EFFECT_CLICK/DOUBLE_CLICK/TICK/HEAVY_CLICK`）→
  5. `buildWaveform`（振幅波形回退）。
- API 隔离：外层 `Haptics` 不直接引用 `VibrationEffect.Composition`、`VibratorManager`、`VibrationAttributes`、`createPredefined` 等新类型，分别放进 `PrimitivesApi30` / `PredefinedApi29` / `Api30Vibration` / `Api31` 内部类；外层原语 ID 用纯 int，由 `verify_haptics.py` 对照 `android.jar` 校验。
- 新增效果流程：`Haptics` 加语义常量与 `E_*` 表 → `spec()` 写原语组合与同节奏波形回退 → 按需补 `preferredNativeFeedback` / `fallbackNativeFeedback` / `predefinedForEffect` → 调用点只传常量 → 更新 `tools/verify_haptics.py` 的 `EFFECTS` 与映射表。
- `DRAWER_TAP`、`LOGO_TAP` 等满量程效果**不要**写进 `preferredNativeFeedback`（原生常量不乘强度档位，会盖掉当前档位最强），但必须保留 `fallbackNativeFeedback`（API 30+ `CONFIRM`，旧系统 `CONTEXT_CLICK`）与 `predefinedForEffect`（`EFFECT_HEAVY_CLICK`），否则无原语设备会退化成普通波形。
- 开关类效果的顺序：关开关时先播 `TOGGLE_OFF` 再写入 false；开时先写入 true 再播 `TOGGLE_ON`。
- 禁止绕过 `Haptics` 直接 `Vibrator.vibrate()` / `performHapticFeedback()`；禁止用 `View.OnLongClickListener` 触发框架默认 `LONG_PRESS` 震动（会绕过开关和强度），长按计时自行 `postDelayed`。

### 2.6 工程风格（代码层）

- 先读后写：修改前先看 `AGENTS.md` 对应章节与现有实现，找可复用代码，不重复造轮子。
- 精准手术刀：一次修改只针对一个需求或一个区域；结构性问题用重构，不写特例兜底。
- 不写只调用一次的私有 Helper（除非能明显拆小复杂方法）；单个类别太胖（`MainActivity` 大是历史现实，新项目建议把抽屉、离线缓存、更新等按职责拆出去，通过组合/回调协作）。
- 测试先行或同步：稍复杂逻辑写进 `tools/` 的宿主测试或校验脚本，并保留；不在终端里一次性跑大段临时测试代码。
- 改常量/文案/资源后，同步所有镜像位置（例如开屏时间轴同时出现在 `SplashView.java`、`render_preview.py`、`make_infinity_order.py`、`verify_infinity_order.py`、`verify_splash_pacing.py`）。
- 功能变化同步更新 `README.md`；发布变化更新 `DEVNOTES.md`。
- 代码注释记录组件级经验，项目级通用经验写 `AGENTS.md` 或 `.agents/skills/`。

---

## 3. 开发环境与构建

### 3.1 工具链

| 工具 | 要求 | 用途 |
| --- | --- | --- |
| OS / Shell | Windows 桌面（非 Android 系统）下的 Git Bash，或 Linux、WSL（`build.sh` 需要 `bash`、`zip`、`find`） | 构建与签名 |
| JDK | 17+（`javac` / `java` / `jar`） | 编译 Java 8 字节码、运行 D8 |
| `aapt2` | 2.19（Debian/Ubuntu 包 `aapt`） | 编译与链接资源 |
| `zip` | Info-ZIP | 把 `classes.dex` 打进 APK |
| `zipalign` | Android build-tools（Ubuntu 包即可） | 4 字节对齐 |
| `apksigner` | 支持 v2/v3 签名 | 签名与验签 |
| D8 | 8.6.2（`sdk/build-tools/lib/d8.jar`） | dex 编译 |
| Python 3 | 3.10+，`numpy`、`Pillow` | 回归校验脚本与预览/图标生成 |
| Node.js | 任意 LTS | 跑 `tools/edge_inset_harness.js` 与 `node --check` |

> 当前开发环境说明：项目现为 Windows 桌面环境开发（非 Android 系统，无 Android 运行时或真机环境）；早期曾在 Android 手机上开发/验证，相关说明仅作历史参考。桌面可完成源码编辑、APK 构建、宿主静态/编译校验与发布；依赖 Android 运行时的测试（真机安装、WebView、输入法、触感、系统权限等）无法在本机直接执行，需由负责人按需在真机验证。

Android SDK 的 `platforms;android-35`、`build-tools` 可用 SDK Manager / `sdkmanager` 获取，只需把 `android.jar` 和 `d8.jar` 复制到 `sdk/android-35/`、`sdk/build-tools/lib/`。`sdk/` 下除 `sdk/README.md` 外全部被 `.gitignore` 忽略；换工具必须按 `sdk/README.md` 同步版本、字节数与 SHA-256。

Debian/Ubuntu 起步命令：

```sh
sudo apt install openjdk-17-jdk-headless aapt zip zipalign apksigner libandroid-23-java
```

> 说明：`aapt2 link` 用 API 23 的 `android.jar`，`javac` 与 D8 用 API 35 的 `android.jar`。这是 Debian `aapt2` 2.19 对 API 35 `resources.arsc` 的兼容折中；如果新环境 `aapt2` 版本更新、`-I` 可直接用 API 35 jar，可把 `COMPILE_PLATFORM_JAR` 指过去并同步更新文档与校验清单。

### 3.2 构建流水线（`build.sh`）

```text
read version.properties
  -> aapt2 compile --dir res
  -> aapt2 link --manifest AndroidManifest.xml --min-sdk 24 --target-sdk 34 --version-*
  -> javac --release 8 (gen + src)
  -> d8 --release --min-api 24
  -> zip classes.dex into APK
  -> zipalign 4
  -> apksigner sign (v1 on, v2 on, v3 on, v4 off)
```

- 产物：`dist/Limitless-<VERSION_NAME>.apk`；无签名材料时输出 `-unsigned.apk`。
- 可覆盖环境变量：`ANDROID_JAR`、`COMPILE_PLATFORM_JAR`、`D8_JAR`、`KEYSTORE`、`KS_TYPE`、`KS_ALIAS`、`KS_PASS_FILE`、`KEY_PASS_FILE`（以及直接 `KS_PASS` / `KEY_PASS`）。
- 缺文件时脚本会打印 `missing: <path>` 并以状态 1 退出，不会自动下载。

### 3.3 签名与包名（新 App 必改）

- 当前基准的签名材料在 `signing/`（**不入库**）：`lapp.pfx`（PKCS12，别名 `1`，空密码）、证书 RSA 2048、主题 `CN=app.limitless.net.cn`、有效期至 2046-12-14、SHA-256 `892d6ac9…`。
- **新 App 必须是新包名 + 新证书**，不要复用旧私钥；`signing/`、`*.p12/*.pfx/*.jks/*.pem/*.key` 永远不进仓库。
- 同一包名后续升级必须同一把私钥；换签名后旧版本无法覆盖升级，必须先卸载。
- `UpdateApkProvider` 的 `android:authorities` 当前为 `cn.net.limitless.updates`，新 App 必须换成自己的唯一 authority（如 `<your.package>.updates`）。

### 3.4 清单基准（`AndroidManifest.xml`）

- 权限只有 `INTERNET`、`VIBRATE`、`REQUEST_INSTALL_PACKAGES`。
- `application`：`allowBackup=false`、`fullBackupContent=false`、`usesCleartextTraffic=false`、`supportsRtl=true`、`icon/label/theme` 引用资源。
- `MainActivity`：`launchMode=singleTask`、`exported=true`、`windowSoftInputMode=adjustResize`、声明 `configChanges` 覆盖旋转/屏幕尺寸/键盘/导航/uiMode（自行处理配置变化并重注入页面样式）。
- `SettingsActivity`、`PrivacyActivity`：`exported=false`，同样 `adjustResize` 与 `configChanges`。
- `UpdateApkProvider`：`exported=false`、`grantUriPermissions=true`。
- 仅 `version.properties` 决定版本，Manifest 不写 `android:versionCode/versionName`。

---

## 4. 架构与模块基准

### 4.1 目录结构

```text
src/cn/net/limitless/     Java 源码（单包，纯 framework）
res/layout|drawable|raw|values|mipmap  原生资源
docs/                     用户协议/隐私协议 Markdown（唯一源）
assets-src/               图标与品牌图源文件
tools/                    回归校验、宿主测试、预览与图标生成脚本
preview/                  开屏/图标预览图与 GIF
sdk/README.md             构建工具版本与校验和清单（其余 sdk/ 忽略）
signing/                  本地签名材料（忽略）
AndroidManifest.xml       清单
version.properties        版本号唯一来源
build.sh                  无 Gradle 构建脚本
AGENTS.md                 维护红线
DEVNOTES.md               历史记录与踩坑
DEVELOPMENT_GUIDE.md      本文档
```

### 4.2 模块职责（按当前源码）

| 文件 | 职责 |
| --- | --- |
| `MainActivity.java` | 主壳：开屏与加载调度、隐私弹窗、WebView 配置与客户端、错误页、全面屏 insets、侧栏与收藏、手势提示、离线缓存调度、触感桥注入、更新入口、返回键与生命周期 |
| `ScrollAwareWebView.java` | 自定义 WebView：滚动上报、横滑进度/武装/松手回调，不直接决定动作归属 |
| `SplashView.java` | 手绘开屏、融解加载态、播放头时钟（步长上限）、帧间隔环、开屏/加载触感节拍、完成回调 |
| `Haptics.java` | 触感引擎：效果表、原生→原语→兜底→预定义→波形派发、能力缓存、API 隔离 |
| `WebHaptics.java` | WebView 内链接/按钮点击的 JS bridge（两个无参方法、45 ms 限频、`isTrusted` 过滤） |
| `AppSettings.java` | SharedPreferences 唯一入口：键常量、默认值、范围 clamp、旧键迁移 |
| `SettingsActivity.java` | 设置页：侧栏项显隐、滑动模式、悬浮球、收藏长按时长、开屏开关、触感开关与强度、自动更新、协议/备案/关于 |
| `PrivacyActivity.java` | 原生 TextView + `LegalMarkdown` 渲染协议页，链接走 `LinkSpan` |
| `LegalMarkdown.java` | Markdown 子集解析为 `SpannableStringBuilder`（标题/引用/列表/表格/粗体/行内代码/链接/内联 `<a>`） |
| `AboutDialog.java` | 关于卡片弹窗、GPLv3/组件/官网外链/复制网址链接（加粗无下划线可点击）、版本读取 |
| `LimitlessDialog.java` | 统一卡片弹窗（标题、可滚动正文/自定义内容、等宽文字按钮、`Spanned` 链接自动可点、窗口尺寸与 dim） |
| `MaxHeightScrollView.java` | 弹窗长正文的最大高度滚动容器 |
| `AppInfo.java` | 从 PackageManager 读版本名 |
| `FloatingBallView.java` | 悬浮球：拖动、吸附边缘、安全 inset、显示模式、自定义长按计时 |
| `DrawerFavorites.java` | 收藏模型与 JSON 持久化（`{title,url}`，离线时加 `"offline":true`） |
| `BackdropView.java` / `BlurUtils.java` / `MenuTintView.java` | 抽屉模糊快照绘制、模糊算法、颜色/不透明度蒙层 |
| `PageInsetScript.java` | 注入页面的安全区 CSS 与顶部白色遮罩脚本（body border + 内联 `!important` + `<style>` 双保险） |
| `OfflineStore.java` | SHA-256(url) 文件名、合成 URL、快照删除与映射 |
| `OfflineSnapshotScript.java` | 读取并执行 `res/raw/offline_snapshot.js` |
| `OfflineBridgeHost.java` | WebView 上持久注册的 JS 桥宿主（`LimitlessOffline`），未激活时全部拒绝 |
| `OfflineSnapshotBridge.java` | 单次捕获状态：抓资源、Cookie/UA/Referer、并发下载、16/32 MiB 限制、分块写入 `.part` 后原子改名、清理 |
| `UpdateInfo.java` | 版本文件解析与数字段版本比较（纯 Java，可宿主测试） |
| `UpdateManager.java` | 启动/手动检查、忽略版本、下载 APK 到 `cacheDir/updates`、未知来源权限跳转与续装 |
| `UpdateDialog.java` | 更新提示框：当前版本/最新版本/可复制下载链接/更新说明/更新/忽略/关闭 |
| `UpdateApkProvider.java` | 非导出只读 `content://` Provider，把 APK 交给系统安装器 |

### 4.3 数据与状态

- SharedPreferences 名称 `limitless_prefs`（新 App 换成自己的名字）。键名带语义与版本后缀（如 `privacy_agreed_v1`、`drawer_favorites_v1`），避免后续改结构冲突。
- 设置读写集中在 `AppSettings`：getter 读出来也要 clamp；旧键迁移（例如悬浮球旧布尔键迁到三态模式）也放在这里。
- 收藏**只在 key 不存在时**播种默认三项；用户移除全部后保存为 `[]`，不能删 key 或空列表再播种。
- 离线快照保存在应用私有目录（无存储权限），文件名 = `sha256(trim(url))` 的 64 位小写 hex + `.html`；写入同目录 `.html.part` 后 `renameTo` 原子替换；失败/取消删除临时文件。
- 不使用数据库、不申请外部存储权限；图片选择/文件上传走系统文件选择器（`ACTION_GET_CONTENT` / `OpenDocument` 类流程）。

### 4.4 线程模型

- UI、WebView、动画、触感派发只在主线程；`WebHaptics` 的 `@JavascriptInterface` 线程调用 `Haptics.play` 后由其 post 回主线程。
- 离线捕获：JS 在页面内完成克隆与资源内联，原生桥用固定 4 线程池下载资源，`OfflineSnapshotBridge` 结束后立即清空内存缓存并 `shutdownNow` 线程池。
- 更新下载：`ExecutorService` 后台写 `.part` + Content-Length 校验 + rename；UI 回调回主线程。
- 截图模糊：`PixelCopy` 在 API 24+ 走异步回调，失败/取消释放 bitmap。

---

## 5. 关键功能基准与注意事项

以下每条都是当前项目踩过坑后的结论；新 App 可以裁剪功能，但保留的功能建议遵守同样约束。

### 5.1 启动、开屏与串行加载

- **红线：开屏动画期间不得加载首屏页面。** `MainActivity.onCreate` 在 `animateSplash && privacyAgreed` 时只能 `splashView.whenIntroComplete(() -> loadInitialPage())`。`loadInitialPage()` 必须在 `webView.loadUrl(lastUrl)` 之前，当 `!splashGone && splashView != null` 时调用 `splashView.startLoading()`。
- 分支：用户未同意隐私 → `schedulePrivacyPrompt(animateSplash)`，同意后再 `loadInitialPage()`（同样先进加载态）；关闭开屏动画 → 立即 `loadInitialPage()`（无加载态）；`onPageFinished` / `onReceivedError` / 12 s 兜底 → `scheduleSplashDismiss()` → `splashView.dismiss()` → 420 ms 淡出。
- 原因：开屏期间并行 `loadUrl` 会与动画争抢 CPU/GPU/主线程/无线，表现为正常网络偶发顿、飞行模式反而顺滑；调动画参数无法解决。
- 时间轴基准：手记 30+280、无穷 190+600、手写词 700+850、划线 1430+310、`INTRO_MS=1750`、加载溶解 300 ms、滑移 480 ms、旋转周期 1500 ms、`LOADING_MAX_MS=60000`（12 s 兜底先结束）、淡出 420 ms。
- 加载态绘制红线：每帧只画 1 次 ∞ 位图（溶解期额外 3 次 paint-alpha），不用 `saveLayer`/`ColorMatrix`/每帧 `new`，不要把 intro reveal 循环重放当加载动画；旋转支点按资产 alpha 加权质心动态计算，不写死。
- 时钟：播放头 = `min(墙钟间隔, 最近 9 帧中位 × 1.25)`，8–50 ms 夹取，<5 帧用 16 ms 预热，>80 ms 不入环；首帧/恢复首帧只记时间戳；暂停/隐藏/分离重置时钟。不要退回纯墙钟。
- 若新 App 换品牌资产或时间轴，必须同步修改 `SplashView.java`、`tools/render_preview.py`、`tools/make_infinity_order.py`、`tools/verify_infinity_order.py`、`tools/verify_splash_pacing.py`，重新生成 `preview/` 并重跑校验。
- 注意：`verify_splash_pacing.py` 会按字节码检查 `MainActivity$1`（whenIntroComplete 回调）和 `MainActivity$2`（12 s 兜底）；不要在 `onCreate` 里新增匿名类，新监听器写成命名内部类或放到 `onCreate` 之后的方法里。

### 5.2 隐私 gate 与协议页

- 隐私未同意：不加载页面、不检查更新、不写同意状态；弹窗提供“同意并继续”/“暂不同意”与两份协议入口。
- 协议正文唯一源是 `docs/privacy-policy.md`、`docs/user-agreement.md`，由 `tools/build_legal_pages.py` 同步到 `res/raw/legal_privacy.txt`、`res/raw/legal_user_agreement.txt`；`PrivacyActivity` 用 `openRawResource` 读取、原生 `TextView` + `LegalMarkdown` 渲染。
- **不要**改回 WebView 加载本地/合成 HTML，也**不要**放回 `assets/`（真机上都有过打不开的失败案例）；原生 TextView 方案完全离线、无 WebView/网络栈依赖。
- 协议内本站链接（`limitless.net.cn` 及子域，http 自动升级 https）走 `MainActivity.openUrlInApp` → `EXTRA_OPEN_URL` Intent → `onNewIntent`（首屏未加载/未同意时先记入 `lastUrl`，等条件满足再加载）；站外链接与 `mailto:` 交给系统。`isSiteHost` 只在 `MainActivity` 定义一份。
- 新 App 必须替换协议正文、本站域名、备案号与生效日期等；修改后跑 `python3 tools/build_legal_pages.py` 与 `python3 tools/verify_legal_pages.py`。

### 5.3 主 WebView 浏览

- 只允许站点域名及子域在主 WebView 内打开；站内 http 自动升级 https；`target="_blank"`、`window.open()`、下载、站外链接交给系统浏览器。
- 禁用明文流量（`usesCleartextTraffic=false`）与混合内容；关闭系统强制深色反色与备份。
- 错误页带“重试”按钮并绑定 `retryLoad()`；渲染进程异常退出自动重载；返回键先走网页历史，无历史时双击退出；系统文件选择器完成上传。
- 注入 `WebHaptics.install(view)` 到 `onPageCommitVisible`/`onPageFinished`；要求 `MainActivity.LimitlessClient.onPageCommitVisible` 方法体仍以 `applyPageInsets(); }` 结尾（`verify_edge_to_edge.py` 正则检查），`WebHaptics.install(view);` 放在它之前。
- JS bridge 红线：`OfflineBridgeHost` 必须在页面加载前一次性 `addJavascriptInterface(new OfflineBridgeHost(), "LimitlessOffline")`；不要在点击离线缓存时对已加载页面临时 add/remove，Android/Chromium 规定桥变更要到下一次页面加载才对 JS 可见。未激活时宿主所有网络/写入方法直接拒绝。

### 5.4 全面屏与键盘

- 全程 edge-to-edge：API 30+ `setDecorFitsSystemWindows(false)`，API 24–29 `LAYOUT_STABLE | LAYOUT_FULLSCREEN | LAYOUT_HIDE_NAVIGATION`；状态栏/导航栏透明，API 29+ 关闭对比度强制，API 28+ 去分割线并允许挖孔区短边绘制。
- 根视图 insets 监听取 `systemBars() | displayCutout()` 四边；API 24–27 用 `getStableInset*()` 四边；API 28–29 再与 `DisplayCutout.getSafeInset*()` 取 max。四边同时作用到进度条边距、错误页 padding、抽屉内容 padding、`FloatingBallView.setSafeInsets(l,t,r,b)`。
- 返回给子视图的 insets 用 `WindowInsets.Builder` 把 `systemBars() | displayCutout()` 置为 `Insets.NONE`，保留 IME insets 原样交给 WebView；不要返回 `WindowInsets.CONSUMED`。
- **红线：键盘弹出时不要根据 IME insets 修改 WebView 原生尺寸**（不加 padding/margin/改高度）；否则 Chromium 输入连接失效、键盘立刻收起。WebView 声明 `focusable=true`、`focusableInTouchMode=true`，Manifest 保留 `adjustResize`。
- 网页背景铺满靠页面内 body padding/border 注入（`PageInsetScript`）：上下用随文档滚动的白色 CSS border = inset + 12 dp，左右加 padding = inset；顶部另有 `position:absolute` 白色遮罩 `#__limitless_app_top_edge` 盖住向上溢出的页头（不要改 `fixed`，不要加 `pointer-events:none`）；所有样式用 `<style id="__limitless_app_edge_insets">` + body 内联 `!important` 双写防 CSP，重算从 `window.__limitlessAppEdgeInsets` 存的原值起算，不累加。
- 不要在 `MainActivity.onCreate` 里新增匿名类，监听器用命名内部类（`EdgeInsetsListener`、`EdgeLayoutListener`），旋转/宽度变化重新注入页面样式。
- 验证：`python3 tools/verify_edge_to_edge.py`（静态 + javac 编译 `PageInsetScript` + Node DOM mock，当前 76/76）、`verify_infinity_order.py`（57/57）、`verify_splash_pacing.py --label new --out-dir scratch/verify6`（84/84）。

### 5.5 侧栏、收藏与悬浮球

- `setupDrawer()` 只登记 `drawerCommands`（图标/标题/可隐藏 id/动作）；`rebuildDrawerMenu()` 按 `AppSettings.isDrawerItemVisible` 重建全部行、收藏分隔符（仅收藏非空，隐藏最后一个功能按钮自带分隔线）与收藏行；最后 `updateDrawerTone` 统一上色。不要在 `setupDrawer` 里直接 `drawerMenu.addView` 绕过描述表。
- 可隐藏项只有 `HIDEABLE_DRAWER_ITEMS`（刷新/分享/复制链接/收藏此页面/离线缓存/内置浏览器/退出）；首页与设置永远显示；偏好键 `drawer_item_hidden_<id>` 默认 false；只通过 `isDrawerItemVisible` / `setDrawerItemVisible` 读写。侧栏“收藏此页面”与长按悬浮按钮共用 `addCurrentPageToFavorites()` 预填确认框；对应设置开关 `drawer_visible_favorite`。
- **红线：透明抽屉容器不要加 `elevation` / `outlineProvider` / 自定义 outline 投阴影**。模糊底图 `drawer_backdrop` 与容器是兄弟层，elevation 阴影会透过半透明内容形成四周内缩暗框（低不透明度最明显，100% 被蒙层盖住，极易误判为模糊半径或网页卡片问题）。想要投影只能放在有独立不透明背景的层上。
- 抽屉背景是打开前截取的当前页面固定模糊快照（`PixelCopy`），打开期间不随网页滚动刷新；颜色/不透明度/模糊 dp/宽度变化后必须验证 0% / 50% / 82% / 100% 不透明度 × 60% / 82% / 90% 宽度。
- 收藏当前页的触发是**长按 APP 悬浮圆形按钮**（`FloatingBallView.setOnLongPressListener` 或自定义回调），不是长按侧栏功能行；长按计时用 `AppSettings.getFavoriteLongPressMs(context)` + `postDelayed`，移动超过 touch slop 取消；UP/CANCEL/onDetachedFromWindow 移除回调；长按松手不触发点击；确认对话框保存成功才播 `FAVORITE_ADD` 并重建菜单。
- 确认对话框预填当前标题与 URL、可编辑；校验标题非空、仅 http/https、URL 去重；失败播 `ERROR` + `setError` 不关闭；取消播 `TAP`。
- 收藏拖动排序不用框架拖拽、不在拖动中 remove/add 触摸视图：自计时长按，`translationY` 跟随 + 其它行让位，目标索引用 `drawerMenu.getLocationOnScreen + row.getTop()`（不受 translation 影响），松手/取消恢复 translation；**未移动松手才弹重命名/移除菜单**，移动后松手才保存顺序；`computeFavoriteDropIndex` 结果同时用于 `favorites` 与 `favoriteRows` 保持一一对应。开始拖动要 `requestDisallowInterceptTouchEvent(true)`。
- 删除收藏先保存列表再 `OfflineStore.deleteSnapshot`（不额外确认）；`withTitle` 保留 offline；离线收藏用 `ic_menu_offline`，普通收藏用 `ic_menu_bookmark`；删除收藏播 `FAVORITE_REMOVE`，拖过一格播 `REORDER_TICK`。
- 侧栏 logo 800 ms 内连续点击 5 次启动无限自转（周期 1200 ms），关闭抽屉时取消并复位；每下 `LOGO_TAP`，第 5 下改为 `LOGO_SPIN`（不再播 `TAP`）；这两个效果不要写进 `preferredNativeFeedback`，但必须保留 fallback 与 predefined（见 §2.5）。

### 5.6 手势与悬浮球

- 横滑在 `ScrollAwareWebView.dispatchTouchEvent` 里检测：16 dp 起报进度、56 dp 武装、1.5× 横向优势；武装后补发 WebView `ACTION_CANCEL` 并吞后续 MOVE，**动作只在 ACTION_UP 时执行**，UP 时重新用最终位移确认 ≥56 dp 且横向占优，否则只收提示不执行。
- 手势归属统一在 `MainActivity.resolveSwipeAction` / `onHorizontalSwipe`，按 `AppSettings.getGestureMode` 决定：网页导航模式（左滑前进/右滑后退，`canGoBack()==false` 时右滑回退到 `openDrawer()`）或拉出菜单模式（只响应右滑开抽屉）。WebView 与其他位置不要再各写一套判断。
- 提示层只是视觉反馈，不拦截触摸；“网页前进/后退”模式下无可执行动作时 `onHorizontalSwipeProgress` 返回 false。
- 悬浮球：四参数 `setSafeInsets(left, top, right, bottom)`；拖动 clamp 与 `snapToNearestEdge` 的左右 gap 都按 safeInset 算；偏好保存边缘（左/右/自由）与 x/y 比例；抽屉打开时临时隐藏；长按收藏计时器参考 §5.5。

### 5.7 离线缓存

- 流程：侧栏“离线缓存当前页” → 弹出 `dialog_offline_cache.xml` → `offlineBridgeHost.setActive(new OfflineSnapshotBridge(...))` → 执行 `res/raw/offline_snapshot.js`；120 s 超时、取消、`onPause`/`onDestroy` 都走 `cancelOfflineCapture`，清理 `.part`、`setActive(null)`，不改收藏。
- 脚本：临时 `scrollBehavior=auto` 从顶到底按视口步进滚动并还原位置；lazy 图片改 eager；等待图片、`document.fonts.ready`、MathJax `startup.promise` 与 Mermaid 渲染完成；MathJax 脚本存在但未加载成功或 Mermaid 有未处理占位时以 `CODE_RENDER` 失败，不保存未渲染公式/图表。
- 冻结：克隆 `documentElement`（不动实时页面），移除 `script`、`link`（样式表另转 `<style>`）、`base`、CSP/refresh meta、`on*`/`integrity`/`target` 等属性；`iframe/object/embed/video/audio` 外链与 `<source>` 去掉；锚点改绝对 URL（`#` 保留，`javascript:` 移除）；图片用 `currentSrc`（懒加载回退 `data-src` 等）并移除 `srcset/sizes`（srcset 放 data URL 会因逗号破坏语法）；2D canvas 转 PNG，WebGL canvas 直接移除让背景接管。
- 资源内联：`<style>` 用 `CSSOM cssRules` 序列化（保留动态注入的 MathJax 样式与 `insertRule`）；外部样式表经桥取文本、按 CSS URL 解析相对路径、递归内联 `@import`、重写 `url()`；内联 style 同样重写；`@font-face`、背景图、SVG `<image>/<use>`、video poster、`input[type=image]` 都转 data URL。
- 原生抓取：`CookieManager.getCookie`、WebView UA、Referer、`Accept-Encoding: identity`，仅 http/https，4 线程并发；单资源 16 MiB / 总计 32 MiB，超限置 `tooLarge`；404/410/204 返回空串（永久缺失），其他失败返回 `ERROR_SENTINEL`（首字符 `\u0001`，避免依赖 Java null 跨桥转换），JS 视为关键资源失败；CSS `url()` 404 用 `about:blank`，在线本就失败的 `<img>` 404 用透明 GIF。
- 写入：JS 把 `<!DOCTYPE html>\n` + `outerHTML` 按 512K 字符分块（不拆 UTF-16 代理对）调 `writeChunk`，原生写 `.html.part` 再 `renameTo` 原子替换 `<sha256(url)>.html`；不要通过 `evaluateJavascript` 返回值传整份大 HTML。
- 存储与查看：`OfflineStore` 合成 URL `https://offline.limitless.local/snapshot/<64位小写hex>`；`idFromViewUrl` 接受 `#fragment`/`?query` 但拒绝路径穿越；`shouldInterceptRequest` 对合成 URL 用 `FileInputStream` 返回 `text/html; utf-8` + `Cache-Control: no-store`；`offlinePageActive` 时拦截所有非主框架请求（主框架放行以便导航回在线页）；文件缺失返回 null 走 `onReceivedError` 显示专用错误页。
- 离线收藏点击始终加载合成 URL；`onPageStarted` 根据 URL 更新 `offlinePageActive` 与 `activeOfflineOriginalUrl`；`currentUrl()` 把合成 URL 映射回原始 URL 供分享/复制/刷新；`shouldOverrideUrlLoading` 与 `routePopupUrl` 在离线页只放行合成 URL，其他链接提示“离线页面仅支持页内跳转”。
- 收藏模型：`DrawerFavorites.Favorite` 的 `offline` 布尔值只在 true 时写 `"offline":true`；缓存成功升级已有普通收藏并保留自定义标题，已离线则更新并提示“已更新离线缓存”；失败不改收藏。
- 验证：`python3 tools/verify_offline_cache.py`（含 JS `node --check` 与 `OfflineStoreTest`）；修改捕获逻辑后用真实测试页 `?p=4952`（公式+Mermaid）与 `?p=4905`（quote+懒加载）人工回归。

### 5.8 自动更新

- 启动检查只在 `MainActivity.loadInitialPage()` 里调用 `UpdateManager.checkForUpdate(this, false)`：它本身只在开屏结束、隐私已同意后执行。不要挪到 `onCreate` 或开屏动画期间。
- 检查前判断 `AppSettings.isAutoUpdateEnabled()`；关闭自动更新时启动检查不得发任何请求。手动检查 `checkForUpdate(activity, true)` 不受自动开关限制，也不因版本被忽略而隐藏。自动检查仅在「版本严格更高且不等于 `getIgnoredUpdateVersion()`」时弹窗；弹窗点“关闭”不记录忽略，点“忽略此次”才写 `update_ignored_version`。
- 版本文件：`https://limitless.net.cn/forDown/LAPP/version`（下载型 UTF-8 文本，不是网页），第一行版本号（可带 `v`），第二行 APK 文件名，其余行更新说明。解析与比较在纯 Java `UpdateInfo`：按数字段比较（`10.0 > 2.0.5`，缺段=0，忽略 `v` 与段前导零），不要字符串比较。下载 URL = 固定目录 + 第二行文件名。宿主测试 `tools/UpdateInfoTest.java`，由 `python3 tools/verify_update.py` 编译执行。
- `UpdateDialog` 三按钮语义固定：更新（后台下载后尝试安装）、忽略此次（记录忽略版本）、关闭（仅关闭）。显示当前版本、最新版本、可点击复制的下载链接与可选更新说明（说明为空隐藏标题与正文）。
- 下载：后台 `ExecutorService`，写应用私有缓存 `cacheDir/updates/update.apk`（`.part` + Content-Length 校验 + rename），经非导出只读 `UpdateApkProvider`（`content://` + `FLAG_GRANT_READ_URI_PERMISSION`）交给安装器；不要用 `file://` / `Uri.fromFile`。
- 保留 `REQUEST_INSTALL_PACKAGES`；Android 8+ 无未知来源权限时先提示并跳 `ACTION_MANAGE_UNKNOWN_APP_SOURCES`，返回由 `UpdateManager.resumePendingInstall()` 续装；`MainActivity` 与 `SettingsActivity` 的 `onResume` 都接该钩子，新增 Activity 有安装入口也要接。
- 新 App 必须替换更新服务器地址、目录结构、自定义文件格式（若沿用三行格式则继续同步版本单一来源）、Provider authority 与包名。

### 5.9 设置、关于、备案与应用信息

- 设置页分区：侧边菜单、滑动操作、APP 悬浮操作按钮、开屏、触感反馈、其他、应用更新。“恢复默认外观”只重置外观键（菜单颜色/不透明度/模糊/宽度），不要重置触感键。
- 关于对话框版本读 `AppInfo`；版权/网站/标题/链接文案各用唯一字符串资源；GPLv3 / 组件列表 / 官网链接 / 网址四个链接统一 `appendLink` 加 `StyleSpan(Typeface.BOLD)`、无下划线可点击；官网链接点击用系统浏览器打开，末尾网址链接点击写剪贴板并提示。
- “其他”分区在隐私协议下方、关于上方有“应用备案信息”行：标题“应用备案信息”，内容含 ICP 备案号（加粗可点击 `ClickableSpan` + `LinkMovementMethod`，点击播 `Haptics.LINK` 并用 `ACTION_VIEW` 打开 `https://beian.miit.gov.cn/`）与公安备案状态；文案与链接各自独立字符串资源。新 App 必须替换成自己的备案信息。
- `LICENSE`（仓库根）与 `res/raw/gpl3.txt` 必须字节一致（官方 GPLv3 原文 35149 字节，SHA-256 `3972dc97…`）；改任意一个都同步另一个并跑 `verify_gesture_drawer.py`。

---

## 6. 新 App 的差异化与复用清单

### 6.1 必须替换为新 App 自己的内容

| 类别 | 当前基准值 | 新 App 要求 |
| --- | --- | --- |
| 包名 / applicationId | `cn.net.limitless` | 新包名；`R` 包与源码目录同步 |
| 应用名 / 图标 / 品牌图 | `Limitless`、∞ 手写开屏 | 新品牌资产；若换资产同步改生成脚本与校验阈值 |
| 主站域名 | `limitless.net.cn` 及子域 | 新站点域名；同步改 `isSiteHost`、`normalizeSiteUrl`、离线拦截/Cookie 相关判断 |
| 更新服务 | `https://limitless.net.cn/forDown/LAPP/` | 新目录/新格式，但保持单一版本来源与数字段比较 |
| 更新 Provider authority | `cn.net.limitless.updates` | `<new.package>.updates`（必须唯一） |
| SharedPreferences | `limitless_prefs` | 新名字 |
| 签名证书 | `signing/lapp-cert/lapp.pfx` | 新证书；不入库；更换签名需卸载旧版 |
| 协议正文 / 备案 | `docs/*.md`、陕 ICP 备… | 新主体、新备案号、新协议；同步 `res/raw` 并跑校验 |
| 关于/版权/链接 | GPLv3、GitHub、官网、版权年份 | 新项目实际信息 |
| 默认收藏三项 | Lhome / 故障自助排除 / 小工具 | 新 App 的默认入口，或空列表（注意播种规则） |
| 主色/强调 | 单色系 `#1E1E1E/#EFEFEF` | 若沿用 limitless 风格则保持单色系；要换色只改 `colors.xml` 与相关 drawable |

### 6.2 建议保留为基准的部分

- `build.sh` 的流水线与产物命名规则、`version.properties` 单一版本源、`sdk/README.md` 校验清单。
- `Haptics` 的语义表 + 优先级 + API 隔离 + 三档强度（这是最费踩坑、最值得复用的模块）。
- 全面屏 insets 处理与 `PageInsetScript` 的「CSS border + 顶部 absolute 遮罩 + 双写样式」方案。
- 开屏「串行加载 + 轻量 ∞ 加载态 + 播放头步长上限」方法论（即使换品牌动画，也保留串行加载与防跳帧时钟）。
- 隐私同意前零网络、原生 TextView 协议页（res/raw）、最小权限、无遥测等产品红线。
- 离线缓存的冻结思路、桥持久注册、分块写入与大小限制。
- `tools/` 的回归校验组织方式与「文档/资源/常量多处同步」的检查习惯。

### 6.3 建议的新项目里程碑

1. **M0 工程骨架**：新包名、`version.properties`、`build.sh`、最小 `AndroidManifest.xml`、`AppInfo`、`AppSettings`、主题与色板；`./build.sh` 出可安装 APK。
2. **M1 壳与合规**：隐私弹窗、原生协议页、主 WebView、错误页、返回键、下载/外链转交；确保同意前零请求。
3. **M2 视觉与设置**：`styles.xml` 组件规范、设置页分区、关于/备案、恢复默认外观。
4. **M3 交互骨架**：侧栏（先不做模糊也可）→ 收藏（增删改排序与确认框）→ 悬浮球 → 手势提示与两种模式 → 全面屏 insets 与键盘验证。
5. **M4 触感**：接入 `Haptics` 语义表，把所有交互改为 `Haptics.play`，跑通宿主校验。
6. **M5 品牌开屏与加载态**：自己品牌的手绘动画 + 串行加载 + 播放头限步长；生成预览与节奏报告。
7. **M6 离线缓存**（可选，复杂度高）：按 §5.7 全部约束实现，先做简单页面再覆盖公式/图表/懒加载。
8. **M7 自动更新与发布**：`UpdateInfo`/`UpdateManager`/Provider、版本文件、签名、`DEVNOTES.md`。
9. **M8 回归与发布**：补全 `tools/verify_*.py` 对应项，更新 README/DEVNOTES，按发布清单生成 `dist/version`。

每个里程碑都以「可构建 + 对应校验脚本通过 + README 同步」为完成标准；不要等功能全堆齐再补校验。

### 6.4 裁剪建议

- 新 App 首版建议保留：隐私 gate、原生协议页、WebView 壳、全面屏、设置、开屏（可简化）、触感（可先少量效果）、更新、关于/备案。
- 可后置：离线缓存（约 3–4 个源文件 + JS 脚本，回归脚本重）、收藏拖拽排序（细节多）、开屏手绘逐笔节奏优化（先用简单淡入/进度动画，遵守串行加载即可）。
- 不要为了「功能齐全」引入 AndroidX/Compose/Kotlin/第三方库；若产品确实需要，单独评估体积、构建复杂度与长期维护成本，并在新项目文档中显式记录偏离。

---

## 7. 质量保障与验证

### 7.1 回归校验脚本（当前基准）

先 `./build.sh`（部分脚本读取 `dist/` APK 或 `build/classes`），再在仓库根目录运行：

| 命令 | 校验内容 |
| --- | --- |
| `python3 tools/verify_card_dialogs.py` | 卡片弹窗背景/布局/`LimitlessDialog` 统一迁移、无原生 `AlertDialog`、侧栏收藏入口与内容布局边距 |
| `python3 tools/verify_app_info.py` | 备案信息、关于链接加粗、弹窗富文本链接、版本单一来源、APK 签名 |
| `python3 tools/verify_legal_pages.py` | docs 与 `res/raw` 一致、无 assets 遗留、原生渲染与链接、`LegalMarkdownTest` |
| `python3 tools/verify_gesture_drawer.py` | 手势模式、抽屉菜单与设置文案、关于对话框、GPLv3 一致性、版本来源 |
| `python3 tools/verify_haptics.py` | 触感常量/原语/优先级/API 隔离/设置/调用点、`from_user_ticks` 等 |
| `python3 tools/verify_drawer_favorites.py` | 抽屉可见项、收藏 CRUD/长按/排序、满量程触感约束 |
| `python3 tools/verify_update.py` | 更新流程与文件格式、`UpdateInfoTest`（当前 34 项） |
| `python3 tools/verify_edge_to_edge.py` | 全面屏静态检查 + javac 编译 `PageInsetScript` + Node DOM mock（当前 76/76） |
| `python3 tools/verify_offline_cache.py` | 离线缓存流程、JS `node --check`、`OfflineStoreTest` |
| `python3 tools/verify_image_metadata.py` | 入库图片元数据（可加 `--fix` 无损剥离 PNG 文本/时间块） |
| `python3 tools/verify_infinity_order.py` | 无穷顺序图、墨迹面积节奏、连续性（当前 57/57） |
| `python3 tools/verify_splash_pacing.py --label new --out-dir scratch/verify6` | 开屏串行加载、时间轴、逐帧节奏、preview 一致性（当前 84/84） |

另外：`python3 tools/render_preview.py` 生成 `preview/` 开屏分镜与 GIF；`python3 tools/make_infinity_order.py` 生成顺序图；`python3 tools/make_app_icon.py` 生成图标。当前项目在 Windows 桌面（非 Android 系统）开发、构建与自动化校验：本机没有 Android 运行时、手机环境或测试目录，以上脚本能覆盖桌面侧静态/编译/Node 模拟校验，但依赖 Android 运行时的测试（真机安装、WebView、输入法、触感、系统权限等）无法直接进行，需要由项目负责人按需在真机完成；不需要也不应把产物复制到手机目录。Windows JDK 的 `javap` 输出 CRLF 时 `verify_splash_pacing.py` 可能对 `MainActivity` 字节码项误报 1 项 FAIL，属已知环境假阴性。`DEVNOTES.md` 历史记录里早期基于 Android 手机 DSH Go 的 `/sdcard/Download/DSH-Go/` 相关描述已过期。

### 7.2 测试编写约定

- 自动测试写入独立文件（`tools/verify_*.py`、`tools/*Test.java`）并保留仓库，不删除；纯逻辑（版本比较、Markdown 解析、JSON 存储）优先写成不依赖 Android 设备、可 `javac`/`java` 直接运行的宿主测试。
- 回归脚本尽量检查源码/资源/APK 真实内容（正则/字节码/清单/校验和），不只看字符串是否存在；为当前口径写死阈值时，注释说明依据。
- 校验脚本用 `verify_common.py` 定位当前版本与 APK，不硬编码版本号。
- 测试样例加注释，文档化意图。
- 新增模块时同步新增 verify 脚本并在 `README.md` 的测试清单中列出。

---

## 8. 许可、合规与发布

### 8.1 许可

- 当前项目为 **GNU GPLv3**（`LICENSE` 与 `res/raw/gpl3.txt` 字节一致）。**如果新 App 复用本项目的代码**，新 App 也必须以 GPLv3 兼容方式开源发布、保留版权与许可声明、提供对应源码（网络分发亦同）；不要直接把 GPLv3 代码拷进闭源项目。若只参考本文档中的设计思想/参数，不复制代码，则不构成代码复用。
- 关于对话框需展示 GPLv3、组件列表与项目链接（当前三个链接统一加粗无下划线可点击）。
- 使用第三方字体/图标/图片资产前确认许可；本仓库自带图标/开屏位图由脚本生成，优先自己生成或使用可商用授权资产。

### 8.2 中国大陆合规

- 应用内需展示 ICP 备案号（可点击跳转 `https://beian.miit.gov.cn/`）与公安备案状态（当前为已备案，无对外编号）；新 App 替换成自己的备案主体信息。
- 内置可离线阅读的《用户协议》《隐私协议》，首次启动同意前不联网、不采集；隐私承诺需与实现一致（无第三方统计/广告 SDK）。
- 权限最小化并在 README 与隐私协议中逐项说明用途（网络、震动、安装未知应用）。
- 发布内容与站点内容需遵守相关法律法规（备案、内容安全等由运营主体负责）。

### 8.3 发布流程

1. 改 `version.properties` 的 `VERSION_CODE` / `VERSION_NAME`（递增）。
2. `./build.sh`，确认 `dist/Limitless-<版本>.apk`；`aapt2 dump badging` 核对实际版本号与包名。
3. 跑 §7.1 全部校验脚本；功能/使用说明变化同步 `README.md`，发布记录、验证情况、踩坑同步 `DEVNOTES.md`。
4. 准备更新目录的 `version` 文件（UTF-8、LF）：第一行版本号（可带 `v`）、第二行 APK 文件名（含后缀）、其余行更新说明。示例：

   ```text
   v1.0.10
   Limitless-1.0.10.apk
   修复输入框无法输入的问题
   ```

5. 运行 `pwsh tools/publish_update.ps1` 将 APK 与 `version` 发布到更新服务器对应目录（当前为 `root@limitless.net.cn:/www/wwwroot/limitless.net.cn/forDown/LAPP/`，可用 `-Server` / `-RemoteDir` 覆盖）；脚本要求本机可用 SSH 密钥登录，上传前校验本地版本/APK/`dist/version` 与服务器版本（服务器版本必须小于本地版本，防止忘记递增版本号），上传后在服务器校验 SHA-256 并原子替换 `version`。也可用 `-Notes "更新说明"` 自动写入 `dist/version`、用 `-DryRun` 只校验不上传。**这一步仅网站管理员执行，AI 未获明确同意不得执行发布/推送/上传**。
6. 无需复制到手机目录或打包源码 ZIP；当前项目在 Windows 桌面（非 Android 系统）开发与发布，本机没有 Android 运行时、手机环境或 `/sdcard/Download/DSH-Go/` 测试目录，依赖 Android 运行时的测试无法直接进行，APK 保留在 `dist/` 并随更新服务器发布；真机验证由负责人按需完成。
7. git 提交、推送、打 tag 并推送。

---

## 9. 常见坑速查

| 现象 / 场景 | 根因与处理 |
| --- | --- |
| 抽屉四周出现内缩暗框 | 给透明 `drawer_container` 加了 elevation/outline；删除它，模糊底图是兄弟层 |
| 点击网页输入框弹不出键盘 | 根据 IME insets 改了 WebView 原生尺寸；删除 padding/margin/改高度，保留 `adjustResize` 与原样 IME insets |
| 点离线缓存只弹“正在预加载”直到超时 | 在已加载页面临时 `addJavascriptInterface`/remove；改为页面加载前持久注册桥，点击时只 `setActive` |
| 协议页真机“内容加载失败” | 用 `assets/` 或 WebView 加载本地/合成 HTML；改为 `res/raw` + 原生 TextView + `openRawResource` |
| 正常网络开屏偶发顿、飞行模式反而顺滑 | 开屏动画期间并行 `loadUrl`；改为 intro 完成后串行加载并进加载态 |
| 开屏掉帧时笔画瞬移 | 用纯墙钟推进播放头；改为步长上限 `min(墙钟, 最近 9 帧中位×1.25)` |
| 加载态卡顿/变慢 | `drawLoading` 每帧画多次位图/用了 `saveLayer`/`ColorMatrix`/`new`；恢复每帧一次 ∞ 位图 |
| 收藏全部移除后重启又出现默认三项 | 空列表时删了 key 或重新播种；只在 `!prefs.contains(KEY_FAVORITES)` 时写默认 |
| 长按悬浮球时额外震一下或绕过触感开关 | 用了 `OnLongClickListener` 触发框架 `LONG_PRESS`；自行 `postDelayed` 计时并走 `Haptics` |
| 设置页改隐藏项返回不生效 | 没走 `rebuildDrawerMenu()`；`onResume` 的 `applyAppearance()` 会重建成统一入口 |
| 更新提示在未同意隐私/开屏期间冒出 | 检查被放到 `onCreate` 或 `loadInitialPage` 外；只在开屏结束且同意后调用，且受自动更新开关约束 |
| 换签名后无法覆盖安装 | 新旧私钥不同；先用旧签名或卸载重装，发布必须同一私钥 |
| 外源图片带入 XMP/EXIF/时间元数据 | 跑 `verify_image_metadata.py --fix` 并复检；GIF/JPEG 元数据不在自动修复范围，换干净素材 |
| 改了开屏常量后校验失败 | 时间轴/阈值分散在 Java 与 tools 多处；按 §5.1 全量同步并重生成 preview |
| 编译时 `aapt2 link` 报 API 35 `resources.arsc` 错误 | 用 API 23 `android.jar` 做 `aapt2 link`，API 35 用于 `javac` 与 D8 |
| 旧基线校验失败 | 校验阈值按当前口径写死后，旧版本按预期 FAIL；需要复跑历史基线时用 `--ref <历史 tag>` 并接受预期差异 |

---

## 10. 新 App 启动检查清单

- [ ] 新包名、新应用名、新图标/开屏资产、新 SharedPreferences 名
- [ ] 新签名证书生成并妥善保管（`signing/` 不入库）；`UpdateApkProvider` authority 唯一
- [ ] `AndroidManifest.xml`：minSdk 24 / targetSdk 34、仅必要权限、`allowBackup=false`、`usesCleartextTraffic=false`、`adjustResize`、`configChanges`
- [ ] `version.properties` 唯一版本源；Manifest 不写版本；`AppInfo` 从 PackageManager 读版本
- [ ] `colors.xml` / `styles.xml` 落地 §2 设计令牌；所有文案进 `strings.xml`
- [ ] 隐私 gate：同意前零网络；协议 Markdown 放 `docs/` 并同步 `res/raw/`；原生 TextView 渲染；本站域名替换
- [ ] 主 WebView：域名白名单、http→https、外链/下载交系统、错误页重试、渲染进程异常重载、文件选择器
- [ ] 全面屏：透明系统栏、四边 insets、`PageInsetScript`、键盘不 resize WebView
- [ ] 触感：统一 `Haptics`，Activity 设锚点，三档强度与开关顺序正确，无直接 `Vibrator` 调用
- [ ] 开屏：串行加载、加载态轻量绘制、播放头限步长、12 s 兜底、关闭开屏分支正确
- [ ] 侧栏/收藏/悬浮球/手势：按 §5.5–5.6，无 elevation 阴影，长按计时可配置
- [ ] 若做离线缓存：桥持久注册、16/32 MiB 限制、分块写入原子替换、合成 URL 与离线条目规则
- [ ] 自动更新：版本文件三行格式、数字段比较、忽略/关闭语义、`content://` Provider、未知来源权限续装
- [ ] 关于/备案/GPLv3：替换实际信息；若复用代码则整项目 GPLv3 兼容开源
- [ ] `tools/verify_*.py` 与宿主测试覆盖各模块；`verify_image_metadata.py` 全 PASS
- [ ] README、DEVNOTES、发布流程与更新目录就绪；桌面侧自动校验完成，依赖 Android 运行时的测试与真机验证按需交由负责人完成（无需手机测试目录）
