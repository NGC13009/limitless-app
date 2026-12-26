# Limitless 原生网页壳

`limitless.net.cn` 的超轻量 Android 客户端，用来替代旧的在线封装 App（旧包名 `com.keafsq.kpxcruo`）。

- 包名：`cn.net.limitless`
- 版本：`1.1.3`（versionCode 50）；版本号唯一来源是根目录 `version.properties`
- minSdk 24（Android 7.0），targetSdk 34
- 权限：`INTERNET` + `VIBRATE` + `REQUEST_INSTALL_PACKAGES`（`VIBRATE` 是普通权限，安装时自动授予；安装更新时还需用户允许“安装未知应用”）；不申请存储权限
- 无 AndroidX、无 Kotlin 标准库、无第三方 SDK、无广告、无统计
- 当前使用最新的 LAPPCERT 证书签名（SHA-256 `892d6ac9…`）；旧线 2.1.0 及以前使用旧的自签证书（`9a133ce0…`），签名不同，不能覆盖安装，需先卸载旧版；APK 约 300 KB

> 开发环境说明：当前开发环境是 Windows 桌面（非 Android 系统），可完成电脑侧开发、APK 构建、宿主校验与发布；本机没有 Android 运行时、手机环境或 `/sdcard/Download/DSH-Go/` 测试目录，依赖 Android 运行时的测试（真机安装、WebView、输入法、触感、系统权限等）无法直接执行，需由用户在真机按需验证。产物保存在 `dist/` 并通过发布脚本上传更新服务器。下方历史版本记录中出现的手机真机安装、`/sdcard/Download/DSH-Go/`、早期在 Android 手机上使用 DSH Go 开发的流程已过期，仅作历史记录。

## 1.1.3 的变化

### 关于页面官网链接位置调整

- “此应用的官网：https://limitless.net.cn/?p=4960”移至组件列表正下方、版权行上方，作为正文独立一行；与版权行之间保留空行，不再紧贴版权行下方。链接加粗、无下划线、可点击并通过系统浏览器打开的样式与行为不变。
- `tools/verify_app_info.py` 增加资源引用顺序校验，确认官网行位于组件列表之后、版权行之前。

### 验证与构建（1.1.3）

- 验证：`verify_card_dialogs.py` **13/13 PASS**；`verify_app_info.py` **9/9 PASS**；`verify_legal_pages.py` **35/35 PASS**；`verify_gesture_drawer.py` **46/46 PASS**；`verify_haptics.py` **67/67 PASS**；`verify_drawer_favorites.py` **59/59 PASS**；`verify_update.py` **34/34 PASS**；`verify_edge_to_edge.py` **76/76 PASS, 0 FAIL**；`verify_image_metadata.py` **3 PASS / 0 FAIL**；`verify_infinity_order.py` **57 checks PASS**；`verify_offline_cache.py` **38/38 PASS**；`verify_splash_pacing.py --label new --out-dir scratch/verify6` **83 PASS / 1 FAIL**（仍是 Windows JDK 17 `javap` 输出 CRLF 导致 `MainActivity` 字节码正则不匹配的已知环境误报；源码检查与其余项全部 PASS，本次未改动开屏流程）。
- **构建**：`version.properties` 为 `VERSION_NAME=1.1.3` / `VERSION_CODE=50`；`dist/Limitless-1.1.3.apk`（324403 字节，sha256 `009065b1a01c8d0067b8827e4bd3bbdba698ef253202f36ab25c0cbbf8ab9de7`），v2 + v3 签名证书 SHA-256 `892d6ac9…`；`aapt2 dump badging` 确认包名 `cn.net.limitless`、versionCode 50 / versionName 1.1.3、minSdk 24、targetSdk 34、权限 `INTERNET` + `VIBRATE` + `REQUEST_INSTALL_PACKAGES`；`zipalign -c 4` 通过；`dist/version` 为 `v1.1.3` / `Limitless-1.1.3.apk` / `调整关于页面官网链接位置`，已运行 `pwsh tools/publish_update.ps1 -Notes "调整关于页面官网链接位置"` 上传至 `https://limitless.net.cn/forDown/LAPP/`。
- **版本控制**：已提交并推送 `main`，打 `v1.1.3` 标签并推送。当前开发/构建/发布均在 Windows 桌面（非 Android 系统）完成，无 Android 运行时；真机安装与关于页链接跳转验证按需由用户自行完成。

## 1.1.2 的变化

### 关于页面新增官网链接

- `AboutDialog` 在版权行下方新增一行“此应用的官网：https://limitless.net.cn/?p=4960”，前缀与网址分别使用独立字符串资源 `about_official_prefix` / `about_official_url`；其中网址通过 `appendLink` 加粗、无下划线、可点击，点击播放 `Haptics.LINK` 并通过系统浏览器（`Intent.ACTION_VIEW`）打开，无可用浏览器时提示 `no_app_for_link`。保留原有官网网址链接的点击复制功能。
- 同步更新 `README.md`、`AGENTS.md`、`DEVELOPMENT_GUIDE.md` 与校验脚本 `tools/verify_app_info.py`、`tools/verify_gesture_drawer.py`、`tools/verify_haptics.py`。

### 验证与构建（1.1.2）

- 验证：`verify_card_dialogs.py` **13/13 PASS**；`verify_app_info.py` **9/9 PASS**；`verify_legal_pages.py` **35/35 PASS**；`verify_gesture_drawer.py` **46/46 PASS**；`verify_haptics.py` **67/67 PASS**；`verify_drawer_favorites.py` **59/59 PASS**；`verify_update.py` **34/34 PASS**；`verify_edge_to_edge.py` **76/76 PASS, 0 FAIL**；`verify_image_metadata.py` **3 PASS / 0 FAIL**；`verify_infinity_order.py` **57 checks PASS**；`verify_offline_cache.py` **38/38 PASS**；`verify_splash_pacing.py --label new --out-dir scratch/verify6` **83 PASS / 1 FAIL**（仍是 Windows JDK 17 `javap` 输出 CRLF 导致 `MainActivity` 字节码正则不匹配的已知环境误报；源码检查与其余项全部 PASS，本次未改动开屏流程）。
- **构建**：`version.properties` 为 `VERSION_NAME=1.1.2` / `VERSION_CODE=49`；`dist/Limitless-1.1.2.apk`（324403 字节，sha256 `8c14d8a87e2b2694e4222979cd192b753cf8dc668e2792b41d2850779710da57`），v2 + v3 签名证书 SHA-256 `892d6ac9…`；`aapt2 dump badging` 确认包名 `cn.net.limitless`、versionCode 49 / versionName 1.1.2、minSdk 24、targetSdk 34、权限 `INTERNET` + `VIBRATE` + `REQUEST_INSTALL_PACKAGES`；`zipalign -c 4` 通过；`dist/version` 为 `v1.1.2` / `Limitless-1.1.2.apk` / `关于页面新增官网链接`，已运行 `pwsh tools/publish_update.ps1 -Notes "关于页面新增官网链接"` 上传至 `https://limitless.net.cn/forDown/LAPP/`。
- **版本控制**：已提交并推送 `main`，打 `v1.1.2` 标签并推送。当前开发/构建/发布均在 Windows 桌面（非 Android 系统）完成，无 Android 运行时；真机安装与关于页链接跳转验证按需由用户自行完成。

## 1.1.1 的变化

### 隐私协议与用户协议披露口径完善

- 更新 `docs/privacy-policy.md`：补充系统 WebView 保存的 Cookie（含网页可能设置的第三方 Cookie）、LocalStorage、数据库与页面缓存等本地数据披露；补充更新包缓存、离线缓存可能包含页面内容提醒；明确不读取/上传 IMEI、MAC、Android ID、广告标识符等设备标识符，同时说明联网请求会发送 IP 地址、访问时间、请求地址及 User-Agent（含设备型号/系统版本/浏览器或应用版本等）；将“不会上传个人数据”改为区分应用自身与访问本站/检查更新必然产生的网络通信数据；明确系统 WebView 由设备系统或系统更新提供、不属于应用打包或接入的第三方 SDK；补充 Android 8.0+ 安装未知应用授权流程、Android 7.x 由系统安装器确认、系统分享组件、撤回同意路径与清除本地数据范围、未满 14 周岁监护人同意及重大变更重新征得同意的条款。
- 更新 `docs/user-agreement.md`：明确系统 WebView 由设备操作系统或系统更新提供；删除与 GPLv3 冲突的商业转售限制并明确以 GPLv3 为准；补充系统文件选择器/系统分享组件说明及重大权利义务变化提示。
- 运行 `python tools/build_legal_pages.py` 将两份 Markdown 原样同步到 `res/raw/legal_privacy.txt`、`res/raw/legal_user_agreement.txt`；两个协议最后更新/生效日期均为 2026年12月25日。

### 验证与构建（1.1.1）

- 验证：`verify_card_dialogs.py` **13/13 PASS**；`verify_app_info.py` **9/9 PASS**；`verify_legal_pages.py` **35/35 PASS**（含 `LegalMarkdownTest`）；`verify_gesture_drawer.py` **46/46 PASS**；`verify_haptics.py` **67/67 PASS**；`verify_drawer_favorites.py` **59/59 PASS**；`verify_update.py` **34/34 PASS**；`verify_edge_to_edge.py` **76/76 PASS, 0 FAIL**；`verify_offline_cache.py` **38/38 PASS**；`verify_image_metadata.py` **3 PASS / 0 FAIL**；`verify_infinity_order.py` **57 checks PASS**；`verify_splash_pacing.py --label new --out-dir scratch/verify6` **83 PASS / 1 FAIL**（仍是 Windows JDK 17 `javap` 输出 CRLF 导致 `MainActivity` 字节码正则不匹配的已知环境误报；源码检查与其余项全部 PASS，本次未改动开屏流程）。
- **构建**：`version.properties` 为 `VERSION_NAME=1.1.1` / `VERSION_CODE=48`；`dist/Limitless-1.1.1.apk`（324403 字节，sha256 `999f060996c3bf7a1b3085c60739038b1b989adf16a13c0395a6fd35b50407f7`），v1 + v2 + v3 签名证书 SHA-256 `892d6ac9…`；`aapt2 dump badging` 确认包名 `cn.net.limitless`、versionCode 48 / versionName 1.1.1、minSdk 24、targetSdk 34；`zipalign -c 4` 通过；APK 内 `res/raw/legal_privacy.txt` 为 10861 字节且包含新版条款；`dist/version` 为 `v1.1.1` / `Limitless-1.1.1.apk` / `更新隐私协议与用户协议，完善披露口径`，已运行 `pwsh tools/publish_update.ps1 -Notes "更新隐私协议与用户协议，完善披露口径"` 上传至 `https://limitless.net.cn/forDown/LAPP/`。
- **版本控制**：已提交并推送 `main`，打 `v1.1.1` 标签并推送。当前开发/构建/发布均在 Windows 桌面（非 Android 系统）完成，无 Android 运行时；真机安装与协议阅读验证按需由用户自行完成。

## 1.1.0 的变化

### Android 7.0（API 24）兼容与 x86 32 位支持

- 合并 `android7` 分支到 `main`（包含说明文档技能文件的版权/格式提交 `d0a13c5`）：`AndroidManifest.xml` 的 `minSdkVersion` 26 → 24；`build.sh` 的 aapt2 `--min-sdk-version`、D8 `--min-api`、apksigner `--min-sdk-version` 同步改为 24，并启用 v1 签名（APK 同时含 v1/v2/v3 签名，继续使用 LAPPCERT 证书）。APK 为纯 Java/DEX，无 `lib/` 原生库，不区分 ABI，支持 x86 32 位设备。
- **Haptics**：新增 `Haptics$Api26Vibration`，隔离 `VibrationEffect`、`Vibrator.hasAmplitudeControl()` 与波形播放；外层 `Haptics` 不再引用 `VibrationEffect` / `VibrationAttributes` / `VibratorManager`，预定义效果 ID 改为纯 int 常量（`PREDEFINED_CLICK=0` / `DOUBLE_CLICK=1` / `TICK=2` / `HEAVY_CLICK=5`）；`PredefinedApi29`、`PrimitivesApi30` 在各自嵌套类内创建并播放；API 24/25 回退旧版 `Vibrator.vibrate(long[], -1)` 时序模式（无振幅控制/Composition/预定义效果）。API 26+ 的触感映射、调用顺序、强度缩放与波形语义保持不变。
- **MainActivity**：API 30/29/28 的 insets 逻辑拆入 `InsetsApi30` / `InsetsApi29` / `InsetsApi28`，API 24–27 使用 `getStableInset*()` 四边稳定 insets；`BarTintApi30` 隔离 `WindowInsetsController`；新增 `LimitlessClientApi26` 隔离 API 26 才存在的 `RenderProcessGoneDetail`，`configureWebView` 按 `Build.VERSION.SDK_INT >= 26` 选择；API 26+ 使用与旧版相同的回调逻辑，动画、视觉效果、交互模式与布局资源均未改动。
- **文档与测试同步**：`README.md` 最低系统改为 Android 7.0（API 24）；`DEVELOPMENT_GUIDE.md` 平台基线、构建流水线与启动检查清单改为 minSdk 24；`AGENTS.md` 更新全面屏 API 范围、API 类型隔离及 Haptics API 隔离说明；`tools/verify_haptics.py`、`tools/verify_drawer_favorites.py` 适配 `Api26Vibration`、`playWaveform` 与纯 int 预定义常量并增加外层类引用检查。
- **Android 7 已知限制**：API 24/25 无振幅强度档位/Composition/预定义触感，走旧版时序模式；无 `onRenderProcessGone` 渲染进程回调；不支持 `SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR`（浅色导航栏图标对比度受限）；离线快照脚本 `res/raw/offline_snapshot.js` 使用 `async/await`，需要较新 WebView（Chrome 55+），Android 7.0 出厂 WebView 51 若未更新则离线缓存不可用，普通浏览不受影响。

### 验证与构建（1.1.0）

- 验证：`verify_card_dialogs.py` **13/13 PASS**；`verify_app_info.py` **9/9 PASS**；`verify_legal_pages.py` **35/35 PASS**；`verify_gesture_drawer.py` **46/46 PASS**；`verify_haptics.py` **67/67 PASS**；`verify_drawer_favorites.py` **59/59 PASS**；`verify_update.py` **34/34 PASS**；`verify_edge_to_edge.py` **76/76 PASS, 0 FAIL**；`verify_offline_cache.py` **38/38 PASS**；`verify_image_metadata.py` **3 PASS / 0 FAIL**；`verify_infinity_order.py` **57 checks PASS**；`verify_splash_pacing.py --label new --out-dir scratch/verify6` **83 PASS / 1 FAIL**（仍是 Windows JDK 17 `javap` 输出 CRLF 导致 `MainActivity` 字节码正则不匹配的已知环境误报；源码检查与其余项全部 PASS，本次未改动开屏流程）。宿主字节码审计确认外层 `Haptics` 不含 `VibrationEffect`/`VibrationAttributes`/`VibratorManager`，外层 `MainActivity` 不含 `Insets`/`DisplayCutout`/`WindowInsetsController`/`RenderProcessGoneDetail`，API 24/25 使用旧版 `Vibrator.vibrate(long[], int)`；`aapt2 dump badging` 确认 `sdkVersion 24`、`targetSdkVersion 34`、版本 47 / 1.1.0、无 `native-code`。
- **构建**：`version.properties` 为 `VERSION_NAME=1.1.0` / `VERSION_CODE=47`；`dist/Limitless-1.1.0.apk`（324403 字节，sha256 `a0a2780fc3f65cb4c06dd1998c9bab8172560ed3ed912bdb02fe642437674409`），v1 + v2 + v3 签名证书 SHA-256 `892d6ac9…`；`zipalign -c 4` 通过；`dist/version` 为 `v1.1.0` / `Limitless-1.1.0.apk` / `支持 Android 7.0（API 24）及 x86 32 位设备`，已运行 `pwsh tools/publish_update.ps1 -Notes "支持 Android 7.0（API 24）及 x86 32 位设备"` 上传至 `https://limitless.net.cn/forDown/LAPP/`。
- **版本控制**：已将 `android7` 分支快进合并到 `main`，提交发布改动并推送 `main`，打 `v1.1.0` 标签并推送。当前开发/构建/发布均在 Windows 桌面（非 Android 系统）完成，无 Android 运行时；真机安装与 Android 7 手感/兼容性验证按需由用户自行完成。

## 1.0.14 的变化

### 备案信息与开发环境说明

- 设置页“应用备案信息”弹窗中的公安备案文案由“公安备案信息：正在备案中”改为“公安备案状态：已备案”；公安备案没有对外编号可填写，只展示状态。同步更新 `res/values/strings.xml`、`tools/verify_app_info.py`、`README.md`、`AGENTS.md`、`DEVELOPMENT_GUIDE.md`。
- 明确当前开发环境是 Windows 桌面（非 Android 系统），早期基于 Android 手机 DSH Go 的开发/测试流程已过期；桌面可完成源码编辑、APK 构建、宿主静态/编译校验与发布，依赖 Android 运行时的测试（真机安装、WebView、输入法、触感、系统权限等）无法直接执行，需由用户在真机按需验证。同步更新 `README.md`、`AGENTS.md`、`DEVELOPMENT_GUIDE.md` 与本文件顶部说明。

### 验证与构建（1.0.14）

- 验证：`verify_card_dialogs.py` **13/13 PASS**；`verify_app_info.py` **9/9 PASS**；`verify_legal_pages.py` **35/35 PASS**；`verify_gesture_drawer.py` **46/46 PASS**；`verify_haptics.py` **67/67 PASS**；`verify_drawer_favorites.py` **59/59 PASS**；`verify_update.py` **34/34 PASS**；`verify_edge_to_edge.py` **76/76 PASS, 0 FAIL**；`verify_offline_cache.py` **38/38 PASS**；`verify_image_metadata.py` **3 PASS / 0 FAIL**；`verify_infinity_order.py` **57 checks PASS**；`verify_splash_pacing.py --label new --out-dir scratch/verify6` **83 PASS / 1 FAIL**（仍是 Windows JDK 17 `javap` 输出 CRLF 导致 `MainActivity` 字节码正则不匹配的已知环境误报；源码检查与其余项全部 PASS，本次未改动 `MainActivity`/`SplashView`）。
- **构建**：`version.properties` 为 `VERSION_NAME=1.0.14` / `VERSION_CODE=46`；`dist/Limitless-1.0.14.apk`（316026 字节，sha256 `9076d3c1d4300b07c508cfca0f941a51da4560d48edcefa22deacdedb7c3f91d`），v2 + v3 签名证书 SHA-256 `892d6ac9…`；`aapt2 dump badging` 确认包名 `cn.net.limitless`、versionCode 46 / versionName 1.0.14、minSdk 26、targetSdk 34、权限 `INTERNET` + `VIBRATE` + `REQUEST_INSTALL_PACKAGES`；`zipalign -c 4` 通过；`dist/version` 为 `v1.0.14` / `Limitless-1.0.14.apk` / `修正公安备案状态并更新开发环境说明`，已运行 `pwsh tools/publish_update.ps1 -Notes "修正公安备案状态并更新开发环境说明"` 上传至 `https://limitless.net.cn/forDown/LAPP/`。
- **版本控制**：已提交并推送 `main`，打 `v1.0.14` 标签并推送。当前开发/构建/发布均在 Windows 桌面（非 Android 系统）完成（无 Android 运行时或测试目录），APK 留在 `dist/` 并已发布更新服务器；真机安装与手感验证按需由用户自行完成。

## 1.0.13 的变化

### 更新提示的忽略按钮文案改为“忽略此次”

- `update_button_ignore` 从“忽略这次更新”改为“忽略此次”，避免更新提示弹窗按钮出现单字换行；按钮顺序与忽略版本的语义不变。
- 同步更新 `tools/verify_update.py`、`README.md`、`AGENTS.md`、`DEVELOPMENT_GUIDE.md` 中的按钮文案说明。

### 验证与构建（1.0.13）

- 验证：`verify_update.py` **34/34 PASS**；`verify_card_dialogs.py` **13/13 PASS**；`verify_app_info.py` **9/9 PASS**；`verify_drawer_favorites.py` **59/59 PASS**；`verify_offline_cache.py` **38/38 PASS**；`verify_haptics.py` **67/67 PASS**；`verify_gesture_drawer.py` **46/46 PASS**；`verify_edge_to_edge.py` **76/76 PASS**；`verify_legal_pages.py` **35/35 PASS**；`verify_image_metadata.py` **3 PASS / 0 FAIL**。
- **构建**：`version.properties` 为 `VERSION_NAME=1.0.13` / `VERSION_CODE=45`；`dist/Limitless-1.0.13.apk`（316009 字节，sha256 `70f44da1dd54a9abb712efc408bcfbe443728fc3166f0cdf51a4505f1bf54e47`），v2 + v3 签名证书 SHA-256 `892d6ac9…`；`aapt2 dump badging` 确认包名 `cn.net.limitless`、versionCode 45 / versionName 1.0.13、minSdk 26、targetSdk 34、权限 `INTERNET` + `VIBRATE` + `REQUEST_INSTALL_PACKAGES`；`zipalign -c 4` 通过；`dist/version` 为 `v1.0.13` / `Limitless-1.0.13.apk` / `更新提示的忽略按钮文案改为“忽略此次”`，已运行 `pwsh tools/publish_update.ps1 -Notes ...` 上传至 `https://limitless.net.cn/forDown/LAPP/`。
- **版本控制**：已提交并推送 `main`，打 `v1.0.13` 标签并推送。当前开发/构建/发布均在电脑完成（无手机环境或测试目录），APK 留在 `dist/` 并已发布更新服务器；真机安装与手感验证按需由用户自行完成。

## 1.0.12 的变化

### 弹窗按钮改为深色实心圆角样式

- `Limitless.DialogButton` 改为继承 `Limitless.Button.Dark`：复用 `bg_button_dark`（14dp 圆角、`#1E1E1E` 底、1dp `#CCCCCC` 描边、白色 ripple）与 `button_dark_text`（`#EFEFEF`）、`sans-serif-medium` 14sp、minHeight 44dp；删除 `bg_dialog_button.xml`，不恢复纯文字按钮。卡片底部 padding 改为 20dp、按钮行 `marginTop` 改为 16dp，可见按钮之间 10dp 间距：1–2 个按钮横向等宽，3 个按钮（更新弹窗的忽略 / 关闭 / 更新）由 `LimitlessDialog.arrangeButtons()` 改为纵向整行排列；首次启动隐私弹窗 `dialog_privacy.xml` 的按钮保持不变。
- 测试与文档：`tools/verify_card_dialogs.py` 更新为校验深色按钮复用、10dp 间距与 3 按钮纵向排列（13 项）；同步更新 `README.md`、`AGENTS.md`、`DEVELOPMENT_GUIDE.md`。
- 验证：`verify_card_dialogs.py` **13/13 PASS**；`verify_update.py` **34/34 PASS**；`verify_drawer_favorites.py` **59/59 PASS**；`verify_offline_cache.py` **38/38 PASS**；`verify_haptics.py` **67/67 PASS**；`verify_gesture_drawer.py` **46/46 PASS**；`verify_edge_to_edge.py` **76/76 PASS**；`verify_app_info.py` **9/9 PASS**；`verify_legal_pages.py` **35/35 PASS**；`verify_image_metadata.py` **3 PASS / 0 FAIL**。

### 验证与构建（1.0.12）

- **构建**：`version.properties` 为 `VERSION_NAME=1.0.12` / `VERSION_CODE=44`；`dist/Limitless-1.0.12.apk`（316009 字节，sha256 `864457346d891a50572e454c52c806b6ed07d2bea0d8c86455f302095de75e85`），v2 + v3 签名证书 SHA-256 `892d6ac9…`；`aapt2 dump badging` 确认包名 `cn.net.limitless`、versionCode 44 / versionName 1.0.12、minSdk 26、targetSdk 34、权限 `INTERNET` + `VIBRATE` + `REQUEST_INSTALL_PACKAGES`；`zipalign -c 4` 通过；`dist/version` 为 `v1.0.12` / `Limitless-1.0.12.apk` / `弹窗按钮改为深色实心圆角样式`，已运行 `pwsh tools/publish_update.ps1 -Notes ...` 上传至 `https://limitless.net.cn/forDown/LAPP/`。
- **版本控制**：已提交并推送 `main`，打 `v1.0.12` 标签并推送。当前开发/构建/发布均在电脑完成（无手机环境或测试目录），APK 留在 `dist/` 并已发布更新服务器；真机安装与手感验证按需由用户自行完成。

## 1.0.11 的变化

### 卡片弹窗：关于 / 更新 / 确认 / 收藏 / 离线缓存统一 Limitless 样式

- 新增 `LimitlessDialog`（`res/layout/dialog_card.xml` + `MaxHeightScrollView`）：窗口透明、dim 0.42、宽 92% 屏（上限 560dp），卡片背景 `@drawable/bg_dialog`（`card_bg` `#FFFFFF`、14dp 圆角、1dp `ink` 描边，对齐设置页卡片样式说明）；标题 20sp `sans-serif-medium`、正文 15sp ink 行距 4dp；正文为 `Spanned` 时自动应用 `LinkMovementMethod` + 透明高亮；底部为等宽纯文字按钮（`Limitless.DialogButton`：`bg_dialog_button` 圆角 ripple、`sans-serif-medium` 15sp ink、minHeight 44dp），按 neutral / negative / positive 实现左 / 中 / 右排布（对应更新弹窗“忽略这次更新 / 关闭 / 更新”）。正文最大 62% 屏高，GPLv3 等长文本在卡片内滚动。
- 全应用迁移：`AboutDialog`（关于、GPLv3、组件列表）、`UpdateDialog`、`UpdateManager` 安装权限提示、`SettingsActivity`（恢复默认外观、关闭自动更新、应用备案信息）、`MainActivity`（收藏 / 重命名收藏、离线缓存进度）全部改用 `LimitlessDialog.Builder`，源码不再使用原生 `AlertDialog`；`dialog_update`、`dialog_add_favorite`、`dialog_rename_favorite`、`dialog_offline_cache` 去掉外层 24dp 内边距（由卡片统一提供），`dialog_update` 去掉嵌套 `ScrollView`，离线缓存“取消”改由弹窗 negative 按钮承载；首次启动隐私弹窗仍为独立 `Dialog`，背景改用 `@drawable/bg_dialog`。删除旧 `dialog_bg.xml` 与 `dialog_bg` 颜色。所有按钮文案与触感（TAP / LINK / SUCCESS / ERROR 等）保持不变。
- 侧栏新增可隐藏功能“收藏此页面”（`menu_favorite`、`ic_menu_favorite_add` 书签加号图标、`DRAWER_ITEM_FAVORITE = "favorite"`），位于“复制此页访问链接”后、“离线缓存当前页”前；点击关闭抽屉后调用 `addCurrentPageToFavorites()`，与长按悬浮按钮共用预填确认收藏框。设置页“显示的功能按钮”新增 `drawer_visible_favorite` 开关（7 个开关），说明文案同时提到两种收藏入口；`SettingsActivity.DRAWER_VISIBILITY_SWITCH_IDS`、`AppSettings.HIDEABLE_DRAWER_ITEMS` 与布局顺序一致。
- 测试与文档：新增 `tools/verify_card_dialogs.py` 12 项；同步更新 `verify_drawer_favorites.py`（59/59）、`verify_offline_cache.py`（38/38）、`verify_gesture_drawer.py`、`verify_app_info.py` 中弹窗 / 侧栏断言；更新 `README.md`、`AGENTS.md`、`DEVELOPMENT_GUIDE.md`。

### 验证与构建（1.0.11）

- `python3 tools/verify_card_dialogs.py` **12/12 PASS**；`verify_app_info.py` **9/9 PASS**；`verify_legal_pages.py` **35/35 PASS**；`verify_gesture_drawer.py` **46/46 PASS**；`verify_haptics.py` **67/67 PASS**；`verify_drawer_favorites.py` **59/59 PASS**；`verify_update.py` **34/34 PASS**；`verify_edge_to_edge.py` **76/76 PASS**；`verify_offline_cache.py` **38/38 PASS**；`verify_image_metadata.py` **3 PASS / 0 FAIL**；`verify_infinity_order.py` **57 checks PASS**；`verify_splash_pacing.py --label new --out-dir scratch/verify6` **83 PASS / 1 FAIL**（仍是 Windows JDK 17 `javap` 输出 CRLF 导致 `MainActivity` 字节码正则不匹配的已知环境误报；用 LF 归一化后的 javap 输出独立复核 onCreate / loadInitialPage / $1 / $2 串行加载断言全部为 True，本次未改动这些流程）。
- **构建**：`version.properties` 为 `VERSION_NAME=1.0.11` / `VERSION_CODE=43`；`dist/Limitless-1.0.11.apk`（316105 字节，sha256 `32f7022d292e1256756383711335c78224629835841799d2c53c56a6679eb141`），v2 + v3 签名证书 SHA-256 `892d6ac9…`；`aapt2 dump badging` 确认包名 `cn.net.limitless`、versionCode 43 / versionName 1.0.11、minSdk 26、targetSdk 34、权限 `INTERNET` + `VIBRATE` + `REQUEST_INSTALL_PACKAGES`；`zipalign -c 4` 通过；`dist/version` 为 `v1.0.11` / `Limitless-1.0.11.apk` / `弹窗改为 Limitless 卡片样式；侧栏新增“收藏此页面”入口`，已运行 `pwsh tools/publish_update.ps1 -Notes ...` 上传至 `https://limitless.net.cn/forDown/LAPP/`。
- **版本控制**：已提交并推送 `main`，打 `v1.0.11` 标签并推送。当前开发/构建/发布均在电脑完成（无手机环境或测试目录），APK 留在 `dist/` 并已发布更新服务器；真机安装与手感验证按需由用户自行完成。

## 1.0.10 的变化

### 设置页卡片样式对齐扁平描边风格

- 卡片背景由 `@drawable/card_bg` 重命名为 `@drawable/bg_card`（并删除旧文件）：矩形、10dp 圆角、`card_bg` 填充改为 `#FFFFFF`、1dp `ink` `#1E1E1E` 描边；`Limitless.Card` 统一增加 `android:elevation="2dp"`，在 `SettingsActivity.applyCardClipping()` 对 8 张卡片设置 `setClipToOutline(true)`（`aapt2` 2.19 链接所用 API 23 平台 jar 不含 `android:clipToOutline` 属性）。
- 新增 `ink_muted` `#999999` 与 `ripple_light` `#1A1E1E1E`；页脚提示改用 `ink_muted`。设置页顶部返回按钮改用 `bg_icon_button`（透明椭圆水波纹）；“其他”卡片的四个可点击行改用 `bg_option_row`（`ripple_light` 水波纹），行高 `minHeight 64dp`、`paddingStart 16dp / paddingEnd 12dp / paddingTop/Bottom 10dp`，箭头增加 `marginStart 6dp`，由卡片轮廓裁切圆角。协议页卡片同步改用 `bg_card`。
- `README.md` 功能说明无需变化；`AGENTS.md` 补充卡片样式与 `clipToOutline` 的实现位置说明。
- **验证**：`verify_app_info.py` **9/9 PASS**；`verify_legal_pages.py` **35/35 PASS**；`verify_gesture_drawer.py` **46/46 PASS**；`verify_haptics.py` **67/67 PASS**；`verify_drawer_favorites.py` **57/57 PASS**；`verify_update.py` **34/34 PASS**；`verify_edge_to_edge.py` **76/76 PASS**；`verify_offline_cache.py` **38/38 PASS**；`verify_image_metadata.py` **3 PASS / 0 FAIL**；`verify_infinity_order.py` **57 checks PASS**；`verify_splash_pacing.py --label new --out-dir scratch/verify6` **83 PASS / 1 FAIL**（仍是 Windows JDK 17 `javap` CRLF 导致 `MainActivity` 字节码检查的环境误报；源码检查与其余项全部 PASS）。
- **构建**：`version.properties` 为 `VERSION_NAME=1.0.10` / `VERSION_CODE=42`；`dist/Limitless-1.0.10.apk`（311 775 字节，sha256 `4241a7868d96ad7329a053f006e8bb0d542a00e8cda9e9aa6dd496d0439e4bdb`），v2 + v3 签名证书 SHA-256 `892d6ac9…`；`aapt2 dump badging` 确认包名 `cn.net.limitless`、versionCode 42 / versionName 1.0.10、minSdk 26、targetSdk 34、权限 `INTERNET` + `VIBRATE` + `REQUEST_INSTALL_PACKAGES`；`zipalign -c 4` 通过；`dist/version` 更新为 `v1.0.10` / `Limitless-1.0.10.apk` / `修复设置页卡片样式`。

## 1.0.9 的变化

### 应用备案信息行移至“关于”上方

- `res/layout/activity_settings.xml` 的“其他”分区顺序调整为：用户协议、隐私协议、应用备案信息、关于；应用备案信息成为倒数第二个菜单项，分隔线随行调整，点击行为、对话框内容与备案链接保持不变。
- 同步更新 `tools/verify_app_info.py`、`tools/verify_legal_pages.py` 的行顺序校验，以及 `README.md`、`AGENTS.md` 中的位置说明。
- **验证**：`verify_app_info.py` **9/9 PASS**；`verify_legal_pages.py` **35/35 PASS**；`verify_gesture_drawer.py` **46/46 PASS**；`verify_haptics.py` **67/67 PASS**；`verify_drawer_favorites.py` **57/57 PASS**；`verify_update.py` **34/34 PASS**；`verify_edge_to_edge.py` **76/76 PASS**；`verify_offline_cache.py` **38/38 PASS**；`verify_image_metadata.py` **3 PASS / 0 FAIL**；`verify_infinity_order.py` **57 checks PASS**；`verify_splash_pacing.py --label new --out-dir scratch/verify6` **83 PASS / 1 FAIL**（仍是 Windows JDK 17 `javap` CRLF 导致 `MainActivity` 字节码检查的环境误报，源码检查与其余项全部 PASS）。
- **构建**：`version.properties` 为 `VERSION_NAME=1.0.9` / `VERSION_CODE=41`；`dist/Limitless-1.0.9.apk`（307 526 字节，sha256 `dcf46ca6d5218c5483ffa1c110598ccb39cadeac38b9eeb9e80d7d84706fae97`），v2 + v3 签名证书 SHA-256 `892d6ac9…`；`aapt2 dump badging` 确认包名 `cn.net.limitless`、versionCode 41 / versionName 1.0.9、minSdk 26、targetSdk 34、权限 `INTERNET` + `VIBRATE` + `REQUEST_INSTALL_PACKAGES`；`zipalign -c 4` 通过；`dist/version` 更新为 `v1.0.9` / `Limitless-1.0.9.apk` / `应用备案信息移至关于上方`。

## 1.0.8 的变化

### 协议页中的本站链接改为应用内打开

