# Limitless APP - 一款小而美的limitless博客轻量客户端应用

> 在线页面：
>
> - 本文（README）：[limitless APP – 一款小而美的limitless博客轻量客户端应用](https://limitless.net.cn/?p=4960)
> - 用户协议：[limitless APP 用户协议](https://limitless.net.cn/?p=4961)
> - 隐私协议：[limitless APP 隐私协议](https://limitless.net.cn/?p=4959)
> - GitHub: [NGC13009/limitless-app.git](https://github.com/NGC13009/limitless-app.git)
> - LICENSE: [GPLv3](https://www.gnu.org/licenses/gpl-3.0.zh-cn.html)
>
> 说明：用户协议与隐私协议的在线版本仅供参考；如在线版本与应用内版本不一致，以应用内版本为准。

Limitless APP 是 [limitless.net.cn](https://limitless.net.cn/) 的轻量 Android 网页壳客户端。它只依赖 Android 系统框架与原生 WebView，不引入 AndroidX、Kotlin 标准库或任何第三方 SDK，没有广告和统计，APK 约 300 KB（甚至 limitless 的一个页面的大小都比这个 APP 大！）。

点击下方链接，获取 limitless APP 的 APK 安装包。

<a href="http://limitless.net.cn/wyb/get_lapp/lapp.html" class='card-link'>获取 limitless APP 的 apk</a>

![title](preview/icon-preview.png)

## 功能特性

1. 🎨 统一的设计风格和原语
2. 📱 适配全面屏画幅，没有白边，充分利用屏幕
3. ✨ 流畅丝滑的开屏动画
4. 📳 充分利用线性振动马达的舒适触感反馈
5. 🗂️ 便捷的左侧侧栏菜单
6. 📥 离线缓存当前页面为自包含单文件，断网也能从收藏栏完整打开（含公式、Mermaid、图片与字体）
7. 👆 方便的手势操作
8. ⭐ 随时收藏喜欢的功能或页面，或者移除他们
9. ⚙️ 丰富的自定义功能，包括视觉效果、侧栏功能、手势操作、开屏动画、振动触感等
10. 🔄 自动更新
11. 🔒 尊重用户和用户的设备，包括隐私、性能、安全、体验等
12. 📦 app**只有大概270kB**的体积，这几乎不给手机存储带来负担。[^1]
13. 🌐 仅使用设备的网络权限用于获取limitless的内容，同时**可选的**，使用振动马达权限给予触感，使用安装应用权限，仅用于升级自身版本。[^2]
14. 🔒 承诺永远不进行遥测，不收集用户信息，不主动扫描任何手机文件。[^3]
15. 🚫 承诺永远不投放广告。[^4]
16. 🥚彩蛋：连续点击侧栏中的logo……

[^1]: 仅APK大小，随着程序运行带来的缓存与临时文件，可能会占用更多磁盘空间。
[^2]: 用户如希望禁止振动马达权限或安装应用权限，需要借助手机自带应用权限管理能力实现限制。
[^3]: 为遵守中华人民共和国大陆相关法律法规，可能会留存一些法律所要求的最小访问信息，例如登录用户的登录IP、登录时间、发布内容等。
[^4]: 指APP自身携带的广告，例如开屏广告以及插入广告等。提供的网页内容是否携带广告由网页自身相关宣称确定范围。

## 快速开始

### 环境要求

Android 7.0（API 24）及以上。

### 安装

点击下方链接，获取 limitless APP 的 APK 安装包。

<a href="http://limitless.net.cn/wyb/get_lapp/lapp.html" class='card-link'>获取 limitless APP 的 apk</a>

### 首次启动

首次打开会显示协议提示弹窗，请阅读并同意《用户协议》和《隐私协议》后继续。弹窗内可分别点击打开两份协议的完整页面，由应用原生 TextView 直接解析展示打包在 `res/raw/` 的 Markdown 协议正文（与「关于」页的 GPLv3 文本同一读取方式），不创建 WebView、不依赖网络；协议中的本站链接点击后在应用内主 WebView 打开（同意前不会发起网络请求），站外链接与 `mailto:` 交给系统浏览器或邮件应用。同意前不会加载网页或记录同意状态。之后启动会依次播放开屏动画、加载页面。

## 详细功能介绍

![screenshot](preview/screenshot.jpg)

### 浏览

- 主界面 WebView 加载 `limitless.net.cn` 及其子域，站内 `http://` 自动升级为 `https://`。
- 站外链接、`target="_blank"` 与 `window.open()` 交给系统浏览器；下载链接同样转交系统浏览器。
- 断网、超时或 SSL 错误时显示带“重试”按钮的错误页；页面渲染进程异常退出时自动重新加载。
- 返回键按网页历史后退，没有历史时双击退出。
- 使用系统文件选择器完成网页文件上传；禁用明文流量与混合内容，关闭系统强制深色反色和备份。

### 侧边菜单与收藏

- 点击悬浮操作按钮或按手势打开左侧菜单；菜单背景是对当前页面的固定模糊快照，叠加可调的颜色蒙层。
- 默认菜单外观：背景不透明度 25%、磨砂强度 30 dp、菜单宽度 70%，可在设置中调整并恢复默认外观。
- 功能按钮：首页、刷新、分享此页（系统内置）、复制此页访问链接、收藏此页面、离线缓存当前页、使用系统内置浏览器打开此页、设置、退出；除首页和设置外均可隐藏。
- 点击侧栏“收藏此页面”或长按悬浮按钮都会弹出“确认收藏”对话框，预填当前页标题与 URL，允许编辑；标题非空、仅支持 http/https、按 URL 去重。
- 收藏项长按可拖动排序，松手后通过菜单重命名或移除；默认包含 Lhome、故障自助排除、小工具三项，移除后不会自动恢复。
- 长按悬浮按钮的触发时间可在 500–2000 毫秒之间调整，默认 1000 毫秒。
- 侧栏顶部 logo 在 800 毫秒内连续点击 5 次会开始匀速自转。

### 离线缓存

- 侧栏“离线缓存当前页”会先自动从页面顶部滚动到底部完成预加载，并等待图片、字体、MathJax 公式与 Mermaid 图表渲染完成；过程中显示进度对话框，可随时取消，取消不会产生任何缓存或收藏变化。
- 渲染完成后把当前 DOM 冻结为**自包含的单文件 HTML**：图片、字体、样式表、CSS 背景与 `@font-face` 全部内联为 data URL；MathJax 公式（CHTML 及其字体）与 Mermaid SVG 保留渲染结果；移除脚本、事件属性、外链预加载、iframe/视频外链等在线依赖，链接改写为原始绝对地址（页内 `#锚点` 保留）。动态 Canvas 转为静态图片，站点 WebGL 动态背景离线时退回静态背景。
- 快照按原始 URL 命名保存在应用私有目录（无存储权限），成功后作为**带离线图标的收藏**出现在侧栏；若当前页已有普通收藏则升级为离线收藏，已有离线收藏则更新缓存并保留自定义标题。
- 点击离线收藏时**无论是否联网都始终打开本地离线单文件**；离线页内只响应页内锚点跳转，其他链接点击提示“离线页面仅支持页内跳转”，不会发出网络请求。分享、复制链接仍使用原始网址。
- 普通浏览相同 URL 时仍正常联网加载，不匹配离线缓存；离线缓存只通过离线收藏进入。
- 删除离线收藏时自动清除对应本地快照，不额外确认；重命名与拖动排序保留离线状态。
- 各离线快照互不共享资源；单个资源超过 16 MiB、总资源超过 32 MiB 或存在无法下载的资源时会中止并提示，不会保存残缺快照。

### 手势与悬浮按钮

- 两种手势模式：“网页前进/后退”（默认，左滑前进、右滑后退，无法后退时右滑打开菜单）和“拉出左侧菜单”（右滑直接打开菜单）。
- 横滑在 56 dp 处触发，松手时才执行；拖动过程中底部显示胶囊提示，松手后停留 500 毫秒再淡出。
- 悬浮按钮支持拖动并吸附屏幕边缘。显示方式有三种：默认显示（向上滑动出现、向下滑动隐藏）、默认隐藏、持续显示；抽屉打开时临时隐藏。

### 开屏动画

手绘开屏动画依次写出“∞”、手写词和划线，随后进入加载态（∞ 移到屏幕中心旋转），页面就绪或超时后淡出。

![fenjing](preview/splash-storyboard.png)

为保证动画流畅，首屏页面在开屏动画结束后才开始加载（串行加载）；关闭“开屏动画”后直接进入网页或隐私提示，不经过加载态。

![gif](preview/splash.gif)

动画时钟在切后台或暂停时冻结，掉帧时限制单帧进度步长，避免笔画突跳。

![xigneng](preview/splash-whole-stroke-60fps-1.6.2-1.6.3-1.6.4.png)

### 全面屏与系统栏

- 主界面全程 edge-to-edge，状态栏、导航栏透明，页面内容延伸到系统栏和刘海区域。
- 网页四边注入安全区留白：左右为系统 insets，上下为 insets 加 12 dp 白色 border，随文档一起滚动；顶部另有覆盖层挡住向上溢出的页头。
- 键盘弹出时由 WebView 根据 IME insets 调整可视视口以避开键盘；应用不改变 WebView 的原生尺寸，避免 Chromium 令输入连接失效并收起键盘。

### 触感反馈

- 统一由线性马达触感引擎派发，覆盖按钮、链接、开关、滑块、手势、抽屉、收藏、开屏与加载动画等交互。
- 优先使用系统原生触感常量（由系统调校），其次使用线性马达原语组合、原生手势兜底、预定义效果与振幅波形回退。
- 设置中可关闭触感或选择轻柔/标准/强劲三档强度；系统原生触感强度由系统决定。

### 设置、关于与更新

- 设置页分为侧边菜单、滑动操作、APP悬浮操作按钮、开屏、触感反馈、其他、应用更新等区块。
- “应用备案信息”位于“隐私协议”下方、“关于”上方，显示 ICP 备案号（加粗可点击，跳转工信部备案系统）与公安备案状态（已备案）。
- “用户协议”与“隐私协议”入口位于“其他”栏，点击后在应用内原生查看打包的 Markdown 协议正文（标题、引用、列表、表格与行内样式由原生 TextView 渲染，遵循 limitless 卡片风格），不依赖网络与 WebView；协议内指向本站（`limitless.net.cn` 及其子域）的链接（如“在线版本”、网站首页、下载目录）点击后在应用内主 WebView 打开，站外链接与 `mailto:` 仍交给系统浏览器或邮件应用。
- 关于对话框显示从已安装 APK 读取的版本号、简介、GPLv3 与组件列表链接；组件列表下方、版权行上方新增一行“此应用的官网：https://limitless.net.cn/?p=4960”，其中网址加粗可点击，点击后通过系统浏览器打开；原有官网网址链接位于版权行下方，点击后复制。
- 关于、更新、确认、收藏、离线缓存等弹窗统一采用 Limitless 卡片样式：白色底、14dp 圆角、1dp 近黑描边，正文可滚动，底部为深色实心圆角按钮（`#1E1E1E` 底、`#EFEFEF` 字，1–2 个横向等宽、3 个纵向整行；不使用原生 `AlertDialog` 外观）；富文本链接仍加粗、无下划线且可点击。
- 启动时在开屏结束且隐私已同意后自动检查更新（可在设置中关闭），也可手动“检查更新”。
- 更新提示显示当前版本、最新版本、下载链接与更新说明；“忽略此次”会记住该版本，“关闭”不记录状态。
- 确认更新后后台下载 APK 到应用私有缓存，并通过只读 `content://` Provider 交给系统安装器；首次安装需授权“安装未知应用”。

### 所需权限

- `INTERNET`：网络权限，必要，不然你下载这个app干啥呢？看动画吗？
- `VIBRATE`：震动权限，可选，但是关闭的话你会失去一个手感非常好的反馈。
- `REQUEST_INSTALL_PACKAGES`：安装应用权限，可选，仅用于升级自身。

## 开发说明

- 修改前先阅读 [AGENTS.md](AGENTS.md)，其中记录了几条红线（例如透明抽屉容器不能加 elevation、开屏串行加载流程、触感优先级顺序等）。
- 当前开发环境是 Windows 桌面（非 Android 系统），可在 Git Bash 中配合 Android build-tools（`aapt2`、`zipalign`、`apksigner`）与 `sdk/` 中的 jar 构建；本机没有 Android 运行时或真机环境，涉及安装 APK、WebView、输入法、触感、系统权限等依赖 Android 系统的测试无法直接执行，需要由项目负责人在真机验证。
- 当前项目在 Windows 桌面（非 Android 系统）开发、构建、校验与发布；早期曾直接在 Android 手机上开发，电脑上没有 Android 运行时、手机环境或 `/sdcard/Download/DSH-Go/` 测试目录。可完成桌面侧构建、静态/宿主校验与发布，构建产物保存在 `dist/` 并通过发布脚本上传更新服务器；依赖 Android 运行时的测试（真机安装、WebView、输入法、触感、系统权限等）无法在本机直接执行，需由用户按需在真机验证。早期文档/历史记录中基于 Android 手机 DSH Go 的说明已过期，仅作历史参考。
- [DEVNOTES.md](DEVNOTES.md) 保存了旧版 README 的完整内容：各版本变更、验证记录、开屏动画调参与踩坑记录、证书细节等，排查历史问题时查阅。
- 协议正文的 Markdown 源文件位于 `docs/`（`user-agreement.md`、`privacy-policy.md`）；修改后运行 `python3 tools/build_legal_pages.py` 同步到 `res/raw/legal_user_agreement.txt`、`res/raw/legal_privacy.txt`，再运行 `python3 tools/verify_legal_pages.py` 校验（含 `LegalMarkdownTest` 宿主机解析测试）。
- 版本号只改 `version.properties`，不要在 `AndroidManifest.xml` 或 Java/字符串资源里另写一份。
- 新增或修改交互后，运行上面对应的校验脚本；涉及开屏节奏的改动还需要同步预览与 `tools/verify_splash_pacing.py`。
- 发布时同步更新 `DEVNOTES.md` 的版本变更与验证记录。

### 设计取舍与已知限制

- 侧栏不投外投影：`drawer_container` 不使用 elevation/outline，避免半透明内容透出内缩暗框。
- 抽屉磨砂是打开前截取的固定快照，打开期间不随网页滚动刷新。
- 没有下拉刷新，请使用菜单中的“刷新”。
- 下载和站外链接交给系统浏览器，应用内不保存下载文件。
- 开屏动画期间不加载首屏页面，总时长为 1.75 秒开屏 + 实际加载时间 + 0.42 秒淡出，以此换取动画不被加载争抢。
- 手写词与划线的开屏擦除保留原有路径权重，不按墨迹面积均匀化，因此逐帧峰值与相位有关。

### 项目结构

```text
src/cn/net/limitless/   Java 源码（Activity、WebView、SplashView、Haptics、更新等）
res/                    布局、字符串、颜色、矢量/位图资源、GPLv3 与协议正文等 raw 资源
docs/                   用户协议与隐私协议的 Markdown 源文件
assets-src/             图标与品牌图源文件
tools/                  回归校验脚本与预览/图标生成脚本
preview/                开屏动画与图标预览图
sdk/README.md           构建工具版本与 jar 校验和清单
signing/                本地签名材料（已忽略，不随仓库发布）
AndroidManifest.xml     清单：包名、组件、权限（INTERNET、VIBRATE、REQUEST_INSTALL_PACKAGES）
version.properties      版本号唯一来源（VERSION_CODE / VERSION_NAME）
build.sh                无 Gradle 构建脚本
AGENTS.md               维护红线与易踩坑提示，改动前先读
DEVNOTES.md             历史版本记录、验证数据、排障过程与设计取舍
LICENSE                 GNU GPLv3 全文（与 res/raw/gpl3.txt 字节一致）
```

### 构建

本项目不使用 Gradle。构建脚本 [build.sh](build.sh) 依次执行：

```text
aapt2 compile -> aapt2 link -> javac -> d8 -> zip -> zipalign -> apksigner
```

构建产物为 `dist/Limitless-<版本号>.apk`；版本号唯一来源是 [version.properties](version.properties)，`build.sh` 通过 `--version-code/--version-name` 传给 `aapt2`。应用内版本号由 `AppInfo` 从已安装 APK 读取。

#### 构建环境

- JDK 17+（`javac`、`java`、`jar`）
- `aapt2` 2.19、`zipalign`、`apksigner`、`zip`、`bash`
- `sdk/android-35/android.jar`：Java 编译与 D8
- `sdk/build-tools/lib/d8.jar`：D8 8.6.2
- 默认路径 `/usr/lib/android-sdk/platforms/android-23/android.jar`：`aapt2 link` 资源链接

> [!NOTE]
> Debian 的 `aapt2` 2.19 无法解析 API 35 平台 jar 的 `resources.arsc`，因此资源链接改用 API 23 平台 jar；Java 编译与 D8 仍针对 API 35。

#### 构建工具恢复

`build.sh` 不会自动下载依赖，缺少必需文件时会在构建前打印 `missing: <路径>` 并以状态 1 退出。Ubuntu/Debian 可先安装系统包：

```sh
sudo apt install openjdk-17-jdk-headless aapt zip zipalign apksigner libandroid-23-java
```

Android SDK 的 `platforms;android-35` 与含 D8 8.6.2 的 `build-tools` 可通过 Android Studio 的 SDK Manager 或 `sdkmanager` 获取，再把 `android.jar` 和 `d8.jar` 复制到 `sdk/android-35/`、`sdk/build-tools/lib/`。`sdk/` 其余内容已被 `.gitignore` 忽略；工具版本、字节数与 SHA-256 清单见 [sdk/README.md](sdk/README.md)。

可用环境变量覆盖默认路径：

| 变量 | 用途 |
| :--- | :--- |
| `ANDROID_JAR` | 编译与 D8 使用的 Android 35 `android.jar` |
| `COMPILE_PLATFORM_JAR` | `aapt2 link` 使用的平台 `android.jar` |
| `D8_JAR` | D8 的 jar |
| `KEYSTORE` / `KS_TYPE` / `KS_ALIAS` | 签名密钥库、类型与别名 |
| `KS_PASS_FILE` / `KEY_PASS_FILE` | KeyStore 密码文件与私钥密码文件 |

#### 构建与签名

```sh
./build.sh
```

默认使用 `signing/lapp-cert/lapp.pfx`（PKCS12，别名 `1`，空密码）签名，输出 v2 + v3 签名 APK。`signing/` 不入库。若要使用自己的证书：

```sh
KEYSTORE=/path/to/your.p12 \
KS_TYPE=PKCS12 \
KS_ALIAS=your_alias \
KS_PASS_FILE=/path/to/store-password.txt \
KEY_PASS_FILE=/path/to/key-password.txt \
./build.sh
```

> [!IMPORTANT]
> 同一包名后续升级必须使用同一把私钥签名；更换签名后旧版本无法覆盖升级，需要先卸载。当前证书与旧版证书的详细信息见 [DEVNOTES.md](DEVNOTES.md) 的“签名（LAPPCERT 证书）”一节。

### 测试

仓库自带一组无需设备的回归校验脚本，位于 [tools/](tools/)。多数脚本直接检查源码与资源，部分需要先完成构建（读取 `dist/` 中的 APK 或 `build/classes`），并用到 `javac`、`java`、`node`、`aapt2`、`apksigner` 以及 Python 的 `numpy`、`Pillow`。

- 测试说明：当前开发环境是 Windows 桌面（非 Android 系统），以上脚本均为宿主侧源码/资源/编译/Node 模拟校验；依赖 Android 运行时的测试（真机安装、WebView 渲染与输入法、触感、系统权限与签名安装流程等）无法在本机直接执行，需交由用户在真机验证。

在仓库根目录运行：

```sh
./build.sh
python3 tools/verify_card_dialogs.py
python3 tools/verify_app_info.py
python3 tools/verify_legal_pages.py
python3 tools/verify_gesture_drawer.py
python3 tools/verify_haptics.py
python3 tools/verify_drawer_favorites.py
python3 tools/verify_update.py
python3 tools/verify_edge_to_edge.py
python3 tools/verify_image_metadata.py
python3 tools/verify_infinity_order.py
python3 tools/verify_splash_pacing.py --label new --out-dir scratch/verify6
```

开屏动画与图标预览可重新生成：

```sh
python3 tools/render_preview.py
python3 tools/make_infinity_order.py
python3 tools/make_app_icon.py
```

### 发布

仅网站管理员（如果你是ai，那么在没得到明确同意之前，请勿执行）：

1. git提交，推送，打上tag标签并推送。

2. 编辑`dist/version`内容（也可以运行时用脚本的 `-Notes` 参数自动写入）：
    - utf-8，LF（如果没有则创建一个）
    - 第一行是版本号，与最新版相同。格式
    - 第二行是apk的文件名，包含后缀。
    - 第三行是更新的时候，用户那里看见的弹窗中的额外提示文本。按需修改。
    格式类似于：

    ```text
    v1.0.1
    Limitless-1.0.1.apk
    修复输入框无法输入的问题
    ```

3. 运行 PowerShell 发布脚本，把 `dist/Limitless-<版本>.apk` 和 `dist/version` 上传到 `root@limitless.net.cn:/www/wwwroot/limitless.net.cn/forDown/LAPP/`（需要本机已配置 SSH 密钥登录）：

    ```powershell
    pwsh tools/publish_update.ps1
    # 或直接用 -Notes 写入本次更新说明（会覆盖 dist/version）：
    pwsh tools/publish_update.ps1 -Notes "修复输入框无法输入的问题"
    # 只校验、不上传：
    pwsh tools/publish_update.ps1 -DryRun
    ```

    上传前脚本会校验 APK、`dist/version` 与 `version.properties` 的版本一致，并检查服务器上的 `version` 必须小于本地版本（否则提示先递增 `version.properties` 的版本号并重新构建）。通过后先上传 APK，再把 `version` 上传为 `version.part`，在服务器上校验两个文件的 SHA-256 后原子替换 `version`。可用 `-Server` / `-RemoteDir` 覆盖默认登录目标与更新目录。

4. 之后，用户即可在启动软件后收到更新提示。

## 中华人民共和国大陆地区的合规性

- ICP备案信息：[陕ICP备2026018470号-2A](https://beian.miit.gov.cn/)
- 公安备案状态：已备案

## 许可

NGC13009

[GPLv3](LICENSE)

[limitless © Copyright 2021~2027](https://limitless.net.cn/)

用户协议：[limitless APP 用户协议](https://limitless.net.cn/?p=4961)，请以应用内部的为准。

隐私协议：[limitless APP 隐私协议](https://limitless.net.cn/?p=4959)，请以应用内部的为准。

GitHub: [NGC13009/limitless-app.git](https://github.com/NGC13009/limitless-app.git)
