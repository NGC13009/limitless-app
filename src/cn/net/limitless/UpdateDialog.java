package cn.net.limitless;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Context;
import android.graphics.Paint;
import android.view.View;
import android.widget.Button;
import android.widget.ProgressBar;
import android.widget.TextView;
import android.widget.Toast;

import java.io.File;

/**
 * 更新提示框：当前版本/最新版本、可复制的下载 URL、可选的更新说明，
 * 以及三个操作（更新、忽略此版本、关闭）。
 */
final class UpdateDialog {

    private UpdateDialog() {
    }

    static void show(final Activity activity, final UpdateInfo info) {
        if (activity == null || activity.isFinishing() || activity.isDestroyed()) {
            return;
        }
        View content = activity.getLayoutInflater()
                .inflate(R.layout.dialog_update, null);
        TextView currentView = content.findViewById(R.id.update_current_version);
        TextView latestView = content.findViewById(R.id.update_latest_version);
        final TextView urlView = content.findViewById(R.id.update_download_url);
        TextView notesLabel = content.findViewById(R.id.update_notes_label);
        TextView notesView = content.findViewById(R.id.update_notes);
        final ProgressBar progress =
                content.findViewById(R.id.update_progress);
        final TextView status = content.findViewById(R.id.update_status);

        currentView.setText(activity.getString(R.string.update_current_version,
                AppInfo.versionName(activity)));
        latestView.setText(activity.getString(R.string.update_latest_version,
                info.version));
        urlView.setText(info.apkUrl);
        urlView.setPaintFlags(urlView.getPaintFlags()
                | Paint.UNDERLINE_TEXT_FLAG);
        urlView.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                ClipboardManager clipboard = (ClipboardManager) activity
                        .getSystemService(Context.CLIPBOARD_SERVICE);
                if (clipboard != null) {
                    clipboard.setPrimaryClip(ClipData.newPlainText(
                            activity.getString(R.string.update_download_link),
                            info.apkUrl));
                }
                Haptics.play(activity, Haptics.SUCCESS);
                Toast.makeText(activity, R.string.update_url_copied,
                        Toast.LENGTH_SHORT).show();
            }
        });
        if (info.notes == null || info.notes.isEmpty()) {
            notesLabel.setVisibility(View.GONE);
            notesView.setVisibility(View.GONE);
        } else {
            notesView.setText(info.notes);
        }

        final AlertDialog dialog = new AlertDialog.Builder(activity)
                .setIcon(R.drawable.logo_infinity)
                .setTitle(R.string.update_dialog_title)
                .setView(content)
                .setPositiveButton(R.string.update_button_update,
                        (d, which) -> {
                        })
                .setNeutralButton(R.string.update_button_ignore,
                        (d, which) -> {
                        })
                .setNegativeButton(R.string.update_button_close,
                        (d, which) -> {
                        })
                .create();
        dialog.show();

        final Button updateButton =
                dialog.getButton(AlertDialog.BUTTON_POSITIVE);
        final Button ignoreButton =
                dialog.getButton(AlertDialog.BUTTON_NEUTRAL);
        final Button closeButton =
                dialog.getButton(AlertDialog.BUTTON_NEGATIVE);
        final boolean[] downloading = {false};

        updateButton.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                if (downloading[0]) {
                    return;
                }
                Haptics.play(activity, Haptics.TAP);
                downloading[0] = true;
                updateButton.setEnabled(false);
                ignoreButton.setEnabled(false);
                closeButton.setEnabled(false);
                updateButton.setText(R.string.update_button_downloading);
                progress.setVisibility(View.VISIBLE);
                progress.setIndeterminate(true);
                status.setVisibility(View.VISIBLE);
                status.setText(R.string.update_downloading);
                UpdateManager.downloadApk(activity, info,
                        new UpdateManager.DownloadCallback() {
                            @Override
                            public void onProgress(long downloaded, long total) {
                                if (!dialog.isShowing()) {
                                    return;
                                }
                                if (total > 0) {
                                    long percent =
                                            Math.min(100L, downloaded * 100L / total);
                                    progress.setIndeterminate(false);
                                    progress.setProgress((int) percent);
                                    status.setText(activity.getString(
                                            R.string.update_downloading_percent,
                                            (int) percent));
                                } else {
                                    progress.setIndeterminate(true);
                                    status.setText(activity.getString(
                                            R.string.update_downloading_bytes,
                                            downloaded / 1024L));
                                }
                            }

                            @Override
                            public void onFinished(File apk, int errorRes) {
                                downloading[0] = false;
                                if (apk != null && errorRes == 0) {
                                    if (dialog.isShowing()) {
                                        dialog.dismiss();
                                    }
                                    UpdateManager.installApk(activity, apk);
                                    return;
                                }
                                int messageRes = errorRes != 0
                                        ? errorRes
                                        : R.string.update_download_failed;
                                if (activity.isFinishing()
                                        || activity.isDestroyed()) {
                                    return;
                                }
                                Toast.makeText(activity, messageRes,
                                        Toast.LENGTH_SHORT).show();
                                Haptics.play(activity, Haptics.ERROR);
                                if (dialog.isShowing()) {
                                    updateButton.setEnabled(true);
                                    ignoreButton.setEnabled(true);
                                    closeButton.setEnabled(true);
                                    updateButton.setText(
                                            R.string.update_button_update);
                                    progress.setVisibility(View.GONE);
                                    status.setText(messageRes);
                                }
                            }
                        });
            }
        });

        ignoreButton.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                Haptics.play(activity, Haptics.SELECT);
                AppSettings.setIgnoredUpdateVersion(activity, info.version);
                Toast.makeText(activity, R.string.update_ignored,
                        Toast.LENGTH_SHORT).show();
                dialog.dismiss();
            }
        });

        closeButton.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                Haptics.play(activity, Haptics.TAP);
                dialog.dismiss();
            }
        });
    }
}
