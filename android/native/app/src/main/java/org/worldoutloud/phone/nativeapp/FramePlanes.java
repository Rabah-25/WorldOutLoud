package org.worldoutloud.phone.nativeapp;

import java.nio.ByteBuffer;

final class FramePlanes {
  static void copy(
      ByteBuffer input,
      int rowStride,
      int pixelStride,
      ByteBuffer out,
      int stride,
      int width,
      int height) {
    if (width < 1
        || height < 1
        || pixelStride < 1
        || rowStride < (width - 1) * pixelStride + 1
        || stride < width) throw new IllegalArgumentException("Invalid YUV plane");
    int base = input.position();
    if (base + (height - 1) * rowStride + (width - 1) * pixelStride >= input.limit()
        || (height - 1) * stride + width > out.limit())
      throw new IllegalArgumentException("Truncated YUV plane");
    for (int y = 0; y < height; y++)
      for (int x = 0; x < width; x++)
        out.put(y * stride + x, input.get(base + y * rowStride + x * pixelStride));
  }

  static void rotate(
      ByteBuffer input,
      int inputStride,
      ByteBuffer output,
      int outputStride,
      int width,
      int height,
      int rotation) {
    if (rotation != 90 && rotation != 180 && rotation != 270)
      throw new IllegalArgumentException("Unsupported rotation");
    for (int y = 0; y < height; y++)
      for (int x = 0; x < width; x++) {
        int dx = rotation == 90 ? height - 1 - y : rotation == 180 ? width - 1 - x : y;
        int dy = rotation == 90 ? x : rotation == 180 ? height - 1 - y : width - 1 - x;
        output.put(dy * outputStride + dx, input.get(y * inputStride + x));
      }
  }
}
