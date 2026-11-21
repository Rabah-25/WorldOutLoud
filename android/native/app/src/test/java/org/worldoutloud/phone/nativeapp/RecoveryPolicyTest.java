package org.worldoutloud.phone.nativeapp;

import static org.junit.Assert.*;

import java.nio.ByteBuffer;
import org.junit.Test;

public class RecoveryPolicyTest {
  @Test
  public void retriesAreBoundedAndReset() {
    RecoveryPolicy p = new RecoveryPolicy();
    for (long d : new long[] {2000, 4000, 8000, 16000, -1, -1}) assertEquals(d, p.nextDelay());
    p.reset();
    assertEquals(2000, p.nextDelay());
  }

  @Test
  public void rotatesPortraitPixelsWithoutReceiverMetadata() {
    byte[] input = {1, 2, 3, 4, 5, 6};
    ByteBuffer out = ByteBuffer.allocate(6);
    FramePlanes.rotate(ByteBuffer.wrap(input), 3, out, 2, 3, 2, 90);
    assertArrayEquals(new byte[] {4, 1, 5, 2, 6, 3}, out.array());
    FramePlanes.rotate(ByteBuffer.wrap(input), 3, out, 3, 3, 2, 180);
    assertArrayEquals(new byte[] {6, 5, 4, 3, 2, 1}, out.array());
    FramePlanes.rotate(ByteBuffer.wrap(input), 3, out, 2, 3, 2, 270);
    assertArrayEquals(new byte[] {3, 6, 2, 5, 1, 4}, out.array());
  }
}
