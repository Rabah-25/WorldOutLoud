package org.worldoutloud.phone.nativeapp;

import java.net.URI;

final class Endpoint {
  static String failure(Exception error) {
    String message = error.getMessage();
    return message != null && message.matches("HTTP [0-9]{3}")
        ? message
        : error.getClass().getSimpleName();
  }

  static String origin(String raw) throws Exception {
    URI u = new URI(raw.trim());
    if (!"https".equals(u.getScheme())
        || u.getHost() == null
        || u.getUserInfo() != null
        || u.getQuery() != null
        || u.getFragment() != null
        || !(u.getPath().isEmpty() || u.getPath().equals("/")))
      throw new IllegalArgumentException("Trusted HTTPS origin required");
    return "https://" + u.getRawAuthority();
  }
}