- `PrivacyActivity` 的协议链接点击统一走 `openLink(url)`：先由 `MainActivity.normalizeSiteUrl(url)` 判断，若为本站（`limitless.net.cn` 及子域，`http` 自动升级为 `https`）则通过 `MainActivity.openUrlInApp(this, siteUrl)` 发起带 `EXTRA_OPEN_URL` 的 Intent（`FLAG_ACTIVITY_CLEAR_TOP | FLAG_ACTIVITY_SINGLE_TOP`），回到主界面的 WebView 打开；站外链接与 `mailto:` 保持 `openExternal` 的 `ACTION_VIEW` 交给系统浏览器/邮件应用。`isSiteHost` 只在 `MainActivity` 定义一份，`PrivacyActivity` 不再复制站点判断。
- `MainActivity` 新增 `EXTRA_OPEN_URL`、`normalizeSiteUrl`、`openUrlInApp`、`takeOpenUrl` 与 `onNewIntent`：已有实例收到 Intent 时更新 `lastUrl`、清理错误页/抽屉；若已同意协议且首屏已开始加载（`pageLoadStarted`），直接在 `webView.loadUrl(target)` 打开；若尚未同意协议或首屏尚未开始加载（例如首次启动协议弹窗期间、或开屏串行流程未结束），只更新 `lastUrl`，等用户同意或开屏结束后按原有串行流程加载，保证同意前绝不发起网络请求。`onCreate` 也消费 `EXTRA_OPEN_URL`（覆盖恢复的 `lastUrl`），`handleUrl` 复用 `normalizeSiteUrl`。
- 同步更新 `README.md`、`AGENTS.md` 与 `tools/verify_legal_pages.py`（新增“本站链接通过 MainActivity 应用内 WebView 打开”校验，**35/35 PASS**）。
- **验证**：`verify_app_info.py` **9/9 PASS**；`verify_gesture_drawer.py` **46/46 PASS**；`verify_haptics.py` **67/67 PASS**；`verify_drawer_favorites.py` **57/57 PASS**；`verify_update.py` **34/34 PASS**；`verify_edge_to_edge.py` **76/76 PASS**；`verify_offline_cache.py` **38/38 PASS**；`verify_image_metadata.py` **3 PASS / 0 FAIL**；`verify_infinity_order.py` **57 checks PASS**；`verify_splash_pacing.py --label new --out-dir scratch/verify6` **83 PASS / 1 FAIL**（仍是 Windows JDK 17 `javap` CRLF 导致 `MainActivity` 字节码检查的环境误报，源码检查与其余项全部 PASS）。
- **构建**：`version.properties` 为 `VERSION_NAME=1.0.8` / `VERSION_CODE=40`；`dist/Limitless-1.0.8.apk`（307 526 字节，sha256 `605657787258b50801241dd463a9eaac62dd8772f0d31e9f35779c7b0900f10e`），v2 + v3 签名证书 SHA-256 `892d6ac9…`；`dist/version` 更新为 `v1.0.8` / `Limitless-1.0.8.apk` / `协议页本站链接改为应用内打开`。

## 1.0.7 的变化

### 协议正文改放 res/raw（与「关于」页 GPLv3 同路径），修复真机内容加载失败

- **现象**：真机安装 1.0.6 后打开用户协议页面，标题栏正常但正文显示“协议内容加载失败，请重新安装应用。”，即 `PrivacyActivity.readAsset` 从 `getAssets().open("legal/user-agreement.md")` 读取时抛出了 `IOException`。
- **根因**：1.0.6 虽然已经把 APK 内的 `assets/legal/*.md` 打包进去（本地解包可见），但真机上 `getAssets().open(...)` 读取失败；这也解释了 1.0.5 中 `shouldInterceptRequest` 从 `getAssets().open(...)` 读取失败后返回 `null`、WebView 转而请求网络并显示“请检查网络连接后重试”。1.0.4 的 `file:///android_asset/` 同样依赖 assets。按用户建议改用「关于」页 GPLv3 的同款做法：把协议正文放进 `res/raw/`，用 `getResources().openRawResource(...)` 读取。
- **改动**：
  - `tools/build_legal_pages.py` 改为将 `docs/user-agreement.md` / `docs/privacy-policy.md` 原样同步为 `res/raw/legal_user_agreement.txt` / `res/raw/legal_privacy.txt`；删除 `assets/` 目录；`build.sh` 移除 `-A "$ROOT/assets"`。
  - `PrivacyActivity` 改为根据 `DOCUMENT_USER_AGREEMENT` 选择 `R.raw.legal_user_agreement` / `R.raw.legal_privacy`，通过 `getResources().openRawResource(resId)` 以 UTF-8 读取，再交给原生 `LegalMarkdown` + `SpannableStringBuilder` 渲染；页面布局、标题、返回、链接触感与系统浏览器打开逻辑保持不变。
  - `tools/verify_legal_pages.py` 同步校验 docs 与 `res/raw/legal_*.txt` 字节一致、`assets` 目录已移除、`PrivacyActivity` 使用 `openRawResource` 且不使用 `getAssets()`/WebView、`build.sh` 不再使用 `-A assets`；同步更新 `README.md`、`AGENTS.md`。
- **验证**：`python3 tools/verify_legal_pages.py` **34/34 PASS**；`verify_app_info.py` **9/9 PASS**；`verify_gesture_drawer.py` **46/46 PASS**；`verify_haptics.py` **67/67 PASS**；`verify_drawer_favorites.py` **57/57 PASS**；`verify_update.py` **34/34 PASS**；`verify_edge_to_edge.py` **76/76 PASS**；`verify_offline_cache.py` **38/38 PASS**；`verify_image_metadata.py` **3 PASS / 0 FAIL**；`verify_infinity_order.py` **57 checks PASS**；`verify_splash_pacing.py --label new --out-dir scratch/verify6` **83 PASS / 1 FAIL**（同上：Windows JDK 17 `javap` CRLF 导致 `MainActivity` 字节码项环境误报，本次未改动 `MainActivity`/`SplashView`）。
- **构建**：`version.properties` 为 `VERSION_NAME=1.0.7` / `VERSION_CODE=39`；`dist/Limitless-1.0.7.apk`（307 526 字节，sha256 `25f3c1cc133715df8ff54f54ec3bb8cc2d4fd96f62b585a5f4b07b54c2fd942c`），v2 + v3 签名证书 SHA-256 `892d6ac9…`；`aapt2 dump badging` 确认包名 `cn.net.limitless`、versionCode 39 / versionName 1.0.7、minSdk 26、targetSdk 34、权限 `INTERNET` + `VIBRATE` + `REQUEST_INSTALL_PACKAGES`；`zipalign -c 4` 通过；APK 内协议正文位于 `res/raw/legal_privacy.txt` 与 `res/raw/legal_user_agreement.txt`；`dist/version` 更新为 `v1.0.7` / `Limitless-1.0.7.apk` / `修复协议页内容加载失败`。当前 Windows 构建环境未挂载 `/sdcard/Download/DSH-Go/`，未复制到手机目录；真机安装与验证由用户自行完成。

## 1.0.6 的变化

### 协议页改为原生 TextView 渲染 Markdown，彻底移除 WebView 依赖

- **现象**：1.0.5 安装到真机后，从首次启动弹窗或设置页打开用户协议 / 隐私协议仍进入错误页，提示“无法打开页面 / 请检查网络连接后重试。”（`onReceivedError` 收到网络类错误，说明 WebView 没有从本地拦截拿到内容）。
- **原因**：1.0.4 依赖 WebView 的 `file:///android_asset/`（受 `setAllowFileAccess(false)` 等文件策略影响）；1.0.5 改为合成 HTTPS 地址 + `shouldInterceptRequest` 返回 `WebResourceResponse` 后，真机上仍出现网络错误，协议加载依赖 WebView 实现与网络栈的不可控行为。按用户建议放弃用 WebView 打开本地 HTML。
- **改动**：
  - 新增纯 Java 解析器 `src/cn/net/limitless/LegalMarkdown.java`，解析 `docs/` 协议实际用到的 Markdown 语法：ATX 标题、引用块、有序/无序列表（含缩进嵌套）、管道表格、粗体、行内代码、Markdown 链接与内联 `<a href>`。
  - `PrivacyActivity` 重写为原生阅读页：不创建 WebView、不加载 URL、不访问网络；从 `assets/legal/privacy.md` / `assets/legal/user-agreement.md` 读取 UTF-8 正文，用 `SpannableStringBuilder` 映射标题层级、引用、列表缩进、表格标签/值与行内样式；协议内链接通过 `LinkMovementMethod` + `ClickableSpan` 播放 `Haptics.LINK` 并用 `ACTION_VIEW` 交给系统浏览器（仅允许 http/https/mailto），`mailto:` 同样由系统处理；返回播放 `Haptics.NAV_BACK`。
  - `res/layout/activity_privacy.xml` 改为 `ScrollView` + 卡片 + `TextView`（`privacy_content`），移除 WebView、进度条、错误页与重试按钮，保留标题栏与返回按钮；新增字符串 `legal_content_unavailable` 作为资源读取失败时的兜底提示。
  - `tools/build_legal_pages.py` 改为将 `docs/privacy-policy.md` / `docs/user-agreement.md` 原样同步为 `assets/legal/privacy.md` / `assets/legal/user-agreement.md`；删除旧的 `assets/legal/*.html`，不再依赖 Python-Markdown。`tools/verify_legal_pages.py` 重写为校验 docs/assets 同步、无遗留 HTML、原生渲染/链接跳转/布局无 WebView，并运行宿主机 `tools/LegalMarkdownTest.java`（含两份真实协议的标题、链接、权限表与残留标记检查）。`tools/verify_haptics.py` 的协议页检查同步改为返回/链接触感与锚点。
  - 同步更新 `README.md`、`AGENTS.md` 中协议页说明。
- **验证**：`python3 tools/verify_legal_pages.py` **34/34 PASS**；`verify_app_info.py` **9/9 PASS**；`verify_gesture_drawer.py` **46/46 PASS**；`verify_haptics.py` **67/67 PASS**；`verify_drawer_favorites.py` **57/57 PASS**；`verify_update.py` **34/34 PASS**；`verify_edge_to_edge.py` **76/76 PASS**；`verify_offline_cache.py` **38/38 PASS**；`verify_image_metadata.py` **3 PASS / 0 FAIL**；`verify_infinity_order.py` **57 checks PASS**；`verify_splash_pacing.py --label new --out-dir scratch/verify6` **83 PASS / 1 FAIL**：唯一失败项为已知的 Windows JDK 17 `javap` 输出 CRLF 导致 `MainActivity` 字节码解析为空的环境误报（本次未改动 `MainActivity`/`SplashView`，源码检查、开屏节奏与预览项全部 PASS；1.0.1/1.0.2 记录过同一问题）。重新运行 `python3 tools/build_legal_pages.py` 后 docs 与 assets 一致。
- **构建**：`version.properties` 为 `VERSION_NAME=1.0.6` / `VERSION_CODE=38`；`dist/Limitless-1.0.6.apk`（307 522 字节，sha256 `ab71e4e35e4282e8901dd4e7465c0dfc0b6890f033eefe5b8ae72a150932b988`），v2 + v3 签名证书 SHA-256 `892d6ac9…`；`aapt2 dump badging` 确认包名 `cn.net.limitless`、versionCode 38 / versionName 1.0.6、minSdk 26、targetSdk 34、权限 `INTERNET` + `VIBRATE` + `REQUEST_INSTALL_PACKAGES`；`zipalign -c 4` 通过；APK 内仅有 `assets/legal/privacy.md` 与 `assets/legal/user-agreement.md`；`dist/version` 更新为 `v1.0.6` / `Limitless-1.0.6.apk` / `协议页改为原生文本渲染，修复无法打开问题`。当前 Windows 构建环境未挂载 `/sdcard/Download/DSH-Go/`，未复制到手机目录；真机安装与验证由用户自行完成。

## 1.0.5 的变化

### 修复打开用户协议 / 隐私协议提示“无法打开页面”

- **现象**：真机安装 1.0.4 后，从首次启动协议弹窗或设置页打开用户协议 / 隐私协议，页面进入错误页提示无法打开。
- **根因**：1.0.4 的 `PrivacyActivity` 直接 `loadUrl("file:///android_asset/legal/*.html")`，并保持 `setAllowFileAccess(false)` 等 WebView 文件访问限制；真机 WebView 对该 `file://` 主框架加载失败触发 `onReceivedError`，显示错误页。另外 `handleUrl` 对 `file` scheme 返回 `true`（拦截导航），这条加载路径整体依赖 WebView 的 `file://` 策略。
- **修复**：`PrivacyActivity` 改用合成 HTTPS 地址 `https://legal.limitless.local/privacy.html` / `https://legal.limitless.local/user-agreement.html` 加载，在 `PrivacyClient.shouldInterceptRequest` 中按白名单路径从 `getAssets()` 读取 `assets/legal/privacy.html` / `assets/legal/user-agreement.html`，返回 `text/html; utf-8` 且 `Cache-Control: no-store`（与离线缓存 `OfflineStore` 的合成地址思路一致），不再依赖 `file://`；`handleUrl` 放行该合成地址，`limitless.net.cn` 在线版本链接仍在当前 WebView 内打开，其他链接与 `mailto:` 仍交给系统浏览器。`setAllowFileAccess(false)` 等安全设置保持不变。
- **验证**：`python3 tools/verify_legal_pages.py` **22/22 PASS**（更新校验合成 HTTPS URL、`shouldInterceptRequest` 从 assets 读取、白名单路径、`Cache-Control: no-store`、源码不含 `file:///` 加载）；`verify_app_info.py` **9/9**、`verify_update.py` **34/34**、`verify_haptics.py` **67/67**、`verify_drawer_favorites.py` **57/57**、`verify_edge_to_edge.py` **76/76**、`verify_gesture_drawer.py` **46/46**、`verify_offline_cache.py` **38/38**、`verify_image_metadata.py` 全通过、`verify_infinity_order.py` **57 checks PASS**。
- **构建**：`version.properties` 为 `VERSION_NAME=1.0.5` / `VERSION_CODE=37`；`dist/Limitless-1.0.5.apk`（307 526 字节，sha256 `4a30f0b5338d24fc67d7b0ecdee6dd0d64a64bc84f6b8aa7aca8d7eeff2e688f`），v2 + v3 签名证书 SHA-256 `892d6ac9…`；`aapt2 dump badging` 确认包名 `cn.net.limitless`、versionCode 37 / versionName 1.0.5、minSdk 26、targetSdk 34、权限 `INTERNET` + `VIBRATE` + `REQUEST_INSTALL_PACKAGES`；`zipalign -c 4` 通过。`dist/version` 更新为 `v1.0.5` / `Limitless-1.0.5.apk` / `修复打开用户协议与隐私协议提示无法打开`。
- **真机**：按用户要求，智能体未安装、未操控手机；由用户自行安装验证。

## 1.0.4 的变化

### 用户协议与隐私协议内置离线页面

- 首次启动的协议提示弹窗标题改为“用户协议与隐私协议”，正文说明继续前需阅读并同意《用户协议》和《隐私协议》，并提供“查看完整《用户协议》”与“查看完整《隐私协议》”两个下划线入口；设置页“其他”分区在“应用备案信息”下方、“隐私协议”上方新增“用户协议”行。
- 新增协议 Markdown 源文件 `docs/user-agreement.md`、`docs/privacy-policy.md`；`tools/build_legal_pages.py` 按 limitless 网站“浅灰底 + 白色圆角卡片 + 近黑描边 + 柔和阴影”卡片风格编译为自包含离线页面 `assets/legal/user-agreement.html`、`assets/legal/privacy.html`（不引用外部脚本、样式表、字体或图片，页面无脚本）。`build.sh` 在 `aapt2 link` 时增加 `-A "$ROOT/assets"` 将页面打包进 APK。
- `PrivacyActivity` 改为通过 `DOCUMENT_PRIVACY` / `DOCUMENT_USER_AGREEMENT` 选择 `file:///android_asset/legal/privacy.html` / `file:///android_asset/legal/user-agreement.html` 本地加载，标题随协议切换；背景色与 WebView 底色改为 `@color/splash_bg`。协议页顶部“在线版本”等 `limitless.net.cn` 链接在当前 WebView 内继续打开（自动将 HTTP 升级为 HTTPS），其他站外链接与 `mailto:` 交给系统浏览器；首次启动对话框留在其后方，返回后仍可重新选择同意或拒绝。
- README 顶部补充 README / 用户协议 / 隐私协议在线页面链接及“在线版本仅供参考，以应用内版本为准”的说明，并补充协议页功能与文档更新流程；新增 `tools/verify_legal_pages.py` 校验协议源文件、编译产物风格与集成入口。另无损剥离 `preview/screenshot.jpg` 的 EXIF 段（逐像素校验不变），使图片元数据校验通过。

### 应用备案信息显示 ICP 备案号

- 设置页“其他”分区的“应用备案信息”行位于“用户协议”上方；点击播放 `TAP` 并弹出标题为“应用备案信息”的对话框，内容为“ICP备案信息：陕ICP备2026018470号-2A”与“公安备案信息：正在备案中”，不再显示“应用正在备案中。”。
- ICP 备案号为 `StyleSpan(Typeface.BOLD)` + `ClickableSpan`（保持无下划线），点击播放 `Haptics.LINK` 并通过 `ACTION_VIEW` 打开 `https://beian.miit.gov.cn/`，无可用浏览器时提示 `no_app_for_link`；关闭按钮复用“关闭”并播放 `TAP`。README 合规性章节同步列出 ICP 备案号与公安备案状态。

### 验证与构建（1.0.4）

- `python3 tools/verify_legal_pages.py` **22/22 PASS**（协议源文件与离线 HTML 存在、自包含且符合 limitless 卡片风格、两组协议入口与标题、在线版本链接、本地 asset 加载与 WebView 内打开站内链接、`build.sh` 打包 `assets`）；重新运行 `python3 tools/build_legal_pages.py` 生成的产物与提交内容一致。
- `python3 tools/verify_app_info.py` **9/9 PASS**；`verify_drawer_favorites.py` **57/57 PASS**；`verify_gesture_drawer.py` **46/46 PASS**；`verify_haptics.py` **67/67 PASS**；`verify_update.py` **34/34 PASS**；`verify_edge_to_edge.py` **76/76 PASS**；`verify_offline_cache.py` **38/38 PASS**；`verify_image_metadata.py` **3 PASS / 0 FAIL**；`verify_infinity_order.py` **57 checks PASS**；`verify_splash_pacing.py --label new --out-dir scratch/verify6` **84 PASS / 0 FAIL**（含 `MainActivity$1`/`$2` 字节码检查）。
- **构建**：`version.properties` 为 `VERSION_NAME=1.0.4` / `VERSION_CODE=36`；`dist/Limitless-1.0.4.apk`（307 526 字节，sha256 `c72c6914409ffc1ad7723127cbea0a53228fd873c8945fa264e4458fa9e63c66`），v2 + v3 签名证书 SHA-256 `892d6ac9…`；`aapt2 dump badging` 确认包名 `cn.net.limitless`、versionCode 36 / versionName 1.0.4、minSdk 26、targetSdk 34、权限 `INTERNET` + `VIBRATE` + `REQUEST_INSTALL_PACKAGES`；`zipalign -c 4` 通过。`dist/version` 更新为 `v1.0.4` / `Limitless-1.0.4.apk` / `新增内置离线用户协议与隐私协议，应用备案信息显示ICP备案号`，APK 与 `dist/version` 已上传至 `https://limitless.net.cn/forDown/LAPP/`。
- **版本控制**：已提交并推送 `main`，打 `v1.0.4` 标签并推送。
- **真机**：按用户要求，智能体未安装、未操控手机；由用户自行安装验证。

## 1.0.3 的变化

### 修复离线缓存真机不滚动、无法开始保存

- **现象**：真机安装 1.0.2 后点击“离线缓存当前页”只看到“正在预加载并保存当前页面…”弹窗，页面不滚动，一直到 120 s 超时才失败。
- **根因**：`startOfflineCapture` 在页面已经加载完成之后才调用 `addJavascriptInterface(new OfflineSnapshotBridge(...), "LimitlessOffline")`。Android WebView 文档与 Chromium Java bridge 实现均规定：`addJavascriptInterface` / `removeJavascriptInterface` 只对之后新加载的页面生效，不会注入到当前已加载页面的 JS 上下文。页面脚本第一行 `var bridge = window.LimitlessOffline; if (!bridge) return;` 取不到桥直接返回，所以既没有滚动，也没有调用任何原生方法，弹窗只能等 120 s 超时。（桌面 Chromium 播放测试不经过 Android Java bridge，暴露不了这个问题。）
- **修复**：
  - 新增 `OfflineBridgeHost`，在 `MainActivity.configureWebView()` 里、首次 `loadUrl` 之前一次性 `addJavascriptInterface(offlineBridgeHost, "LimitlessOffline")`，使它在当前及后续所有页面都可见；只有 `@JavascriptInterface` 方法对外暴露，未激活时 `fetchDataUrl`/`fetchText` 返回错误哨兵、`writeChunk` 返回 false、`isCancelled()` 返回 true，普通浏览页面无法借它联网或写文件。
  - `startOfflineCapture` 不再临时注入/移除接口，只通过 `offlineBridgeHost.setActive(bridge)` 激活本次 `OfflineSnapshotBridge`；`cleanupOfflineCaptureUi` 改为 `setActive(null)`。`OfflineSnapshotBridge` 本身不再带 `@JavascriptInterface`，只作为每次捕获的临时状态与线程池宿主。
  - 新增 `scrollToPosition(x, y)`：先调用 `window.scrollTo`，若 `scrollY` 未变化再回退设置 `document.scrollingElement` / `documentElement` / `body` 的 `scrollTop`，兼容移动 WebView 的滚动属性差异；所有预加载与恢复滚动都走该 helper。
- **验证**：`tools/verify_offline_cache.py` 更新检查持久桥注册、`setActive` 激活/清理、桥方法注解与未激活保护，**38/38 PASS**；`verify_drawer_favorites.py` **57/57 PASS**；`verify_update.py` **34/34 PASS**；`verify_gesture_drawer.py` **46/46 PASS**；`node --check res/raw/offline_snapshot.js` 通过；`OfflineStoreTest` 通过。真机滚动与缓存行为待用户安装 1.0.3 确认。
- **构建**：`version.properties` 更新为 `VERSION_NAME=1.0.3` / `VERSION_CODE=35`；`dist/Limitless-1.0.3.apk`（295 072 字节，sha256 `de6bb1cb0a25231eb1594ac3844030759824c2b83542cd74616f61302272acce`），v2+v3 签名证书 SHA-256 `892d6ac9…`；`aapt2 dump badging` 确认包名 `cn.net.limitless`、versionCode 35 / versionName 1.0.3、minSdk 26、targetSdk 34、三项权限不变；`Limitless-source-1.0.3.zip` 已同步当前源码、资源、文档与工具。真机安装与实测由用户自行完成。

## 1.0.2 的变化

### 离线缓存当前页面

- 侧栏新增可隐藏功能“离线缓存当前页”（第六个抽屉开关），点击后自动从顶到底滚动页面并等待图片、字体、MathJax、Mermaid 渲染完成；`dialog_offline_cache.xml` 显示进度并可取消，取消/超时/切后台都会删除 `.part` 且不改收藏。
- 页面脚本（`res/raw/offline_snapshot.js`）克隆渲染完成的 DOM，去掉脚本、事件属性、外链 preload/iframe/视频、CSP 等，把图片（`currentSrc`/懒加载回退）、CSS（含 `@import`、`url()`、动态注入的 MathJax `MJX-CHTML-styles` 字体）、样式属性、SVG image/use、video poster 等内联为 data URL；2D canvas 转 PNG，WebGL canvas 移除并退回静态背景。最终 HTML 分块写入应用私有目录，由 `OfflineSnapshotBridge` 并发抓取（Cookie/UA/Referer，单资源 ≤16 MiB / 总 ≤32 MiB，404 与网络失败区分）并原子替换 `<sha256(url)>.html`。
- 收藏 JSON 增加 `"offline": true`，离线收藏在侧栏用 `ic_menu_offline` 图标；点击离线收藏始终加载合成地址 `https://offline.limitless.local/snapshot/<id>`，由 `LimitlessClient.shouldInterceptRequest` 本地返回且阻止非主框架外链请求；离线页只允许页内锚点跳转，其他链接提示阻止，分享/复制仍映射回原始 URL。普通浏览同 URL 仍联网加载；删除离线收藏自动删除快照文件。
- **验证**：新增 `python3 tools/verify_offline_cache.py` **38/38 PASS**（含 `node --check res/raw/offline_snapshot.js` 与宿主机 `tools/OfflineStoreTest.java`）；`verify_drawer_favorites.py` **57/57 PASS**；`verify_haptics.py` **67/67 PASS**；`verify_edge_to_edge.py` **76/76 PASS**；`verify_gesture_drawer.py` **46/46 PASS**；`verify_update.py` **34/34 PASS**；`verify_infinity_order.py` **57/57 PASS**。Windows 下 JDK 17 `javap` 输出 CRLF 导致 `verify_splash_pacing.py` 字节码正则为空，归一化换行后该子项全 PASS（`MainActivity$1`/`$2`、accessor 调用者仍符合，`$2` 仍为 12s 兜底，`$1`+隐私同意为恰好两个 `access$000` 调用者）。
- **真实页面回归**（Playwright 无头/自动化，非真机）：用测试页 `https://limitless.net.cn/?p=4952`（4 个 MathJax 公式、2 个 Mermaid 图、懒加载图片）和 `?p=4905`（quote 样式/懒加载 35 图）跑完整脚本生成单文件 HTML：`p=4952` 生成约 2.2 MB 自包含文件，离线加载后 4 个公式与 2 个 Mermaid 的矩形位置/尺寸、公式文本、页面 scrollHeight 与在线完全一致，0 个外部请求、0 个脚本，MJX 字体加载正常；`p=4905` 离线后 scrollHeight 与 35 张图片加载数与在线一致、0 外部请求。（该回归用页面内同步 XHR mock 桥；跨域图片在同页测试中替换为透明占位，真实 App 由原生桥以 Cookie/UA/Referer 下载。）
- **构建**：`version.properties` 更新为 `VERSION_NAME=1.0.2` / `VERSION_CODE=34`；`dist/Limitless-1.0.2.apk`（295 072 字节，sha256 `409c19ed71ad5be8ea1f6e51f8af88230323b73e593d0d8c8950b881f8beccab`），v2+v3 签名证书 SHA-256 `892d6ac9…`；`aapt2 dump badging` 确认包名 `cn.net.limitless`、versionCode 34 / versionName 1.0.2、minSdk 26、targetSdk 34、三项权限不变；`Limitless-source-1.0.2.zip` 已同步当前源码、资源、文档与工具。真机安装与实测由用户自行完成。

## 1.0.1 的变化

### 修复网页输入框点击后弹不出输入法

- **现象**：网页里的搜索框等输入控件点击后，手机输入法弹不出来（或刚出现就立即收起），完全无法输入。
- **根因**：全面屏实现用 `WindowInsets.Type.ime()` 给 `page_layer` 加底部 padding，键盘弹出时改变 WebView 原生尺寸，导致 Chromium 输入连接失效并立即调用 `hideSoftInputFromWindow()` 收起键盘；同时根监听把原始 `systemBars/displayCutout` insets 返回给 WebView，和页面注入的安全区重复叠加。
- **改动（`MainActivity.java`、`res/layout/activity_main.xml`）**：
  - 移除 `WindowInsets.Type.ime()` 读取和 `page_layer` 底部 padding，不再在键盘弹出时改变 WebView 原生尺寸。
  - 根 insets 监听处理完原生布局的 `systemBars | displayCutout` 后，用 `WindowInsets.Builder` 将这两类 insets 置为 `Insets.NONE`（不用 `CONSUMED`）再传给子视图；IME insets 原样保留给 WebView，由 WebView 内核调整可视视口避开键盘。
  - WebView 显式设置 `android:focusable="true"`、`android:focusableInTouchMode="true"`；保留清单中的 `adjustResize` 以便系统下发 IME insets。
  - 同步更新 `README.md`、`AGENTS.md` 与 `tools/verify_edge_to_edge.py`。
- **验证**：`python3 tools/verify_edge_to_edge.py` **76/76 PASS**（新增：主界面不再读取/处理 IME insets、不再 `pageLayer.setPadding`；子视图 insets 清零系统栏/挖孔且不使用 `CONSUMED`；WebView 触摸模式可聚焦）；`verify_gesture_drawer.py` **46/46 PASS**；`verify_haptics.py` **67/67 PASS**；`verify_drawer_favorites.py` **56/56 PASS**；`verify_update.py` **34/34 PASS**；`verify_infinity_order.py` **57/57 PASS**；`verify_splash_pacing.py` 源码检查全 PASS（本机 JDK 17 `javap` 输出缩进与脚本旧格式不同导致字节码项误报，`MainActivity$1`/`$2` 与 accessor 已人工核对未变）。
- **构建**：`dist/Limitless-1.0.1.apk`（274 360 字节，sha256 `96a6b9a982f6f63e55583af7be02a3fb6d7b73868d78636bdca7a6105dc8a0d6`）；`aapt2 dump badging` 确认 `cn.net.limitless`、versionCode 33 / versionName 1.0.1、minSdk 26、targetSdk 34、权限 `INTERNET` + `VIBRATE` + `REQUEST_INSTALL_PACKAGES`；`zipalign -c 4` 通过；`apksigner` v2/v3 通过，证书 SHA-256 `892d6ac9164e7692be0d78b77efaf90f3a7946888bfe09c9fdca2284cf0eea9d`；APK `classes.dex` 与 `build/dex/classes.dex` 一致（sha256 `0ce53d9865872f9391c22092a3d29b940df58c8f42646881795ef9b5504c531e`）；源码包 `Limitless-source-1.0.1.zip` 已生成在仓库根目录。
- **真机**：由用户自行安装验证；当前环境无 `/sdcard/Download/DSH-Go/` 挂载，产物保存在 `dist/` 与仓库根目录。

## 0.1.0 的变化

### 版本号与签名

- `version.properties` 改为 `VERSION_NAME=0.1.0` / `VERSION_CODE=32`；`build.sh` 默认使用最新的 LAPPCERT 密钥 `signing/lapp-cert/lapp.pfx`（PKCS12，别名 `1`，空密码），证书主题 `CN=app.limitless.net.cn`，APK 使用 v2 + v3 签名。
- 与 2.1.0 及以前使用的旧自签证书不同，安装 0.1.0 前需先卸载旧版本，不能直接覆盖升级。

### 设置页“应用备案信息”

- “其他”分区的“隐私协议”上方新增“应用备案信息”行；点击后弹出对话框，标题为“应用备案信息”，内容为“应用正在备案中。”，关闭按钮复用“关闭”，点击行为播放 `TAP` 触感。目前尚未取得备案号，界面不显示备案号。

### 关于对话框链接加粗

- 关于对话框中的 GPLv3、组件列表与底部网站 URL 三个可点击链接统一加上 `StyleSpan(Typeface.BOLD)` 粗体，仍保持无下划线、可点击；点击分别打开 GPLv3 文本、组件列表和复制网址。

### 验证与构建（0.1.0）

- 新增 `python3 tools/verify_app_info.py` **8/8 PASS**：覆盖版本号 0.1.0 / versionCode 32、`build.sh` 默认使用 LAPPCERT、新增备案信息文案/位置/对话框、关于对话框链接粗体与点击目标、APK 版本号及 LAPPCERT v2/v3 签名。
- `python3 tools/verify_gesture_drawer.py` **46/46 PASS**；`python3 tools/verify_haptics.py` **67/67 PASS**；`python3 tools/verify_drawer_favorites.py` **56/56 PASS**；`python3 tools/verify_update.py` **34/34 PASS**；`python3 tools/verify_edge_to_edge.py` **74/74 PASS**；`python3 tools/verify_infinity_order.py` **57/57 PASS**；`python3 tools/verify_splash_pacing.py --label new --out-dir scratch/verify6` **84 PASS / 0 FAIL**。
- **构建**：`dist/Limitless-0.1.0.apk`（274 384 字节，sha256 `057c86a7afefaabca60845dcc4757b8368cc2f64aa0f1acbe9512155b2b5d013`）；`aapt2 dump badging` 确认 `cn.net.limitless`、versionCode 32 / versionName 0.1.0、minSdk 26、targetSdk 34、权限为 `INTERNET` + `VIBRATE` + `REQUEST_INSTALL_PACKAGES`；`apksigner` v2/v3 通过，证书 SHA-256 为 `892d6ac9164e7692be0d78b77efaf90f3a7946888bfe09c9fdca2284cf0eea9d`；APK `classes.dex` 与 `build/dex/classes.dex` 一致（sha256 `8dd68b9cc70a4aeb67292bfd0e9f062e1e21d56cf0eaa5e9ed10862169f9637b`）。
- **真机**：按用户要求，智能体未安装、未操控手机；`dist/Limitless-0.1.0.apk` 与 `Limitless-source-0.1.0.zip` 已放到 `/sdcard/Download/DSH-Go/`，由用户自行安装验证（旧版需先卸载）。

## 2.1.0 的变化

### 启动自动检查更新

- `MainActivity.loadInitialPage()` 在开屏结束、隐私已同意后调用 `UpdateManager.checkForUpdate(this, false)`；自动更新关闭时这个入口在发请求前直接返回，不会产生任何更新网络请求。请求在单线程后台执行器上以 `HttpURLConnection` 读取 `https://limitless.net.cn/forDown/LAPP/version`（强制 HTTPS、禁用缓存、连接 10 s / 读取 15 s 超时、最多 64 KiB、按 UTF-8 解码）。
- 版本文件是下载型文本文件，格式固定：第一行版本号（可带 `v` 前缀）、第二行当前路径下的 APK 文件名、其余行作为更新说明。`UpdateInfo`（纯 Java）解析文件、按数字段比较版本（`10.0` > `2.0.5`，缺失段按 0，忽略 `v` 前导与各段前导零），并把下载地址拼成 `https://limitless.net.cn/forDown/LAPP/<文件名>`。只有服务端版本严格高于本地 `AppInfo.versionName()` 才弹窗；本次实测服务端文件为 `v10.0.1` / `test.apk` / `limitless APP版本更新标识`，`test.apk` 为 0 字节，能稳定触发更新提示。
- 更新提示框 `UpdateDialog`（`res/layout/dialog_update.xml`）显示当前版本、最新版本、可点击复制的下载链接（复制成功有提示）和可选的更新说明（为空时隐藏标题与正文）。三个按钮语义固定：
  - **更新**：在后台下载 APK 到应用私有缓存 `cacheDir/updates/update.apk`（先写 `.part` 临时文件，校验 `Content-Length` 后原子改名，过程中显示进度/已下载大小）；下载完成后通过只读、非导出的 `UpdateApkProvider`（authority `cn.net.limitless.updates`，`grantUriPermissions=true`）以 `content://` URI 交给系统安装器，并携带 `FLAG_GRANT_READ_URI_PERMISSION`，不使用 `file://`。
  - **忽略这次更新**：把规范化后的版本号保存到 `update_ignored_version`，以后自动检查遇到同一版本不再提示；服务端出现更高版本仍提示，手动检查也会再次显示被忽略的版本。
  - **关闭**：只关闭提示框，不记录任何状态，下次启动仍会提示。
