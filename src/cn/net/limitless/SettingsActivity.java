package cn.net.limitless;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Intent;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.os.Bundle;
import android.os.SystemClock;
import android.text.SpannableStringBuilder;
import android.text.Spanned;
import android.text.TextPaint;
import android.text.method.LinkMovementMethod;
import android.text.style.ClickableSpan;
import android.text.style.StyleSpan;
import android.view.Gravity;
import android.view.View;
import android.view.Window;
import android.view.inputmethod.InputMethodManager;
import android.widget.Button;
import android.widget.EditText;
import android.widget.FrameLayout;
import android.widget.ImageButton;
import android.widget.LinearLayout;
import android.widget.RadioGroup;
import android.widget.SeekBar;
import android.widget.Switch;
import android.widget.TextView;
import android.widget.Toast;

import java.util.ArrayList;
import java.util.List;

/**
 * 原生设置页。每项更改都会立即写入 SharedPreferences，
 * 并由 MainActivity 在 onResume() 中读取生效。
 */
public class SettingsActivity extends Activity {

    private static final int[] PRESET_COLORS = {
            0xFFEFEFEF,
            0xFFFFFFFF,
            0xFFD9D4C7,
            0xFFE7EEF4,
            0xFF1E1E1E,
            0xFF5B6B7A,
    };

    private static final int[] DRAWER_VISIBILITY_SWITCH_IDS = {
            R.id.drawer_visible_refresh,
            R.id.drawer_visible_share,
            R.id.drawer_visible_copy,
            R.id.drawer_visible_offline_cache,
            R.id.drawer_visible_browser,
            R.id.drawer_visible_exit,
    };

    private static final int[] CARD_IDS = {
            R.id.settings_card_appearance,
            R.id.settings_card_drawer_items,
            R.id.settings_card_gesture,
            R.id.settings_card_ball,
            R.id.settings_card_splash,
            R.id.settings_card_haptics,
            R.id.settings_card_update,
            R.id.settings_card_other,
    };

    private final List<FrameLayout> swatchHolders = new ArrayList<>();

    private TextView currentColorHex;
    private TextView opacityValue;
    private TextView blurValue;
    private TextView widthValue;
    private TextView favoriteLongPressValue;
    private View currentColorSwatch;
    private LinearLayout swatchContainer;
    private EditText colorInput;
    private Button colorApplyButton;
    private Button resetButton;
    private SeekBar opacitySeek;
    private SeekBar blurSeek;
    private SeekBar widthSeek;
    private SeekBar favoriteLongPressSeek;
    private RadioGroup ballVisibilityGroup;
    private RadioGroup gestureModeGroup;
    private Switch splashAnimationSwitch;
    private Switch hapticsSwitch;
    private Switch autoUpdateSwitch;
    private RadioGroup hapticsStrengthGroup;

