package cn.net.limitless;

import java.util.regex.Pattern;

/**
 * 从已发布的版本文件读取的更新描述。
 *
 * 该文件是纯 UTF-8 文本：
 *   第 1 行：已发布版本，例如 v1.0.1 或 10.0
 *   第 2 行：位于 {@link #APK_BASE_URL} 之下的 APK 文件名
 *   第 3 行起：可选的更新说明，显示在对话框中
 *
 * 此类是纯 Java（不导入 Android 类），因此解析器和版本比较可以在宿主机上测试。
 */
final class UpdateInfo {

    static final String VERSION_URL =
            "https://limitless.net.cn/forDown/LAPP/version";
    static final String APK_BASE_URL =
            "https://limitless.net.cn/forDown/LAPP/";

    private static final Pattern VERSION_PATTERN =
            Pattern.compile("[0-9]+(\\.[0-9]+)*");

    /** 规范化后的版本号，不含前导 v，例如 10.0。 */
    final String version;
    /** 来自第二行的 APK 文件名，不含前导斜杠。 */
    final String apkName;
    /** 由 APK 基础 URL 和文件名构成的绝对下载 URL。 */
    final String apkUrl;
    /** 从第 3 行起的可选说明；没有说明时为空。 */
    final String notes;

    private UpdateInfo(String version, String apkName, String notes) {
        this.version = version;
        this.apkName = apkName;
        this.apkUrl = APK_BASE_URL + apkName;
        this.notes = notes;
    }

    static UpdateInfo parse(String content) {
        if (content == null) {
            return null;
        }
        if (content.startsWith("\uFEFF")) {
            content = content.substring(1);
        }
        String[] lines = content.split("\r\n|\n|\r", -1);
        if (lines.length < 2) {
            return null;
        }
        String version = normalizeVersion(lines[0]);
        String apkName = lines[1].trim();
        while (apkName.startsWith("/")) {
            apkName = apkName.substring(1);
        }
        if (version == null || apkName.isEmpty()) {
            return null;
        }
        StringBuilder notes = new StringBuilder();
        for (int i = 2; i < lines.length; i++) {
            if (i > 2) {
                notes.append('\n');
            }
            notes.append(lines[i]);
        }
        return new UpdateInfo(version, apkName, notes.toString().trim());
    }

    /** 去除空白和前导 v，并拒绝格式错误的版本号。 */
    static String normalizeVersion(String raw) {
        if (raw == null) {
            return null;
        }
        String value = raw.trim();
        if (value.startsWith("v") || value.startsWith("V")) {
            value = value.substring(1);
        }
        if (value.isEmpty() || !VERSION_PATTERN.matcher(value).matches()) {
            return null;
        }
        return value;
    }

    /**
     * 点分版本号的数值比较：10.0 比 2.0.5 新，1.0 等于 1.0.0。
     * latest 更新时返回正值。
     */
    static int compareVersions(String latest, String current) {
        String left = normalizeVersion(latest);
        String right = normalizeVersion(current);
        if (left == null || right == null) {
            return 0;
        }
        String[] leftParts = left.split("\\.");
        String[] rightParts = right.split("\\.");
        int count = Math.max(leftParts.length, rightParts.length);
        for (int i = 0; i < count; i++) {
            String leftPart = i < leftParts.length ? leftParts[i] : "0";
            String rightPart = i < rightParts.length ? rightParts[i] : "0";
            int compared = compareNumber(leftPart, rightPart);
            if (compared != 0) {
                return compared;
            }
        }
        return 0;
    }

    private static int compareNumber(String left, String right) {
        String a = stripLeadingZeros(left);
        String b = stripLeadingZeros(right);
        if (a.length() != b.length()) {
            return a.length() < b.length() ? -1 : 1;
        }
        int compared = a.compareTo(b);
        return compared < 0 ? -1 : (compared > 0 ? 1 : 0);
    }

    private static String stripLeadingZeros(String value) {
        int index = 0;
        while (index < value.length() - 1 && value.charAt(index) == '0') {
            index++;
        }
        return value.substring(index);
    }
}