- Android 8+ 未允许安装未知应用时，下载完成后先提示并打开系统“安装未知应用”设置页；用户返回 `MainActivity` 或 `SettingsActivity` 的 `onResume` 时由 `UpdateManager.resumePendingInstall()` 继续拉起安装器。`AndroidManifest.xml` 增加 `REQUEST_INSTALL_PACKAGES` 权限与 provider 声明。

### 设置页更新选项

- 设置页新增“应用更新”区块：`自动更新` 开关（默认开启，键 `auto_update_enabled`）和 `检查更新` 按钮。
- 关闭自动更新必须先二次确认，开关在确认前保持开启；确认对话框说明关闭后启动时不再自动检查，并提醒“需要更新时，请记得在设置中重新打开自动更新开关”，同时提示仍可使用“检查更新”手动检查。只有确认后才写入 `false` 并播放 `TOGGLE_OFF`；取消/返回不改设置。重新打开立即写入 `true` 并播放 `TOGGLE_ON`。
- 手动检查走 `UpdateManager.checkForUpdate(this, true)`，不受自动开关与忽略版本限制；会提示“正在检查更新…”，无新版本提示“当前已是最新版本”，失败提示检查网络。

### 验证与构建（2.1.0）

- 新增 `python3 tools/verify_update.py` **34/34 PASS**：覆盖版本文件解析宿主测试（`tools/UpdateInfoTest.java`，含 `v10.0.1` / `test.apk` / 更新说明、BOM/CRLF、非法版本、`10.0 > 2.0.5` 等）、自动开关与手动检查差异、忽略版本、后台检查/下载/安装流程、provider 只读与非导出、更新对话框三按钮与复制链接、设置页二次确认与手动按钮、清单权限及构建产物。
- `python3 tools/verify_gesture_drawer.py` **46/46 PASS**；`python3 tools/verify_haptics.py` **67/67 PASS**；`python3 tools/verify_drawer_favorites.py` **56/56 PASS**；`python3 tools/verify_edge_to_edge.py` **74/74 PASS**；`python3 tools/verify_infinity_order.py` **57/57 PASS**；`python3 tools/verify_splash_pacing.py --label new --out-dir scratch/verify6` **84 PASS / 0 FAIL**（`MainActivity$1` / `$2` 校验保持原样）。
- **构建**：`dist/Limitless-2.1.0.apk`（274 384 字节，sha256 `d9f33caae7edccca9b5bc00dcaa3c94ca55897b2a1952799fdc6f519b34f53b0`）；`aapt2 dump badging` 确认 `cn.net.limitless`、versionCode 31 / versionName 2.1.0、minSdk 26、targetSdk 34、权限为 `INTERNET` + `VIBRATE` + `REQUEST_INSTALL_PACKAGES`；`zipalign -c 4` 通过；`apksigner` v2/v3 通过、证书 SHA-256 与 1.1.0 相同；APK `classes.dex` 与 `build/dex/classes.dex` 一致（sha256 `5be677fcded7dd3b3254096f68e990bfe0f0723e95f7ca7616a75e49c657da`）。
- **网络实测**：从本机用与 App 相同的 `HttpURLConnection` 读取版本文件返回 200 / `application/octet-stream` / 48 字节，内容为 `v10.0.1`、`test.apk`、`limitless APP版本更新标识`；第二个 URL 返回 200 / 0 字节，符合测试用空 APK 的预期。
- **真机**：按用户要求，智能体未安装、未操控手机；`dist/Limitless-2.1.0.apk` 与 `Limitless-source-2.1.0.zip` 已放到 `/sdcard/Download/DSH-Go/`，由用户自行覆盖安装验证。

## 2.0.5 的变化

### 点击 logo 的震动恢复原生线性马达回退

- 用户反馈 2.0.4 侧栏行触感正常，但点击 logo 似乎退化成普通震动。原因是 2.0.3 的 `LOGO_TAP` / `LOGO_SPIN` 只走原语 / 波形，完全跳过了 `fallbackNativeFeedback` 与 `predefinedForEffect`；在设备不支持（或被拒绝）`VibrationEffect.Composition` 原语时，它们直接落到振幅波形，而侧栏 `DRAWER_TAP` 会先走 `CONFIRM` / `CONTEXT_CLICK` 原生回退和 `EFFECT_HEAVY_CLICK` 预定义回退，导致手感不一致。
- 现在 `LOGO_TAP` 与 `LOGO_SPIN` 和 `DRAWER_TAP` 使用同一套回退链：优先 `VibrationEffect.Composition` 的原生线性马达原语（满量程 `P_THUD`；`LOGO_SPIN` 再加 `P_SPIN`，按逐原语回退）；原语不可用时先播原生 `HapticFeedbackConstants.CONFIRM`（API 30+；旧系统 `CONTEXT_CLICK`），无锚点时再播预定义 `EFFECT_HEAVY_CLICK`，最后才用振幅波形。它们仍然不写进 `preferredNativeFeedback`，所以设备支持原语时仍由所选强度档位（轻柔 0.60 / 标准 0.85 / 强劲 1.00）取最大值。
- 侧栏行（`DRAWER_TAP`）与 logo 普通点击的满量程单步保持一致；第 5 下自转的 `LOGO_SPIN` 在原语路径上多一个 `P_SPIN`，在回退路径上与普通点击使用同一原生回退。

### 验证与构建（2.0.5）

- `python3 tools/verify_drawer_favorites.py` **56/56 PASS**（logo 断言更新为“跳过 preferred 原生常量但保留原生 / 预定义回退”；版本 2.0.5 / 30、APK 文件名）。
- `python3 tools/verify_haptics.py` **67/67 PASS**（fallback 列表加入 `LOGO_TAP` / `LOGO_SPIN`，版本 2.0.5 / 30）；`python3 tools/verify_gesture_drawer.py` **46/46 PASS**；`python3 tools/verify_edge_to_edge.py` **74/74 PASS**；`python3 tools/verify_infinity_order.py` **57/57 PASS**；`python3 tools/verify_splash_pacing.py --label new --out-dir scratch/verify6` 退出码 0，**84 PASS / 0 FAIL**。
- **构建**：`dist/Limitless-2.0.5.apk`（257 926 字节，sha256 `cbd621c2d4dd6ab5e4305bc10d8aab535e8f445d2ad410edb2e8af2fccbd7d7c`）；`aapt2 dump badging` 确认 `cn.net.limitless`、versionCode 30 / versionName 2.0.5、minSdk 26、targetSdk 34、权限仅 `INTERNET` + `VIBRATE`；`zipalign -c 4` 通过；`apksigner` v2/v3 通过、证书 SHA-256 与 1.1.0 相同；APK `classes.dex` 与 `build/dex/classes.dex` 一致（sha256 `62c8d4d88e77a746dd76f90d05df9d0eac94f6c4792956191f51b10417f5c07d`）。
- **真机**：按用户要求，智能体未安装、未操控手机；`dist/Limitless-2.0.5.apk` 与 `Limitless-source-2.0.5.zip` 已放到 `/sdcard/Download/DSH-Go/`，由用户自行覆盖安装验证。

## 2.0.4 的变化

### 侧栏按钮触感统一到当前档位最强

- 侧栏的功能按钮（首页 / 刷新 / 分享 / 复制链接 / 内置浏览器 / 设置 / 退出）与收藏行点击统一使用同一个 `Haptics.DRAWER_TAP` 效果：在 `createDrawerRow` 与 `addFavoriteRow` 里直接播放，`DrawerCommand` / `addDrawerItem` 不再保存逐行触感，因此所有侧栏行的强度与手感完全一致。此前首页 / 分享 / 设置用 `TAP`、刷新用 `REFRESH`、复制链接用 `SUCCESS`、内置浏览器用 `LINK`、退出用 `EXIT`，有的走系统原生常量、有的走原语，强弱不同（例如设置比刷新弱）。
- `DRAWER_TAP` 的步长是满量程 `P_THUD`（`scale = 1.0`、18 ms、波形振幅 255），调用不带额外强度，因此走原语 / 波形时实际强度 = 所设档位的最大值（轻柔 0.60 / 标准 0.85 / 强劲 1.00）。`LOGO_TAP` 也使用相同的满量程单步，所以 logo 普通点击与侧栏行点击强度一致。
- 触感路径优先使用 `VibrationEffect.Composition` 的**原生线性马达原语**；故意不映射 `preferredNativeFeedback`（系统原生常量不乘强度档位，会盖掉“当前档位最强”的要求），但保留原生与预定义回退：原语不可用时先尝试 `HapticFeedbackConstants.CONFIRM`（API 30+；旧系统 `CONTEXT_CLICK`），无锚点时尝试预定义 `EFFECT_HEAVY_CLICK`，最后才落到振幅波形，尽量使用系统调校效果、避免退化。触感总开关仍然生效。

### 验证与构建（2.0.4）

- `python3 tools/verify_drawer_favorites.py` **56/56 PASS**（新增：侧栏描述表不再携带逐行触感、功能行与收藏行共用 `DRAWER_TAP`、满量程 scale/振幅断言、原生与预定义回退存在；版本 2.0.4 / 29、APK 文件名）。
- `python3 tools/verify_haptics.py` **67/67 PASS**（`EFFECTS` 加入 `DRAWER_TAP`、侧栏接线断言更新、fallback 列表更新，版本 2.0.4 / 29）；`python3 tools/verify_gesture_drawer.py` **46/46 PASS**；`python3 tools/verify_edge_to_edge.py` **74/74 PASS**；`python3 tools/verify_infinity_order.py` **57/57 PASS**；`python3 tools/verify_splash_pacing.py --label new --out-dir scratch/verify6` 退出码 0，**84 PASS / 0 FAIL**。
- **构建**：`dist/Limitless-2.0.4.apk`（257 926 字节，sha256 `bb577a800ec60c38ddf75d4d9c1885f6e4beae81b6ba883526aa5ac78000ab9b`）；`aapt2 dump badging` 确认 `cn.net.limitless`、versionCode 29 / versionName 2.0.4、minSdk 26、targetSdk 34、权限仅 `INTERNET` + `VIBRATE`；`zipalign -c 4` 通过；`apksigner` v2/v3 通过、证书 SHA-256 与 1.1.0 相同；APK `classes.dex` 与 `build/dex/classes.dex` 一致（sha256 `c83b060c91f61d1a766438af86af273a0da11a1dd74727397bb51064dcc2be0b`）。
- **真机**：按用户要求，智能体未安装、未操控手机；`dist/Limitless-2.0.4.apk` 与 `Limitless-source-2.0.4.zip` 已放到 `/sdcard/Download/DSH-Go/`，由用户自行覆盖安装验证。

## 2.0.3 的变化

> 历史记录：2.0.5 起 `LOGO_TAP` / `LOGO_SPIN` 已补回原生与预定义回退，不再跳过它们直接落到普通波形；以下保留 2.0.3 的实现记录。

### 侧栏 logo 彩蛋震动达到当前档位最强

- 侧栏顶部 logo 的连点彩蛋（相邻点击 ≤800 ms，连点 5 次启动无限自转）每次点击改用新语义触感 `LOGO_TAP`，第 5 下启动自转改用 `LOGO_SPIN`。两者都按满量程定义（原语 `scale = 1.0`、波形振幅 `255 = 满幅`），调用时不额外传事件强度，因此实际强度直接等于用户所设档位能给出的最大值：轻柔 0.60 / 标准 0.85 / 强劲 1.00。此前的 `TAP`（0.45 scale，优先 `VIRTUAL_KEY`）和 `SPIN`（0.30 + 0.55）会把彩蛋反馈压得偏弱。
- 这两个效果故意不映射系统原生 `HapticFeedbackConstants` 与 `VibrationEffect` 预定义效果：原生/预定义路径不乘 App 的强度档位、只由系统调校，无法保证达到当前档位最强。设备支持原语时走 `VibrationEffect.Composition`（`P_THUD`；`LOGO_SPIN` 再加 `P_SPIN`，继续按逐原语回退链），否则走振幅波形回退；触感总开关仍然生效。
- 第 5 下仍在 `animator.start()` 之后播放 `LOGO_SPIN`。

### 验证与构建（2.0.3）

- `python3 tools/verify_drawer_favorites.py` **54/54 PASS**（新增：`LOGO_TAP` / `LOGO_SPIN` 常量、spec、调用点、满量程 scale/振幅断言、故意不映射原生/预定义路径；版本 2.0.3 / 28、APK 文件名）。
- `python3 tools/verify_haptics.py` **67/67 PASS**（`EFFECTS` 加入两个新效果、logo 接线断言更新，版本 2.0.3 / 28）；`python3 tools/verify_gesture_drawer.py` **46/46 PASS**；`python3 tools/verify_edge_to_edge.py` **74/74 PASS**；`python3 tools/verify_infinity_order.py` **57/57 PASS**；`python3 tools/verify_splash_pacing.py --label new --out-dir scratch/verify6` 退出码 0，**84 PASS / 0 FAIL**。
- **构建**：`dist/Limitless-2.0.3.apk`（257 926 字节，sha256 `a0d0a0f2ccb835cdefb566110d8b739e85d88484791343ecc79d721766dfeb57`）；`aapt2 dump badging` 确认 `cn.net.limitless`、versionCode 28 / versionName 2.0.3、minSdk 26、targetSdk 34、权限仅 `INTERNET` + `VIBRATE`；`zipalign -c 4` 通过；`apksigner` v2/v3 通过、证书 SHA-256 与 1.1.0 相同；APK `classes.dex` 与 `build/dex/classes.dex` 一致（sha256 `9fc678ea2a1b7e2cf7175ca1d0051512957016e5fc78c6f17903d2c5a028ae33`）。
- **真机**：按用户要求，智能体未安装、未操控手机；`dist/Limitless-2.0.3.apk` 与 `Limitless-source-2.0.3.zip` 已放到 `/sdcard/Download/DSH-Go/`，由用户自行覆盖安装验证。

## 2.0.2 的变化

### 收藏长按时间可配置

- 设置页“APP悬浮操作按钮”卡片新增“长按时间”滑块：范围 **500–2000 毫秒**、默认 **1000 毫秒**、界面步进 100 毫秒，右侧实时显示“%d 毫秒”，并附说明“长按 APP 悬浮操作按钮多久后弹出收藏确认（500–2000 毫秒，默认 1000 毫秒）”。
- `AppSettings` 新增 `KEY_FAVORITE_LONG_PRESS_MS = "favorite_long_press_ms"`、`MIN_FAVORITE_LONG_PRESS_MS = 500`、`MAX_FAVORITE_LONG_PRESS_MS = 2000`、`DEFAULT_FAVORITE_LONG_PRESS_MS = 1000`、`FAVORITE_LONG_PRESS_STEP_MS = 100`；`getFavoriteLongPressMs` / `setFavoriteLongPressMs` 读写都夹取到 500–2000。设置页拖动沿用滑块开始拖动 `DRAG_START` 与限频刻度 `SLIDER_TICK`。
- `FloatingBallView` 的悬浮按钮长按计时从系统 `ViewConfiguration.getLongPressTimeout()` 改为 `AppSettings.getFavoriteLongPressMs(getContext())`；修改设置后下一次按压立即生效。该设置只控制悬浮按钮的“长按收藏”触发，收藏项拖动/菜单的长按逻辑不变。

### 长按收藏先弹出确认对话框

- 长按 APP 悬浮按钮后不再直接添加收藏：先播放 `SELECT` 触感并弹出“确认收藏”对话框，**自动填入当前网页标题和 URL**，标题与 URL 两个输入框都允许编辑。
- 点击“添加”时依次校验：标题非空（空则提示“标题不能为空”）、URL 为 `http`/`https`（否则提示“请输入 http 或 https 开头的链接”）、URL 不在现有收藏中（否则提示“该链接已在收藏中”）。校验失败播放 `ERROR` 触感、在对应输入框 `setError` 且不关闭对话框；成功后保存新收藏、播放 `FAVORITE_ADD`、重建侧栏、提示“已收藏当前页面”并关闭对话框。
- 点击“取消”或返回/点外部关闭对话框不会添加收藏，取消按钮播放 `TAP`。新增 `res/layout/dialog_add_favorite.xml` 与确认收藏相关字符串资源；原有收藏项的重命名/移除流程不变。

### 验证与构建（2.0.2）

- `python3 tools/verify_drawer_favorites.py` **52/52 PASS**（新增：长按时间范围/默认值/夹取、设置页滑块与说明、`FloatingBallView` 使用可配置时长、确认对话框预填/校验/保存/取消、新布局与文案；版本 2.0.2 / 27、APK 文件名）。
- `python3 tools/verify_haptics.py` **67/67 PASS**（设置页滑块刻度计数更新为 4，版本 2.0.2 / 27）；`python3 tools/verify_gesture_drawer.py` **46/46 PASS**；`python3 tools/verify_edge_to_edge.py` **74/74 PASS**；`python3 tools/verify_infinity_order.py` **57/57 PASS**；`python3 tools/verify_splash_pacing.py --label new --out-dir scratch/verify6` 退出码 0，**84 PASS / 0 FAIL**。
- **构建**：`dist/Limitless-2.0.2.apk`（257 849 字节，sha256 `22f6a4ce2c6f72e657c3516cb68ebf9fd0a1dae9ed46f2e2350115ea664159c5`）；`aapt2 dump badging` 确认 `cn.net.limitless`、versionCode 27 / versionName 2.0.2、minSdk 26、targetSdk 34、权限仅 `INTERNET` + `VIBRATE`；`zipalign -c 4` 通过；`apksigner` v2/v3 通过、证书 SHA-256 与 1.1.0 相同；APK `classes.dex` 与 `build/dex/classes.dex` 一致（sha256 `c1749cd0f1b4bda97a5ceafc12b4ad5140447169d0ffde47bd55781004800e83`）。
- **真机**：按用户要求，智能体未安装、未操控手机；`dist/Limitless-2.0.2.apk` 与 `Limitless-source-2.0.2.zip` 已放到 `/sdcard/Download/DSH-Go/`，由用户自行覆盖安装验证。

## 2.0.1 的变化

> 历史记录：2.0.2 已将长按收藏改为先弹出可编辑的确认对话框，并把悬浮按钮长按时间改为可在设置中配置（默认 1000 毫秒）；以下保留 2.0.1 的实现记录。

### 收藏改为长按悬浮操作按钮

- 收藏当前页面的入口从侧栏功能行改为 **长按 APP 悬浮操作按钮（圆形菜单按钮）**：短按仍打开左侧抽屉，长按约 500 ms 触发收藏，长按后继续拖动不再移动按钮，长按松手也不会触发点击/打开抽屉；原有的拖动与吸附行为保持不变。
- `FloatingBallView` 新增 `OnLongPressListener` / `setOnLongPressListener` 与自己的长按计时 `Runnable`（`ViewConfiguration.getLongPressTimeout()` + `postDelayed`）；移动超过 touch slop 会取消计时并照常开始拖动，`ACTION_CANCEL` / `ACTION_UP` / `onDetachedFromWindow` 都会移除计时。没有调用 `performLongClick`，避免框架额外触发不受 `Haptics` 设置控制的 `LONG_PRESS` 震动；收藏成功/重复/失败的触感继续由 `addCurrentPageToFavorites` 里的 `FAVORITE_ADD` / `TAP` / `ERROR` 提供。
- `MainActivity.setupFloatingBall()` 注册长按监听，在开屏结束、隐私已同意且抽屉关闭时调用 `addCurrentPageToFavorites()`；侧栏功能行已移除长按收藏监听，只保留点击功能。设置页说明同步改为“长按 APP 悬浮操作按钮可收藏当前页面”。

### 文案修正

- 首次打开 APP 的隐私协议弹窗：第一句改为 **“欢迎使用 limitless APP。”**，并删除“**本应用是 limitless.net.cn 的轻量客户端，不接入广告、统计或第三方 SDK。**”整句（连同前后空行），其余内容不变。
- 设置页“手势模式 → 网页前进/后退”的说明末尾改为“**当在最初页面时，右滑打开左侧菜单。**”（替换原“无法后退时右滑打开左侧菜单”）。

### 验证与构建（2.0.1）

- `python3 tools/verify_drawer_favorites.py` **48/48 PASS**（新增/更新：长按悬浮按钮监听、`FloatingBallView` 长按计时与取消、功能行不再长按收藏、设置提示文案、隐私协议与手势说明文案；版本 2.0.1 / 26、APK 文件名）。
- `python3 tools/verify_haptics.py` **67/67 PASS**（版本 2.0.1 / 26）；`python3 tools/verify_gesture_drawer.py` **46/46 PASS**（手势说明校验更新为新文案）；`python3 tools/verify_edge_to_edge.py` **74/74 PASS**；`python3 tools/verify_infinity_order.py` **57/57 PASS**；`python3 tools/verify_splash_pacing.py --label new --out-dir scratch/verify6` 退出码 0，**84 PASS / 0 FAIL**（开屏串行加载与 `MainActivity$1` / `$2` 回调检查仍通过）。
- **构建**：`dist/Limitless-2.0.1.apk`（253 673 字节，sha256 `d406557336e5ab1bb1e9358042b50a9784bc6503202e986dce9d2c7b92f80dd6`）；`aapt2 dump badging` 确认 `cn.net.limitless`、versionCode 26 / versionName 2.0.1、minSdk 26、targetSdk 34、权限仅 `INTERNET` + `VIBRATE`；`zipalign -c 4` 通过；`apksigner` v2/v3 通过、证书 SHA-256 与 1.1.0 相同；APK `classes.dex` 与 `build/dex/classes.dex` 一致（sha256 `d72f37473bca8065c87ad6ab3cfa6b42544d8fa4d31804204cfc936ba03b76a7`）。
- **真机**：按用户要求，智能体未安装、未操控手机；`dist/Limitless-2.0.1.apk` 与 `Limitless-source-2.0.1.zip` 已放到 `/sdcard/Download/DSH-Go/`，由用户自行覆盖安装验证。

## 2.0.0 的变化

> 历史记录：2.0.1 已将收藏触发从长按侧栏功能按钮改为长按 APP 悬浮操作按钮，并修正隐私协议与手势说明文案；以下保留 2.0.0 的实现记录。

### 左侧栏功能按钮可配置显示

- 设置页“侧边菜单”新增“显示的功能按钮”卡片：可分别开关刷新、分享此页（系统内置）、复制此页访问链接、使用系统内置浏览器打开此页、退出；主页和设置始终显示，没有开关。
- `AppSettings` 新增 `DRAWER_ITEM_*` / `HIDEABLE_DRAWER_ITEMS` 与 `isDrawerItemVisible` / `setDrawerItemVisible`，可见性保存为 `drawer_item_hidden_<id>`（默认全部显示）；非可隐藏项（含未知 id）读取始终返回显示，写入被忽略。设置页 5 个 `Switch` 绑定这些 id，切换时写入并播放 `TOGGLE_ON` / `TOGGLE_OFF` 触感。
- `MainActivity` 的侧栏菜单改为由 `drawerCommands` 描述表 + `rebuildDrawerMenu()` 动态重建：`setupDrawer()` 只登记图标、标题、触感效果、可隐藏 id 与动作；`onResume` 的 `applyAppearance()` 会重新读取设置并重建 `drawer_menu`，同时恢复深浅色。隐藏的功能按钮不会出现在侧栏中，收藏项不受影响。

### 侧栏收藏（URL 快捷方式）

- 长按任意侧栏功能按钮可收藏当前页面：URL 取当前页（错误页时取失败 URL），标题取当前网页标题（空则取域名）；重复 URL 不重复添加并提示“当前页面已在收藏中”，只接受 `http` / `https`；成功播放新触感 `FAVORITE_ADD` 并即时刷新侧栏。
- 收藏显示在所有功能按钮下方；存在收藏项时在其上方插入 1dp 分隔符，并隐藏最后一个可见功能按钮自带的底部分隔线；没有收藏时不显示分隔符。每行使用 `ic_menu_bookmark` 图标，单行标题过长时省略。
- 收藏列表以 JSON 数组保存到同一个 SharedPreferences 的 `drawer_favorites_v1`（每项 `{title,url}`）。默认收藏只在 key 不存在时写入一次，顺序和内容为 `Lhome` → `https://limitless.net.cn/home/index.html`、`故障自助排除` → `https://limitless.net.cn/when_fault.html`、`小工具` → `https://limitless.net.cn/wyb/`；移除全部后保存为 `[]`，不会重新写回默认项。
- 点击收藏项播放 `LINK` 触感，关闭抽屉后经现有 `handleUrl` 打开：站内链接在 WebView 加载，站外链接交给外部浏览器。
- 长按收藏项使用自定义触摸状态机（`OnTouchListener` + 长按计时）：长按后行被抬起并播放 `DRAG_START`，跟随手指位移、其余行让出空位；跨过相邻收藏项时播放 `REORDER_TICK`，松手播放 `SNAP` 并保存新顺序；靠近滚动区上下边缘时自动滚动；拖动期间阻止 `ScrollView` 抢触摸。
- 长按后不移动直接松手会弹出 `PopupMenu`（`SELECT` 触感），提供“重命名”和“移除”。重命名对话框带输入框，空标题拦截并播放 `ERROR`，保存后播放 `SUCCESS` 并刷新；移除保存缩短后的列表并播放 `FAVORITE_REMOVE`。新增 `DrawerFavorites.java`、`ic_menu_bookmark.xml` 与 `dialog_rename_favorite.xml`。

### 触感

- `Haptics` 新增 `FAVORITE_ADD`（20）、`FAVORITE_REMOVE`（21）、`REORDER_TICK`（22）：均有原语 composition 步骤、原生常量优先映射（API 30+ `CONFIRM`、API 35+ `TOGGLE_OFF`、`SEGMENT_TICK`/`CLOCK_TICK`）以及原生/预定义/波形回退。
- 收藏相关触感：收藏成功 `FAVORITE_ADD`、重复或菜单项 `TAP`、打开收藏 `LINK`、长按菜单 `SELECT`、开始拖动 `DRAG_START`、跨项 `REORDER_TICK`、落位 `SNAP`、移除 `FAVORITE_REMOVE`、重命名成功 `SUCCESS`、空标题 `ERROR`；设置页隐藏开关沿用 `TOGGLE_ON` / `TOGGLE_OFF`。全部统一走 `Haptics.play(...)`，受触感总开关与强度设置控制（系统原生常量仍由系统调校）。

### 验证与构建（2.0.0）

- 新增 `python3 tools/verify_drawer_favorites.py` **44/44 PASS**：校验版本、隐藏按钮设置与 5 个开关（不含主页/设置）、动态重建与分隔符、默认收藏内容和首次写入条件、JSON 存取/URL 校验、标题清洗、长按当前页收藏与去重、打开收藏、长按菜单重命名/移除、自定义长按拖动/目标索引/让位/保存/取消、三个新触感效果与原生常量、编译产物。
- `python3 tools/verify_haptics.py` **67/67 PASS**（EFFECTS 与原生/回退映射加入三个新效果，版本改为 2.0.0 / 25）；`python3 tools/verify_gesture_drawer.py` **46/46 PASS**；`python3 tools/verify_edge_to_edge.py` **74/74 PASS**；`python3 tools/verify_infinity_order.py` **57/57 PASS**；`python3 tools/verify_splash_pacing.py --label new --out-dir scratch/verify6` 退出码 0，全部检查 PASS（`MainActivity$1` / `$2` 开屏回调与串行加载保持原样）。
- **构建**：`dist/Limitless-2.0.0.apk`（253 673 字节，sha256 `ef1e9fb0b4a2e79f87d170cfe3bdae34b4aff8bd5bf4d91cf90566ea2b3027e0`）；`aapt2 dump badging` 确认 `cn.net.limitless`、versionCode 25 / versionName 2.0.0、minSdk 26、targetSdk 34、权限仅 `INTERNET` + `VIBRATE`；`zipalign -c 4` 通过；`apksigner` v2/v3 通过、证书 SHA-256 与 1.1.0 相同；APK `classes.dex` 与 `build/dex/classes.dex` 一致（sha256 `5d64af644837d5d6d279096d06553162506694727df0426216a003f4403edefd`）。
- **真机**：按用户要求，智能体未安装、未操控手机；`dist/Limitless-2.0.0.apk` 与 `Limitless-source-2.0.0.zip` 已放到 `/sdcard/Download/DSH-Go/`，由用户自行覆盖安装验证。

## 1.9.1 的变化

### 触感改为系统原生常量优先 + 修复全局原语回退

- **1.9.0 为什么像普通震动马达**：
  - 1.9.0 用 `areAllPrimitivesSupported(全部 7 种原语)` 做了一次全有或全无的判断，并且把一次组合失败记成全局 `primitiveFailure`。只要设备少支持一种原语（例如 `SPIN` / `LOW_TICK`）或某次组合被拒，**整个 App 都会永久退回波形回退**，手感就只剩长短、振幅不同的脉冲。
  - 修复：逐个原语查询支持情况（`arePrimitivesSupported`，API 31+），效果表的每一步按 `PRIMITIVE_FALLBACKS` 选择设备支持的最接近原语（如 `THUD→CLICK`、`SPIN→QUICK_RISE→TICK`），拒绝状态改为按效果的 `compositionRejected[effect]` / 按预定义效果的 `predefinedRejected[id]`；不再存在全局禁用开关。
- **新的首选路径：系统自己的触感反馈** `View.performHapticFeedback` + `HapticFeedbackConstants`：
  - 每个 Activity 在 `onResume` 把 decor view 通过弱引用交给 `Haptics.setAnchor()`；播放时在主线程对锚点调用 `performHapticFeedback(constant, FLAG_IGNORE_VIEW_SETTING)`。这条路径与系统按钮、开关、输入法、时钟/滚动刻度共用 WindowManagerService / VibratorService 的 OEM 调校，手感就是手机原生的按压/开关/刻度反馈，而不是 App 自己拼的波形。
  - 语义映射（API 35 起使用 Android 15 新增常量，旧系统退回可用常量或原语）：
    - 按钮/点击 `TAP → VIRTUAL_KEY`；链接 `LINK → KEYBOARD_TAP`；选择 `SELECT → CLOCK_TICK`；
    - 滑块刻度 `SLIDER_TICK → SEGMENT_TICK`(API 35+) / `CLOCK_TICK`；横滑进度 `SWIPE_TICK → SEGMENT_FREQUENT_TICK`(35+) / `CLOCK_TICK`；横滑到位 `SWIPE_ARM → GESTURE_THRESHOLD_ACTIVATE`(35+) / `CLOCK_TICK`；
    - 开关 `TOGGLE_ON/OFF → TOGGLE_ON/OFF`(35+)；拖动开始 `DRAG_START → DRAG_START`(35+)；成功 `SUCCESS → CONFIRM`(30+)；错误 `ERROR → REJECT`(30+)；
    - 开屏：手记起笔 `KEYBOARD_TAP`、∞ 起笔 `GESTURE_START`、交叉点 `CONTEXT_CLICK`、手写字母 `CLOCK_TICK`、小点 `SPLASH_DOT → SEGMENT_FREQUENT_TICK`(35+)/`CLOCK_TICK`、划线 `GESTURE_END`、加载半圈 `SEGMENT_FREQUENT_TICK`(35+)/`CLOCK_TICK`。
  - 没有直接原生常量的方向/转场效果（前进后退、抽屉开关、吸附/碰撞、刷新、退出、旋转加载）先走线性马达原语组合；原语不可用时再用原生 `GESTURE_START/END`、`CONTEXT_CLICK`、`CLOCK_TICK`、`VIRTUAL_KEY` 兜底，避免只剩裸波形。
  - 完整回退顺序：**系统原生常量 → 原语 Composition → 原生手势/点击兜底 → 预定义 `EFFECT_CLICK/TICK/HEAVY_CLICK/DOUBLE_CLICK` → 波形**。预定义效果在 API 29+ 可用，API 31+ 先用 `areEffectsSupported` 查询；最后波形仍保留振幅控制/无振幅控制两条分支。
  - 直接调 `Vibrator` 的路径在 API 30+ 使用 `VibrationAttributes.USAGE_TOUCH`；WebView 的 `@JavascriptInterface` 回调在后台线程进入时统一 post 到主线程；API 30/31 专用类型分别隔离在 `Haptics$PrimitivesApi30` / `Haptics$PredefinedApi29` / `Haptics$Api30Vibration` / `Haptics$Api31`，外层 `Haptics` 不引用它们。
- **滚动/拖动/碰撞类触感补强**：
  - 横滑拖动在进度 25% / 50% / 75% 时各给一次轻刻度（`SWIPE_TICK`），到达 56 dp 再给到位提示 `SWIPE_ARM`；松手/收起重置进度桶。设置页滑块开始拖动时给 `DRAG_START`，拖动中保持 55 ms 限频的 `SLIDER_TICK`。
  - 悬浮按钮松手吸附仍用 `LOW_TICK + THUD` 的“落位”组合（原语不可用时退回原生 `CONTEXT_CLICK`）；开屏小点与字母拆成两个效果（`SPLASH_DOT` 更轻），仍是 15 个击拍、时间轴与加载态节拍不变（手记 30、∞ 起笔 190、交叉 510、11 个手写部件按权重、划线 1430 ms；加载 `SPIN` + 每 750 ms 一次、上限 8）。
- **强度设置的边界**：系统原生常量反馈的强度由系统统一调校，不受本 App 的“震动强度”缩放；该设置用于前进/后退、抽屉、吸附等自定义原语/波形触感。设置页触感卡片新增说明文字，避免误解。

### 验证与构建（1.9.1）

- `python3 tools/verify_haptics.py` **67/67 PASS**（覆盖：原生 `View.performHapticFeedback` 锚点与主线程派发、14 个 `HapticFeedbackConstants` 数值与 `android.jar` 一致及 API 30/35 守门、原生→原语→原生兜底→预定义→波形顺序、逐原语查询与 `PRIMITIVE_FALLBACKS`、按效果/预定义拒绝、`USAGE_TOUCH`、嵌套 API 类隔离与字节码、26 个效果、横滑 25/50/75% 刻度、开屏 9 字母 + 2 小点共 15 击拍、Node mock 执行 WebHaptics 脚本等）。
- `python3 tools/verify_gesture_drawer.py` **46/46 PASS**；`python3 tools/verify_edge_to_edge.py` **74/74 PASS**；`python3 tools/verify_infinity_order.py` **57/57 PASS**；`python3 tools/verify_splash_pacing.py --label new --out-dir scratch/verify6` **84 项 PASS / 0 FAIL**。
- **构建**：`dist/Limitless-1.9.1.apk`（245 319 字节，sha256 `92de25e61a1a61fca246fe1cb951e21da8f528a86c2fb9e150fbbcc473ecd961`）；`aapt2 dump badging` 确认 `cn.net.limitless`、versionCode 24 / versionName 1.9.1、minSdk 26、targetSdk 34、权限 `INTERNET` + `VIBRATE`；`zipalign -c 4` 通过；`apksigner` v2/v3 通过、证书 SHA-256 与 1.1.0 相同；APK `classes.dex` 与 `build/dex/classes.dex` 一致（sha256 `a4ea71cb914c0f8bbb17efc4e95e5ae587f15fd347780a6c00e07cb54ff57ecf`）。
- **真机**：按用户要求，智能体未安装、未操控手机；`dist/Limitless-1.9.1.apk` 与 `Limitless-source-1.9.1.zip` 已放到 `/sdcard/Download/DSH-Go/`，由用户自行覆盖安装验证手感。

