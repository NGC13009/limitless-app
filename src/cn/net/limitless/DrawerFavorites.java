package cn.net.limitless;

import android.content.Context;
import android.content.SharedPreferences;
import android.net.Uri;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.util.ArrayList;
import java.util.List;

/**
 * 侧边抽屉的 URL 快捷方式。有序列表与其余应用设置保存在同一个
 * SharedPreferences 文件中。内置默认项只在键不存在时写入，
 * 因此移除所有收藏后它们不会再次出现。
 */
final class DrawerFavorites {

    private static final String JSON_TITLE = "title";
    private static final String JSON_URL = "url";
    private static final String JSON_OFFLINE = "offline";
    private static final int MAX_TITLE_LENGTH = 80;

    static final class Favorite {
        final String title;
        final String url;
        final boolean offline;

        Favorite(String title, String url) {
            this(title, url, false);
        }

        Favorite(String title, String url, boolean offline) {
            this.title = title;
            this.url = url;
            this.offline = offline;
        }

        Favorite withTitle(String newTitle) {
            return new Favorite(cleanTitle(newTitle, url), url, offline);
        }

        Favorite withOffline(boolean value) {
            if (offline == value) {
                return this;
            }
            return new Favorite(title, url, value);
        }
    }

    private DrawerFavorites() {
    }

    static List<Favorite> load(Context context) {
        SharedPreferences prefs = AppSettings.prefs(context);
        if (!prefs.contains(AppSettings.KEY_FAVORITES)) {
            List<Favorite> defaults = defaults(context);
            save(context, defaults);
            return defaults;
        }
        return parse(prefs.getString(AppSettings.KEY_FAVORITES, null));
    }

    static void save(Context context, List<Favorite> favorites) {
        JSONArray array = new JSONArray();
        if (favorites != null) {
            for (Favorite favorite : favorites) {
                if (favorite == null || !isSupportedUrl(favorite.url)) {
                    continue;
                }
                try {
                    JSONObject item = new JSONObject();
                    item.put(JSON_TITLE, cleanTitle(favorite.title, favorite.url));
                    item.put(JSON_URL, favorite.url);
                    if (favorite.offline) {
                        item.put(JSON_OFFLINE, true);
                    }
                    array.put(item);
                } catch (JSONException e) {
                    // 格式错误的条目不能导致列表其余部分被丢弃。
                }
            }
        }
        AppSettings.prefs(context).edit()
                .putString(AppSettings.KEY_FAVORITES, array.toString())
                .apply();
    }

    static List<Favorite> defaults(Context context) {
        List<Favorite> favorites = new ArrayList<>();
        favorites.add(new Favorite(
                context.getString(R.string.favorite_default_lhome_title),
                context.getString(R.string.favorite_default_lhome_url)));
        favorites.add(new Favorite(
                context.getString(R.string.favorite_default_fault_title),
                context.getString(R.string.favorite_default_fault_url)));
        favorites.add(new Favorite(
                context.getString(R.string.favorite_default_tools_title),
                context.getString(R.string.favorite_default_tools_url)));
        return favorites;
    }

    static int indexOfUrl(List<Favorite> favorites, String url) {
        if (favorites == null || url == null) {
            return -1;
        }
        for (int i = 0; i < favorites.size(); i++) {
            Favorite favorite = favorites.get(i);
            if (favorite != null && url.equals(favorite.url)) {
                return i;
            }
        }
        return -1;
    }

    static boolean isSupportedUrl(String url) {
        if (url == null) {
            return false;
        }
        Uri uri = Uri.parse(url.trim());
        String scheme = uri.getScheme();
        return "http".equalsIgnoreCase(scheme)
                || "https".equalsIgnoreCase(scheme);
    }

    static String cleanTitle(String title, String url) {
        String value = title == null ? "" : title.trim();
        if (value.isEmpty()) {
            String host = Uri.parse(url == null ? "" : url).getHost();
            value = host == null || host.isEmpty()
                    ? (url == null ? "" : url) : host;
        }
        if (value.length() > MAX_TITLE_LENGTH) {
            value = value.substring(0, MAX_TITLE_LENGTH);
        }
        return value;
    }

    private static List<Favorite> parse(String raw) {
        List<Favorite> favorites = new ArrayList<>();
        if (raw == null) {
            return favorites;
        }
        try {
            JSONArray array = new JSONArray(raw);
            for (int i = 0; i < array.length(); i++) {
                JSONObject item = array.optJSONObject(i);
                if (item == null) {
                    continue;
                }
                String url = item.optString(JSON_URL, "").trim();
                if (!isSupportedUrl(url)) {
                    continue;
                }
                String title = cleanTitle(item.optString(JSON_TITLE, ""), url);
                boolean offline = item.optBoolean(JSON_OFFLINE, false);
                favorites.add(new Favorite(title, url, offline));
            }
        } catch (JSONException e) {
            // 数据损坏时显示空的收藏区，而不是让抽屉崩溃；
            // 已存储的值保持不变。
        }
        return favorites;
    }
}