    private int selectedColor = AppSettings.DEFAULT_MENU_COLOR;
    private long lastSliderHapticAt;
    private boolean autoUpdateListenerSuppressed;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_settings);
        applySystemBars();
        applyCardClipping();
        bindViews();
        bindStaticActions();
        populateSwatches();
        loadValues();
        bindValueListeners();
        updateColorUi(true);
        updateValueLabels();
    }

    @Override
    protected void onResume() {
        super.onResume();
        Haptics.setAnchor(getWindow().getDecorView());
        UpdateManager.resumePendingInstall(this);
    }

    /** 让卡片子视图（例如“其他”分区的行水波纹）按卡片圆角轮廓裁切。 */
    private void applyCardClipping() {
        for (int id : CARD_IDS) {
            View card = findViewById(id);
            if (card != null) {
                card.setClipToOutline(true);
            }
        }
    }

    private void bindViews() {
        ImageButton back = findViewById(R.id.settings_back);
        back.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                Haptics.play(SettingsActivity.this, Haptics.NAV_BACK);
                finish();
            }
        });

        currentColorHex = findViewById(R.id.current_color_hex);
        opacityValue = findViewById(R.id.opacity_value);
        blurValue = findViewById(R.id.blur_value);
        widthValue = findViewById(R.id.width_value);
        favoriteLongPressValue = findViewById(R.id.favorite_long_press_value);
        currentColorSwatch = findViewById(R.id.current_color_swatch);
        swatchContainer = findViewById(R.id.color_swatches);
        colorInput = findViewById(R.id.color_hex_input);
        colorApplyButton = findViewById(R.id.color_apply);
        resetButton = findViewById(R.id.reset_appearance);
        opacitySeek = findViewById(R.id.opacity_seek);
        blurSeek = findViewById(R.id.blur_seek);
        widthSeek = findViewById(R.id.width_seek);
        favoriteLongPressSeek = findViewById(R.id.favorite_long_press_seek);
        favoriteLongPressSeek.setMax(
                (AppSettings.MAX_FAVORITE_LONG_PRESS_MS
                        - AppSettings.MIN_FAVORITE_LONG_PRESS_MS)
                        / AppSettings.FAVORITE_LONG_PRESS_STEP_MS);
        ballVisibilityGroup = findViewById(R.id.ball_visibility_group);
        gestureModeGroup = findViewById(R.id.gesture_mode_group);
        splashAnimationSwitch = findViewById(R.id.splash_animation_switch);
        hapticsSwitch = findViewById(R.id.haptics_switch);
        autoUpdateSwitch = findViewById(R.id.auto_update_switch);
        hapticsStrengthGroup = findViewById(R.id.haptics_strength_group);
    }

    private void bindStaticActions() {
        colorApplyButton.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                applyHexColor();
            }
        });

        resetButton.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                Haptics.play(SettingsActivity.this, Haptics.TAP);
                confirmReset();
            }
        });

        findViewById(R.id.settings_user_agreement_row).setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                Haptics.play(SettingsActivity.this, Haptics.TAP);
                openUserAgreementPage();
            }
        });

        findViewById(R.id.settings_privacy_row).setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                Haptics.play(SettingsActivity.this, Haptics.TAP);
                openPrivacyPage();
            }
        });

        findViewById(R.id.settings_app_filing_row).setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                Haptics.play(SettingsActivity.this, Haptics.TAP);
                showAppFilingDialog();
            }
        });

        findViewById(R.id.settings_about_row).setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                Haptics.play(SettingsActivity.this, Haptics.TAP);
                AboutDialog.show(SettingsActivity.this);
            }
        });

        findViewById(R.id.settings_check_update).setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                Haptics.play(SettingsActivity.this, Haptics.TAP);
                UpdateManager.checkForUpdate(SettingsActivity.this, true);
            }
        });
    }

    private void loadValues() {
        selectedColor = AppSettings.getMenuColor(this);
        opacitySeek.setProgress(AppSettings.getMenuOpacity(this));
        blurSeek.setProgress(AppSettings.getMenuBlurDp(this));
        widthSeek.setProgress(AppSettings.getMenuWidthPercent(this)
                - AppSettings.MIN_MENU_WIDTH);
        int longPressProgress = Math.round(
                (AppSettings.getFavoriteLongPressMs(this)
                        - AppSettings.MIN_FAVORITE_LONG_PRESS_MS)
                        / (float) AppSettings.FAVORITE_LONG_PRESS_STEP_MS);
        favoriteLongPressSeek.setProgress(Math.max(0,
                Math.min(favoriteLongPressSeek.getMax(), longPressProgress)));
        int visibility = AppSettings.getBallVisibility(this);
        ballVisibilityGroup.check(visibility == AppSettings.BALL_VISIBILITY_HIDE
                ? R.id.ball_visibility_hide
                : visibility == AppSettings.BALL_VISIBILITY_ALWAYS
                ? R.id.ball_visibility_always
                : R.id.ball_visibility_show);
        gestureModeGroup.check(AppSettings.getGestureMode(this) == AppSettings.GESTURE_DRAWER
                ? R.id.gesture_mode_drawer
                : R.id.gesture_mode_web);
        splashAnimationSwitch.setChecked(AppSettings.isSplashAnimationEnabled(this));
        hapticsSwitch.setChecked(AppSettings.isHapticsEnabled(this));
        autoUpdateSwitch.setChecked(AppSettings.isAutoUpdateEnabled(this));
        int strength = AppSettings.getHapticsStrength(this);
        hapticsStrengthGroup.check(strength == AppSettings.HAPTICS_SOFT
                ? R.id.haptics_strength_soft
                : strength == AppSettings.HAPTICS_STRONG
                ? R.id.haptics_strength_strong
                : R.id.haptics_strength_normal);
        for (int i = 0; i < DRAWER_VISIBILITY_SWITCH_IDS.length; i++) {
            Switch toggle = findViewById(DRAWER_VISIBILITY_SWITCH_IDS[i]);
            toggle.setChecked(AppSettings.isDrawerItemVisible(this,
                    AppSettings.HIDEABLE_DRAWER_ITEMS[i]));
        }
    }

    private void bindValueListeners() {
        opacitySeek.setOnSeekBarChangeListener(new SimpleSeekListener() {
            @Override
            public void onProgressChanged(SeekBar seekBar, int progress, boolean fromUser) {
                AppSettings.setMenuOpacity(SettingsActivity.this, progress);
                updateValueLabels();
                if (fromUser) {
                    playSliderTick();
                }
            }
        });

        blurSeek.setOnSeekBarChangeListener(new SimpleSeekListener() {
            @Override
            public void onProgressChanged(SeekBar seekBar, int progress, boolean fromUser) {
                AppSettings.setMenuBlurDp(SettingsActivity.this, progress);
                updateValueLabels();
                if (fromUser) {
                    playSliderTick();
                }
            }
        });

        widthSeek.setOnSeekBarChangeListener(new SimpleSeekListener() {
            @Override
            public void onProgressChanged(SeekBar seekBar, int progress, boolean fromUser) {
                AppSettings.setMenuWidthPercent(SettingsActivity.this,
                        AppSettings.MIN_MENU_WIDTH + progress);
                updateValueLabels();
                if (fromUser) {
                    playSliderTick();
                }
            }
        });

        favoriteLongPressSeek.setOnSeekBarChangeListener(new SimpleSeekListener() {
            @Override
            public void onProgressChanged(SeekBar seekBar, int progress, boolean fromUser) {
                int value = Math.min(AppSettings.MAX_FAVORITE_LONG_PRESS_MS,
                        AppSettings.MIN_FAVORITE_LONG_PRESS_MS
                                + progress * AppSettings.FAVORITE_LONG_PRESS_STEP_MS);
                AppSettings.setFavoriteLongPressMs(SettingsActivity.this, value);
                updateValueLabels();
                if (fromUser) {
                    playSliderTick();
                }
            }
        });

        ballVisibilityGroup.setOnCheckedChangeListener((group, checkedId) -> {
            int mode;
            if (checkedId == R.id.ball_visibility_hide) {
                mode = AppSettings.BALL_VISIBILITY_HIDE;
            } else if (checkedId == R.id.ball_visibility_always) {
                mode = AppSettings.BALL_VISIBILITY_ALWAYS;
            } else {
                mode = AppSettings.BALL_VISIBILITY_SHOW;
            }
            AppSettings.setBallVisibility(SettingsActivity.this, mode);
            Haptics.play(SettingsActivity.this, Haptics.SELECT);
        });

        gestureModeGroup.setOnCheckedChangeListener((group, checkedId) -> {
            AppSettings.setGestureMode(SettingsActivity.this,
                    checkedId == R.id.gesture_mode_drawer
                            ? AppSettings.GESTURE_DRAWER
                            : AppSettings.GESTURE_WEB_NAVIGATION);
            Haptics.play(SettingsActivity.this, Haptics.SELECT);
        });

        splashAnimationSwitch.setOnCheckedChangeListener((buttonView, isChecked) -> {
            AppSettings.setSplashAnimationEnabled(SettingsActivity.this, isChecked);
            Haptics.play(SettingsActivity.this,
                    isChecked ? Haptics.TOGGLE_ON : Haptics.TOGGLE_OFF);
        });

        hapticsSwitch.setOnCheckedChangeListener((buttonView, isChecked) -> {
            if (isChecked) {
                AppSettings.setHapticsEnabled(SettingsActivity.this, true);
                Haptics.play(SettingsActivity.this, Haptics.TOGGLE_ON);
            } else {
                // 在反馈仍启用时播放关闭确认，然后再持久化禁用状态。
                Haptics.play(SettingsActivity.this, Haptics.TOGGLE_OFF);
                AppSettings.setHapticsEnabled(SettingsActivity.this, false);
            }
        });

        hapticsStrengthGroup.setOnCheckedChangeListener((group, checkedId) -> {
            int strength;
            if (checkedId == R.id.haptics_strength_soft) {
                strength = AppSettings.HAPTICS_SOFT;
            } else if (checkedId == R.id.haptics_strength_strong) {
                strength = AppSettings.HAPTICS_STRONG;
            } else {
                strength = AppSettings.HAPTICS_NORMAL;
            }
            AppSettings.setHapticsStrength(SettingsActivity.this, strength);
            Haptics.play(SettingsActivity.this, Haptics.TAP);
        });

        autoUpdateSwitch.setOnCheckedChangeListener((buttonView, isChecked) -> {
            if (autoUpdateListenerSuppressed) {
                return;
            }
            if (isChecked) {
                AppSettings.setAutoUpdateEnabled(SettingsActivity.this, true);
                Haptics.play(SettingsActivity.this, Haptics.TOGGLE_ON);
            } else {
                // 在用户确认关闭自动检查之前保持开关开启；恢复视觉状态时
                // 监听器不能陷入循环。
                autoUpdateListenerSuppressed = true;
                buttonView.setChecked(true);
                autoUpdateListenerSuppressed = false;
                confirmDisableAutoUpdate();
            }
        });

        for (int i = 0; i < DRAWER_VISIBILITY_SWITCH_IDS.length; i++) {
            final String itemId = AppSettings.HIDEABLE_DRAWER_ITEMS[i];
            Switch toggle = findViewById(DRAWER_VISIBILITY_SWITCH_IDS[i]);
            toggle.setOnCheckedChangeListener((buttonView, isChecked) -> {
                AppSettings.setDrawerItemVisible(SettingsActivity.this, itemId, isChecked);
                Haptics.play(SettingsActivity.this,
                        isChecked ? Haptics.TOGGLE_ON : Haptics.TOGGLE_OFF);
            });
        }
    }

    /** 滑块的刻度触感，经过限频，让拖动有质感而不显得嘈杂。 */
    private void playSliderTick() {
        long now = SystemClock.uptimeMillis();
        if (now - lastSliderHapticAt < 55L) {
            return;
        }
        lastSliderHapticAt = now;
        Haptics.play(this, Haptics.SLIDER_TICK);
    }

    private void updateValueLabels() {
        opacityValue.setText(getString(R.string.settings_value_percent, opacitySeek.getProgress()));
        blurValue.setText(getString(R.string.settings_value_dp, blurSeek.getProgress()));
        widthValue.setText(getString(R.string.settings_value_percent,
                AppSettings.MIN_MENU_WIDTH + widthSeek.getProgress()));
        int longPressMs = Math.min(AppSettings.MAX_FAVORITE_LONG_PRESS_MS,
                AppSettings.MIN_FAVORITE_LONG_PRESS_MS
                        + favoriteLongPressSeek.getProgress()
                        * AppSettings.FAVORITE_LONG_PRESS_STEP_MS);
        favoriteLongPressValue.setText(getString(R.string.settings_value_ms, longPressMs));
    }

    // ---------------------------------------------------------------------
    // 颜色
    // ---------------------------------------------------------------------

    private void populateSwatches() {
        int size = dp(34);
        int circleSize = dp(26);
        for (int i = 0; i < PRESET_COLORS.length; i++) {
            final int color = PRESET_COLORS[i];
            FrameLayout holder = new FrameLayout(this);
            LinearLayout.LayoutParams holderParams = new LinearLayout.LayoutParams(size, size);
            if (i > 0) {
                holderParams.setMarginStart(dp(8));
            }
            holder.setLayoutParams(holderParams);
            holder.setClickable(true);
            holder.setFocusable(true);
            holder.setContentDescription(AppSettings.colorToHex(color));

            View circle = new View(this);
            GradientDrawable circleBg = new GradientDrawable();
            circleBg.setShape(GradientDrawable.OVAL);
            circleBg.setColor(color);
            circleBg.setStroke(dp(1), 0x331E1E1E);
            circle.setBackground(circleBg);
            FrameLayout.LayoutParams circleParams = new FrameLayout.LayoutParams(
                    circleSize, circleSize, Gravity.CENTER);
            holder.addView(circle, circleParams);

            holder.setOnClickListener(new View.OnClickListener() {
                @Override
                public void onClick(View v) {
                    selectedColor = color;
                    AppSettings.setMenuColor(SettingsActivity.this, color);
                    Haptics.play(SettingsActivity.this, Haptics.SELECT);
                    updateColorUi(true);
                }
            });
            swatchContainer.addView(holder);
            swatchHolders.add(holder);
        }
    }

    private void updateColorUi(boolean syncInput) {
        String hex = AppSettings.colorToHex(selectedColor);
        currentColorHex.setText(hex);
        GradientDrawable current = new GradientDrawable();
        current.setShape(GradientDrawable.RECTANGLE);
        current.setCornerRadius(dp(9));
        current.setColor(selectedColor);
        current.setStroke(dp(1), 0x331E1E1E);
        currentColorSwatch.setBackground(current);
        if (syncInput) {
            colorInput.setText(hex);
        }
        for (int i = 0; i < swatchHolders.size(); i++) {
            boolean selected = (PRESET_COLORS[i] & 0xFFFFFF) == (selectedColor & 0xFFFFFF);
            if (selected) {
                GradientDrawable ring = new GradientDrawable();
                ring.setShape(GradientDrawable.OVAL);
                ring.setColor(Color.TRANSPARENT);
                ring.setStroke(dp(2), 0xFF1E1E1E);
                swatchHolders.get(i).setBackground(ring);
            } else {
                swatchHolders.get(i).setBackground(null);
            }
        }
    }

    private void applyHexColor() {
        int parsed = AppSettings.parseHexColor(colorInput.getText().toString());
        if (parsed == -1) {
            Haptics.play(this, Haptics.ERROR);
            colorInput.setError(getString(R.string.settings_color_invalid));
            return;
        }
        colorInput.setError(null);
        selectedColor = parsed;
        AppSettings.setMenuColor(this, parsed);
        Haptics.play(this, Haptics.SUCCESS);
        colorInput.setText(AppSettings.colorToHex(parsed));
        updateColorUi(false);
        hideKeyboard();
    }

    // ---------------------------------------------------------------------
    // 重置与其他行
    // ---------------------------------------------------------------------

    private void confirmReset() {
        new AlertDialog.Builder(this)
                .setTitle(R.string.settings_reset_confirm_title)
                .setMessage(R.string.settings_reset_confirm_message)
                .setNegativeButton(R.string.settings_reset_confirm_cancel,
                        (dialog, which) -> Haptics.play(this, Haptics.TAP))
                .setPositiveButton(R.string.settings_reset_confirm_ok,
                        (dialog, which) -> {
                            Haptics.play(SettingsActivity.this, Haptics.SUCCESS);
                            AppSettings.resetMenuAppearance(SettingsActivity.this);
                            selectedColor = AppSettings.getMenuColor(SettingsActivity.this);
                            opacitySeek.setProgress(AppSettings.getMenuOpacity(SettingsActivity.this));
                            blurSeek.setProgress(AppSettings.getMenuBlurDp(SettingsActivity.this));
                            widthSeek.setProgress(AppSettings.getMenuWidthPercent(SettingsActivity.this)
                                    - AppSettings.MIN_MENU_WIDTH);
                            updateColorUi(true);
                            updateValueLabels();
                            Toast.makeText(SettingsActivity.this, R.string.settings_restored,
                                    Toast.LENGTH_SHORT).show();
                        })
                .show();
    }

    private void confirmDisableAutoUpdate() {
        new AlertDialog.Builder(this)
                .setTitle(R.string.settings_auto_update_off_title)
                .setMessage(R.string.settings_auto_update_off_message)
                .setNegativeButton(R.string.update_cancel,
                        (dialog, which) -> Haptics.play(this, Haptics.TAP))
                .setPositiveButton(R.string.settings_auto_update_off_confirm,
                        (dialog, which) -> {
                            AppSettings.setAutoUpdateEnabled(
                                    SettingsActivity.this, false);
                            autoUpdateListenerSuppressed = true;
                            autoUpdateSwitch.setChecked(false);
                            autoUpdateListenerSuppressed = false;
                            Haptics.play(SettingsActivity.this,
                                    Haptics.TOGGLE_OFF);
                        })
                .show();
    }

    private void openUserAgreementPage() {
        PrivacyActivity.start(this, PrivacyActivity.DOCUMENT_USER_AGREEMENT);
        overridePendingTransition(android.R.anim.fade_in, android.R.anim.fade_out);
    }

    private void openPrivacyPage() {
        PrivacyActivity.start(this, PrivacyActivity.DOCUMENT_PRIVACY);
        overridePendingTransition(android.R.anim.fade_in, android.R.anim.fade_out);
    }

    private void showAppFilingDialog() {
        final int linkColor = getColor(R.color.ink);
        SpannableStringBuilder content = new SpannableStringBuilder();
        content.append(getString(R.string.settings_app_filing_icp_label));
        int linkStart = content.length();
        content.append(getString(R.string.settings_app_filing_icp_number));
        int linkEnd = content.length();
        content.setSpan(new StyleSpan(Typeface.BOLD), linkStart, linkEnd,
                Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
        content.setSpan(new ClickableSpan() {
            @Override
            public void onClick(View widget) {
                Haptics.play(SettingsActivity.this, Haptics.LINK);
                openExternal(getString(R.string.settings_app_filing_icp_url));
            }

            @Override
            public void updateDrawState(TextPaint ds) {
                ds.setColor(linkColor);
                ds.setUnderlineText(false);
            }
        }, linkStart, linkEnd, Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
        content.append("\n")
                .append(getString(R.string.settings_app_filing_police));

        AlertDialog filingDialog = new AlertDialog.Builder(this)
                .setTitle(R.string.settings_app_filing)
                .setMessage(content)
                .setPositiveButton(R.string.about_close,
                        (dialog, which) -> Haptics.play(this, Haptics.TAP))
                .show();
        TextView messageView = filingDialog.findViewById(android.R.id.message);
        if (messageView != null) {
            messageView.setMovementMethod(LinkMovementMethod.getInstance());
            messageView.setHighlightColor(Color.TRANSPARENT);
        }
    }

    private void openExternal(String url) {
        try {
            startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(url)));
        } catch (Exception e) {
            Toast.makeText(this, R.string.no_app_for_link, Toast.LENGTH_SHORT).show();
        }
    }

    private void hideKeyboard() {
        InputMethodManager imm = (InputMethodManager) getSystemService(INPUT_METHOD_SERVICE);
        if (imm != null) {
            imm.hideSoftInputFromWindow(colorInput.getWindowToken(), 0);
        }
        colorInput.clearFocus();
    }

    private void applySystemBars() {
        Window window = getWindow();
        int color = getColor(R.color.splash_bg);
        window.setStatusBarColor(color);
        window.setNavigationBarColor(color);
        int flags = window.getDecorView().getSystemUiVisibility();
        flags |= View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR;
        flags |= View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR;
        window.getDecorView().setSystemUiVisibility(flags);
    }

    @Override
    public void onBackPressed() {
        Haptics.play(this, Haptics.NAV_BACK);
        super.onBackPressed();
    }

    private int dp(float value) {
        return Math.round(value * getResources().getDisplayMetrics().density);
    }

    private abstract class SimpleSeekListener implements SeekBar.OnSeekBarChangeListener {
        @Override
        public void onStartTrackingTouch(SeekBar seekBar) {
            Haptics.play(SettingsActivity.this, Haptics.DRAG_START);
        }

        @Override
        public void onStopTrackingTouch(SeekBar seekBar) {
        }
    }
}