## 1.9.0 的变化

> 历史记录：1.9.1 将触感改为系统原生常量优先并修复全局原语回退；以下保留 1.9.0 的实现记录。

### 线性马达触感：统一语义引擎（Haptics）

- 新增 `Haptics`（`src/cn/net/limitless/Haptics.java`），所有震动都在这里定义成语义效果，界面只调用 `Haptics.play(context, effect[, intensity])`：
  - API 30+ 优先使用 `VibrationEffect.Composition` 原语（`PRIMITIVE_CLICK / TICK / LOW_TICK / THUD / SPIN / QUICK_RISE / QUICK_FALL`）按效果组合；API 31+ 通过 `VibratorManager.getDefaultVibrator()` 取默认马达，并先用 `areAllPrimitivesSupported` 查询支持情况。
  - 回退波形：支持振幅控制的马达用 `createWaveform(timings, amplitudes, -1)`（逐脉冲振幅 1..255），没有振幅控制的马达用 `createWaveform(timings, -1)` 的同节奏开关脉冲；API 26–29 直接走波形。
  - API 30/31 专用代码隔离在 `Haptics$PrimitivesApi30` / `Haptics$Api31`，外层 `Haptics` 用 `Build.VERSION.SDK_INT` 守门且不引用 API 30/31 类型；原语 ID 以纯 int 保存（`verify_haptics.py` 与 `android.jar` 的 `VibrationEffect.Composition` 常量核对），避免 API 26–29 类加载风险。
  - 设备/马达能力（是否有马达、振幅控制、原语支持）一次性探测并缓存，播放路径不再反复查系统服务；任何异常都吞掉，震动失败绝不影响交互。无马达或用户关闭触感时静默无操作。
- 24 个语义效果：
  - `TAP`（CLICK）、`LINK`（TICK + CLICK）、`SELECT`（TICK）、`SLIDER_TICK`（LOW_TICK）；
  - `TOGGLE_ON`（TICK + QUICK_RISE）、`TOGGLE_OFF`（QUICK_FALL + LOW_TICK）；
  - `NAV_BACK`（QUICK_FALL + LOW_TICK，下沉）、`NAV_FORWARD`（TICK + QUICK_RISE，上扬）；
  - `DRAWER_OPEN`（QUICK_RISE + CLICK）、`DRAWER_CLOSE`（QUICK_FALL）、`DRAG_START`（LOW_TICK）、`SNAP`（LOW_TICK + THUD）；
  - `SUCCESS`（TICK + CLICK）、`ERROR`（THUD + QUICK_FALL）、`REFRESH`（TICK + QUICK_RISE）、`EXIT`（QUICK_FALL + THUD）、`SPIN`（LOW_TICK + SPIN）、`SWIPE_ARM`（TICK）；
  - 开屏 `SPLASH_DOODLE / SPLASH_INFINITY_START / SPLASH_INFINITY_CROSS / SPLASH_WORD / SPLASH_SWASH / SPLASH_LOADING_TICK`。
- 强度设置（轻柔 / 标准 / 强劲）把原语 scale / 波形振幅按 `0.60 / 0.85 / 1.00` 缩放；事件自身强度（例如手写词的小点比整字轻）在此基础上再乘。

### 触感接线

- 横滑：拖过 56 dp 第一次武装时 `SWIPE_ARM` 轻点；松手执行时后退/前进/打开菜单分别用 `NAV_BACK` / `NAV_FORWARD` / `DRAWER_OPEN`。状态在提示停留、收起时复位，可再次触发。
- 抽屉与悬浮按钮：悬浮按钮点击 `DRAWER_OPEN`；遮罩/返回关闭 `DRAWER_CLOSE`；抽屉行按功能分别用 `TAP`（首页/分享/设置）、`REFRESH`、`SUCCESS`（复制链接）、`LINK`（内置浏览器）、`EXIT`；logo 连点每下 `TAP`，第 5 下启动自转时 `SPIN`；悬浮按钮开始拖动 `DRAG_START`，松手吸附 `SNAP`。
- 返回键/手势：抽屉打开 `DRAWER_CLOSE`，网页可后退 `NAV_BACK`，首次按退出提示 `TAP`，双击退出 `EXIT`；设置页与隐私页返回同样 `NAV_BACK`。
- 按钮、设置与对话框：预设色块 `SELECT`；应用合法颜色 `SUCCESS`、非法 `ERROR`；三个滑块拖动时限频 55 ms 的 `SLIDER_TICK`；开关/单选用 `TOGGLE_ON/OFF` 或 `SELECT`；重置对话框取消 `TAP`、确认 `SUCCESS`；隐私弹窗链接 `LINK`、不同意 `TAP`、同意 `SUCCESS`；关于对话框 GPLv3/组件列表链接 `LINK`、复制官网链接 `SUCCESS`、关闭按钮 `TAP`；加载失败/隐私页失败/渲染进程崩溃 `ERROR`；错误页重试按钮 `TAP`。
- **修复**：主界面错误页的重试按钮此前没有绑定点击监听，现由 `setupErrorRetry()` 接上 `retryLoad()` 并带 `TAP` 触感。
- 网页内点击：新增 `WebHaptics`（`__limitlessHapticsBridge` + `__limitlessHapticsClickBound`，捕获阶段 click 监听），页面里的链接/按钮分别触发 `LINK` / `TAP`；只暴露两个无参 `@JavascriptInterface` 方法并做 45 ms 节流，脚本忽略 `isTrusted === false` 的合成点击；主界面和隐私页 WebView 在 `onPageCommitVisible` / `onPageFinished` 重新注入（同一文档只装一次）。
- `AndroidManifest.xml` 新增普通权限 `VIBRATE`。

### 开屏动画 / 加载态触感

- 击拍表与画面共用同一个限步播放头：只在 `onDraw` 且 `animating` 时派发，暂停、切后台、隐藏不会补发；掉帧时播放头步长上限仍生效，击拍随帧到达，不会瞬间连发。
- 1.6.6 时间轴下 15 个击拍：手记起笔 30 ms（`SPLASH_DOODLE`）、无穷符号起笔 190 ms（`SPLASH_INFINITY_START`）、笔回到交叉点 510 ms（`INFINITY_START + 320 ms`，落在 500–533 ms 交叉窗；`SPLASH_INFINITY_CROSS`）、手写词 11 个部件按权重开始时刻各一下 `SPLASH_WORD`（小点更轻、整字更强）、划线起笔 1430 ms（`SPLASH_SWASH`）。
- 加载态：首次绘制加载帧时 `SPIN`；之后每 750 ms（∞ 每半圈）一次 `SPLASH_LOADING_TICK`，最多 8 次（6 s）后停止；单帧跨过多个周期只补 1 次；页面就绪进入淡出（`dismissing`）后停止加载触感；暂停/隐藏依旧冻结。`startLoading()` 重置加载触感状态。
- 触感派发在 `SplashView.onDraw` 绘制之后；`drawLoading` 仍保持每帧只画一次 ∞ 位图、无 saveLayer/ColorMatrix/重操作，不改变 1.6.4–1.6.6 的动画节奏和预览。

### 设置页

- 新增「触感反馈」区块：`线性马达触感` 开关（默认开）和 `震动强度` 单选（轻柔 / 标准 / 强劲，默认标准）。关闭时先播 `TOGGLE_OFF` 再写入关闭（关闭动作本身仍有最后一次触感），重新打开先写入再播 `TOGGLE_ON`；切换强度立即用新强度播 `TAP` 预览；关闭后所有触感（包括开屏和设置页操作）都静默。
- `AppSettings` 新增 `haptics_enabled`（默认 true）、`haptics_strength`（0/1/2，默认 1）；「恢复默认外观」不重置这两个键。

### 验证与构建（1.9.0）

- 新增 `python3 tools/verify_haptics.py` **54/54 PASS**：权限/设置、24 个效果表、七种原语、强度、API 30–31 隔离与字节码守卫、原语 ID 与 `android.jar` 一致、能力缓存一次性探测、设置 UI 与开关顺序、滑块限频、全部交互接线、开屏 15 击拍与加载 8 次上限模型、Node mock 执行 WebHaptics 脚本、桥接注解。
- `python3 tools/verify_gesture_drawer.py` **46/46 PASS**；`python3 tools/verify_edge_to_edge.py` **74/74 PASS**；`python3 tools/verify_infinity_order.py` **57/57 PASS**；`python3 tools/verify_splash_pacing.py --label new --out-dir scratch/verify6` **84 项 PASS / 0 FAIL**。
- **构建**：`dist/Limitless-1.9.0.apk`（241 223 字节，sha256 `7de3da0c90ae7aad969ea19b81c1eecf1fd02a7650f4d3994ebd125726a877be`）；`aapt2 dump badging` 确认 `cn.net.limitless`、versionCode 23 / versionName 1.9.0、minSdk 26、targetSdk 34、权限 `INTERNET` + `VIBRATE`；`zipalign -c 4` 通过；`apksigner` v2/v3 通过、证书 SHA-256 与 1.1.0 相同；APK `classes.dex` 与 `build/dex/classes.dex` 一致（sha256 `313136c2de0bce0d469667a6b40de5ea2d9913e725adb2a476b63edacc6cf803`）。
- **真机**：按用户要求，智能体未安装、未操控手机；`dist/Limitless-1.9.0.apk` 与 `Limitless-source-1.9.0.zip` 已放到 `/sdcard/Download/DSH-Go/`，由用户自行覆盖安装验证。

## 1.8.2 的变化

### 横滑改为松手触发，提示停留 0.5 秒后消失

- 达到 56 dp 时只“武装”手势：给 WebView 补发 `ACTION_CANCEL` 并吞掉后续 MOVE，**不再立即执行**后退/前进/打开菜单；手指抬起（`ACTION_UP`）时用最终位移重新确认 ≥56 dp 且横向占优，才执行动作。抬手指前拖回阈值以内则只收提示、不执行。
- 未达到 56 dp 就松手时不拦截网页，网页正常收到 `ACTION_UP`；只有已经武装的手势才由 WebView 层吞掉结束事件。
- 视觉提示在松手后保留在最后位置 **500 ms**（`SWIPE_HINT_HOLD_MS`），随后用 180 ms 淡出；拖动中途转纵向、多指或被系统取消时仍走 120 ms 快速淡出。`onHorizontalSwipeProgress` 改为返回“当前方向是否有可用动作”，无动作（如无前进历史）时不显示提示也不接管页面。

### 验证与构建（1.8.2）

- `python3 tools/verify_gesture_drawer.py` **46/46 PASS**（新增：动作调用点在 `ACTION_UP` 分支且 MOVE 阶段不得调用、`onHorizontalSwipeReleased` 在 `onHorizontalSwipe` 之后、500 ms 延迟 + 180 ms 淡出常量与 `postDelayed`、取消仍为 120 ms）。
- `python3 tools/verify_edge_to_edge.py` **74/74 PASS**；`python3 tools/verify_infinity_order.py` **57/57 PASS**；`python3 tools/verify_splash_pacing.py --label new --out-dir scratch/verify6` **84 项 PASS / 0 FAIL**。
- **构建**：`dist/Limitless-1.8.2.apk`（233 031 字节，sha256 `597c0d720751ec16dff13e5f596ebce2188f663a021db77a168e689c538cd2f3`）；`aapt2 dump badging` 确认 `cn.net.limitless`、versionCode 22 / versionName 1.8.2、minSdk 26、targetSdk 34、仅 `INTERNET`；`zipalign -c 4` 通过；`apksigner` v2/v3 通过、证书同 1.1.0；APK `classes.dex` 与 `build/dex/classes.dex` 一致（sha256 `b176ac6c…`）。
- **真机**：按用户要求，智能体未安装、未操控手机；APK 与 `Limitless-source-1.8.2.zip` 已放到 `/sdcard/Download/DSH-Go/`，由用户自行覆盖安装验证。

## 1.8.1 的变化

### 横滑手势增加实时视觉提示

- 向左/向右拖动、尚未达到触发距离时（16 dp 起），屏幕下方出现一个深色胶囊提示，跟随手指方向移动并随拖动进度放大、变清晰：右滑显示“← 后退”（无后退历史时显示“打开菜单”），左滑可前进时显示“前进 →”；没有可用动作时不显示，提示不会拦截触摸。
- 达到 56 dp 提交距离并执行动作时，提示向动作方向滑出并淡出 180 ms；拖动中途松手或转为纵向滚动时淡出 120 ms 收起。提示仍在页面层之上、开屏层之下；滑出菜单时由抽屉动画自然接管。底部位置避让系统导航 inset（底部安全区 + 72 dp）。
- 实现：`ScrollAwareWebView.OnHorizontalSwipeListener` 新增 `onHorizontalSwipeProgress(direction, progress)` / `onHorizontalSwipeCancel()`，在提交前持续上报 0..1 进度；`MainActivity.resolveSwipeAction` 统一决定提示标签与动作，`showSwipeHint` / `finishSwipeHint` / `hideSwipeHint` 驱动 `swipe_hint` 叠层；新增 `swipe_hint_bg` 胶囊背景和“后退 / 前进 / 打开菜单”文案资源。

### 验证与构建（1.8.1）

- `python3 tools/verify_gesture_drawer.py` **45/45 PASS**（新增进度上报、提示叠层层级与只读属性、动作标签、提交/取消动画、底部安全 inset 等断言）。
- `python3 tools/verify_edge_to_edge.py` **74/74 PASS**；`python3 tools/verify_infinity_order.py` **57/57 PASS**；`python3 tools/verify_splash_pacing.py --label new --out-dir scratch/verify6` **84 项 PASS / 0 FAIL**。
- **构建**：`dist/Limitless-1.8.1.apk`（233 031 字节，sha256 `0f02628acb85c960cc53dd8647967eabf778b0035deb33c6dd33381cf406d021`）；`aapt2 dump badging` 确认 `cn.net.limitless`、versionCode 21 / versionName 1.8.1、minSdk 26、targetSdk 34、仅 `INTERNET`；`zipalign -c 4` 通过；`apksigner` v2/v3 通过、证书同 1.1.0；APK `classes.dex` 与 `build/dex/classes.dex` 一致（sha256 `71e859f2…`）。
- **真机**：按用户要求，智能体未安装、未操控手机；APK 与 `Limitless-source-1.8.1.zip` 已放到 `/sdcard/Download/DSH-Go/`，由用户自行覆盖安装验证。

## 1.8.0 的变化

### 滑动操作：网页前进/后退与拉出左侧菜单可切换

- 新增设置项“滑动操作 → 手势模式”（保存在 `AppSettings.KEY_GESTURE_MODE`），因为“右滑后退”和“右滑拉出左侧菜单”会争用同一个手势：
  - **网页前进/后退（默认）**：右滑（从左向右）后退、左滑前进；当前页面已经无法后退时，右滑改为打开左侧抽屉（用户要求首屏也能用滑动拉出菜单）。无法前进时左滑交还给网页，不拦截。
  - **拉出左侧菜单**：右滑直接打开左侧抽屉，不响应网页前进/后退。
- `ScrollAwareWebView.dispatchTouchEvent` 用 56 dp 位移阈值、1.5 倍横向优势、单指判定识别横滑；命中后给 WebView 补发 `ACTION_CANCEL`，避免留下按下的链接/选区状态；双指缩放不参与手势。手势归属统一由 `MainActivity.onHorizontalSwipe` 按设置决定。
- 抽屉菜单和设置页均不再需要点击悬浮按钮才能打开；悬浮按钮的拖动/吸附、滚动隐藏行为不变。

### 侧边菜单默认外观调整

- 默认背景不透明度 **25%**、磨砂强度 **30 dp**、菜单宽度 **70%**（此前为 82% / 16 dp / 82%）；已保存过的用户设置保留，点“恢复默认外观”回到新默认值。

### 设置入口、菜单项与 logo 彩蛋

- 移除抽屉右上角的设置齿轮；设置改为正文普通菜单项，位置在“使用系统内置浏览器打开此页”与“退出”之间。
- 抽屉移除“关于”（设置页里已有关于和隐私协议）；菜单文案改为：
  - “分享此页” → **分享此页（系统内置）**
  - “复制链接” → **复制此页访问链接**
  - “在浏览器中打开” → **使用系统内置浏览器打开此页**
- 抽屉顶部 logo 连续点击 5 次（相邻点击间隔 ≤800 ms）开始匀速自转（`ObjectAnimator`，无限循环）；关闭抽屉时取消动画并复位。

### 设置页文案与关于对话框

- 悬浮按钮区块改名为 **APP悬浮操作按钮**，增加说明“这个按钮是limitless APP的操作按钮，用于打开左侧菜单栏”；三个显示方式的解释移入选项本身，并用 `<b>默认显示</b>：...` 这样的粗体标签格式（`aapt2` 编译为 styled string），同时保留“悬浮按钮仍可拖到任意位置并吸附边缘”的小字提示。
- 开屏动画说明只改为“关闭后启动时直接进入网页，不播放手绘开屏动画”，不改开屏/隐私流程代码。
- 设置页隐私协议行去掉小字解释；底部版权改为 `limitless © Copyright 2021~2027 All rights reserved`，不再显示版本号与网址。
- “关于 limitless”改为 **关于 limitless APP**。内容按用户给定文案重做：版本（`AppInfo` 从已安装 APK 的 manifest 读取）、简介、开发信息、自由/隐私声明、GPLv3 许可、组件列表、版权与官网链接。GPLv3 / 组件列表 / 官网链接为无下划线的 `ClickableSpan`：GPLv3 打开内置 GPLv3 纯文本；组件列表打开列表（当前无第三方组件，显示“无”）；官网链接点击复制到剪贴板并提示“已复制网址链接文本”。底部按钮改为“关闭”。

### GPLv3 LICENSE 与版本单一真相源

- 根目录新增 `LICENSE`，内容为 GNU GPLv3 官方原文（674 行 / 35149 字节，sha256 `3972dc97…`），并同步内嵌到 `res/raw/gpl3.txt`（两者字节一致，由 `tools/verify_gesture_drawer.py` 校验）。
- 版本号不再在 `AndroidManifest.xml` 与 `build.sh` 各写一份：唯一来源是 `version.properties`，`build.sh` 读取后通过 `aapt2 link --version-code/--version-name` 注入；应用内统一由 `AppInfo.versionName()` 从 PackageManager 读取；版权、网址、关于标题、设置页脚等也各自只保留一个字符串资源。

### 验证与构建（1.8.0）

- `python3 tools/verify_gesture_drawer.py` **40/40 PASS**（版本单一来源、手势模式与回退、抽屉项顺序与 logo 彩蛋、设置文案/默认值、关于内容与链接、LICENSE/GPLv3 文本、版权/网址共享资源）。
- `python3 tools/verify_edge_to_edge.py` **74/74 PASS**；`python3 tools/verify_infinity_order.py` **57/57 PASS**；`python3 tools/verify_splash_pacing.py --label new --out-dir scratch/verify6` **84 项 PASS / 0 FAIL**（开屏与加载逻辑未改）。
- **构建**：`dist/Limitless-1.8.0.apk`（228 859 字节，sha256 `0b77f2f35f30e8288da9db4404a47562ed37d450ad73b436af7bf5f4c4c2a692`）；`aapt2 dump badging` 确认 `cn.net.limitless`、versionCode 20 / versionName 1.8.0、minSdk 26、targetSdk 34、仅 `INTERNET`；`zipalign -c 4` 通过；`apksigner` v2/v3 通过、证书同 1.1.0；APK `classes.dex` 与 `build/dex/classes.dex` 一致（sha256 `6606fc27…`）。
- **真机**：按用户要求，智能体未安装、未操控手机；APK 与 `Limitless-source-1.8.0.zip` 已放到 `/sdcard/Download/DSH-Go/`，由用户自行覆盖安装验证。

## 1.7.3 的变化

### 顶部白色 padding 层盖住向上溢出的页头 logo / 阴影

- 现象：网站页头 logo 略高于横幅，向上伸进顶部白色 padding；1.7.2 的白色 `border-top` 与页面背景在同一绘制顺序里，logo/阴影画在它上面，把顶部白带和阴影弄断了（用户截图圈出的 ∞ 处）。
- **改动（`PageInsetScript.java`）**：
  - 在 `<html>` 末尾创建唯一的 `div#__limitless_app_top_edge` 白色遮罩层，内联 `!important`：`position:absolute; top:0; left:0; right:0; height=<顶部 inset + 12dp 换算后的 CSS px>; background:#ffffff; z-index:2147483647; display:block; margin:0; padding:0; border:0; box-sizing:border-box; aria-hidden=true`。
  - 它和 `body` 顶部白色 `border-top` 高度一致；`position:absolute; top:0` 相对文档初始包含块，随网页一起滚动离开屏幕（不是固定白条，正常浏览时刘海区域仍可显示网页背景）。顶部白带内的页头内容、logo、阴影都会被它盖住；该层也接收该区域的点击，避免误触被盖住的页头元素。
  - 只创建一次；每次注入（insets 变化、旋转、页面加载/切换）只更新其高度；挂在 `documentElement` 上，body 被替换后仍保留复用；页面没有 body 时不创建。底部仍为 `border-bottom`，左右仍为 padding。
- **验证**：`python3 tools/verify_edge_to_edge.py` **74/74 PASS**（新增顶部遮罩层静态与动态断言：`__limitless_app_top_edge` 唯一创建、`position:absolute`/`top:0`/`left:0`/`right:0`、白色、`z-index:2147483647`、`height` 随顶部 56→40px 更新、980px 宽视口按 k 缩放、侧边 insets 下 48px、body 替换后保留且为单例、无 body 不创建；原 63 项继续通过）；`verify_infinity_order.py` **57/57 PASS**；`verify_splash_pacing.py --label new --out-dir scratch/verify6` **84/84 PASS**。
- **构建**：`dist/Limitless-1.7.3.apk`（212 413 字节，sha256 `16595581b4e3e40ecc5b1ceea5df8abe9e28a0d3a8a4606326174c5ff0e9139c`）；`aapt2 dump badging` 确认 `cn.net.limitless`、versionCode 19 / versionName 1.7.3、minSdk 26、targetSdk 34、仅 `INTERNET`；`zipalign -c 4` 通过；`apksigner` v2/v3 通过、证书同 1.1.0；APK `classes.dex` 与 `build/dex/classes.dex` 一致。
- **真机**：按用户要求，智能体未安装、未操控手机；`dist/Limitless-1.7.3.apk` 已复制到 `/sdcard/Download/DSH-Go/`，由用户自行覆盖安装验证。

## 1.7.2 的变化

### 上下安全留白改为随网页滚动的白色 padding（撤掉固定白色覆盖层）

- 用户澄清：白色 padding 应随网页滚动，正常浏览时大部分时间仍要利用整个全面屏（刘海/手势区不被固定白条占用）。
- **改动（`PageInsetScript.java`、`res/layout/activity_main.xml`、`MainActivity.java`）**：
  - 删除 1.7.1 的两块固定白色 View（`edge_top_cover` / `edge_bottom_cover`）及 `updateCoverHeight()`；进度条 `topMargin` 回到 `top`（紧贴状态栏下缘、仍在侧边 insets 内）。
  - 页面上下安全留白改由 **body 的白色 `border-top` / `border-bottom`** 实现：宽度 = 对应系统栏/刘海/手势 inset + 12dp，颜色 `#ffffff`、`solid`，与网页原始 padding 相加后总留白与上一版一致，但 border 属于 body 盒、绘制在页面背景之上，并随文档一起滚动——滚动后即离开屏幕，页面其余位置仍铺满全屏（系统栏透明）。
  - `PageInsetScript` 恢复 body 原始 padding（top/bottom 不再叠加安全区），左右把系统 insets 加到 `padding-left`/`padding-right`（不加额外 margin）；同时写 `<style id="__limitless_app_edge_insets">` 与内联 `!important`，覆盖 `border-top/bottom`、四边 padding 与 `html` 的 `scroll-padding-*`。每次重算从 `window.__limitlessAppEdgeInsets` 记录的原始 padding 起算、不累加；body 被替换时先移除自己的 style 再读 computed padding。
  - 白色 border 宽度按 `window.innerWidth / windowWidthDp`（`root` 宽度 / density）换算 CSS px，兼容 980px 宽视口；边栏/刘海/横屏侧边 insets 保持原安全区处理。
- **验证**：`python3 tools/verify_edge_to_edge.py` **63/63 PASS**（新增/更新断言：布局中已无固定白色 cover、无 `updateCoverHeight`；进度条 `topMargin=top`；脚本使用 `#ffffff` border-top/bottom 而不是叠加 padding，无 fixed/absolute 覆盖；javac 编译 `PageInsetScript` 后在 Node DOM mock 中验证响应式、980px 宽视口、侧边 insets、重复注入不累加、body 替换重新采样、无 body、windowDp=0）；`verify_infinity_order.py` **57/57 PASS**；`verify_splash_pacing.py --label new --out-dir scratch/verify6` **84/84 PASS**。
- **构建**：`dist/Limitless-1.7.2.apk`（212 413 字节，sha256 `7044595fdb7159f338cec504e4f41db3926ec2a1683146736a041184f979da70`）；`aapt2 dump badging` 确认 `cn.net.limitless`、versionCode 18 / versionName 1.7.2、minSdk 26、targetSdk 34、仅 `INTERNET`；`zipalign -c 4` 通过；`apksigner` v2/v3 通过、证书同 1.1.0；APK `classes.dex` 与 `build/dex/classes.dex` 一致。
- **真机**：按用户要求，智能体未安装、未操控手机；`dist/Limitless-1.7.2.apk` 已复制到 `/sdcard/Download/DSH-Go/`，由用户自行覆盖安装验证。

## 1.7.1 的变化

### 页面上下安全留白带改为白色固定覆盖

- 用户要求：1.7.0 为滚动区域上下额外增加的 padding 部分改为白色覆盖。
- **改动（`res/layout/activity_main.xml`、`MainActivity.java`）**：
  - `page_layer` 中 WebView 之后、`progress`/`error` 之前新增两块不透明白色 View：`edge_top_cover`（`layout_gravity=top`）和 `edge_bottom_cover`（`layout_gravity=bottom`）；`splash`、`drawer_layer` 仍在更上层，错误页（在 cover 之后）也会盖住它们。
  - `updateEdgeInsets()` 每次都会按当前 insets 设置高度：顶部 = `insetTop + 12dp`，底部 = `insetBottom + 12dp`，与 `PageInsetScript` 注入的 body 上下 padding 视觉高度一致（系统栏/刘海/侧边手势区 + 12dp 可点击裕度）。覆盖层固定在 WebView 上方，内容滚动到这条带下面会被白色遮住，不会在状态栏/手势区显示；body padding 继续保留，保证滚动内容首尾从白带下方开始。
  - 覆盖层 `clickable=true`：吃掉落在白带内的触摸，避免点到被盖住的隐藏内容；`importantForAccessibility=no`。进度条 `topMargin` 跟随 `coverTop = insetTop + 12dp`，贴在白带下缘，左右仍避让侧边 insets。
  - 页面背景/系统栏透明逻辑不变：白带之外的区域仍是透明系统栏 + 网页背景；深色抽屉等逻辑不受影响。
- **验证**：`python3 tools/verify_edge_to_edge.py` **62/62 PASS**（新增静态断言：两块白色 cover 存在、`layout_gravity`/白色背景/`clickable=true`、位于 webview 与 progress/error 之间、高度 = inset + `dp(PAGE_EDGE_EXTRA_*)`、每轮 insets 都更新、进度条 `topMargin = coverTop`；原有 18 项动态 JS 测试与其余静态检查全过）；`verify_infinity_order.py` **57/57 PASS**；`verify_splash_pacing.py --label new --out-dir scratch/verify6` **84/84 PASS**。
- **构建**：`dist/Limitless-1.7.1.apk`（212 413 字节，sha256 `28e839de7f23bc57d5834516b4c887d6ee0daad39116aecbe7f5efcdd776a83d`）；`aapt2 dump badging` 确认 `cn.net.limitless`、versionCode 17 / versionName 1.7.1、minSdk 26、targetSdk 34、仅 `INTERNET`；`zipalign -c 4` 通过；`apksigner` v2/v3 通过、证书同 1.1.0；`classes.dex` 与 `build/dex/classes.dex` 一致。
- **真机**：按用户要求，智能体未安装、未操控手机；`dist/Limitless-1.7.1.apk` 已复制到 `/sdcard/Download/DSH-Go/`，由用户自行覆盖安装验证。

## 1.7.0 的变化

### 主界面全面屏：去掉上下白边，页面四边避让系统栏并留出可点击裕度

- **现象**：主界面没有铺进状态栏/导航栏区域；主题把两条系统栏染成 `splash_bg`/白色，网页的格纹背景在顶部和底部被截成两道白边。网页首尾内容又直接贴着状态栏和手势条，不好点。
- **改动（`MainActivity.java`、`FloatingBallView.java`、`PageInsetScript.java`）**：
  - **窗口 edge-to-edge**：API 30+ `window.setDecorFitsSystemWindows(false)`；API 26–29 使用 `SYSTEM_UI_FLAG_LAYOUT_STABLE | LAYOUT_FULLSCREEN | LAYOUT_HIDE_NAVIGATION`。状态栏/导航栏颜色都设为 `Color.TRANSPARENT`，API 29+ 关闭 `setStatusBarContrastEnforced(false)` / `setNavigationBarContrastEnforced(false)`，API 28+ 去掉导航栏分割线并设置 `LAYOUT_IN_DISPLAY_CUTOUT_MODE_SHORT_EDGES`。开屏、错误页、网页背景、抽屉都延伸到系统栏后；`applyBarTint()` 不再按 splash/页面状态把系统栏染白，只维护透明栏和图标颜色。
  - **四边安全 inset**：根布局监听 `WindowInsets`。API 30+ 取 `WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout()` 的 left/top/right/bottom；API 26–29 取 `getStableInset*()` 并与 `DisplayCutout.getSafeInset*()` 取 max。`updateEdgeInsets()` 据此调整：进度条边距（在状态栏下、侧栏内）、错误页四边 padding（32dp + inset）、`drawer_content` 四边 padding、`FloatingBallView.setSafeInsets(left, top, right, bottom)`（停靠、拖动、吸附 gap 都限制在安全区内）。旋转/分屏导致 root 宽度变化时重新注入页面样式。
  - **页面滚动区域 padding**：新增 `PageInsetScript`，在 `onPageCommitVisible`、`onPageFinished`、insets 变化和 `onConfigurationChanged` 时通过 `WebView.evaluateJavascript` 注入。`body` 四边 padding = 页面原有 padding + 系统栏/刘海 insets；顶部、底部再各加 **12dp** 可点击裕度（左右不加额外 margin）。用 `window.innerWidth / windowWidthDp`（`root` 宽度 / density）把 dp 换算成 CSS px，980px 宽视口等非响应式页面也能得到正确视觉高度。同时写 `<style id="__limitless_app_edge_insets">` 和 body 内联 `!important`（`<style>` 可能被 CSP 拦），并同步设置 `html` 的 `scroll-padding-*`。每次重算从 `window.__limitlessAppEdgeInsets` 记录的原始 body padding 加起、不累加；body 被替换时先移除自己的 style 再读 computed padding，避免把上次注入值当成原值。
  - **键盘**：API 30+ 读 `WindowInsets.Type.ime()`，把 `page_layer` 底部 padding 设为 IME 高度，让 WebView 缩到键盘上方；API 26–29 继续靠 `adjustResize`。
  - **深色抽屉**：抽屉打开且菜单色为深色时，系统栏图标切为浅色，并把 status/nav bar 临时设成 `0x66000000` 半透明条（抽屉只覆盖约 82% 宽度，右侧仍有页面/遮罩）；关闭/旋转/销毁后恢复透明栏 + 深色图标。浅色抽屉/普通页面保持透明栏 + 深色图标。
- **验证**：`python3 tools/verify_edge_to_edge.py` **59/59 PASS**（新增；静态校验 edge-to-edge/insets/全部视图四边安全区，另从源码 javac 编译 `PageInsetScript` 并在 Node DOM mock 中执行注入脚本：响应式 k=1、980px 宽视口、左右 insets、重复注入不累加、body 替换、无 body、windowDp=0，共 18 项动态断言）；`python3 tools/verify_infinity_order.py` **57/57 PASS**；`python3 tools/verify_splash_pacing.py --label new --out-dir scratch/verify6` **84/84 PASS**（开屏/加载逻辑未改；MainActivity 字节码检查仍过，`MainActivity$1`/`$2` 未被新增监听器改变）。
- **构建**：`dist/Limitless-1.7.0.apk`（212 413 字节，sha256 `71fbd0b61ecc29df4fd238341b16e71114229f8b74047acf1da3d839e548446c`）；`aapt2 dump badging` 确认 `cn.net.limitless`、versionCode 16 / versionName 1.7.0、minSdk 26、targetSdk 34、仅 `INTERNET`；`zipalign -c 4` 通过；`apksigner` v2/v3 通过、证书 SHA-256 与 1.1.0 相同；APK 内 `classes.dex` 与 `build/dex/classes.dex` 一致（sha256 `359f7af9…`）；`javap` 确认 `setupEdgeToEdge`/`applyPageInsets`/`EdgeInsetsListener`/`EdgeLayoutListener`/`PageInsetScript.build(float,float,float,float,float)`/`FloatingBallView.setSafeInsets(int,int,int,int)`。
- **真机**：按用户要求，智能体未安装、未操控手机；`dist/Limitless-1.7.0.apk` 已复制到 `/sdcard/Download/DSH-Go/`，由用户自行覆盖安装验证。

## 1.6.6 的变化

### 开屏：无穷符号绘制速度翻倍（1200→600 ms），其余笔画速度不变

