package cn.net.limitless;

/**
 * 宿主机端对离线快照命名与合成 URL 解析的检查。
 * 由 tools/verify_offline_cache.py 编译并运行。
 */
public final class OfflineStoreTest {

    private static int failures;

    private OfflineStoreTest() {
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
        String url = "https://limitless.net.cn/?p=4952";
        String id = OfflineStore.snapshotId(url);
        check("snapshot id is sha-256 of the trimmed URL",
                "e4e81252113e9f974500c94012813a1e5c1d9232c937b874a62f5e4d633f5c73"
                        .equals(id)
                        && id.equals(OfflineStore.snapshotId("  " + url + "  ")));

        String view = OfflineStore.viewUrl(url);
        check("view URL uses the synthetic snapshots host",
                view.startsWith("https://offline.limitless.local/snapshot/")
                        && view.endsWith(id)
                        && !view.contains("limitless.net.cn?"));

        check("view URL round-trips the snapshot id",
                OfflineStore.isOfflineViewUrl(view)
                        && id.equals(OfflineStore.idFromViewUrl(view))
                        && OfflineStore.isOfflineViewUrl(view + "#section")
                        && id.equals(OfflineStore.idFromViewUrl(view + "#section"))
                        && OfflineStore.isOfflineViewUrl(view + "?from=test")
                        && id.equals(OfflineStore.idFromViewUrl(view + "?from=test")));

        check("different URLs produce different snapshot ids",
                !OfflineStore.snapshotId("https://limitless.net.cn/?p=4905")
                        .equals(OfflineStore.snapshotId("https://limitless.net.cn/?p=4952")));

        check("rejects non-synthetic, short, uppercase and traversing ids",
                !OfflineStore.isOfflineViewUrl("https://limitless.net.cn/?p=4952")
                        && !OfflineStore.isOfflineViewUrl("https://offline.limitless.local/snapshot/")
                        && !OfflineStore.isOfflineViewUrl(
                        "https://offline.limitless.local/snapshot/../../secret")
                        && !OfflineStore.isOfflineViewUrl(view + "x")
                        && !OfflineStore.isOfflineViewUrl(
                        "https://offline.limitless.local/snapshot/" + id.toUpperCase())
                        && OfflineStore.idFromViewUrl(null) == null
                        && OfflineStore.snapshotFileForId(
                        null, "../../etc/passwd") == null);
    }
}
