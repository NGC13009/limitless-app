package cn.net.limitless;

/**
 * 宿主机端对 UpdateInfo 的版本文件解析与版本比较的检查。
 * 由 tools/verify_update.py 使用普通 javac/java 编译并运行。
 */
public final class UpdateInfoTest {

    private static int failures;

    private UpdateInfoTest() {
    }

    private static void check(String name, boolean ok) {
        if (!ok) {
            failures++;
            System.out.println("FAIL  " + name);
        } else {
            System.out.println("PASS  " + name);
        }
    }

    public static void main(String[] args) {
        // 已发布的文件为 UTF-8，可能带有 BOM / CRLF。
        UpdateInfo info = UpdateInfo.parse(
                "\uFEFFv10.0\r\ntest.apk\r\n其他内容\r\n第二行说明\r\n");
        check("parses scoped version + apk name + notes",
                info != null
                        && "10.0".equals(info.version)
                        && "test.apk".equals(info.apkName)
                        && "其他内容\n第二行说明".equals(info.notes));
        check("builds the APK URL under the version file's directory",
                info != null
                        && "https://limitless.net.cn/forDown/LAPP/test.apk"
                                .equals(info.apkUrl));

        // 当前为功能测试发布的文件。
        UpdateInfo live = UpdateInfo.parse(
                "v10.0.1\ntest.apk\nlimitless APP版本更新标识\n");
        check("parses the currently published test file",
                live != null
                        && "10.0.1".equals(live.version)
                        && "test.apk".equals(live.apkName)
                        && "https://limitless.net.cn/forDown/LAPP/test.apk"
                                .equals(live.apkUrl)
                        && "limitless APP版本更新标识".equals(live.notes));

        UpdateInfo noNotes = UpdateInfo.parse("1.2.3\napp.apk");
        check("notes are optional", noNotes != null && noNotes.notes.isEmpty());

        UpdateInfo leadingSlash = UpdateInfo.parse("v1.0\n/test.apk\n");
        check("strips a leading slash from the apk name",
                leadingSlash != null
                        && "test.apk".equals(leadingSlash.apkName)
                        && leadingSlash.notes.isEmpty());

        check("rejects a missing APK line", UpdateInfo.parse("10.0") == null);
        check("rejects a missing version line", UpdateInfo.parse("\napp.apk") == null);
        check("rejects an empty APK name", UpdateInfo.parse("v10.0\n\nnotes") == null);
        check("rejects malformed versions",
                UpdateInfo.parse("ten\napp.apk") == null
                        && UpdateInfo.parse("v1..2\napp.apk") == null
                        && UpdateInfo.parse("1.0-beta\napp.apk") == null);
        check("rejects null input", UpdateInfo.parse(null) == null);

        check("10.0 is newer than 2.0.5",
                UpdateInfo.compareVersions("10.0", "2.0.5") > 0);
        check("v10.0 is newer than 2.0.5",
                UpdateInfo.compareVersions("v10.0", "2.0.5") > 0);
        check("equal versions compare as zero",
                UpdateInfo.compareVersions("2.0.5", "2.0.5") == 0);
        check("missing trailing segments count as zero",
                UpdateInfo.compareVersions("1.0", "1.0.0") == 0);
        check("trailing segment makes a newer patch",
                UpdateInfo.compareVersions("1.0.1", "1.0") > 0);
        check("numeric segments do not compare as strings",
                UpdateInfo.compareVersions("1.10", "1.9") > 0
                        && UpdateInfo.compareVersions("1.9", "1.10") < 0);
        check("older versions compare as negative",
                UpdateInfo.compareVersions("1.0.0", "2.0.5") < 0);
        check("leading zeros are ignored",
                UpdateInfo.compareVersions("1.02", "1.2") == 0);

        if (failures > 0) {
            System.out.println(failures + " FAIL");
            System.exit(1);
        }
        System.out.println("ALL PASS");
    }
}