- 用户反馈开屏动画太慢，要求只把无穷大符号的绘制速度提到现在的 2 倍。
- **改动**：`SplashView.INFINITY_DURATION` 1200→600 ms（起点仍 190 ms，区间 190–790 ms）。为保持层间衔接不出现空档，后续图层整体提前 600 ms：手写词 `WORD_START` 1300→700 ms（850 ms 时长不变）、划线 `SWASH_START` 2030→1430 ms（310 ms 不变）、`INTRO_MS` 2350→1750 ms；手记 30–310 ms、120/90/120 ms 重叠与 10 ms 收尾余量、无穷的 0.6t+0.4(3t²−2t³) 缓动、柔边 0.050、顺序图（sha256 `1c4f493a…`）以及加载态常量（300/480/1500 ms、0.92×、∞ 旋转）全部不变；只是加载态随 intro 提前 600 ms 开始。手记/手写词/划线的绘制速度与时长均未改。
- **节奏数据**（alpha 加权新墨迹质量）：60 fps 峰值 435.0@800 → **870.0@500 ms**（均值 670.2、峰值/均值 1.298，平滑单峰；首 5 帧 27.9/191.2/415.2/571.8/610.6，末 5 帧 603.1/557.6/366.4/152.4/12.1）；120 fps 峰值 217.5@791.7 → **435.0@491.7 ms**（均值 339.7，峰值/均值 1.281）。最快处淡入 `0.050×600/1.2=25 ms` = **1.5 帧@60 fps / 3.0 帧@120 fps**（1.6.4 为 50 ms = 3.0/6.0；空间柔边宽度不变）。回程交叉点 X 在 60 fps 500–533 ms 连续 3 帧写出（133.5/489.4/182.1，单帧占比 60.8%；120 fps 491.7–533.3 ms 连续 6 帧 18.1/115.4/239.7/249.7/152.9/29.2，单帧最大 31%）——这是速度翻倍后 60 fps 帧数减半的必然结果；多团块帧 0/36（60 fps）与 0/71（120 fps）；稳态质心推进 max/median 1.16（60 fps，最大 30.32 px/帧 @550 ms）/ 1.17（120 fps，最大 15.33 px/帧 @541.7 ms），无尖峰。60 fps 各区峰值：右环底 849.6 / SE 臂 835.9 / 橙圈 865.2 / 左环顶 852.8（极差 3.38%，max/mean 1.291 ≤1.30），无热点。手写词/划线/手记峰值 293.0/169.0/93.2（60 fps）与 237.1/98.0/52.8（120 fps），均低于同帧率无穷峰值 870.0/435.0。
- **预览**：`preview/splash-final.png`（sha256 `efb7e0bc…`，末帧不变）、`splash-storyboard.png`（`dbc799a2…`）、`splash-infinity-storyboard.png`（`aa3c9d7c…`）、`splash.gif`（`e32a2eaf…`，30 ms/帧，覆盖 0–1740 ms 并停留 500 ms）已按 1.6.6 重新生成；`splash-loading-storyboard.png`（`d1bd9bcb…`）与 `splash-loading.gif`（`fd73194f…`，1500 ms 一圈，51 帧）相对加载时间不变。
- **验证**：`python3 tools/verify_infinity_order.py` **57/57 PASS**（1.6.6 口径：190+600、F=0.050、blend、60/120 fps）；`python3 tools/verify_splash_pacing.py --label new --out-dir scratch/verify6` **84/84 PASS**（含串行加载/字节码、加载态、pivot、预览一致、播放头步长上限与掉帧场景、新时间轴）；`tools/render_preview.py` 与 Java 常量/公式逐项一致（预览 max diff 1）。旧基线按新口径按预期 FAIL。
- **构建**：`dist/Limitless-1.6.6.apk`（212 413 字节，sha256 `45af94cf9ce84097152bb9440402964a15fddbb9e8362bea56667db918e37f9a`）；`aapt2 dump badging` 确认 `cn.net.limitless`、versionCode 15 / versionName 1.6.6、minSdk 26、targetSdk 34、仅 `INTERNET`；`zipalign -c 4` 通过；`apksigner verify` v2/v3 通过、证书 SHA-256 与 1.1.0 相同；`classes.dex` 与 `build/dex/classes.dex` 一致；`javap` 确认常量 `INTRO_MS=1750`、`INFINITY_START=190`/`DURATION=600`、`WORD_START=700`、`SWASH_START=1430`、`FEATHER=0.05f`、加载态常量不变。
- **真机**：按用户要求，真机安装/操作由用户自行完成；智能体未安装、未操控手机。`dist/Limitless-1.6.6.apk` 已复制到 `/sdcard/Download/DSH-Go/`。

## 1.6.5 的变化（历史）

> 历史记录：1.6.6 把无穷符号绘制提速一倍并将 intro 缩短到 1750 ms，详见上节。

### 开屏加载改为串行 + 轻量 ∞ 旋转加载动画

- **现象与定位**：用户自行安装 1.6.4 后，正常网络下开屏仍偶发顿一下；**开飞行模式后整段顺滑**。飞行模式下 WebView 仍会创建、`loadUrl` 仍会调用，只是真实页面加载失败、退化成极小错误页——所以 1.6.4 的动画本身没问题；剩下的卡顿来自 `onCreate` 里 `splashView.start()` 后立刻 `loadUrl`：DNS/TLS、HTML/CSS/JS 解析执行、渲染器启动、首帧栅格/合成、无线收发全挤在 2.35 s 动画窗口里，和动画抢 CPU/GPU/主线程/无线。1.6.4 的步长上限只能防“前沿一次跳 2–3 帧”，救不了“整帧迟到”（一帧晚 50 ms，停顿本身就看得见）。
- **修复 ① 串行加载（用户选定 A 方案）**：开屏动画期间**不再加载页面**；`onCreate` 在 `animateSplash && privacyAgreed` 时改为 `splashView.whenIntroComplete(() -> loadInitialPage())`，`loadInitialPage()` 在 `webView.loadUrl(lastUrl)` 之前调用 `splashView.startLoading()`。隐私未同意：intro 完成后弹隐私框，同意后走同一条 `loadInitialPage`（先加载态再加载）；关闭「开屏动画」：仍然立即加载、无开屏、无加载动画；`onPageFinished` / `onReceivedError` / 12 s 兜底 → `scheduleSplashDismiss()` → 420 ms 淡出（语义不变，暂停/切后台仍不误计时）。首屏加载与动画彻底解耦后，开屏动画的帧环境与飞行模式一致。
- **修复 ② 加载动画（开屏的 ∞ 挪来当加载动画）**：intro 最后一帧之后无缝进入加载态——300 ms 内小记号 / `limitless` 手写词 / 划线淡出；原 logo 里的**无穷符号**从 logo 位置按 smoothstep 滑到屏幕中心（480 ms）并缩到 0.92×，同时顺时针匀速旋转（**1500 ms/圈**），直到页面就绪（或失败 / 12 s 兜底）再淡出。旋转支点取 `splash_infinity.png` 的 alpha 加权质心（≈ (265.5, 189.1)，像素中心 +0.5 口径），由 `computeInfinityPivot()` 在构造时从素材动态计算，不写死。**加载态每帧只画 1 次 ∞ 位图**（溶解的 300 ms 里额外用 paint alpha 画小记号/词/划线；没有 saveLayer、没有 ColorMatrix、没有顺序图），所以正好在 WebView 最忙时也最轻。
  - 加载时钟继续复用同一个“限步播放头”（1.25× 最近中位、8–50 ms）：加载期掉帧只会让旋转慢一点、不会跳；平滑 60 fps 每帧约 4.0°、120 fps 每帧约 2.0°；60 fps 掉 2 帧（50 ms 间隔）时旋转约 4.8–5.0°（20–21 ms 步；21 ms / 邻帧中位 17 ms = 1.235×，对理想 16.67 ms 为 1.26×）而不是墙钟的 12.0°；120 fps 25 ms 间隔时约 2.4°（预热 <5 帧时按 16 ms 回退最多 4.8°）而不是 6.0°。暂停/切后台旋转停住、回来继续；淡出期间继续转，淡出结束即停。
  - **为什么不是把开屏描边动画循环播放当加载动画**：那会把刚从动画窗口移走的 reveal 绘制负载（saveLayer + ColorMatrix + 柔边，每帧 3 次绘制）又放回加载争抢窗口里，可能重新掉帧。∞ 旋转是单张位图，最稳；若更想要“整段开屏循环”，可以后续再改，建议先看这版真机效果。
  - 不想用/等待过久时仍由 12 s 兜底淡出；隐私弹窗仍等 intro 完成；错误页/重试/返回等行为不变。
- **代价（已知并接受）**：总时长 = 开屏 2.35 s + 实际页面加载 + 淡出 0.42 s；1.6.4 是 `max(2.35 s, 加载) + 0.42 s`，所以页面会比 1.6.4 晚约一次加载时间出现（正常网络约 0.5–2 s）。这是为了“整段动画绝对流畅”交换来的（例：加载 0.5 s → 总约 3.3 s；1 s → 约 3.8 s；2 s → 约 4.8 s；而 1.6.4 在加载 ≤2.35 s 时总约 2.8 s）。若之后嫌慢，可再讨论：缩短 intro 到约 1.7 s、或加载期淡出后露出进度/加载中页面等。
- **没变的部分**：intro 本身（时间轴 30+280 / 190+1200 / 1300+850 / 2030+310 / 2350、0.6/1.2 缓动、F=0.050、顺序图 `1c4f493a…`）与 1.6.4 完全一致：60 fps 峰 435.0@800（峰值/均值 1.281）、最快淡入 3.00 帧@60 / 6.00 帧@120、多团块 0、各区峰 423–434。预览 `splash-final.png` / `splash-storyboard.png` / `splash-infinity-storyboard.png` / `splash.gif` 与 1.6.4 逐字节相同；新增 `preview/splash-loading-storyboard.png`（loading +0/150/300/450/650/900/1300/1700 ms）与 `preview/splash-loading.gif`（1500 ms 一圈，51 帧）。
- **加载态预览实测**：loading t=0 与 intro 末帧一致（公式级独立模型 max diff 0；预览 PNG 因光栅化/取整 ≤1/255）；滑移完成后 ∞ 质心落在视图中心（360×800 预览约 (179.9, 399.1) vs (180, 400)，误差 <1 px）；旋转角 = 360°·(t mod 1500)/1500，顺时针；溶解 300 ms、滑移 480 ms 按 smoothstep；这些数值与 APK 内常量、`tools/render_preview.py`、独立模型一致（见下「验证情况」）。
- **验证**：`tools/verify_splash_pacing.py` 1.6.5 口径 **84 项 PASS / 0 FAIL**；独立模型 `scratch/verify5/indep_loading.py` **14/14 PASS**；旧基线 `--ref 1.6.4` 67 PASS / 17 FAIL（66 项旧检查全 PASS，17 项新检查因缺串行/加载态 FAIL，属预期）、`--ref 1.6.3` 36/48、`--ref 1.6.2` 35/49；APK/字节码/预览全部核对通过（详见下「验证情况」与 `scratch/verify5/REPORT.md`）；真机由用户自行覆盖安装验证（智能体未安装、未操控手机）。

## 1.6.4 的变化

> 历史记录：1.6.5 起开屏改为串行加载（intro 完成才 `loadUrl`）+ 轻量 ∞ 旋转加载动画；下列 1.6.4 数据与图保留作历史对照。

### 开屏：不再追着“下一个卡点”修——整段统一变柔，并给播放头加掉帧步长上限

- **现象**：装上 1.6.3 后，无穷符号画到右下角（右环底部 / SE 臂 / 交叉点一带）又看着顿一下；用户追问“每次修好一处另一处又卡；到底是动画还是手机？”
- **复盘 1.6.3**：右下角在数学层面已经没有不连续（多团块 0、前沿推进 11.9–21.0 px/帧平滑）；但 1.6.3 的 smoothstep 缓动峰值 1.5× 正好落在中段，右下角 / SE 臂是它的加速段：60 fps 下每帧新墨迹 582–598 质量、淡入只 1.73 帧、推进 18–21 px/帧——是全段最“粗”的地方（1.6.2 同区是 395 质量 / 1.94 帧 / 12 px）。在 60 fps 的手机或 60 fps 录屏下，这里最容易被读成“卡顿/突然出现”。另外，1.6.3 的播放头按墙钟走：如果手机在开屏时掉帧（WebView 同进程加载网页、GC、刷新率切换、系统调度），下一帧会一次跳过 2–3 帧的墨迹；掉帧时刻固定，而各版本同一时刻画到的位置不同，所以“卡顿的位置”会随版本移动。这两条一起修。
- **修复 ① 整段更柔更匀（动画侧）**：
  - 无穷缓动改为 `p(t) = 0.6t + 0.4(3t² − 2t³)`：两端速度 0.6×、中段 1.2×（导数 `0.6 + 2.4·t(1−t)`，t=0.5 处峰值 1.2）——仍是“中间快两头慢”，但把峰值从 1.5× 压到 1.2×；手记/手写词/划线保持线性。
  - `INFINITY` 190+1200 ms（+120 ms）；柔边 `0.030→0.040→0.050`（面积单位；按笔画宽估算约 43 px，verify 实测沿路径空间柔边中位约 37 px）；时间轴改为手记 30–310、无穷 190–1390、手写词 1300–2150、划线 2030–2340、`INTRO_MS=2350`（总长 2.23→2.35 s，层间重叠仍 120/90/120 ms）；末端安全映射不变；顺序图不变（sha `1c4f493a…`，NE 起笔 28 px）。
  - 结果：60 fps 全段每帧新墨迹 7→435.0@800 ms→3.0，峰值 435.0 是均值 339.7 的 1.28×（缓动中段速度 1.2×；均值含起收尾慢帧）；右下角 / SE 臂 / 橙圈 / 左环顶分别是 425 / 423 / 434 / 428 质量/帧（都在 435 以内、相差 ≤3%），**没有哪个区再是热点**；最快处淡入 0.05×1200/1.2 = 50 ms = **3.0 帧@60 fps**（6.0 帧@120 fps），两端 100 ms = 6 帧；最快一帧前沿推进 15.3 px（900 ms，左环顶/回旋处），落在约 43 px 的柔边里（按估算；verify 实测空间柔边中位约 37 px、旧 1.6.3 约 29 px——时间淡入 3.0 帧是硬指标）；全段推进 11.9–15.3 px/帧（500–950 ms 窗；max/median 1.18–1.20，口径不同），平滑无尖峰；交叉点 X 在 800–883 ms 连续 6 帧写出（49/167/263/219/102/5）；多团块帧 0；全片 60 fps 总峰值从 597.9 降到 **435.0@800 ms**；手写词 0 相位 293.0@2150（12 相位 259.9–345.1，完成帧随相位变化）、划线 169.0@2233.3（12 相位 166.2–186.9）、手记 93.2@166.7（12 相位 91.3–94.7）——60 fps 都低于无穷峰（词 ≤0.79×）。120 fps 无穷峰 217.5@791.7 ms、淡入 6.0 帧；120 fps 全片峰为手写词 m 部件完成帧 237.1@1625（12 相位 210.4–274.1，既有残余，见「设计取舍」）。
- **修复 ② 播放头单帧步长上限（防手机掉帧放大）**：`SplashView` 的播放头不再直接等于墙钟。每帧实际推进 `min(墙钟间隔, 最近 9 帧中位间隔 × 1.25)`（夹在 8–50 ms；样本 <5 时按 16 ms 预热；>80 ms 的长停顿不参与中位）；第一帧 / 恢复后的第一帧只记时间戳、不前进；暂停、隐藏窗口、分离时重置计时（暂停不计入动画时间）。含义：
  - **平滑 60/120 fps**：墙钟间隔 ≤ 上限，播放头 == 墙钟，帧网格逐帧与旧模型完全一致（已验证：1.6.4 与 1.6.3 在 60/120 fps 帧网格上的时间逐帧相同，只有曲线/柔边/时长不同）。
  - **掉一帧**：60 fps 掉 3 个 vsync（帧间隔 50 ms）时，那一帧只前进 21 ms（cap=125%×中位 17 ms）而不是 50 ms（前沿走约 1.2× 正常一步，而不是 3×）；120 fps 掉 4 个 vsync（33 ms）只前进 10 ms 而不是 33 ms；墨迹仍是单团块；开屏总时长相应延长被吞掉的毫秒（实测 60 fps 50 ms 停顿：开屏结束比旧墙钟晚 33 ms、被吞 29 ms；平滑 60/120 fps 上无变化）。20 ms 只在预热 <5 帧（回退 16 ms→cap 20 ms）时出现。
  - 淡出、隐私弹窗、`whenIntroComplete`、`dismiss`、`getRemainingIntroMs()` 继续跟随播放头；暂停/恢复/切后台语义不变（暂停期间不前进）。
  - 另外 `drawInfinity` 的 ColorMatrix 系数改为复用 `float[20]`（每帧不再新建数组；`ColorMatrixColorFilter` 仍每帧一个小对象）。
- **数据表（60 fps；1.6.2 / 1.6.3 / 1.6.4）**：

| 指标 | 1.6.2 | 1.6.3 | 1.6.4 |
| --- | --- | --- | --- |
| 无穷曲线 | 线性匀速 | smoothstep（0→1.5×→0） | 0.6t+0.4(3t²−2t³)（0.6→1.2×→0.6） |
| 无穷时长 / 开屏总长 | 1080 / 2230 ms | 1080 / 2230 ms | 1200 / 2350 ms |
| 柔边（面积）/ 估算 px（verify 空间实测） | 0.030 / ~26 px | 0.040 / ~34 px（实测 29.2 px） | 0.050 / ~43 px（实测 37.1 px） |
| 60 fps 每帧新墨迹峰值 | 394.5 恒定 | 597.9@733.3（峰值/均值 1.52） | **435.0@800（峰值/均值 1.28；缓动中段 1.2×）** |
| 右下角 / SE 臂 / 橙圈 每帧峰值 | 395 / 394 / 395 | 582 / 588 / 597 | **425 / 423 / 434** |
| 左环顶 每帧峰值 | 395 | 585 | **428** |
| 最快处淡入帧数@60 fps | 1.94 | 1.73 | **3.00**（@120 fps 6.0） |
| 最快一帧前沿推进 | 12.0（交叉点瞬移 24.9/27.8） | 21.0 | **15.3**（max/median 1.20） |
| 60 fps 多团块帧 | 2（800.0/816.7 交叉点瞬移） | 0 | 0 |
| 120 fps 峰值 / 淡入帧 | 197.3 / 3.89 | 299.0 / 3.46 | **217.5 / 6.00** |
| 全片每帧峰值 | 520.8@1233.3 | 597.9@733.3 | **435.0@800** |
| 掉帧时单帧进度 | 墙钟（2–3× 跳） | 墙钟（2–3× 跳） | **≤1.25× 中位间隔** |

- **手机侧卡顿：可能原因、自查与本次防护**——见下一小节。
- **预览与校验**：新增 `preview/splash-lower-right-60fps-1.6.3-vs-1.6.4.png`（右下/SE 臂 60 fps 对照）与 `preview/splash-whole-stroke-60fps-1.6.2-1.6.3-1.6.4.png`（整段每帧新墨迹 + 推进曲线，三版本）；`preview/` 的 `splash.gif`、`splash-storyboard.png`、`splash-infinity-storyboard.png` 已按 1.6.4 重生成；`tools/render_preview.py`、`tools/pacing_report.py`、`tools/verify_splash_pacing.py`、`tools/verify_infinity_order.py` 已同步（`pacing_report.py` 旧基线改为 1.6.3，1.6.2/1.6.1 用 `--ref162-order`/`--ref161-order` 或历史数据；`--ref` 是 `verify_splash_pacing.py` 的）；`tools/verify_splash_pacing.py` 新增整段柔度/无热点、播放头步长上限建模与掉帧场景。

## 手机侧（设备/系统）卡顿：可能原因、自查与本次防护

用户问“如果是手机加载导致的卡顿，可能是什么原因、怎么修”。这里把已知机制和本次防护记下来；智能体没有操控手机做设备端诊断（用户要求），以下按代码路径与动画模型分析。

### 可能原因（按可能性排序）

1. **开屏时 WebView 正在同进程加载网页（已由 1.6.4 真机对照确认）**：1.6.4 的 `MainActivity.onCreate` 在 `splashView.start()` 后立刻 `webView.loadUrl`；页面 HTML/CSS/JS、图片、首次布局/绘制/JS 执行会在开屏的 2.3 s 内突发占用 CPU/GPU 与主线程（WebView 回调、`onProgressChanged` 等也在主线程）。任何一次错过 vsync 就是一帧迟到。冷启动头 1–2 秒本身还有系统/桌面/WebView 初始化、类加载与 JIT 的负载。**1.6.4 实测：开飞行模式（WebView 仍创建、`loadUrl` 仍调用，但真实页面加载失败成极小错误页）后整段顺滑；正常网络偶发顿** → 确认就是这条。1.6.5 起首屏加载移到开屏动画之后，开屏窗口内不再有加载。
2. **刷新率 / 帧节奏**：120 Hz 屏上应用可能被系统按 60/90/120 Hz 不同档运行；LTPO/“智能刷新率”在动画中切换档位时，按墙钟走的播放头会出现 2×/半步的步长变化；60 fps 录屏又只采到 120 Hz 动画的一半（采样相位也可能不均）。
3. **录屏本身**：录屏 + 编码额外占 GPU/CPU；60 fps 录屏里看到的“停顿”可能是采样/编码掉帧或重复帧，而眼睛直接看屏幕没有。
4. **系统/热/省电/后台**：省电模式、性能模式、温控降频、内存紧张/GC、后台下载/同步、内存扩展等都会造成偶发掉帧。
5. **绘制负载**：本动画在右下角那段时间其实最轻——只有无穷一层（1 个约 940×940 的离屏层 + 2 次位图绘制）；手记/手写词/划线的时间段反而叠加更多层。所以“右下角卡”不太像 GPU 算不过来；若厂商 GPU 驱动/温度有异常也可能。

### 如何区分是动画还是手机

- **飞行模式 / 断网对照（最直接）**：1.6.4 实测“飞行模式顺滑、正常网络偶发顿” → 锁定加载争抢（不是动画、不是帧率）。1.6.5 起动画期间不加载，开屏应与飞行模式一样顺；加载期的 ∞ 旋转若偶发慢半拍，说明是设备/网络侧（旋转用限步时钟，不会跳）。
- **飞行模式/断网启动**：页面不加载（或快速失败）时若动画明显变顺，说明是网页加载抢资源。
- **开发者选项 → GPU 渲染模式分析 / 显示刷新率**：开屏时若有柱子超过绿线（掉帧）或刷新率在切档，就是设备侧；记下大致时间点即可。
- **120 fps 录屏或慢动作**：若帧间出现“重复帧/时间戳变长、下一帧前沿一次跳 2–3 倍”= 掉帧；若帧间隔均匀、只是墨块大 = 动画。

### 本次已做的防护

- **1.6.5（加载争抢的根治）**：开屏动画期间**完全不加载页面**（串行）；intro 完成才 `loadInitialPage()`，并先切到加载态（∞ 从 logo 滑到屏幕中心、1500 ms/圈旋转）再 `loadUrl`。开屏的帧环境 = 飞行模式；加载期只画 1 次 ∞ 位图，最轻；即使掉帧，限步播放头也只让旋转略慢、不跳。代价：总时长增加一次加载时间（已知取舍）。
- 1.6.4 的动画侧改进保留：整段柔度提高（60 fps 最快处 3.0 帧淡入，峰值 435/帧；旧 1.6.3 为 1.73 帧/598）；没有热点；播放头单帧步长上限（掉帧 ≤1.25× 中位、不跳）；`float[20]` 复用去掉每帧分配。
- 剩余风险与边界：总时长 = 开屏 2.35 s + 加载 + 0.42 s 淡出（页面比 1.6.4 晚一次加载时间出现）；网络很慢/挂起时 ∞ 会一直转到页面完成、错误或 12 s 兜底；加载完成后还需 420 ms 淡出。应用侧无法改变系统调度/温控/录屏；若 1.6.5 的动画窗口仍有卡顿（现在动画期间已无加载），请告诉我是哪一段/是否只在录屏里出现。

## 1.6.3 的变化

> 历史记录：1.6.4 又调整了无穷缓动（0.6/1.2）、柔边（0.050）、时长（1200 ms）并给播放头加了掉帧步长上限；下列数据与工具口径（`pacing_report.py` 旧基线当时是 1.6.2）保留作历史对照。

### 开屏：交叉点不再“瞬移”，无穷符号整段平滑（改为中间快两头慢）

- **现象**：1.6.2 装上后，无穷符号画到右环右下 / SE 臂 / 交叉点附近（截图橙圈，源图约 x269–476、y165–312）又顿一下，像墨迹前沿跳了过去。
- **根因（1.6.2 引入）**：1.6.2 的顺序图按墨迹面积均匀排序，但仍从交叉点起笔——起笔 dab 在 190 ms 就把整个交叉点 X（距交叉点 ≤17 px 的墨迹约 904 质量）预画好了。笔绕完右环、沿 SE 臂回到交叉点时，回程横穿约 34 px 已画好的 X 在“按面积”的参数里没有新墨迹可分配，回程耗时为 0：前沿不是穿过交叉点，而是从 SE 臂直接瞬移到 NW 臂。60 fps 下 t=800.0 ms 新墨迹分成两个不相连团块（NW 臂 (237,168) 173 质量 + SE 臂 (270,205) 220 质量），t=816.7 ms 仍是两团；新墨迹质心每帧推进从约 12 px 猛跳到 24.9/27.8 px（120 fps 下 791.7/800.0/808.3 ms 同样两团，推进 13.7–14.7 px vs 正常 6.0）。橙圈处的“卡顿”就是它。
- **修复**：
  - **起笔从交叉点移到 NE 臂 28 px**：`tools/make_infinity_order.py` 现在从交叉点沿 NE 臂 28 px（约 (277.2,167.6)）落笔；起笔圆头只预画交叉点约 99 质量（NE 臂 stub），交叉点 X 留到笔绕完右环、沿 SE 臂回程经过交叉点时连续写出——60 fps 约 733–800 ms 连续五帧 10/192/409/193/2 质量（主要四帧）；120 fps 733–792 ms 八帧 10/59/132/209/200/135/57/2 质量。之后画左环、沿 SW 臂回到交叉点、再沿 NE 臂收回到起点（闭合段都是已画墨迹，收笔渐隐在 SW 臂/交叉点）。整段每一帧新墨迹都只有一个连续团块（按 ≥20 质量 8 连通域计；起笔 dab 的渐入尾迹见下「已知小残留」），不再瞬移，也没有停顿。
  - **改为“中间快两头慢”**：无穷符号进度不再线性，而是 smoothstep 缓动（两端速度为 0、中段 1.5×）；手记/手写词/划线保持线性。按面积排序保证缓动下逐帧新墨迹是一条平滑单峰曲线（无局部凸起/凹陷）：60 fps 从 216.7 ms 的 1 质量渐入，峰值 597.9@733.3 ms，再平缓衰减到 1250 ms 的 3.4 质量收完；120 fps 峰值 299.0@733.3 ms。用户明确允许“中间快两头慢”，不再强求匀速（1.6.2 的线性匀速正是回程被压成 0 的原因之一）。
  - **柔边 0.030→0.040**（面积单位）：缓动中段快 1.5× 会让柔边时间缩短 1.5 倍，0.040 让最快处淡入仍为 0.04×1080/1.5 = 28.8 ms ≈ 1.73 帧@60 fps（3.46 帧@120 fps），沿路径约 34 px；最快处每帧前沿推进约 21 px，仍在柔边带内。
  - **已知小残留（非前沿瞬移）**：团块按 ≥20 质量（8 连通）计；起笔 dab 的渐入尾迹在 60 fps 383.3 ms（主团 331.5 px + 微碎片 7.4 px @(265.9,176.2)）与 120 fps 375.0 ms（159.3 + 6.7 px）各有一帧 ≤7.4 px 的微碎片，位于 NE 臂起笔处，与主前沿（当时在右环）分离；移动端顺序图还会被双线性放大到 artSize（约 1.73×），微碎片更弱。主前沿在所有活跃帧始终为单团块。
  - **时间轴不变**：手记 30–310、无穷 190–1270、手写词 1180–2030、划线 1910–2220、`INTRO_MS=2230`；末端安全映射 `alpha=clamp((p-(1-F)·order)/F)` 不变。手写词/划线/手记的代码与数据不变：它们的峰值都低于无穷峰值（60 fps 词 252.9、划线 181.8、手记 93.2 vs 无穷 597.9；120 fps 词 211.4 vs 无穷 299.0），1.6.2 遗留的 120 fps 词 1.07× 相对稳态问题在 1.6.3 自然消失。
- **逐帧数据（60 fps，alpha 加权新墨迹质量；旧=1.6.2，新=1.6.3）**：

| 指标 | 1.6.2 | 1.6.3 |
| --- | --- | --- |
| 交叉点/回程多团块帧（≥20 质量 8 连通域） | 800.0 ms 两团块（SE 220 + NW 173）；816.7 ms 仍两团；120 fps 791.7/800.0/808.3 三帧 | 0 帧（60/120 fps 全部单团块） |
| 回程质心推进 | 24.9/27.8 px/帧（±2 邻域比 1.67/1.80；稳态 max/median 2.16；交叉窗 max/min 2.34） | 666.7–850 ms：17.7→17.7→18.0→18.1→18.0→18.2→19.3→20.2→21.0→20.8→20.0→19.7（±2 邻域 0.97–1.04；稳态 max/median 1.19；交叉窗 max/min 1.23） |
| 交叉点 X（约 904 质量） | 起笔阶段预画 904；回程 0 | 起笔预画 99（NE 臂 stub）；回程 733–800 ms 连续 5 帧写出 805（10/192/409/193/2；主要四帧） |
| 无穷每帧曲线 | 恒定 394.5（线性） | 单峰平滑：1→…→597.9@733.3→…→3.4@1250（smoothstep，峰值 1.5×） |
| 起笔 / 收笔 | 200 ms 36.5 起；1250–1283 ms 收 | 216.7 ms 1 质量起（渐入）；1183:106→1233:12→1250:3.4 |
| 最快处淡入 | 32.4 ms ≈ 1.94 帧@60 | 28.8 ms ≈ 1.73 帧@60 / 3.46 帧@120 |
| 120 fps 峰值 / 多团块 | 197.3 / 3 帧多团块 | 299.0@733.3 / 0 |
| 全片每帧峰值 | 520.8@1233.3（无穷末+词起笔重叠） | 597.9@733.3（无穷单峰；全片仍无零帧、无停顿） |
| 其他层峰值 | 词 252.9 / 划线 181.8 / 手记 93.2 | 不变 |
| 时间轴 | 30+280 / 190+1080 / 1180+850 / 1910+310 / 2230 | 不变 |

- **预览与校验**：新增 `preview/splash-crossing-60fps-old-vs-new.png`（1.6.2 vs 1.6.3 交叉点/右环右下 60 fps 相邻帧，标出每帧新墨迹、团块数与交叉点 X 质量）；`preview/` 的 `splash.gif`、`splash-storyboard.png`、`splash-infinity-storyboard.png` 已按 1.6.3 重新生成；`tools/render_preview.py`、`tools/pacing_report.py`、`tools/verify_splash_pacing.py`、`tools/verify_infinity_order.py` 已同步（per-layer 曲线、新顺序图、0.040 柔边）；`tools/pacing_report.py` 的旧基线改为 1.6.2（tag），1.6.1 对照用 `--ref 1.6.1`。

## 1.6.2 的变化

### 开屏：无穷符号左环顶部不再“卡顿 / 突然出现”，整段书写更匀速

- **现象**：无穷符号画到左环顶部（含交叉点）时，看起来顿一下，然后一块墨迹突然出现；逐帧看是该处格点/柔边太粗，视觉上成了“突然出现”。
- **根因（1.6.0 起）**：
  1. **顺序图按弧长而不是按墨迹面积排序**。起笔圆头把约 4.6% 的墨迹质量（1142；order=0）压进同一格，60fps 下头两帧就甩出整块圆头；过交叉点时约 4% 弧长（34 px）几乎没有新墨迹，旧版 60fps 在 633–650 ms 两帧新墨迹从 786 掉到 339/137；收笔最后约 5% 弧长只出约 150 px，1000–1090 ms 基本没有新墨迹。
  2. **smoothstep 缓动**（手记、无穷、划线；手写词本来就是线性）：速度中段 1.5×、两端慢；无穷符号 900 ms 的中段峰值正好落在左环顶部（约 657–790 ms），60fps 每帧新墨迹质量从均值约 480–496（按活跃帧口径）冲到 786.4（不同帧相位峰值 775.0–786.4）。
  3. **柔边太窄**：`INFINITY_REVEAL_FEATHER=0.010`（弧长单位，约 8.5 px），而 60fps 下每帧前沿推进约 22 px；每帧跨过整个柔边，实际是硬切。左环顶部因此每帧 640–710 px 墨迹成块出现。
  4. 手记、无穷、划线都用 smoothstep（手写词本来就是线性进度）；划线 2066.7 ms 收完后到 `INTRO_MS=2150` 有约 83 ms 无新墨迹（其中 2083–2150 ms 共 5 帧全片零新墨迹）。
- **修复**：
  - **顺序图按墨迹面积均匀重参数化**：`tools/make_infinity_order.py` 先保留未截断的原始到达弧长（起笔圆头 raw<0，从交叉点中心径向绽开，占墨迹质量 4.61%），再按 alpha 加权累计墨迹面积给像素排序：`order = 累计墨迹面积比例`（0..1）。交叉点两次经过、收笔回到起点只消耗已揭示的面积，不再产生停顿或死尾；起笔圆头不再整块出现。仍是 16 位 R 高字节 + G 低字节、B=0、A=255 的 opaque PNG；100 个 1% order 分箱各 247.1–248.9 质量（max/mean 1.003）；最终帧仍逐像素等于原图。
  - **柔边末端安全映射**：`alpha = clamp((p - (1 - F) * order) / F)`（F=0.030）。原来的 `(p - order) / F` 在 p→1 时最后一条柔边带还没淡完，`p>=1` 直接画原图会让最后一帧突然补上 387–755 质量（60fps，随帧相位；max/mean 1.03–1.98），120fps 下 max/mean 达 2.01–2.95；乘 `(1-F)` 后最后一条带恰好在 p=1 淡完，末帧与 mask 一致，最后 3 帧平滑减速（60fps 最大帧恒为 394.5，max/mean 1.034–1.050；120fps 最大帧恒为 197.3，max/mean 1.034–1.042）。`SplashView` 的 ColorMatrix 同步为 R 系数 `-(1-F)/F`、G 系数 `-(1-F)/(256F)`、bias `255*p/F`。
  - **手记、无穷、划线改线性进度并重新定时**（去掉 smoothstep；手写词本来就是线性，只重新定时）：手记 30–310 ms、无穷 190–1270 ms、手写词 1180–2030 ms、划线 1910–2220 ms，层间保留 120/90/120 ms 重叠，`INTRO_MS=2230`；划线结束 10 ms 后开始淡出，无死尾。`WORD_PARTS` 权重保留（约等于笔画路径长度；试过按墨迹面积重配，词逐帧峰值反而从 253 升到 261/317，所以不改）。
  - **柔边加宽**：`INFINITY_REVEAL_FEATHER` 0.010→0.030（面积单位）：60fps 下淡入约 2 帧（约 32 ms），沿路径约 25–26 px；左环顶部每帧推进约 11–14 px（旧约 17–23 px，随统计区域），柔边淡入约 2 帧（旧约 0.35 帧），每帧新增墨迹稳定在约 394.5 质量（旧 584–676）。
  - 手记、划线同步改为线性进度，手写词只重新定时；整段 60fps 每帧新墨迹峰值从 786.4 降到 520.8（出现在 1233 ms 无穷收尾与手写词起笔的重叠处）；50 ms 后没有任何一帧零新墨迹，也没有连续停顿。
