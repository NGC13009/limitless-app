package cn.net.limitless;

import android.graphics.Bitmap;

/**
 * 小巧且无依赖的模糊实现，仅作为 Android 8–11（API 26–30）上
 * RenderEffect 不可用时的回退方案。快照会先缩小，在整数域中模糊，
 * 再拉伸回抽屉上方；这对磨砂玻璃背景已足够，并且能避免阻塞 UI 线程。
 */
final class BlurUtils {

    static final class Result {
        final Bitmap bitmap;
        final int targetWidth;
        final int targetHeight;

        Result(Bitmap bitmap, int targetWidth, int targetHeight) {
            this.bitmap = bitmap;
            this.targetWidth = targetWidth;
            this.targetHeight = targetHeight;
        }
    }

    private BlurUtils() {
    }

    static Result blur(Bitmap source, float radiusPx) {
        int targetWidth = source.getWidth();
        int targetHeight = source.getHeight();
        if (radiusPx <= 0.5f) {
            return new Result(source, targetWidth, targetHeight);
        }

        int maxSide = Math.max(targetWidth, targetHeight);
        float scale = Math.min(1f, 420f / (float) maxSide);
        int smallWidth = Math.max(1, Math.round(targetWidth * scale));
        int smallHeight = Math.max(1, Math.round(targetHeight * scale));
        Bitmap small = Bitmap.createScaledBitmap(source, smallWidth, smallHeight, true);
        if (small != source) {
            source.recycle();
        }

        int[] pixels = new int[smallWidth * smallHeight];
        small.getPixels(pixels, 0, smallWidth, 0, 0, smallWidth, smallHeight);
        int radius = Math.max(1, Math.round(radiusPx * scale * 0.9f));
        int[] scratch = new int[pixels.length];
        for (int pass = 0; pass < 3; pass++) {
            boxBlurHorizontal(pixels, scratch, smallWidth, smallHeight, radius);
            boxBlurVertical(scratch, pixels, smallWidth, smallHeight, radius);
        }
        small.setPixels(pixels, 0, smallWidth, 0, 0, smallWidth, smallHeight);
        return new Result(small, targetWidth, targetHeight);
    }

    private static void boxBlurHorizontal(int[] src, int[] dst, int w, int h, int radius) {
        int window = radius * 2 + 1;
        for (int y = 0; y < h; y++) {
            int row = y * w;
            int sumR = 0;
            int sumG = 0;
            int sumB = 0;
            for (int i = -radius; i <= radius; i++) {
                int p = src[row + clamp(i, 0, w - 1)];
                sumR += (p >> 16) & 0xFF;
                sumG += (p >> 8) & 0xFF;
                sumB += p & 0xFF;
            }
            for (int x = 0; x < w; x++) {
                dst[row + x] = 0xFF000000
                        | ((sumR / window) << 16)
                        | ((sumG / window) << 8)
                        | (sumB / window);
                int outgoing = src[row + clamp(x - radius, 0, w - 1)];
                int incoming = src[row + clamp(x + radius + 1, 0, w - 1)];
                sumR += ((incoming >> 16) & 0xFF) - ((outgoing >> 16) & 0xFF);
                sumG += ((incoming >> 8) & 0xFF) - ((outgoing >> 8) & 0xFF);
                sumB += (incoming & 0xFF) - (outgoing & 0xFF);
            }
        }
    }

    private static void boxBlurVertical(int[] src, int[] dst, int w, int h, int radius) {
        int window = radius * 2 + 1;
        for (int x = 0; x < w; x++) {
            int sumR = 0;
            int sumG = 0;
            int sumB = 0;
            for (int i = -radius; i <= radius; i++) {
                int p = src[clamp(i, 0, h - 1) * w + x];
                sumR += (p >> 16) & 0xFF;
                sumG += (p >> 8) & 0xFF;
                sumB += p & 0xFF;
            }
            for (int y = 0; y < h; y++) {
                dst[y * w + x] = 0xFF000000
                        | ((sumR / window) << 16)
                        | ((sumG / window) << 8)
                        | (sumB / window);
                int outgoing = src[clamp(y - radius, 0, h - 1) * w + x];
                int incoming = src[clamp(y + radius + 1, 0, h - 1) * w + x];
                sumR += ((incoming >> 16) & 0xFF) - ((outgoing >> 16) & 0xFF);
                sumG += ((incoming >> 8) & 0xFF) - ((outgoing >> 8) & 0xFF);
                sumB += (incoming & 0xFF) - (outgoing & 0xFF);
            }
        }
    }

    private static int clamp(int value, int min, int max) {
        return Math.max(min, Math.min(max, value));
    }
}
