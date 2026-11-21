package org.worldoutloud.phone.nativeapp;

final class RecoveryPolicy {
  private int failures;

  synchronized void reset() {
    failures = 0;
  }

  synchronized long nextDelay() {
    return ++failures > 4 ? -1 : 1000L << failures;
  }
}