- **逐帧数据（60fps，alpha 加权新墨迹质量，真渲染：`p>=1` 画完整层）**：

| 指标 | 1.6.1 | 1.6.2 |
| --- | --- | --- |
| 无穷符号每帧新墨迹 | 均值约 480–496（按活跃帧口径）；峰值 786.4@616.7 ms；650 ms 谷 137.1 | 稳态 394.5（活跃 66 帧，其中稳态 60 帧；max/mean 1.05；多相位 1.034–1.050）；首 3 帧 36.5/223.2/382.5；末 3 帧 338.4/142.1/4.1 |
| 左环顶部（截图橙圈 ROI，含交叉点） | 616.7–816.7 ms，13 帧，每帧 6–676，650 ms 谷 133 | 750–1066.7 ms，20 帧，均值 253、峰值 394.5；弧顶段 850.0–950.0 ms 连续 7 帧恒 394.5，无谷无峰 |
| 交叉点停顿 / 收笔死尾 | 633–650 ms 两帧 339/137；1000–1090 ms 无新墨迹 | 无；收口最大单帧 237 |
| 手写词峰值 | 332.0@1333.3 ms（m 收笔；1.6.1 的 drawWord 本来就是线性） | 252.9@2033.3 ms（最后一个 s 收笔） |
| 划线峰值 | 261.3@1950 ms | 181.8@2116.7 ms |
| 手记峰值 | 138.4@166.7 ms | 93.2@166.7 ms |
| 全片每帧新墨迹峰值 | 786.4@616.7 ms | 520.8@1233.3 ms（无穷与词重叠） |
| 全片零新墨迹帧 | 2083.3–2150 ms（5 帧，约 67 ms 死尾） | 50 ms 后无；全片末帧 2233.3 ms 仍有 22.3 质量（无穷末帧 1283.3 ms 为 4.1） |
| 总时长 / 淡出 | 2150 ms / 420 ms | 2230 ms / 420 ms |

- **预览与校验**：`tools/make_infinity_order.py` 重新生成顺序图；新增 `tools/verify_infinity_order.py`（顺序图契约 + 60/120 fps 逐帧节奏，plain 与 shifted 两种映射对照）和 `tools/verify_splash_pacing.py`（独立读 `SplashView.java` 常量、顺序图、四层 PNG 和 `render_preview.py` 的逐帧/多相位/一致性校验；`--ref 1.6.1 --label old` 可复现 1.6.1 基线）。`tools/render_preview.py` 与 `SplashView` 使用同一组时间轴、线性进度、顺序图与末端安全映射，`preview/` 已重新生成（`splash.gif` 改为 30 ms 一帧，另有 storyboard、无穷特写、左环顶部 60fps 新旧分镜 `splash-left-loop-top-60fps-old-vs-new.png`）；`tools/pacing_report.py --write` 可复跑本文数据并输出 `scratch/pacing/` 报告（1.6.2 发布时 `pacing_report.py` 的旧基线是 1.6.1；1.6.3 起旧基线改为 1.6.2 tag，1.6.1 的数据可用 `git show 1.6.1:...` 复现）。

## 1.6.1 的变化

### 侧边菜单：去掉低不透明度下内缩的“框”

- **现象**：背景不透明度低于 100%（尤其 0%）时，侧栏四周出现一圈内缩的暗边/阴影，看起来像磨砂只盖了中间一块、外面还有一个框；调到 100% 时框消失。
- **根因（1.3.0 引入）**：1.3.0 为了让模糊层在滑动时留在原地，把 `drawer_backdrop` 从 `drawer_container` 里移到它后面的兄弟层；容器上却仍保留了 `elevation="18dp"` 和 `outlineProvider="bounds"`，且容器没有背景。`drawer_tint` 在不透明度低于 100% 时是透明的，Android 为这个带 elevation 的透明容器绘制的阴影就从容器内部透出来，形成内缩暗框；100% 时整块蒙层不透明，把阴影盖住，所以只在低不透明度出现。这与高斯模糊半径、降采样尺寸和网页内容都无关。
- **修复**：`res/layout/activity_main.xml` 中去掉 `drawer_container` 的 `elevation` 和 `outlineProvider`（容器在 `drawerLayer` 中本就排在 backdrop / scrim 之后，绘制顺序不依赖 elevation；也没有地方用 outline 裁剪）。不保留外投影；以后如要投影，只能放在不透明背景的独立层上。
- **验证**：真机安装测试包 `1.6.0-fix-debug`（versionCode 9）后确认 0% 不透明度下不再有框；正式 1.6.1 从相同修复源码重建。详细踩坑记录见下方「踩坑记录」和 `AGENTS.md`。

## 1.6.0 的变化

### 开屏：修复无穷符号在真机上瞬间弹出、不随笔画出现

- **根因（1.5.0 回归）**：`SplashView` 用 `ColorMatrix` 把顺序图的 R 通道转成透明度，但 Android 的 `ColorMatrix` 按 0–255 通道单位计算，偏置列也以 255 为满值（原生层只把偏置列除以 255）。1.5.0 的 alpha 行写成 `[-1/feather, 0, 0, 0, progress/feather]`，真机上变成 `A' = clamp(71.43 × (progress − R))`；除了 R=0 的起笔点，全部墨迹在 progress 到达 1 之前都是透明的，于是无穷符号先只剩起笔处一个淡灰点，约 1.09 秒时整枚「啪」地弹出。预览脚本在 0–1 归一化域计算，所以看起来正常；1.4.0 的渐变遮罩没有用 `ColorMatrix`，所以也没有这个问题。
- **修复**：alpha 行改为 `[-1/feather, R+G 时的 -1/(256×feather), 0, 0, 255×progress/feather]`，等价于 `A = clamp((progress − order)/feather)`；顺序图改为 **R=高字节、G=低字节的 16 位顺序**（`order = (R + G/256)/255`），8 位旧图也能自动识别。
- **新的单笔路径与顺序图**：从交叉点落笔（圆头笔触，约 17 px），先完整画右环回到交叉点，再完整画左环回到交叉点收笔；两笔在交叉点汇合，起收笔的闭合藏在交叉点里，不再有右环顶部最后才补上的缺口。顺序值是圆头笔刷沿整条中心线首次覆盖每个墨迹像素的弧长位置（对所有中心线采样取最早到达）；中心线按墨迹中轴重新测量、交叉点按两股笔画中心线求交后重建；旧的交叉点缺口和斜向锯齿不再出现。顺序图只决定「何时显示」，每一帧仍只显示原 logo 的墨迹，最终帧与原图逐像素一致。
- **柔和前沿**：`INFINITY_REVEAL_FEATHER` 从 0.014 改为 0.010，配合 16 位顺序，前沿不再出现 8 位量化造成的阶梯/光晕。
- **动画时钟改为从第一帧真正绘制开始**：`onCreate` 只请求播放；播放头在第一帧可见的 `onDraw` 时才启动，窗口不可见或 Activity 暂停时暂停、回来继续。Splash 淡出和首次启动的隐私弹窗都改为等真实播放头走完 2150 ms 再触发，不再用 wall-clock `postDelayed`，所以冷启动首帧被 WebView 初始化拖慢时也不会把整段动画跳过。12 秒兜底、关闭「开屏动画」、首次启动隐私协议流程保持不变。
- 预览 `tools/render_preview.py` 同步改为 R+G 16 位 + feather 0.010，`preview/` 已重新生成，与真机使用同一组素材、时间轴和公式。
- 1.5.0 的悬浮按钮「默认显示 / 默认隐藏 / 持续显示」改动保留。

## 1.5.0 的变化（历史）

> 1.6.0 已修复这里顺序图实现的 ColorMatrix 单位问题，并把起笔位置改为交叉点、顺序图改为 16 位 R+G；以下保留 1.5.0 当时的记录。

### 开屏：无穷符号真正一笔写出来

- **无穷符号改为单笔顺序揭示**：从右上环顶部起笔，沿一条连续的“8”字中心线绕右环、穿过交叉点、绕左环、再穿过交叉点回到起点闭合。每个墨迹像素都按圆头笔刷沿这条线首次到达它的时刻排序；笔尖经过哪里，墨迹就沿着哪里出现，不再先揭右环、再揭左环。
- **交叉点在第一次经过时画完**：交叉处同时属于两股笔画，第一次经过时就把交叉区域补全，避免中间出现方块缺口；第二股笔画只负责它自己剩下的部分。起笔/收笔处用圆头，最后回到起点闭合。
- 仍然只显示原 logo 的像素：新增 `res/drawable-nodpi/splash_infinity_order.png`（R 通道存 0–255 的揭示顺序），`SplashView` 用 `DST_IN` + `ColorMatrix` 把顺序转成柔和的前沿，不重画、不描边。
- 新增 `tools/make_infinity_order.py`：中心线的 8 段三次贝塞尔控制点来自对原图中轴的测量，脚本再沿中心线测量两侧笔画宽度并生成顺序图。中心线、笔刷宽度只用于排序，**不参与绘制**。
- 移除 1.4.0 的左右环 PNG 及 `tools/make_infinity_lobes.py`；1.4.0 的双环方向遮罩不再使用。
- 预览新增 `preview/splash-infinity-storyboard.png`，专门展示无穷符号从起笔到闭合的过程。

### 悬浮按钮

- **显示方式改为三选一**：`默认显示`（进入时显示，向下滑动隐藏，向上滑动再出现）、`默认隐藏`（进入时隐藏，向上滑动出现，向下滑动再隐藏）、`持续显示`（始终显示）。
- 默认值改为 **`默认显示`**：打开 App 进入页面后悬浮按钮是显示的，向下翻动页面后隐藏，再向上翻动会出现。
- 修复进入后按钮一直不显示的问题：按钮初始为 `GONE`，在尚未完成首次测量时调用显示逻辑会因宽高为 0 直接放弃，之后也没有再次触发。现在会先设为可见并等待首次布局完成，再按吸附位置滑入/淡入。
- 滚动隐藏不再只对贴边停靠状态生效；拖到屏幕中间的自由位置同样遵循所选显示方式。
- 旧版的「向下滑动时自动隐藏」开关自动迁移：开 → `默认显示`，关 → `持续显示`。设置页的悬浮按钮选项会即时生效，无需重启。
- 抽屉打开期间仍然临时隐藏悬浮按钮，关闭后恢复。

## 1.4.0 的变化（历史）

> 1.5.0 已用单笔顺序图替换这里的双环方向遮罩，并移除了 `splash_infinity_left.png` / `splash_infinity_right.png` 与 `tools/make_infinity_lobes.py`。

- **无穷符号改成两段图层 + 方向遮罩**：把原图按左右两个环拆成两个像素级精确的透明图层（`splash_infinity_right.png` / `splash_infinity_left.png`，合起来与原图逐像素一致）。动画先揭开右环、再揭开左环；每层用一张从环外上方指向交叉点的柔和方向遮罩依次擦除。这样每一帧都只是原 logo 的像素，没有重画的曲线、没有提前露出的墨迹、也没有缺口。
- 这种“遮罩带着方向逐步露出”的动画叫**遮罩擦除 / 划像（wipe）**；两个环按顺序擦除，视觉上就是无穷符号一笔一笔被写出来。交叉点是原 logo 的一部分，现在由两个环各自的收尾自然闭合，不会再像额外多出来的一小笔。
- 新增 `tools/make_infinity_lobes.py`，按笔画中心线把原图像素归到左右环；中心线只用于给像素分类，**不参与绘制**，运行时没有任何曲线路径。
- 撤销 1.3.1 的整幅横向遮罩；1.3.0 的“中心线一笔画”也已完全移除。

## 1.3.1 的变化（历史）

> 1.4.0 已把整幅横向遮罩改为两个环层的顺序方向遮罩，见上。

- **开屏不再描任何曲线**。无穷符号图层改回原始位图，用从左到右的柔和遮罩直接展开；`SplashView` 里的中心线、`Path`、`PathMeasure`、粗笔刷描边全部删除。每一帧都只是从最终 logo 的像素里选出一列/一段来显示，因此不会再出现缺口、提前冒出的交叉点小笔触，也不会在白边/缺口处“补画”到原图里没有的形状。
- 十字交叉是原 logo 本身的一部分；现在它只会随着整幅图案的横向展开自然出现，不会再像额外多出来的一小笔。
- 其余图层（顶部手记、手写单词、下方划线）保持原来的遮罩顺序；四个图层的最终合成结果与 `limitless_512.png` 逐像素一致。

## 1.3.0 的变化（历史）

> 1.3.1 已撤销其中“无穷符号中心线一笔画”的实现，见上。以下保留 1.3.0 当时的记录。

### 开屏动画

- 无穷符号改为真正的一笔连续绘制：**从右环顶部起笔**，绕右环经过交叉点，再绕左环回到交叉点，最后回到起点闭合右环。起笔不再落在交叉点，因此圆形笔尖不会在第一帧先冒出一个交叉点，交叉点是画笔行走到中间时才画出来的。
- 遮罩笔径从 88 px 缩小到 44 px，接近原图约 30–38 px 的笔画宽度；之前过粗的遮罩会在笔尖还没走到时提前扫到相邻笔画。
- 设置里新增「开屏动画」开关（默认开）。关闭后冷启动不显示 Splash，直接进入网页；首次启动仍会先弹出隐私协议。按要求没有在开屏上添加跳过按钮。
- `tools/render_preview.py` 和 `preview/` 里的开屏 GIF / 分镜 / 完成帧已按新路径重新生成。

### 侧边菜单磨砂

- Android 12+ 之前使用的 `pageLayer` 实时 `RenderEffect` 会在网页白色卡片边缘留下清晰的亮度分界，看起来像磨砂区域比抽屉小一圈、带着一条若隐若现的内边框。
- 1.3.0 在所有 Android 版本都改为：打开抽屉前先截取页面快照，用既有的降采样 box blur 模糊，再把模糊结果**裁剪到抽屉面板的精确宽度**并叠上颜色蒙层。磨砂区域现在和整个抽屉严格同尺寸，网页卡片自身也被真正模糊掉。
- 代价是抽屉打开期间页面的滚动/动画不会实时刷新进玻璃；关闭抽屉后页面照常。这个取舍换来了跨版本一致的外观，并消除了内边框。

## 1.2.0 的变化（历史）

> 1.3.0 已经替换了 1.2.0 的开屏起笔位置和磨砂实现，以下保留当时的改动记录。

### 开屏动画

- 继续使用网站原版 `limitless_512.png` 作为图标和字标依据，开屏拆成顶部手记、无穷符号、手写 `limitless`、下方划线 4 个透明图层；最终画面与网站图标一致，墨色 `#1E1E1E`、纸色 `#EFEFEF`。
- **无穷符号改为真正的一笔连续绘制**：从交叉中心起笔，沿右环绕一圈回到交叉点，再沿左环绕一圈回到交叉点。遮罩现在是一条 `Path`、一个 `PathMeasure`、一个笔尖，和旧版从交叉点同时向左右两个环刷出不同。
- 之后手写 `limitless` 按部件顺序写出，最后下方划线从左到右收笔；整段约 2.15 秒。
- 动画结束后保持静态完整 logo 直到页面加载完成；12 秒兜底仍然保留。
- `tools/render_preview.py` 和 `preview/` 已按单笔路径重新生成。

### 侧边菜单

- 侧栏仍然是左侧原生抽屉，菜单项保持 7 项：首页 / 刷新 / 分享此页 / 复制链接 / 在浏览器中打开 / 关于 / 退出。
- **不再支持设置侧栏背景图片**；背景图片预览、系统选图、导入/缩放/旋转图片的代码和设置项都已移除。升级后旧版本留下的 `menu_background.jpg` 会自动清理。
- 侧栏改为动态透明磨砂玻璃：
  - **Android 12+**：给整个页面层 `page_layer` 加 `RenderEffect` 实时高斯模糊。抽屉滑入时只有颜色蒙层、logo 和菜单内容在移动，背后的模糊页面固定在屏幕坐标并持续显示实时内容。
  - **Android 8–11**：仍然使用降采样 box blur 作为后备；但快照固定为全屏背景层，不再放进抽屉容器里跟着面板一起移动。旧系统没有 `RenderEffect`，所以这一路的快照在抽屉打开期间不会随页面动画刷新。
  - 侧栏颜色、不透明度、磨砂强度（高斯模糊，0–30 dp）和菜单宽度仍可设置；不透明度为 100% 或磨砂强度为 0 时不会启动模糊。
  - 抽屉背景较深时，文字、图标和 logo 自动切换浅色。
- 动态模糊是整页一起模糊，抽屉外区域会再叠一层遮罩；这样模糊始终贴着页面，不会看起来像一张贴在抽屉上的图片。

### 悬浮球

- 可拖到 App 内任意位置；松手时靠近左右边缘（30 dp 内）吸附停靠，否则原地停留并记住自由位置。
- 默认停靠在右侧约 30% 高度；停靠边和自由位置保存在 `SharedPreferences`。
- 侧边菜单打开、页面关闭时自动让出位置。
- 停靠左右边缘后，可开启向下滚动自动隐藏；页面向下滚动时滑出/淡出，向上滚动时重新出现。
- **图标从三条横线改为向下三角形 `∇`**，使用手绘风格描边，不再使用汉堡菜单图标。

### 设置页面

从抽屉右上角齿轮进入，所有改动即时保存，回到主界面自动生效：

| 设置 | 默认值 | 说明 |
| --- | --- | --- |
| 背景颜色 | `#EFEFEF` | 6 个预设色块 + `#RRGGBB` 输入 |
| 背景不透明度 | 82% | 0–100%，决定颜色蒙层的 alpha |
| 磨砂强度 | 16 dp | 0–30 dp；0 关闭高斯模糊；数值越高磨砂越强 |
| 菜单宽度 | 82% | 60–90%；大屏上限 400 dp |
| 悬浮按钮显示方式 | 默认显示 | 默认显示：进入时显示，向下滑动隐藏；默认隐藏：进入时隐藏，向上滑动出现；持续显示：始终显示 |
| 开屏动画 | 开 | 关闭后启动直接进入网页（或隐私提示），不播放开屏动画 |
| 触感反馈 | 开启 | 线性马达触感开关；系统原生反馈由系统调校，震动强度可选 轻柔 / 标准 / 强劲（作用于自定义触感与回退） |
| 恢复默认外观 | — | 重置颜色/不透明度/磨砂强度/宽度，不动隐私同意状态、悬浮按钮显示方式、开屏动画和触感反馈 |
| 隐私协议 / 关于 | — | 在应用内打开隐私协议页面 / 关于对话框 |

设置页代码在 `SettingsActivity.java`，持久层在 `AppSettings.java`。不再有背景图片设置。

### 应用内隐私协议页

- 首次启动弹出的隐私对话框里，「查看完整《隐私协议》」现在在 App 内打开新的 **`PrivacyActivity`**，不再跳系统浏览器。
- 设置页里的「隐私协议」同样进入这个应用内页面。
- 页面使用原生 WebView 加载 `https://limitless.net.cn/?p=37`，带返回、加载进度和失败重试；返回后仍回到原来的隐私对话框，只有点击「同意并继续」才会记录同意并加载网页。
- 隐私页内的本站链接继续在页面内打开，站外链接仍交给系统浏览器。
- 首次启动流程、同意状态保存、不同意即退出等行为不变。

### App 图标

- 启动器图标只保留无穷大符号，不再包含顶部手记、手写字母和下方划线。
- 旧版图标：纸色底 + 居中的无穷符号。
- 自适应图标：前景只画无穷符号（宽度约 58 dp，位于自适应图标安全区内），背景使用纸色 `#EFEFEF`；没有额外文字或装饰。
- 图标素材源在 `assets-src/icon-infinity-512.png`，可用 `python3 tools/make_app_icon.py` 从 `res/drawable-nodpi/logo_infinity.png` 重新生成。

## 链接与其它行为

- `limitless.net.cn` 及其子域在主 WebView 中打开，站外链接交给系统浏览器；`target="_blank"`、`window.open()` 同样处理（`onCreateWindow`）。
- 站内 `http://` 自动升级为 `https://`。
- 错误页（断网/超时/SSL 错误）带重试按钮。
- 返回键按网页历史后退；没有历史时双击退出。
- 横向滑动默认左滑前进、右滑后退；无后退历史时右滑打开抽屉。也可在设置 → 滑动操作里改为右滑直接打开抽屉。手势模式只影响 WebView 上的横滑，悬浮按钮打开菜单不受影响。
- 文件上传使用系统文件选择器；下载链接转交系统浏览器。
- 禁止明文 HTTP 和混合内容，关闭系统自动深色反色；`allowBackup=false`。
- 关闭 WebView 过滚动；纵向滚动方向由 `ScrollAwareWebView` 上报。
- 隐私协议入口在应用内；不再存在「隐私协议打开系统浏览器」的路径。

## 安装

把 `dist/Limitless-1.9.1.apk` 发到手机并打开安装（允许「安装未知应用」），或：

```sh
adb install -r dist/Limitless-1.9.1.apk
```

1.4.0 / 1.5.0 / 1.6.0 / 1.6.1 / 1.6.2 / 1.6.3 / 1.6.4 / 1.6.5 / 1.6.6 / 1.7.0 / 1.7.1 / 1.7.2 / 1.7.3 / 1.8.0 / 1.8.1 / 1.8.2 / 1.9.0 升级到 1.9.1 使用同一把签名密钥，可直接覆盖安装；旧的 1.6.0 调试包（versionCode 8）和 `1.6.0-fix-debug` 测试包（versionCode 9）也能直接覆盖。旧 APK 仍留在 `dist/` 里。若自己用另一把密钥重新签名，需要先卸载旧版。

## 签名（LAPPCERT 证书）

Android 侧载只要求 APK 有签名，不要求公共 CA 信任；同一包名的后续升级必须使用同一把私钥。

当前签名证书（LAPPCERT）：

```text
主题：CN=app.limitless.net.cn（O=limitless, L=Chengdu, ST=Sichuan, C=CN）
签发者：LCA limitless Global Root CA 4（O=Limitless Co. Ltd.）
公钥：RSA 2048
有效期：2026-12-19 08:52 UTC 至 2046-12-14 08:52 UTC（7300 天，即 20×365 天）
SHA-256：892d6ac9164e7692be0d78b77efaf90f3a7946888bfe09c9fdca2284cf0eea9d
```

签名材料在 `signing/`（已 gitignore，不随仓库发布）：

```text
signing/lapp-cert/lapp.pfx   # 当前使用的 PKCS#12，别名 1，空密码
signing/lapp-cert/keystore-password.txt  # 空密码文件（build.sh 默认读取）
signing/lapp-cert/lapp.crt   # 证书（PEM）
signing/lapp-cert/lapp.key   # 未加密私钥（PEM）
signing/lapp-cert/lapp.pem   # 证书 + 未加密私钥
signing/lapp-cert_1.7z       # 加密压缩包原件
```

2.1.0 及以前版本使用旧的自签密钥（证书 SHA-256 `9a133ce0ce822b0c5b799d0f4a01707057db8c5d22c0c23e216dbef5cd83c8ad`），不能直接覆盖升级到换用 LAPPCERT 后的新版本，需先卸载旧版（会清除应用数据）。

签名方案：APK Signature Scheme v2 + v3（minSdk 26 不需要 v1）。

### 使用你自己的自签证书

提供 `.p12` / `.jks` 加别名、KeyStore 密码、私钥密码（或 PEM 私钥 + 证书链），放在工作区后运行：

```sh
KEYSTORE=/path/to/your.p12 \
KS_TYPE=PKCS12 \
KS_ALIAS=your_alias \
KS_PASS_FILE=/path/to/store-password.txt \
KEY_PASS_FILE=/path/to/key-password.txt \
./build.sh
```

密码放在单独文件里，不要直接发在聊天里。

## 构建

不用 Gradle/Gradle Plugin。`build.sh` 的流程：

```text
aapt2 compile -> aapt2 link -> javac -> d8 -> zip -> zipalign -> apksigner
```

环境：

- JDK 17+；`javac`、`jar`、`java`、`keytool`
- `aapt2` 2.19、`zipalign`、`apksigner`、`zip`
- `sdk/android-35/android.jar`：Java 编译与 D8
- `sdk/build-tools/lib/d8.jar`：D8 8.6.2
- `/usr/lib/android-sdk/platforms/android-23/android.jar`：资源链接

> Debian 的 aapt2 2.19 无法解析 Android 35 平台 jar 的 `resources.arsc`，所以 `aapt2 link` 使用 API 23 平台 jar 提供资源属性表；Java 编译仍针对 API 35。当前 XML 没有使用 API 23 之后的平台属性（`clipToOutline` 等在代码里设置），`drawable-*-dpi/ic_launcher_foreground.png` 与 `mipmap-anydpi-v26` 自适应图标按原样打包。

```sh
./build.sh
# 输出 dist/Limitless-1.9.1.apk（版本号从 version.properties 读取）
```

可自定义环境变量：

```text
ANDROID_JAR          Android 35 的 android.jar（编译 + D8）
COMPILE_PLATFORM_JAR aapt2 link 用的平台 android.jar
D8_JAR               d8.jar
KEYSTORE             签名密钥库
KS_TYPE              PKCS12 或 JKS
KS_ALIAS             密钥别名
KS_PASS_FILE         KeyStore 密码文件
KEY_PASS_FILE        私钥密码文件（省略则与 KeyStore 密码相同）
```

### 构建工具恢复

本项目不使用 Gradle，`build.sh` 也不会自动下载依赖：缺少必需工具时在调用处报错退出；缺少下列任一 jar 时，脚本会在构建开始前打印 `missing: <路径>` 并以状态 1 退出。

- 工具：JDK 17+（`javac` / `java` / `jar`：编译 Java、运行 D8、打包）、`aapt2`（资源编译与链接）、`zip`（把 dex 写入 APK）、`zipalign`（APK 对齐）、`apksigner`（签名与校验）
- jar：`sdk/android-35/android.jar`（API 35 平台 jar，供 `javac` 与 D8 使用）、`sdk/build-tools/lib/d8.jar`（D8 8.6.2）、`/usr/lib/android-sdk/platforms/android-23/android.jar`（供 `aapt2 link` 使用）

Ubuntu/Debian 可先安装系统包（`aapt` 提供 `aapt2`，`libandroid-23-java` 提供 API 23 的 jar；若所用发行版仓库已移除后者，需自行提供该 jar）：

```sh
sudo apt install openjdk-17-jdk-headless aapt zip zipalign apksigner libandroid-23-java
```

Android SDK 的两个 jar 可通过 Android Studio 的 SDK Manager 或 `sdkmanager` 安装 `platforms;android-35` 和包含 D8 8.6.2 的 `build-tools` 后复制到项目对应路径。`sdk/` 已被 `.gitignore` 忽略，也可用 `ANDROID_JAR`、`COMPILE_PLATFORM_JAR`、`D8_JAR` 覆盖默认路径。工具版本与 jar 的 SHA-256 清单见 `sdk/README.md`，更换工具或 jar 时须由改动人同步更新。

## 源码结构

```text
AndroidManifest.xml
version.properties           版本号唯一真相源（VERSION_CODE / VERSION_NAME）
LICENSE                      GNU GPLv3 原文（与 res/raw/gpl3.txt 字节一致）
build.sh
AGENTS.md                  维护红线与踩坑记录（改布局 / 排查叠层问题前先读）
src/cn/net/limitless/
  MainActivity.java        WebView、侧边抽屉、悬浮按钮交互、隐私协议弹窗、快照磨砂玻璃、横滑归属判断与进度提示叠层；全面屏/系统栏 insets
  PageInsetScript.java     注入网页四边 padding 与 scroll-padding 的 JS 生成器
  SettingsActivity.java    设置页（颜色/不透明度/磨砂强度/宽度/手势模式/悬浮按钮显示方式/开屏动画/触感反馈）
  AppSettings.java         SharedPreferences、颜色读写、旧版设置迁移、旧背景图片清理
  AppInfo.java             从已安装 APK 的 manifest 读取版本号
  AboutDialog.java         关于对话框、GPLv3/组件列表/复制官网链接
  PrivacyActivity.java     应用内隐私协议 WebView 页面
  FloatingBallView.java    可拖动吸附悬浮按钮 + 默认显示/默认隐藏/持续显示
  ScrollAwareWebView.java  上报纵向滚动方向和位移；识别单指横滑、上报 0..1 进度并交给 Activity 决定动作
  SplashView.java          原图四图层 + 面积均匀 16 位单笔顺序图的开屏书写动画（无穷符号已提速 2×，600 ms）+ 加载态 ∞ 旋转 + 随播放头的触感击拍
  Haptics.java             统一触感引擎（系统原生 HapticFeedbackConstants 优先 / 原语组合逐项回退 / 原生手势兜底 / 预定义效果 / 波形；能力缓存与主线程派发）
  WebHaptics.java          网页链接/按钮点击的 @JavascriptInterface 桥与捕获阶段 click 注入脚本（45 ms 限频）
  MenuTintView.java        侧栏颜色/透明度蒙层（不再承载背景图片）
  BackdropView.java        裁剪到抽屉的固定模糊快照
  BlurUtils.java           降采样 box blur（磨砂快照）

res/
  drawable/                手绘风菜单图标、按钮、卡片、悬浮按钮矢量、∇ 图标
  drawable-*-dpi/          自适应图标前景（只有无穷符号）
  drawable-nodpi/          网站品牌 PNG 拆分图层 + 无穷符号 16 位面积均匀揭示顺序图
  layout/                  activity_main / activity_settings / activity_privacy / 菜单行 / 隐私弹窗
  mipmap-anydpi-v26/       自适应图标
  mipmap-*dpi/             仅含无穷符号的启动器图标
  raw/gpl3.txt             应用内嵌的 GPLv3 纯文本
  values/                  颜色（#EFEFEF / #1E1E1E）、文案、样式

assets-src/
  icon-512.png             网站原版 512 图标（含手记、手写字、划线）
  icon-infinity-512.png    纯无穷符号图标源预览
  icons/*.svg              手绘菜单图标 SVG 源文件（ic_menu.svg 为 ∇）
  logo-title.png           网站页头 logo 原图
  icons/icons-preview.png  图标预览

tools/render_preview.py     开屏动画 / 加载态 ∞ 旋转预览渲染脚本（设计预览，不参与构建）
tools/make_infinity_order.py 沿单笔中心线测量并按墨迹面积生成无穷符号的 16 位揭示顺序图（R 高字节 + G 低字节）
tools/verify_infinity_order.py 校验顺序图契约与逐帧节奏（60/120 fps，plain vs shifted 映射）
tools/verify_splash_pacing.py 独立校验开屏四层逐帧节奏、整段柔度/无热点、交叉点连续团块/推进、播放头步长上限与多相位稳定性；另校验串行加载流程与加载态 ∞ 旋转
tools/pacing_report.py     复跑旧基线 vs 当前基线逐帧数据、整段曲线、热点对照、掉帧模拟与相位
tools/verify_edge_to_edge.py 校验全面屏/insets/页面 padding/随滚动的白色 border 与顶部最高 z-index 遮罩层（静态 + javac/Node DOM mock 执行注入脚本）
tools/edge_inset_harness.js 验证脚本用的最小 DOM/WebView mock
tools/verify_common.py    回归校验共用版本读取与 APK 定位（读取 version.properties，不绑定发布版本号）
tools/verify_app_info.py       校验 version.properties 与 APK 版本/签名一致、设置页应用备案信息与关于对话框链接粗体
tools/verify_gesture_drawer.py       校验手势模式与视觉提示、菜单/设置文案、关于对话框、GPLv3 文件一致性与版本单一真相源
tools/verify_haptics.py       校验原生触感常量优先/逐原语回退/API 隔离、设置与触感接线、横滑进度刻度、开屏击拍模型与 WebHaptics 脚本（含 Node mock）
tools/make_app_icon.py      从无穷符号图层生成启动器图标
tools/render_icon_preview.py 生成手绘图标预览
tools/render_app_icon_preview.py 生成启动器图标的三联预览（方形/圆形/圆角）
preview/                    开屏 GIF（30 ms/帧）/ 分镜 / 无穷特写 / 完成帧 / 图标三联预览；drawer-preview.png 是菜单设计近似图（背景为示意网页）；splash-final/storyboard/infinity-storyboard/splash.gif 为当前预览；splash-loading-storyboard.png / splash-loading.gif 是加载态（溶解→∞ 居中旋转）分镜与一圈 GIF；其余带版本标签的图是历史对照证据（如 splash-lower-right-60fps-1.6.3-vs-1.6.4.png、splash-whole-stroke-60fps-1.6.2-1.6.3-1.6.4.png、splash-crossing-60fps-old-vs-new.png、splash-left-loop-top-60fps-old-vs-new.png、splash-infinity-old-vs-new.png）
signing/                    测试自签密钥
```

## 验证情况

### 1.9.1（本次）

- **原生触感与逐原语回退**：`python3 tools/verify_haptics.py` **67/67 PASS**；`python3 tools/verify_gesture_drawer.py` **46/46 PASS**；`python3 tools/verify_edge_to_edge.py` **74/74 PASS**；`python3 tools/verify_infinity_order.py` **57/57 PASS**；`python3 tools/verify_splash_pacing.py --label new --out-dir scratch/verify6` **84 项 PASS / 0 FAIL**。
- **构建**：`dist/Limitless-1.9.1.apk`（245 319 字节，sha256 `92de25e61a1a61fca246fe1cb951e21da8f528a86c2fb9e150fbbcc473ecd961`）；`aapt2 dump badging` 为 `cn.net.limitless`、versionCode 24 / versionName 1.9.1、minSdk 26、targetSdk 34、权限 `INTERNET` + `VIBRATE`；`zipalign -c 4`、`apksigner` v2/v3、证书 SHA-256 均通过；APK `classes.dex` 与 `build/dex/classes.dex` 一致（sha256 `a4ea71cb914c0f8bbb17efc4e95e5ae587f15fd347780a6c00e07cb54ff57ecf`）。
- **真机**：按用户要求，智能体未安装、未操控手机；`dist/Limitless-1.9.1.apk` 与 `Limitless-source-1.9.1.zip` 已复制到 `/sdcard/Download/DSH-Go/`，由用户自行覆盖安装验证手感。

### 1.9.0（历史记录）

