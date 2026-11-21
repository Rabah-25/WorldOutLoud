package org.worldoutloud.phone.nativeapp;

import static org.junit.Assert.*;

import java.nio.ByteBuffer;
import org.junit.Test;

public class FramePlanesTest {
  @Test
  public void copiesInterleavedChromaWithoutPadding() {
    ByteBuffer src = ByteBuffer.wrap(new byte[] {9, 1, 8, 2, 8, 7, 3, 8, 4, 8});
    src.position(1);
    ByteBuffer out = ByteBuffer.allocate(4);
    FramePlanes.copy(src, 5, 2, out, 2, 2, 2);
    assertArrayEquals(new byte[] {1, 2, 3, 4}, out.array());
    assertEquals(1, src.position());
  }

  @Test
  public void copiesLuma() {
    ByteBuffer out = ByteBuffer.allocate(4);
    FramePlanes.copy(ByteBuffer.wrap(new byte[] {1, 2, 9, 3, 4}), 3, 1, out, 2, 2, 2);
    assertArrayEquals(new byte[] {1, 2, 3, 4}, out.array());
  }

  @Test(expected = IllegalArgumentException.class)
  public void rejectsTruncatedPlanes() {
    FramePlanes.copy(ByteBuffer.allocate(2), 4, 2, ByteBuffer.allocate(4), 2, 2, 2);
  }
}
