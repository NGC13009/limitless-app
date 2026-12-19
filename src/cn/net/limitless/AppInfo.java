package cn.net.limitless;

import android.content.Context;
import android.content.pm.PackageManager;

/**
 * 来自已安装 APK 的信息。版本代码与版本名称在项目中只有一个来源
 * （version.properties，由 build.sh 传给 aapt2），因此应用始终读取打包后的
 * 清单值，而不是在 Java 资源中另存一份副本。
 */
final class AppInfo {

    private AppInfo() {
    }

    static String versionName(Context context) {
        try {
            String version = context.getPackageManager()
                    .getPackageInfo(context.getPackageName(), 0).versionName;
            return version != null ? version : "";
        } catch (PackageManager.NameNotFoundException e) {
            return "";
        }
    }
}