- **线性马达触感**：`python3 tools/verify_haptics.py` **54/54 PASS**；`python3 tools/verify_gesture_drawer.py` **46/46 PASS**；`python3 tools/verify_edge_to_edge.py` **74/74 PASS**；`python3 tools/verify_infinity_order.py` **57/57 PASS**；`python3 tools/verify_splash_pacing.py --label new --out-dir scratch/verify6` **84 项 PASS / 0 FAIL**。
- **构建**：`dist/Limitless-1.9.0.apk`（241 223 字节，sha256 `7de3da0c90ae7aad969ea19b81c1eecf1fd02a7650f4d3994ebd125726a877be`）；`aapt2 dump badging` 为 `cn.net.limitless`、versionCode 23 / versionName 1.9.0、minSdk 26、targetSdk 34、权限 `INTERNET` + `VIBRATE`；`zipalign -c 4`、`apksigner` v2/v3、证书 SHA-256 均通过；APK `classes.dex` 与 `build/dex/classes.dex` 一致（sha256 `313136c2de0bce0d469667a6b40de5ea2d9913e725adb2a476b63edacc6cf803`）。
- **真机**：按用户要求，智能体未安装、未操控手机；`dist/Limitless-1.9.0.apk` 与 `Limitless-source-1.9.0.zip` 已复制到 `/sdcard/Download/DSH-Go/`，由用户自行覆盖安装验证。

### 1.8.2（历史记录）

- **松手触发与提示停留**：`python3 tools/verify_gesture_drawer.py` **46/46 PASS**；`python3 tools/verify_edge_to_edge.py` **74/74 PASS**；`python3 tools/verify_infinity_order.py` **57/57 PASS**；`python3 tools/verify_splash_pacing.py --label new --out-dir scratch/verify6` **84 项 PASS / 0 FAIL**。
- **构建**：`dist/Limitless-1.8.2.apk`（233 031 字节，sha256 `597c0d720751ec16dff13e5f596ebce2188f663a021db77a168e689c538cd2f3`）；`aapt2 dump badging` 为 `cn.net.limitless`、versionCode 22 / versionName 1.8.2、minSdk 26、targetSdk 34、仅 `INTERNET`；`zipalign -c 4`、`apksigner` v2/v3、证书 SHA-256 均通过；APK `classes.dex` 与 `build/dex/classes.dex` 一致（sha256 `b176ac6c…`）。
- **真机**：按用户要求，智能体未安装、未操控手机；`dist/Limitless-1.8.2.apk` 与 `Limitless-source-1.8.2.zip` 已复制到 `/sdcard/Download/DSH-Go/`，由用户自行覆盖安装验证。

### 1.8.1（历史记录）

- **横滑视觉提示**：`python3 tools/verify_gesture_drawer.py` **45/45 PASS**；`python3 tools/verify_edge_to_edge.py` **74/74 PASS**；`python3 tools/verify_infinity_order.py` **57/57 PASS**；`python3 tools/verify_splash_pacing.py --label new --out-dir scratch/verify6` **84 项 PASS / 0 FAIL**。
- **构建**：`dist/Limitless-1.8.1.apk`（233 031 字节，sha256 `0f02628acb85c960cc53dd8647967eabf778b0035deb33c6dd33381cf406d021`）；`aapt2 dump badging` 为 `cn.net.limitless`、versionCode 21 / versionName 1.8.1、minSdk 26、targetSdk 34、仅 `INTERNET`；`zipalign -c 4`、`apksigner` v2/v3、证书 SHA-256 均通过；APK `classes.dex` 与 `build/dex/classes.dex` 一致（sha256 `71e859f2…`）。
- **真机**：按用户要求，智能体未安装、未操控手机；`dist/Limitless-1.8.1.apk` 与 `Limitless-source-1.8.1.zip` 已复制到 `/sdcard/Download/DSH-Go/`，由用户自行覆盖安装验证。

### 1.8.0（历史记录）

- **新功能与单一真相源**：`python3 tools/verify_gesture_drawer.py` **40/40 PASS**。
- **既有验证回归**：`python3 tools/verify_edge_to_edge.py` **74/74 PASS**；`python3 tools/verify_infinity_order.py` **57/57 PASS**；`python3 tools/verify_splash_pacing.py --label new --out-dir scratch/verify6` **84 项 PASS / 0 FAIL**。
- **构建**：`dist/Limitless-1.8.0.apk`（228 859 字节，sha256 `0b77f2f35f30e8288da9db4404a47562ed37d450ad73b436af7bf5f4c4c2a692`）；`aapt2 dump badging` 为 `cn.net.limitless`、versionCode 20 / versionName 1.8.0、minSdk 26、targetSdk 34、仅 `INTERNET`；`zipalign -c 4`、`apksigner` v2/v3、证书 SHA-256 均通过；APK `classes.dex` 与 `build/dex/classes.dex` 一致（sha256 `6606fc27…`）。
- **真机**：按用户要求，智能体未安装、未操控手机；`dist/Limitless-1.8.0.apk` 与 `Limitless-source-1.8.0.zip` 已复制到 `/sdcard/Download/DSH-Go/`，由用户自行覆盖安装验证。

### 1.7.3（历史记录）

- **顶部白色遮罩层**：`python3 tools/verify_edge_to_edge.py` **74/74 PASS**；`verify_infinity_order.py` **57/57 PASS**；`verify_splash_pacing.py --label new --out-dir scratch/verify6` **84 项 PASS / 0 FAIL**。
- **构建**：`dist/Limitless-1.7.3.apk`（212 413 字节，sha256 `16595581b4e3e40ecc5b1ceea5df8abe9e28a0d3a8a4606326174c5ff0e9139c`）；`aapt2 dump badging` 为 `cn.net.limitless`、versionCode 19 / versionName 1.7.3、minSdk 26、targetSdk 34、仅 `INTERNET`；`zipalign -c 4`、`apksigner` v2/v3、证书 SHA-256 均通过；APK `classes.dex` 与 `build/dex/classes.dex` 一致。
- **真机**：按用户要求，智能体未安装、未操控手机；`dist/Limitless-1.7.3.apk` 已复制到 `/sdcard/Download/DSH-Go/`，由用户自行覆盖安装验证。

### 1.7.2（历史记录）

- **滚动白色 padding**：`python3 tools/verify_edge_to_edge.py` **63/63 PASS**；`verify_infinity_order.py` **57/57 PASS**；`verify_splash_pacing.py --label new --out-dir scratch/verify6` **84 项 PASS / 0 FAIL**。
- **构建**：`dist/Limitless-1.7.2.apk`（212 413 字节，sha256 `7044595fdb7159f338cec504e4f41db3926ec2a1683146736a041184f979da70`）；`aapt2 dump badging` 为 `cn.net.limitless`、versionCode 18 / versionName 1.7.2、minSdk 26、targetSdk 34、仅 `INTERNET`；`zipalign -c 4`、`apksigner` v2/v3、证书 SHA-256 均通过；APK `classes.dex` 与 `build/dex/classes.dex` 一致。
- **真机**：按用户要求，智能体未安装、未操控手机；`dist/Limitless-1.7.2.apk` 已复制到 `/sdcard/Download/DSH-Go/`，由用户自行覆盖安装验证。

### 1.7.1（历史记录）

- **白色覆盖层**：`python3 tools/verify_edge_to_edge.py` **62/62 PASS**（新增 cover 静态检查 + 原有 18 项动态 JS 注入断言）；`verify_infinity_order.py` **57/57 PASS**；`verify_splash_pacing.py --label new --out-dir scratch/verify6` **84 项 PASS / 0 FAIL**。
- **构建**：`dist/Limitless-1.7.1.apk`（212 413 字节，sha256 `28e839de7f23bc57d5834516b4c887d6ee0daad39116aecbe7f5efcdd776a83d`）；`aapt2 dump badging` 为 `cn.net.limitless`、versionCode 17 / versionName 1.7.1、minSdk 26、targetSdk 34、仅 `INTERNET`；`zipalign -c 4`、`apksigner` v2/v3、证书 SHA-256 均通过；APK `classes.dex` 与 `build/dex/classes.dex` 一致。
- **真机**：按用户要求，智能体未安装、未操控手机；`dist/Limitless-1.7.1.apk` 已复制到 `/sdcard/Download/DSH-Go/`，由用户自行覆盖安装验证。

### 1.7.0（历史记录）

- **全面屏 / 页面四边内边距**：`python3 tools/verify_edge_to_edge.py` **59/59 PASS**（静态 41 项 + 动态 18 项：responsive k=1、980px 宽视口、左右 insets、重复更新不累加、body 替换先移除旧 style、无 body、windowDp=0；动态部分实际从源码 javac 编译 `PageInsetScript` 后在 Node DOM mock 中执行生成脚本）。
- **既有开屏 / 加载**：`python3 tools/verify_infinity_order.py` **57/57 PASS**；`python3 tools/verify_splash_pacing.py --label new --out-dir scratch/verify6` **84 项 PASS / 0 FAIL**（开屏时间轴、顺序图、预览均未改；MainActivity 字节码检查确认 `MainActivity$1`/`$2` 仍是原来的 whenIntroComplete 回调和 12 s 兜底，新增监听器使用命名内部类）。
- **构建与资源**：`dist/Limitless-1.7.0.apk`（212 413 字节，sha256 `71fbd0b61ecc29df4fd238341b16e71114229f8b74047acf1da3d839e548446c`）；`aapt2 dump badging` 为 `cn.net.limitless`、versionCode 16 / versionName 1.7.0、minSdk 26、targetSdk 34、仅 `INTERNET`；`zipalign -c 4`、`apksigner` v2/v3、证书 SHA-256 均通过；APK `classes.dex` 与 `build/dex/classes.dex` 一致；`javap` 核对新增方法签名。
- **真机**：按用户要求，智能体未安装、未操控手机；`dist/Limitless-1.7.0.apk` 已复制到 `/sdcard/Download/DSH-Go/`，由用户自行覆盖安装验证。

### 1.6.6（历史记录）

- **逐帧节奏与拦截校验**：`python3 tools/verify_infinity_order.py`（1.6.6 口径：190+600、F=0.050、blend、60/120 fps）**57/57 PASS**；`python3 tools/verify_splash_pacing.py --label new --out-dir scratch/verify6` **84/84 PASS**（输出 `scratch/verify6/report_new.md`、`meta.json`、逐帧 CSV/NPZ 与预览一致性检查；含串行源码/字节码、加载态、pivot、播放头步长上限、掉帧场景、新时间轴常量与预览渲染一致）。
- **60 fps**：无穷 37 帧，首 5 帧 27.9/191.2/415.2/571.8/610.6，**峰值 870.0@500.0 ms**（均值 670.2、峰值/均值 1.298），末 5 帧 603.1/557.6/366.4/152.4/12.1；多团块 0/36；稳态质心推进 22.79–30.32 px/帧、max/median 1.16、局部最大比 1.06；交叉点回程 500.0–533.3 ms 连续 3 帧 133.5/489.4/182.1（起笔预画 99.0 ≤110，回程总 805.0/904.0）；区峰值右环底 849.6 / SE 臂 835.9 / 橙圈 865.2 / 左环顶 852.8（极差 3.38%，max/mean 1.291）；最快处淡入 25 ms = **1.50 帧@60**（逐帧最小 1.50 帧），空间柔边宽度 0.050 不变。
- **120 fps**：无穷 73 帧，**峰值 435.0@491.7 ms**（均值 339.7、1.281），首 5 帧 0.7/27.1/70.7/120.5/176.5，末 5 帧 213.1/153.3/99.8/52.5/12.1；多团块 0/71；稳态推进 11.56–15.33 px/帧、max/median 1.17；交叉点 491.7–533.3 ms 连续 6 帧 18.1/115.4/239.7/249.7/152.9/29.2（单帧最大 31%）；区峰值 426.1/424.7/434.2/427.5；最快处淡入 3.00 帧@120。
- **其他层**：60 fps 手写词 293.0@1550.0、划线 169.0@1633.3、手记 93.2@166.7；120 fps 手写词 237.1@1025.0、划线 98.0@1633.3、手记 52.8@316.7；均低于同 fps 无穷峰值；全片无零新墨迹帧/无死区，重叠 120/90/120 ms、intro slack 10 ms。
- **播放头/加载态**：平滑 60/120 fps 帧网格与墙钟逐帧一致；掉帧场景（60 fps 2/3-vsync、120 fps 25/33 ms）延迟帧新墨迹/推进 ≤~1.3×、单团块，开屏墙钟延长≈被吞毫秒（60 fps 3-vsync：step 21 ms、延长 33 ms）；暂停/恢复不误计时；加载态 `startLoading` 在 `loadUrl` 前，t=0 与 intro 末帧逐像素一致，滑移后质心居中，旋转 1500 ms/圈（60 fps 4.0°/帧、120 fps 2.0°/帧），掉帧限步/暂停/淡出继续转均保持；总时长示例（intro 1750 + 加载 1000 + 淡出 420 = 3170 ms）。
- **预览**：`render_preview.py` 重新生成 `preview/splash-final.png`（`efb7e0bc…`）、`splash-storyboard.png`（`dbc799a2…`）、`splash-infinity-storyboard.png`（`aa3c9d7c…`）、`splash.gif`（`e32a2eaf…`，59 个去重后帧/30 ms，覆盖 0–1740 + 末帧停留 500 ms）；`splash-loading-storyboard.png`（`d1bd9bcb…`）与 `splash-loading.gif`（`fd73194f…`，51 帧）不变；预览与独立 Java 公式渲染最大差 1、加载态最大差 2/255。
- **构建与资源**：`dist/Limitless-1.6.6.apk`（212 413 字节，sha256 `45af94cf9ce84097152bb9440402964a15fddbb9e8362bea56667db918e37f9a`）；`aapt2 dump badging` 为 `cn.net.limitless`、versionCode 15 / versionName 1.6.6、minSdk 26、targetSdk 34、仅 `INTERNET`；`zipalign -c 4` 通过；`apksigner verify` v2/v3 通过、证书 SHA-256 与 1.1.0 相同；APK 内 `classes.dex` 与 `build/dex/classes.dex` 一致；`javap` 核对 `INTRO_MS=1750`、`INFINITY_START=190`/`INFINITY_DURATION=600`、`WORD_START=700`、`SWASH_START=1430`、`INFINITY_REVEAL_FEATHER=0.05f`、加载态常量 300/480/1500/0.92/60000 不变；顺序图 sha256 `1c4f493ad2c1bbf0f5ae516cc9156567def7de10a51f57af86b6e0b474b25284` 与四层资源未变。
- **真机**：按用户要求，智能体未安装、未操控手机；`dist/Limitless-1.6.6.apk` 已复制到 `/sdcard/Download/DSH-Go/`，由用户自行覆盖安装验证。

### 1.6.5（历史记录）

- **串行流程**（`MainActivity.java`）：`onCreate` 在 `animateSplash && privacyAgreed` 时改为 `splashView.whenIntroComplete(...) → loadInitialPage()`，动画期间无任何 `webView.loadUrl`；`loadInitialPage()` 在 `loadUrl` 之前、当 `!splashGone && splashView != null` 时调用 `splashView.startLoading()`；隐私未同意（intro 完成后弹框、同意后进加载态再加载）、关闭开屏动画（立即加载、无加载态）、`onPageFinished`/`onReceivedError`/12 s 兜底（`scheduleSplashDismiss` → 420 ms 淡出）语义保持。字节码（`javap -c`）核对：`onCreate` 的 `whenIntroComplete` 回调调用 `loadInitialPage`，`loadInitialPage` 里 `startLoading` 先于 `loadUrl`；动画期间不存在 `loadUrl(lastUrl)` 调用。
- **加载动画**（`SplashView.java`）：新增 `LOADING_DISSOLVE_MS=300`、`LOADING_MOVE_MS=480`、`LOADING_SPIN_PERIOD_MS=1500`、`LOADING_INFINITY_SCALE=0.92f`、`LOADING_MAX_MS=60000`、`PLAYHEAD_MAX_MS=INTRO_MS+60000`、`startLoading()`、`drawLoading()`、`computeInfinityPivot()`、`needsClock()`、`smoothstep()`；`advancePlayhead` 上限由 `INTRO_MS` 改为 `PLAYHEAD_MAX_MS`，`onDraw` 在 `!introDone || loading` 推进；加载态每帧 1 次 ∞ 位图（溶解 300 ms 里额外 3 次 paint-alpha 位图；无 saveLayer / ColorMatrix / 顺序图）；暂停/隐藏/恢复沿用原语义（旋转停住不前进）。
- **独立模型与复核**：`tools/verify_splash_pacing.py`（1.6.5 口径）**84 项 PASS / 0 FAIL**（66 项 1.6.4 intro/播放头检查 + 18 项 1.6.5 新增：串行源码/字节码、`startLoading` 先于 `loadUrl`、loading 常量/公式/单次 ∞ 位图/无 saveLayer·ColorMatrix、t=0 连续、居中、pivot、加载时钟平滑/掉帧/暂停/淡出、串行时间线、预览 loading 公式对照）；旧基线 `--ref 1.6.4` 67 PASS / 17 FAIL（66 项旧检查全 PASS；17 项新检查因缺串行/加载态 FAIL，属预期）、`--ref 1.6.3` 36/48、`--ref 1.6.2` 35/49；独立模型 `scratch/verify5/indep_loading.py`（不 import 预览/校验脚本）**14/14 PASS**：pivot=(265.474, 189.137) 与 APK 内 PNG 一致；loading t=0 与 intro 末帧公式级 max diff 0（预览光栅化 ≤1/255）；8 格分镜独立对照 max diff 1–2、mean ≤0.006；GIF 51 帧/30 ms/360×800；居中质心 (179.94, 399.11)（dx −0.06、dy −0.89 px，360×800）；旋转 6 格模板匹配误差 0.00°、拟合 0.24000°/ms → 1500.0 ms/圈；溶解实测 keep=0.50039（paint alpha 128 → 0.502）；加载时钟平滑/掉帧/暂停/淡出与串行时间线（page 1 s → 总 3770 ms；3 s → 5770 ms；12 s 兜底 14770 ms；隐私同意于 3000 ms → 首帧 3017 ms）
- **intro 不变**：`verify_infinity_order.py` PASS 57/57；`verify_splash_pacing.py` 1.6.5 口径下 1.6.4 的 intro 检查仍全 PASS、旧 1.6.3/1.6.2 基线仍 FAIL；`preview/splash-final.png`（`efb7e0bc…`）、`splash-storyboard.png`（`debd6a7d…`）、`splash-infinity-storyboard.png`（`a21a9175…`）、`splash.gif`（`598dbcc5…`）与 1.6.4 逐字节相同；`pacing_report.py` 的逐帧数据不变（60 fps 峰 435.0@800、淡入 3.00 帧、多团块 0 等）。
- **加载态实测**：`render_loading_frame(0)` 与 intro 末帧逐像素一致（最大差 1/255）；滑移完成后 ∞ 质心落在视图中心（360×800 预览：(179.6, 399.4) vs (180, 400)）；旋转角 = 360°·(t mod 1500)/1500（顺时针）；平稳 60 fps 每帧约 4.0°、120 fps 约 2.0°；60 fps 掉 2 帧（50 ms 间隔）步长 20–21 ms、旋转约 4.8–5.0° 而非墙钟 12.0°（21 ms / 邻帧中位 17 ms = 1.235×，理想 16.67 ms 下 1.26×）；120 fps 25 ms 间隔步长 10 ms（预热期 ≤20 ms）、旋转约 2.4°（预热期 ≤4.8°）而非 6.0°；暂停/隐藏不前进。
- **构建与资源**：`dist/Limitless-1.6.5.apk`（212 413 字节，sha256 `708b328bd7bb19609193a039a71a00e9414e3cfe2dd71b2f5b1fac20ff47dee8`）；`aapt2 dump badging` 为 `cn.net.limitless`、versionCode 14 / versionName 1.6.5、minSdk 26、targetSdk 34、仅 `INTERNET`；`zipalign -c 4` 通过；`apksigner verify` v2/v3 通过、证书 SHA-256 同 1.1.0；APK 内 `classes.dex` 与 `build/dex/classes.dex` 一致；从当前源码重编译的 `SplashView`/`MainActivity` 与 build 类逐字节一致；`javap` 核对 loading 常量与方法、`MainActivity` 串行调用顺序；顺序图与四层资源与 1.6.4 相同。
- **预览**：新增 `preview/splash-loading-storyboard.png`（loading +0/150/300/450/650/900/1300/1700 ms，8 格）与 `preview/splash-loading.gif`（1500 ms 一圈，51 帧）；`tools/render_preview.py` 新增 `render_loading_frame()`；intro 预览 sha 不变。
- **真机**：用户自行安装 `Limitless-1.6.4.apk` 后反馈正常网络仍偶发顿、**开飞行模式后顺滑**（1.6.5 的问题来源与定位依据）；`Limitless-1.6.5.apk` 已复制到 `/sdcard/Download/DSH-Go/`，由用户自行覆盖安装验证——按用户明确要求，智能体未安装、未操控手机。待确认：开屏动画是否已和飞行模式一样顺、∞ 旋转加载动画观感、总时长是否可接受。

### 1.6.4（历史记录）

已在本机完成（命令均可复跑）：

- **顺序图与契约**：顺序图未改，`res/drawable-nodpi/splash_infinity_order.png` sha256 `1c4f493ad2c1bbf0f5ae516cc9156567def7de10a51f57af86b6e0b474b25284`（64069 B；NE 臂 28 px 起笔；`--start crossing` 仍逐字节复现 1.6.2 图 `c0d33be5…`）。`python3 tools/verify_infinity_order.py`（1.6.4 口径：190+1200、F=0.050、`blend` 曲线、shifted/plain 对照、60/120 fps）**PASS 57/57**：覆盖 25753/25755、核心未覆盖 0；CDF 误差 7.66e-6；1% 分箱 247.2–248.9（max/mean 1.004）；起笔 cap 1119.4（4.51%）；交叉圆盘 904 质量、起笔预画 99.0、回程 805.0；NE 晚出缺口 5.95；最终帧与原图逐像素一致、p=1 mask 缺陷 0。旧口径对照：正式图 + 1.6.3 旧时序（190+1080/smoothstep/F=0.040）**FAIL 14/57**（淡入 1.73 帧、峰 597.9、峰值/均值 1.519、推进比 1.252［order-map 口径］、橙圈 596.9、回程 4 帧/单帧 50.8%）；1.6.2 交叉起笔图 + 1.6.3 旧时序 **FAIL 22/57**（多团块 2 帧、推进 34.75=2.06×）；1.6.2 图 + 1.6.2 时序 **FAIL 15/57**（起笔 36.5、多团块 2 帧、推进 27.81=2.16×、淡入 1.94）。
- **整段连续性/柔度/无热点（60/120 fps；`tools/verify_splash_pacing.py` 独立解析 Java 曲线/常量/ColorMatrix、顺序图、四层 PNG 与预览）**：
  - 无穷 60 fps：73 个可见帧（200.0–1400.0 ms），均值 339.70，**峰 435.04@800.0 ms**（峰值/均值 1.281）；首 6 帧 6.74/43.82/89.87/142.12/200.62/262.08；末 6 帧 251.40@1316.7/188.42/131.17/80.16/35.34/2.97@1400.0；主体 400–1140 ms 邻域比 1.0004–1.0009、单峰单调；多团块 **0/73**；p=1 缺陷 0、renderer_p1=mask_p1=3.0。
  - 无穷 120 fps：144 个可见帧（200.0–1391.7 ms），均值 172.21，**峰 217.53@791.67 ms**（峰值/均值 1.263）；末可见 3.0@1391.7；多团块 **0/144**；主体邻域比 1.0001–1.0002。
  - **淡入帧数**（`F·D/v(t)`，v=0.6+2.4t(1−t)）：最快处 50.0 ms = **3.00 帧@60 fps / 6.00 帧@120 fps**；逐帧最小 3.0001/6.0001 帧（旧 1.6.3：1.73/3.46）。柔边约 43 px（按面积/笔宽估算；verify 实测沿路径空间柔边中位 37.1 px、旧 1.6.3 29.2 px；时间淡入 3.0 帧为硬指标）；最快一帧前沿推进 15.27 px，仍在柔边内。
  - **推进**：60 fps 11.87@500→13.13@750→15.27@900→14.42@950 px/帧；峰/稳态中位 15.27/12.73=**1.199**（order-map 口径；pacing 500–950 窗 1.18；verifier 稳态 1.16–1.20；均 ≤1.25）、局部 ±2 邻域比 0.98–1.02（order-map ±2 最大 1.144）；120 fps 峰 7.69@883.3（峰/中位 1.20–1.22，口径不同）、局部 1.096。无尖峰。
  - **无热点**（60 fps 每帧峰值）：右环底 424.6@666.7（550–750 ms，13 帧）、SE 臂 422.9@766.7（666.7–833.3，11 帧）、橙圈 434.4@766.7（200–850，32 帧）、左环顶 428.1@900（816.7–1066.7，16 帧）——极差 **2.66%**、区峰/全段峰 0.999、区峰/均值 1.279（≤1.28）。120 fps 区峰 213.2/214.3/217.3/214.1。
  - **交叉点 X**：起笔预画 99.0 / 回程 805.0；60 fps 800.0–883.3 ms 连续 6 帧 48.6/167.2/263.2/219.3/101.5/4.5（最大 263.2=**32.7%**，≤35%）；120 fps 791.7–875.0 ms 11 帧（最大 133.3=16.6%）。
  - **起笔/收笔**：60 fps 首活跃 200 ms:6.74 渐入；收尾 251.40@1316.7→…→2.97@1400；全片首墨迹 50.0 ms（11.9，doodle）、末活跃 2350.0 ms（32.9，swash）；活跃区间 0 零帧、无停顿；120 fps 首 41.7 ms、末 2341.7 ms。
  - **其他层**（60 fps 0 相位）：词 293.0@2150（12 相位 259.9–345.1）、划线 169.0@2233.3（166.2–186.9）、手记 93.2@166.7（91.3–94.7），均低于无穷峰 435；120 fps：词 237.1@1625（12 相位 210.4–274.1 = 0.97–1.26× 无穷峰 217.5，既有残余，1.6.2 为 1.06–1.40×）、划线 98.0、手记 52.8；120 fps 全片峰 237.1@1625 为 m 完成帧。
- **播放头步长上限（掉帧场景；独立模型 + 源码核对）**：平滑 60/120 fps 上播放头==墙钟（与旧 1.6.3 帧网格逐帧时间一致；上限不触发）。**掉帧模拟**（`pacing_report.py` 的 S1–S4 与 `verify_splash_pacing.py` 的独立模型，`scratch/pacing4/drop_frames.csv`、`scratch/verify4/`）：
  - 60 fps 相邻两帧间隔 50 ms（3-vsync 停顿）：旧 1.6.3 墙钟下掉帧后那一帧的墨迹约 1737（正常帧的 **2.9×**）、质心推进 39.9 px（2.16×）；**1.6.4 步长上限**把这一步压到 21 ms：墨迹 548（**1.23×**）、质心推进 15.4 px（1.11×），单团块；开屏墙钟延长 33 ms（被吞 29 ms）。较轻的 34 ms 间隔（S1）：旧墨迹 2.12× / 推进 1.49× → 新 1.27× / 1.11×，延长 17 ms。
  - 120 fps 间隔 25 ms（S3）：旧墨迹 3.1× / 推进 2.04× → 新 1.07×（step 10 ms，墨迹 261），延长 17 ms；33 ms 间隔（S4）：旧 4.1× / 2.51× → 新 1.07×，延长 25 ms。
  - 长停顿（117 ms，跨 7 帧）：旧墨迹 7.05× / 推进 3.72× → 新 1.26× / 1.13×，且长间隔不进入中位环（median 仍 17）；预热 <5 帧回退 16 ms（cap 20 ms；120 fps 最初 5 帧内掉帧单步可能到 20 ms，但此时起笔墨迹几乎为 0）；暂停/恢复/隐藏首帧只记时间戳、间隔环重置（暂停 1017 ms 后播放头不前进）；`getRemainingIntroMs`/`finishIntro`/`whenIntroComplete`/`dismiss`/隐私继续跟随播放头。**注意**：单帧大步时质心推进会被宽墨迹带“中置”稀释，真正的前沿跳变看新墨迹/步长倍率：旧墙钟 2.0–4.1×、新上限 1.19–1.27×（≤1.3×）。
- **构建与资源**：`dist/Limitless-1.6.4.apk`（208 317 字节，sha256 `748be51705f9c937adb1784135ed71c66b467fccb8fb33b65d6f921878587adb`）；`aapt2 dump badging` 为包名 `cn.net.limitless`、versionCode 13 / versionName 1.6.4、minSdk 26、targetSdk 34、仅 `INTERNET`；`zipalign -c 4` 通过；`apksigner verify --verbose` v2/v3 通过，证书 SHA-256 与 1.1.0 相同。APK 内 `res/drawable-nodpi-v4/splash_infinity_order.png` 为 512×512 RGB、R/G/B 与源文件逐字节一致、B 全 0；`classes.dex` 与 build 产物一致、从当前源码重编译的 `SplashView.class` 逐字节相同；javap 核对常量 2350 / 30+280 / 190+1200 / 1300+850 / 2030+310、F=0.05f、`easeInOut` 字节码为 `0.6f*t + 0.4f*(t*t*(3f-2f*t))`、播放头常量 9/5/16/80/125/8/50。
- **独立复核**：`tools/verify_splash_pacing.py`（per-layer 曲线解析、整段柔度/无热点、交叉点/推进、播放头步长上限建模与掉帧场景、旧基线；完整报告 `scratch/verify4/REPORT.md`）对 1.6.4 **66 项 PASS / 0 FAIL**；`--ref 1.6.3` **35 PASS / 31 FAIL**（复现 597.9 / 右底 581.9–SE 588.2–橙圈 597.0 / 淡入 1.73 帧 / 推进 17.1–21.0 px/帧，order-map 稳态比 1.252、verify 稳态 max/median 1.19 与交叉窗 max/min 1.23 / 回程 4 帧 50.8%）；`--ref 1.6.2` **34 PASS / 32 FAIL**（交叉点瞬移、多团块、推进 2.16×）；独立播放头模型（掉帧 + 预热 + 暂停/恢复 + 长停顿）与源码常量/算法一致；预览 vs 独立 JVM 渲染、最终帧、p=1 mask、ColorMatrix 通过；输出 `scratch/verify4/`。四版热点表见 `scratch/order4/README.md`（1.6.1 全段 786.4、左顶 676.4/右底 732.7/SE 754.8/橙圈 769.0、淡入 0.36 帧；1.6.2 平台 394.5+交叉瞬移；1.6.3 全段 597.9、左顶 585.3/右底 581.9/SE 588.2/橙圈 597.0、淡入 1.73 帧；1.6.4 全段 435.0、左顶 428.1/右底 424.6/SE 422.9/橙圈 434.4、淡入 3.00 帧）。
- **预览**：`tools/render_preview.py` 与 `SplashView` 同步（无穷 0.6/1.2 缓动、其他层线性、新时间轴/柔边、16 位解码、末端安全映射）；`preview/` 重生成（`splash-storyboard.png` 9 帧 140/420/800/917/1320/1650/1900/2080/2330；`splash-infinity-storyboard.png` 16 帧 200–1400；`splash.gif` 30 ms/帧覆盖 0–2340 + 500 ms 停留）；新增 `splash-lower-right-60fps-1.6.3-vs-1.6.4.png` 与 `splash-whole-stroke-60fps-1.6.2-1.6.3-1.6.4.png`；逐帧数据用 `python3 tools/pacing_report.py --write` 生成到 `scratch/pacing4/`。
- **真机**：用户自行安装 `Limitless-1.6.3.apk` 后反馈“无穷大 logo 右下角部分加载起来看着又有点卡顿”（本轮问题来源）；`Limitless-1.6.4.apk` 已复制到 `/sdcard/Download/DSH-Go/`，由用户自行覆盖安装验证——按用户要求，智能体未安装、未操控手机。设备端卡顿（若仍存在）的原因/自查见上文「手机侧（设备/系统）卡顿」。

### 1.6.3（历史记录）

已在本机完成（命令均可复跑）：

- **顺序图**：`res/drawable-nodpi/splash_infinity_order.png` 为 512×512 opaque、R 高字节 + G 低字节、B=0；sha256 `1c4f493ad2c1bbf0f5ae516cc9156567def7de10a51f57af86b6e0b474b25284`（64069 B；源图 `318be98b…16aa`）；默认起笔 NE 臂距交叉点 28.0 px（起点 (277.21,167.64)；`--start crossing` 可逐字节复现 1.6.2 旧图 `c0d33be5…`）。`python3 tools/verify_infinity_order.py`（1.6.3 口径，shifted 映射）41 项 PASS：100 个 1% 分箱 247.2–248.9 质量（max/mean 1.004，空箱 0；独立复核 CV 0.002、其权重口径 246.8–248.9）；覆盖 25753/25755、核心 alpha≥128 未覆盖 0；起笔 cap 1119.4 质量（4.51%）；交叉点圆盘（dist≤17，904 质量）order 0.0158–0.5609，起笔预画 99.0、回程写出 805.0；NE 臂晚出缺口 5.95；最终帧与原图逐像素一致。旧 1.6.2 图在 1.6.3 口径下 11/41 失败（预画 904、回程 0、多团块 2、质心推进 34.7/中位 16.86），1.6.2 线性口径下 14/41 失败。
- **连续性（60/120 fps；`tools/verify_splash_pacing.py` 独立解析 Java 常量/ColorMatrix/顺序图/预览；主脚本跑 0 相位帧网格 + 24 相位末端安全扫描，12 相位连续性由 `scratch/verify3/multiphase_probe.py` 探针复核）**：
  - 无穷逐帧新墨迹始终只有 1 个连通团块（≥20 质量 8 连通域）：**多团块帧 0**（60 fps 与 120 fps 全部活跃帧；12 相位探针亦为 0；起笔 dab 尾迹微碎片见下「已知小残留」）。旧 1.6.2 基线复现：60 fps 800.0 ms（SE 220 @270,205 + NW 173 @237,168）、816.7 ms（358 @232,163 + 29 @257,207）两帧两团；120 fps 791.7/800.0/808.3 ms 三帧两团。
  - 回程质心推进：60 fps 666.7–850 ms 为 17.7/17.7/18.0/18.1/18.0/18.2/19.3/20.2/21.0/20.8/20.0/19.7 px/帧，±2 邻域比值 0.97–1.04、稳态 max/median 1.19、交叉窗 max/min 1.23、无 >1.15 突跳；旧 1.6.2 在 783.3→800.0→816.7→833.3 ms 为 12.9→24.9→27.8→16.8（±2 邻域 0.70–1.80、max/median 2.16）；独立复核 ±3 邻域：新 1.04–1.06@800 ms，旧 2.00@816.7。120 fps：8.9→10.7 px/帧，无尖峰（max/median 1.20；旧 2.24）。
  - 交叉点 X（约 904 质量）：起笔阶段（≤420 ms）只预画 99.0（NE 臂 stub）；回程 600–900 ms 写出 805.0：60 fps 733.3:10、750.0:192、766.7:409、783.3:193、800.0:2；120 fps 733.3:10→741.7:59→750.0:132→758.3:209→766.7:200→775.0:135→783.3:57→791.7:2（连续 8 帧、无单帧 >60% 的集中写出）。旧 1.6.2：起笔预画 904.0、回程 0。
  - 起笔/收笔：60 fps 首活跃帧 216.7 ms:1.0（1.0/6.1/18.5/41.3/77.0/127.8… 渐入）；峰值 597.9@733.3 ms；收尾 1183.3:105.5→1200:61.0→1216.7:30.8→1233.3:12.5→1250.0:3.35，之后 <0.5。120 fps：首 216.7:0.8、峰 299.0@733.3、末 1250.0:1.0。
  - 曲线平滑性：无穷新墨迹质量主体（400–1140 ms）邻域比值 1.00–1.00（单峰、无局部凸起/凹陷）；全片 50 ms 起无 0 新墨迹帧、无连续停顿；全片末活跃帧 2233.3 ms（22.3，swash）。旧 1.6.2 全片峰 520.8@1233.3 ms，新 597.9@733.3 ms（无穷单峰）。
  - 缓动/柔边：无穷 smoothstep（峰值速度 1.5×、两端 0），其他层线性；最快处淡入 = 0.040×1080/1.5 = 28.8 ms = 1.73 帧@60 fps / 3.46 帧@120 fps（旧 1.6.2 线性 0.030：32.4 ms = 1.94 帧@60）；沿路径柔边约 34 px；最快处每帧前沿推进约 21 px（仍在柔边带内）。
  - 其他层（不变，均低于无穷峰）：60 fps 词 252.9@2033.3、划线 181.8@2116.7、手记 93.2@166.7（无穷峰 597.9）；120 fps 词 211.4、无穷峰 299.0（0.71×；1.6.2 为词 211.4 vs 无穷稳态 197.3 = 1.07×，该残余消失）。12 相位：60 fps 无穷 597.8–597.9、total 597.8–597.9、word 252.9–340.8；120 fps 无穷 299.0、total 299.0。
