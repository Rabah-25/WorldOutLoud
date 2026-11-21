package org.worldoutloud.phone.nativeapp;

import static org.junit.Assert.*;

import org.junit.Test;

public class EndpointTest {
  @Test
  public void errorsNeverExposePrivateServerMessages() {
    assertEquals(
        "IOException", Endpoint.failure(new java.io.IOException("Bearer secret credentials")));
    assertEquals("HTTP 401", Endpoint.failure(new java.io.IOException("HTTP 401")));
  }

  @Test
  public void acceptsOnlyTrustedOriginShape() throws Exception {
    assertEquals("https://example.test:443", Endpoint.origin("https://example.test:443/"));
    for (String url :
        new String[] {
          "http://example.test",
          "https://user:password@example.test",
          "https://example.test/path",
          "https://example.test?token=x",
          "https://example.test#x"
        }) {
      try {
        Endpoint.origin(url);
        fail("Invalid origin accepted");
      } catch (IllegalArgumentException expected) {
      }
    }
  }
}