- **独立复核**：`tools/verify_splash_pacing.py`（per-layer 曲线解析、连续性/交叉点/缓动检查）对 1.6.3 44 项全部 PASS（0 FAIL）；`--ref 1.6.2` 基线 46 项 12 FAIL，完整复现多团块与质心尖峰（交叉盘预画 904、回程 0）；12 相位探针（`scratch/verify3/multiphase_probe.py`）：60/120 fps 多团块均 0、峰 597.8–597.9 / 299.0、max/median 1.19–1.20；预览 vs 独立 JVM 渲染 max 1 / mean 0.0018；最终帧 mask=1；输出在 `scratch/verify3/`（old/new、`compare_report.md`、`crossing_60fps_old_vs_new.png`）。
- **已知小残留**：见 1.6.3 的「已知小残留（非前沿瞬移）」——60 fps 383.3 ms / 120 fps 375.0 ms 起笔 dab 尾迹 ≤7.4 px 微碎片（≥20 质量团块口径下 0），位于 NE 臂起笔处，距交叉点前沿远，不构成瞬移或停顿。
- **构建与资源**：`dist/Limitless-1.6.3.apk`（208 317 字节，sha256 `64007608dc25412721c2724771e54b7490b3ae65652132c673d64be619a90692`）；`aapt2 dump badging` 为包名 `cn.net.limitless`、versionCode 12 / versionName 1.6.3、minSdk 26、targetSdk 34、仅 `INTERNET`；`zipalign -c 4` 通过；`apksigner verify --verbose` v2/v3 通过，证书 SHA-256 与 1.1.0 相同。APK 内 `res/drawable-nodpi-v4/splash_infinity_order.png` 为 512×512 RGB、R/G/B 与源文件逐字节一致、B 全 0（aapt2 未灰度 crunch）；`classes.dex` 与 build 产物一致（从当前源码重编译的 `SplashView.class` 逐字节相同）；javap 核对常量 2230 / 30+280 / 190+1080 / 1180+850 / 1910+310、F=0.04f、`easeInOut` 字节码为 `t*t*(3-2t)`、无旧 0.03f 常量。
- **预览**：`tools/render_preview.py` 与 `SplashView` 同步（无穷 smoothstep 缓动、其他层线性、新顺序图、16 位解码、末端安全映射、0.040 前沿）；`preview/` 全部重新生成（`splash-storyboard.png` 9 帧、`splash-infinity-storyboard.png` 16 帧、`splash.gif` 30 ms/帧、新增 `splash-crossing-60fps-old-vs-new.png` 1.6.2 vs 1.6.3 交叉点对照）；逐帧数据可运行 `python3 tools/pacing_report.py --write` 生成到 `scratch/pacing3/`。
- **真机**：用户在真机自行安装 `Limitless-1.6.2.apk` 后反馈“动画到右环右下/交叉点附近又卡顿一下”（1.6.3 的问题来源；用户圈出源图约 x269–476、y165–312）；`Limitless-1.6.3.apk` 由用户自行安装后反馈“无穷大 logo 右下角部分加载起来看着又有点卡顿”（1.6.4 的问题来源）；`Limitless-1.6.4.apk` 已复制到 `/sdcard/Download/DSH-Go/`，由用户自行覆盖安装验证——按用户明确要求，智能体未安装、未操控手机。

### 1.6.2（历史记录）

已在本机完成（命令均可复跑）：

- **顺序图**：`res/drawable-nodpi/splash_infinity_order.png` 为 512×512 opaque、R 高字节 + G 低字节、B=0；sha256 `c0d33be5d673cfeb915b64c1f8dca9179bd39fe96ce2ad0d3c6877f261de81d7`（源图 `318be98b…16aa`）。`python3 tools/verify_infinity_order.py`：100 个 1% order 分箱各 247.1–248.9 质量（max/mean 1.003，空箱 0）；order 单调于 raw arrival；笔刷覆盖 25753/25755 ink，核心 alpha≥128 未覆盖 0；起笔圆头（raw<0）占 4.61% 墨迹质量；最终帧与原图逐像素一致。
- **逐帧节奏**：`tools/verify_infinity_order.py`（顺序图）与 `tools/verify_splash_pacing.py --label new`（独立读 Java 常量/顺序图/四层 PNG/预览，60 与 120 fps、24 相位）：
  - 60 fps 无穷（播放头从 0 起、按 vsync 取帧）：首 3 帧 36.5/223.2/382.5，稳态 394.5（66 个活跃帧，max/mean 1.05），末 3 帧 338.4/142.1/4.1，无死区；多相位（25 个相位）max/mean 1.034–1.050、最大帧恒 394.5。120 fps：最大帧恒 197.3，max/mean 1.034–1.042；90 fps：1.04。
  - 末端安全映射验证（25 个帧相位）：plain `(p-order)/F` 60fps 末帧补 387–755 质量、max/mean 1.031–1.978，120fps max/mean 2.005–2.953；shifted `(p-(1-F)*order)/F` 60fps 末帧仅 0–102 质量、最大帧恒 394.5，120fps 末帧 0–25、最大帧恒 197.3；p=1 时 mask 与完整层一致（残余 0 质量）。
  - 左环顶部（截图橙圈 ROI，含交叉点）：新 750–1066.7 ms 共 20 帧，均值 253、峰值 394.5，无谷无峰；旧 616.7–816.7 ms 共 13 帧、6–676/帧、650 ms 谷 133。左环顶部弧顶（x117–250、y107–180，不含交叉点）：旧 666.7–750.0 ms 每帧新墨迹 584–676（峰值 676.4@700 ms），柔边带约 233 质量（约 8 px ≈ 0.35 帧），每帧推进约 2.8 个柔边宽（质心约 19–23 px/帧）；新 850.0–950.0 ms 连续 7 帧恒 394.5（833.3 ms 为 391.2；弧内 800.0–1016.7 ms 渐入渐出 149.5→333.7→391.2→394.5…→348.4→211.0→82.5→19.6），柔边带约 736 质量（约 26 px ≈ 1.9 帧），每帧推进约 0.5 个柔边宽（质心约 11–14 px/帧，随统计区域），即约 2 帧淡入（32 ms）。
  - 手写词：峰值 252.9@2033.3 ms（末 s 收笔），次高 238@1516.7 ms；旧版峰值 332.0@1333.3 ms（m 收笔）。按墨迹面积重配部件时长实测更差（峰值 261/317），保留原权重。
  - 划线峰值 181.8@2116.7 ms（旧 261.3@1950 ms）；手记峰值 93.2@166.7 ms（旧 138.4@166.7 ms）；全片每帧新墨迹峰值 520.8@1233.3 ms（无穷 394.5 + 手写词 126 重叠；旧 786.4@616.7）。50 ms 之后没有零新墨迹帧，也没有连续停顿；无穷末帧 1283.3 ms 仍有 4.1 质量，全片末帧 2233.3 ms 仍有 22.3（旧版最后新墨迹在 2066.7 ms，之后 5 帧全零）。
- **构建与资源**：`dist/Limitless-1.6.2.apk`（208 317 字节，sha256 `19b8adbff3363e330767e8f835ac59d1ab34be59352b1f5f8baea1d15b0a823f`）；`aapt2 dump badging` 为包名 `cn.net.limitless`、versionCode 11 / versionName 1.6.2、minSdk 26、targetSdk 34、仅 `INTERNET`；`zipalign -c 4` 通过；`apksigner verify --verbose` v2/v3 通过，证书 SHA-256 与 1.1.0 相同。APK 内 `res/drawable-nodpi-v4/splash_infinity_order.png` 为 512×512 RGB、R/G 与源文件逐字节一致、B 全 0（aapt2 未灰度 crunch）；`classes.dex` 含新 `SplashView` 且不再有 smoothstep 实现。
- **已知残余**：120 fps 下手写词峰值约 209–276（部件完成帧，如 m 收笔；0 相位 211.4），约为无穷 120 fps 稳态 197.3 的 1.06–1.40 倍（旧版 1.6.1 同口径 260.5 vs 239.4 = 1.09 倍，属既有且已改善的残余）；60 fps 下 word 峰值约 253–346（0 相位 252.9），仍低于无穷 394.5；120 fps 全片最大约 261–276（0 相位 260.9；60 fps 为 520.8）。原因与取舍见「设计取舍与已知限制」。
- **独立复核**：`tools/verify_splash_pacing.py` 独立解析 `SplashView.java` 常量、线性曲线、ColorMatrix alpha 行（不引用实现代码），38 项检查 38 项 PASS（其中 120fps 手写词峰值 1.07× 按「≤1.10× 同 fps 无穷稳态」的 accepted residual 口径）；预览与独立 JVM 公式渲染 max 差 1、mean 0.0016；最终帧与 `icon-512.png` 的差异与旧版一致（原图重着色固有）；输出在 `scratch/verify/`（`--ref 1.6.1 --label old` 可复现 1.6.1 基线）。
- **预览**：`tools/render_preview.py` 与 `SplashView` 同步（线性时间轴、面积顺序图、16 位解码、末端安全映射、0.030 前沿）；`preview/` 全部重新生成（`splash.gif` 30 ms/帧）；左环顶部 60fps 新旧分镜见 `preview/splash-left-loop-top-60fps-old-vs-new.png`；逐帧数据可运行 `python3 tools/pacing_report.py --write` 生成到 `scratch/pacing/`。
- **真机**：`Limitless-1.6.2.apk` 已复制到 `/sdcard/Download/DSH-Go/`；本次未能由智能体自动安装（手机端确认超时），待用户覆盖安装后确认左环顶部逐帧与开屏总时长（见下方「真机」）。

### 1.6.1 及更早（历史记录）

已在本机完成：

- `aapt2 dump badging`：1.6.1 为包名 `cn.net.limitless`、versionCode 10 / versionName 1.6.1、minSdk 26、targetSdk 34、仅 `INTERNET` 权限；测试包 `1.6.0-fix-debug` 为 versionCode 9 / versionName `1.6.0-fix-debug`。
- `zipalign -c 4 dist/Limitless-1.6.1.apk`：通过。
- `apksigner verify --verbose`：v2、v3 签名通过，证书 SHA-256 与 1.1.0 相同。
- 1.6.1 编译产物布局：`drawer_container` 不再有 `elevation` / `outlineProvider` 属性（只剩悬浮按钮 `menu` 的 `elevation=8dp`）；源码没有给容器设置 elevation / outline；APK 中没有调试用的洋红底色或屏幕读数代码。
- 顺序图资源（1.6.1）：`res/drawable-nodpi/splash_infinity_order.png` 为 512×512、R 高字节 + G 低字节、B=0；经 aapt2 编译后为 RGB，R/G 与源文件逐字节一致（冻结版本 sha256 `7634aa4a…`）。
- 检查 APK 资源：包含「开屏动画」与「悬浮按钮显示方式」设置项；不再包含左右环图层和背景图片预览/导入相关资源。
- 启动器图标只来自 `logo_infinity.png`：旧版 48–192 px 图标和 108–432 px 自适应前景均已重新生成。
- `tools/render_preview.py` 生成的开屏 GIF/分镜/单笔特写与当时的 `SplashView.java` 使用同一组素材、时间轴、顺序图、16 位解码和 0.010 前沿。
- 已检查源码/资源中没有蓝色元素和「无穷大手记」文案。

真机（Android 15 小米手机，即本机）：

- **1.6.0 侧栏问题复现**：不透明度 0%、宽度 90% 时侧栏四周出现内缩暗框；把模糊快照换成纯洋红后框仍在，不透明度 100% 时消失；屏幕读数显示各层满宽、只有 `drawer_container elev=68.0`（18dp）— 与 elevation 阴影透出相符。
- **1.6.1 修复确认**：用户在真机安装 `1.6.0-fix-debug`（versionCode 9）后确认框已消失；正式 `Limitless-1.6.1.apk`（versionCode 10）由同一修复源码构建，未在手机上重新安装正式包。
- **1.5.0 问题复现**：退出后从桌面重新启动并抓帧（17:31:33–17:31:37）。动画时钟和手写单词/划线都在动；17:31:33 那一帧上方小记号已画完，而无穷符号只有起笔处一个淡灰点；17:31:35 无穷符号已整枚出现，手写单词写到一半。说明真机上无穷符号是「灰点 → 约 1.09 s 整枚弹出」，不是逐笔出现；与 `ColorMatrix` 单位错误的分析完全吻合。
- **1.6.0 覆盖安装**：通过 ES 文件浏览器安装 `Limitless-1.6.0.apk`，系统安装器显示 `1.5.0 -> 1.6.0`，同一签名；安装后用户在真机确认开屏动画正常。
- 尚未在真机逐项回归：开屏中途按 Home 再返回的暂停/恢复、关闭「开屏动画」、首次启动隐私弹窗与动画的先后时序。这几条按代码路径检查过（播放头暂停/恢复、`whenIntroComplete`、`splashGone` 分支与旧逻辑一致/兼容）。

## 踩坑记录（改动前先看）

### 点击网页输入框弹不出输入法：不要在 IME 弹出时 resize WebView

- **现象**：网页里的搜索框等输入控件点击后手机输入法弹不出来（或刚出现就被收起），完全无法输入。
- **根因**：全面屏改造时用 `WindowInsets.Type.ime()` 把 `page_layer` 底部 padding 设为键盘高度，同时根 insets 监听把原始 insets 原样返回给 WebView。键盘弹出时 WebView 原生尺寸被改变，会令 Chromium 的输入连接失效并立刻调用 `hideSoftInputFromWindow()` 收起键盘；此外原始 `systemBars/displayCutout` insets 继续下发给 WebView 还会与页面注入的安全区重复叠加。
- **修法**：根监听只负责原生布局所需的 `systemBars | displayCutout` 四边；用 `WindowInsets.Builder` 把这两类 insets 置为 `Insets.NONE` 后再传给子视图（不要用 `WindowInsets.CONSUMED`，否则 WebView 收不到后续更新）。IME insets 原样留给 WebView：新版内核会据此调整可视视口，把可见页面缩到键盘上方。**不要**再给 `page_layer`/WebView 加 IME padding、margin 或改高度，也不要删掉清单里的 `adjustResize`（它保证 IME insets 正常下发）。WebView 布局显式 `focusable=true`、`focusableInTouchMode=true`。
- **校验**：`tools/verify_edge_to_edge.py` 增加断言：`MainActivity` 不再出现 `WindowInsets.Type.ime()`/`imeBottom`/`pageLayer.setPadding`；子视图 insets 清零系统栏和挖孔且不使用 `CONSUMED`；WebView 触摸模式可聚焦。旧版用 IME padding 缩 WebView 的写法会被判 FAIL。

### 开屏“卡顿”第四例：并行 loadUrl 的加载争抢 → 串行加载 + 轻量加载动画（1.6.4 → 1.6.5）

- 1.6.4 已经把动画整段压平、播放头限步，但用户装 1.6.4 后正常网络仍偶发顿、**开飞行模式后顺滑**。飞行模式下 WebView 仍创建、`loadUrl` 仍调用，只是真实页面加载失败成极小错误页 → 锁定：剩下的卡顿不是动画，是 `onCreate` 里 `start()` 后立刻 `loadUrl` 的加载管线（DNS/TLS、HTML/JS 解析、渲染器启动、首帧栅格/合成、无线收发）在 2.35 s 动画窗口里抢 CPU/GPU/主线程/无线。
- 教训：**步长上限只能防“前沿跳变”，防不了“整帧迟到”**；只要加载与动画并行，任何设备都可能偶发掉帧，掉帧落在哪一段就“卡”在哪一段——不要再靠调动画参数去补设备争抢。飞行模式/断网对照是判定加载争抢最快的实验。
- 修法（用户选 A）：**串行**——开屏动画期间不加载；intro 完成（`whenIntroComplete`）才 `loadInitialPage → startLoading + loadUrl`；`onPageFinished`/`onReceivedError`/12 s 兜底照旧 → `scheduleSplashDismiss` → 420 ms 淡出。加载期间显示轻量加载动画：doodle/词/划线 300 ms 溶解，∞ 从 logo 位置滑到屏幕中心（480 ms，缩到 0.92×）并顺时针旋转（1500 ms/圈），**每帧只画 1 次 ∞ 位图**（无 saveLayer/ColorMatrix/顺序图）；加载时钟沿用同一个限步播放头（掉帧只让旋转略慢、不跳；暂停/切后台停转，回来继续）。
- 不要用“循环重放开屏描边动画”当加载动画：那等于把刚移走的 reveal 绘制负载又放回加载争抢窗口，可能重新掉帧；∞ 旋转是单张位图，最稳。旋转支点用资产 alpha 质心（动态计算，不写死）；t=0 必须等于 intro 末帧（无跳切）。
- 代价：总时长 = 2.35 s + 实际加载 + 0.42 s（1.6.4 是 `max(2.35, 加载)+0.42`，页面晚一次加载时间出现）；隐私未同意/关闭开屏动画/错误页/12 s 兜底/暂停恢复语义都要保留。移动端无法完全消除系统调度/无线 burst，但动画窗口已与加载彻底解耦。
- 校验：`verify_splash_pacing.py` 1.6.5 口径新增串行流程（源码 + 字节码：动画期间无 `loadUrl`；`startLoading` 在 `loadUrl` 前）、加载动画常量/公式/时钟/暂停、pivot 与资产 alpha 质心一致、t=0 与 intro 末帧一致、预览对照；旧 1.6.4 基线按新口径 FAIL；intro 的 1.6.4 检查仍全 PASS。

### 开屏“卡顿”第三例：不是追下一个热点，而是整段柔度 + 掉帧步长上限（1.6.3 → 1.6.4）

- 1.6.3 修好了交叉点瞬移，但 smoothstep 的 1.5× 峰值把右环底 / SE 臂 / 橙圈变成全段最粗处：60 fps 582–598 质量/帧、淡入 1.73 帧、推进 18–21 px（1.6.2 同区 395/1.94 帧/12 px）。用户再次在右下角感到卡顿，并指出“每次修一处另一处又卡”。
- 教训：**缓动的峰值落在哪，哪就是新的卡点**；60 fps 下 1.5× 峰值把柔边时间压到 1.73 帧。1.6.4 把峰值降到 1.2×（0.6× 两端 + 1.2× 中段），柔边加到 0.050，无穷时长加到 1200 ms：60 fps 全段峰值 435/帧（1.28× 均值 339.7；缓动中段 1.2×）、最快淡入 3.0 帧、最快推进 15.3 px（落在 43 px 柔边内），各区峰值 423–434，无热点。
- 第二层原因：**播放头纯墙钟会把设备掉帧放大**。WebView 在开屏期间同进程加载页面、GC、刷新率切换/系统调度都可能掉一帧；墙钟进度会让下一帧一次跳过 2–3 帧墨迹，且“掉帧时刻固定、各版本同一时刻画到的位置不同” → 卡顿位置随版本漂移。1.6.4 起每帧步长 ≤1.25× 最近 9 帧中位（8–50 ms；预热 16 ms；>80 ms 不入环），首帧/恢复首帧不前进，暂停/隐藏重置；平滑 60/120 fps 上等于墙钟（帧网格逐帧不变），掉帧时动画略慢、开屏略延长、前沿不跳。校验要有平滑网格等价性 + 掉帧场景（60 fps 3-vsync、120 fps 4-vsync）新 ≤~1.3× vs 旧 2–3×。
- 判定“整段流畅”的新口径（60 fps）：除了多团块 0、推进无尖峰，还要 **每帧淡入帧数 ≥~3**、**任一 ROI 峰值 ≤~1.07× 全段峰值且 ≤~1.28× 均值**、**全段每帧推进 max/median ≤~1.25**；只看“最大帧”或只看一个位置都会漏掉热点。
- 预览/报告：`splash-whole-stroke-60fps-1.6.2-1.6.3-1.6.4.png`、`splash-lower-right-60fps-1.6.3-vs-1.6.4.png`；旧基线 tag 1.6.3。手机侧原因/自查见 README「手机侧（设备/系统）卡顿」一节。

### 开屏“卡顿”第二例：交叉点被起笔预画 → 前沿瞬移（1.6.2 → 1.6.3）

- **症状**：1.6.2 的无穷符号在右环右下 / SE 臂 / 交叉点附近顿一下；逐帧看不是“块太大”，而是新墨迹**分成两个不相连的团块**：60fps t=800.0ms 在 NW 臂 (237,168) 173 质量 + SE 臂 (270,205) 220 质量；t=816.7ms 仍是两团；新墨迹质心推进从约 12 px/帧 跳到 24.9/27.8 px/帧（120fps 791.7/800.0/808.3ms 同样两团）。
- **根因**：面积均匀顺序图 + 起笔在交叉点。起笔 dab 在 190ms 就把整个交叉点 X（距交叉点 ≤17px，约 904 质量）预画好了；笔绕完右环沿 SE 臂回到交叉点时，横穿约 34px 已画好的 X 在“按面积”的参数里**没有新墨迹可分配**，回程耗时为 0 → 前沿从 SE 臂瞬移到 NW 臂。线性进度和“匀速”放大了这个问题；把回程硬塞进时间只会变成停顿。
- **修复**：起笔移到 **NE 臂距交叉点 28px** 处，交叉点 X 留到回程（SE→NW）时连续写出（60fps 733–800ms 四帧 10/192/409/193 质量），闭合段从交叉点沿 NE 臂回起点（已画过，收笔渐隐在 SW 臂/交叉点）。偏移不能太小（起笔会预画更多交叉点）也不能太大（起笔圆头与回程覆盖之间会漏出“晚出”缺口，收尾才补上）：实测 28px 时预画交叉点约 99 质量、晚出缺口约 6 质量。同时按用户要求把无穷进度改为 smoothstep 缓动（两端 0、中段 1.5×，其余层线性），柔边 0.030→0.040 以在最快处仍保持 1.73 帧@60fps 淡入。
- **判定“不卡顿”要一起看三项**：① 逐帧新墨迹的 8 连通团块数恒为 1；② 质心推进无尖峰（本帧/邻域中位；旧 1.6.2 在交叉点为 1.67/1.80，新 1.6.3 为 0.97–1.04）；③ 交叉点 X 在回程连续多帧写出（不是起笔预画 + 回程停顿/瞬移）。只看“每帧墨迹质量”会漏掉这个 bug：1.6.2 的逐帧质量全程恒定 394.5，但前沿瞬移了。
- **工具**：`verify_splash_pacing.py` 已加入团块数、质心推进、交叉点圆盘与多相位检查；`pacing_report.py` 与 `preview/splash-crossing-60fps-old-vs-new.png` 逐帧标出 blobs 与推进。旧基线用 git tag（`1.6.1`=c0a5017、`1.6.2`=89ccbc9）。

### 开屏“卡顿”：先量每帧新墨迹，再看面积参数化、缓动和柔边（1.6.1 → 1.6.2）

- **不要用“每帧新增了多少像素”判断突跳**：柔边里的像素会连续多帧 alpha 上升，像素计数会把柔边算成更大的块。用 **alpha 加权新墨迹质量**（`Σ 墨迹alpha × 本帧 alpha 增量`）或前沿空间推进量；再对照柔边跨了几帧（`feather × duration × fps / 1000`）。
- 1.6.1 左环顶部的“突然出现”是三个因素叠加：① 顺序图按弧长参数化（起笔圆头、交叉点、收笔在面积上都天然不均匀）；② smoothstep 中段 1.5× 速度峰值正好落在左环顶部；③ 0.010 弧长柔边（约 8.5 px）远小于 60fps 每帧推进（约 22 px）。只改其中一项都不够。
- 修复配方（1.6.2）：顺序图按**墨迹面积**均匀重参数化（raw arrival 不截断，起笔圆头径向绽开）+ 四层**线性**进度并重新定时 + 无穷柔边 0.030（淡入约 2 帧）。校验：`tools/verify_infinity_order.py`、`tools/verify_splash_pacing.py`、`tools/pacing_report.py`。
- **末端安全映射**：`alpha = clamp((p - (1-F)*order)/F)`，不是 `(p-order)/F`。后者在 p→1 时最后一条柔边带未淡完，而 `progress >= 1` 分支直接画原图，会让末帧突然补上一大块（60fps 约 390–755 质量，随帧相位；120fps max/mean 可达 2.95）；乘 `(1-F)` 让最后一条带恰好在 p=1 淡完，p=1 时 mask 与完整层逐像素一致。这是继 ColorMatrix 255 单位错误之后第二个“预览看着对、真渲染末帧不一致”的坑；改公式后要同时检查 p=1 与末帧序列。
- 手写词/划线**不要**照搬面积均匀：字形/笔画密度变化会让擦除前沿忽快忽慢，反而像卡顿；保留按笔画路径长度加权的部件时长（实测按墨迹面积重配，词的逐帧峰值从 253 升到 261–317）。它们的单帧峰值只需低于无穷的稳态帧负载即可。
- 时间轴常量在 `SplashView.java`、`tools/render_preview.py`、`tools/make_infinity_order.py`、`tools/verify_infinity_order.py` 多处出现，改一处必须全改；`verify_splash_pacing.py` 会对比 Java 与预览常量/曲线/公式，不一致会报错。

### 透明容器不要用 elevation 投阴影（1.6.0 → 1.6.1）

- 1.1.0 的 `drawer_backdrop` 在 `drawer_container` 内部，容器 elevation 18dp 的阴影被不透明的虚化图盖住；1.3.0 把 `drawer_backdrop` 移到容器外后，容器里只剩透明的 tint 和内容，阴影就从内部透出来。这个框不是模糊图或网页结构。
- 本次排查有效的手段：
  1. 不透明度 100% 对照：框消失，说明它被整块 tint 盖住（不是常驻叠层）。
  2. 用纯洋红替换模糊快照：框仍在，排除“网页卡片透出来”。
  3. 屏幕读数：`backdrop / container / tint / content` 全部是满尺寸约 1296×2964、clip 整块，但 `container elev=68.0`（18dp）、`outlineProvider=bounds`且无背景 → 锁定 elevation 阴影。
  4. 像素几何：亮区约 300dp 宽，正好是 1296px 面板减去左右各约 20dp 的阴影内缘，并非真有一个 300dp 的 View；只凭截图容易误判成“网页卡片”。
- 红线：不要给 `drawer_container` 加回 elevation / outline；详见 `AGENTS.md` 和布局里的注释。
- 版本号：`aapt2 link --version-code/--version-name` 会被 `AndroidManifest.xml` 的显式值覆盖。之前 1.6.0 调试包构建时 `build.sh` 写的是 9 / `1.6.0-debug`，APK 实际仍是 8 / 1.6.0；所以 1.6.1 同时改了 manifest 和 `build.sh`，并以 `aapt2 dump badging` 的实际结果为准。测试包 `1.6.0-fix-debug` 用 versionCode 9，正式 1.6.1 用 versionCode 10，可以直接覆盖。**1.8.0 起改为 `version.properties` 单一来源，manifest 不再写版本号**，见上方 1.8.0 变化与 `AGENTS.md`。

## 设计取舍与已知限制

- **侧栏不投外投影**：`drawer_container` 不设置 elevation / outline。半透明面板加 elevation 会让阴影透过透明内容在面板内侧形成暗框；所以抽屉不再有压在网页上的外投影。若以后要恢复投影，只能加在不透明背景的独立层上，不要加回容器。
- **品牌图使用官网原图而不是重新描摹矢量**：`limitless` 的手写字和上方小记号细节很多，手工重描无法做到「视觉上一样」；直接使用网站原版 PNG 分层，效果与官网一致。
- **应用图标只取无穷符号图层**：其余三个图层不进图标，启动器里只有一个无穷符号；图标可以在圆形/圆角/自适应遮罩下保持安全区。
- **开屏用顺序图揭示原图**：无穷符号不重描、不重画，只在原图上叠加一张按单笔中心线生成的 16 位揭示顺序图。顺序图按**墨迹面积**排序（每 1% 进度揭示等量墨迹）。笔刷从 **NE 臂距交叉点 28px** 处落笔（起笔圆头径向绽开），先画右环、沿 SE 臂回程经过交叉点时把交叉点 X 连续写出、再画左环、沿 SW 臂回到交叉点、最后沿 NE 臂收回到起点；闭合段都是已画墨迹，收笔渐隐在 SW 臂/交叉点。圆头笔刷经过哪里，原图哪里的墨迹就露出来，前沿在每一帧都只有一个连续团块（≥20 质量口径；更早的交叉点起笔方案会出现预画 X 与回程瞬移，不要改回）。无穷符号用温和缓动 `0.6t+0.4(3t²−2t³)`（两端 0.6×、中段 1.2×），手记/手写词/划线线性，四层相邻小幅重叠（重叠 120/90/120 ms，总长 1.75 s），最终合成与原图一致。顺序图和中心线只决定“何时显示”，不改变最终 logo 的像素。动画时钟从第一帧可见绘制开始，启动慢或中途切后台都不会跳过动画；播放头在掉帧时单帧步长有上限（1.25× 中位间隔），首帧/恢复首帧/暂停不计时。**首屏加载串行**：开屏动画期间不加载页面，intro 完成才 `loadInitialPage`（先 `startLoading` 再 `loadUrl`）；加载期间画面切到 ∞ 旋转（每帧 1 次位图绘制），页面就绪/失败/12 s 兜底后 420 ms 淡出。
- **逐帧“加载分块”以墨迹面积为准，速度“中间略快、两头慢、峰值不冒尖”**：无穷符号的 order 和柔边都按墨迹面积（不是弧长）计量；无穷进度用温和缓动（两端 0.6×、中段 1.2×），柔边 0.050、时长 600 ms，60 fps 最快处淡入 1.5 帧（25 ms；120 fps 3.0 帧），逐帧峰值 870/帧（1.30× 均值 670.2），各区峰值 836–865（极差 3.38%）无热点；其他层线性。手写词和划线保留按笔画路径长度的部件权重和直线擦除（它们的墨迹密度随字形变化，按面积均匀会让擦除前沿忽快忽慢）。当前数据：无穷单峰 27.9→870.0@500→12.1；60 fps 词 293.0@1550、划线 169.0@1633.3、手记 93.2@166.7 均低于无穷峰；全片无零新墨迹帧/无停顿，60 fps 总峰值 870.0@500 ms；120 fps 峰 435.0@500 ms、词 237.1@1025 均低于同 fps 无穷峰值。
- **手写词部件完成帧的残余**：手写词的部件完成帧会一次补齐末段柔边；完成帧落在哪个 60/120 fps 帧上由时间轴相位决定，所以峰值随相位变化。当前 60 fps 0 相位词完成帧约 293.0@1550、120 fps 约 237.1@1025（m 完成帧），均明显低于同 fps 无穷峰。这是既有残余：用户未反馈词部卡顿，轮换相位时绝对值不突出。给词加末端安全映射会把 60 fps 峰值推高，调小词柔边（0.22/0.15）可把 120 fps 峰值降到约 160 但会改变手写笔画观感，因此保留；若要彻底消除需改词/划线的擦除公式（把柔边从盒内扫出）并重新定时，留待后续。
- **开屏 1.75 s + 加载 + 420 ms 淡出**：开屏 1.75 s + 420 ms 淡出（层间重叠仍 90–120 ms，无收尾死等）；为了让开屏动画与 WebView 加载彻底解耦，把首屏加载放到开屏之后，加载期显示 ∞ 旋转（轻量加载动画），因此总时长 = 1.75 s + 实际加载 + 0.42 s 淡出。用“页面晚一次加载时间出现”换“开屏整段不被加载争抢”。加载动画不循环重放开屏描边（那会把 saveLayer/ColorMatrix 负载放回加载窗口），只用 ∞ 单张位图旋转；旋转/滑移/溶解继续走限步播放头。串行的边界：intro 播放中切后台会按原语义暂停，页面加载要等 intro 回来后播完才开始（如果并行加载，会在后台先把页面加载好）；隐私框期间 splash 静态停在完整 logo，同意后才进加载态；关闭开屏动画时不经过加载态。
- **悬浮按钮默认显示**：默认进入页面时显示；如果用户改选“默认隐藏”，进入页面时按钮隐藏，向上滑动页面后出现；如果改选“持续显示”，则不再随滚动隐藏。抽屉打开时按钮仍临时隐藏，避免和抽屉重叠。
- **玻璃是固定快照**：所有 Android 版本都在打开抽屉前截取页面，模糊后固定显示，并裁剪到抽屉面板宽度；这样磨砂区域与抽屉严格同尺寸。快照在打开期间不会跟随网页滚动/动画刷新。
- **开屏动画可以关闭**：关闭后不创建可见的 Splash 停留，直接进入网页或隐私提示（不经过加载态）；首次启动的隐私弹窗不会被绕过：隐私未同意时 intro 完成后弹框，同意后才进入加载态并发起 `loadUrl`。
- **菜单图标是自绘矢量而不是位图**：SVG 源和 Android VectorDrawable 同路径，透明背景，默认颜色 `#1E1E1E`，显示在 `#EFEFEF` 纸面上。
- **隐私协议页在应用内**：使用独立 Activity 和 WebView，不依赖系统浏览器；从隐私对话框进入时不会提前记录同意状态，返回后仍在对话框。
- **没有下拉刷新**；用菜单里的「刷新」。
- **下载转交系统浏览器**，不在应用内保存文件。
- **站外链接交给系统浏览器**（隐私页内的站外链接同样处理）。
- 无网络时断网错误页仍可用，重试按钮会重新加载失败地址。
