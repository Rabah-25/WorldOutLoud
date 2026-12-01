"""Shared ICE validation, without initializing the application or loading credentials."""

import os

from fastapi import HTTPException


def ice_settings(settings=None):
    settings = os.environ if settings is None else settings
    url = settings.get("WEBRTC_STUN_URL", "stun:stun.cloudflare.com:3478").strip()
    if url and (
        not url.startswith("stun:") or "@" in url or any(c.isspace() for c in url)
    ):
        raise HTTPException(503, "Invalid STUN configuration")
    servers = [{"urls": [url]}] if url else []
    relay = settings.get("WEBRTC_TURN_URL", "").strip()
    username = settings.get("WEBRTC_TURN_USERNAME", "")
    credential = settings.get("WEBRTC_TURN_CREDENTIAL", "")
    if relay or username or credential:
        from urllib.parse import urlsplit

        if settings.get("WEBRTC_TURN_FREE_CONFIRMED") != "true" or not (
            relay and username and credential
        ):
            raise HTTPException(503, "TURN_FREE_ACCESS_NOT_CONFIRMED")
        try:
            scheme, authority = relay.split(":", 1)
            parsed = urlsplit("https://" + authority)
            valid = (
                scheme in ("turn", "turns")
                and parsed.hostname
                and parsed.username is None
                and not parsed.path
                and not parsed.fragment
                and parsed.query in ("", "transport=tcp", "transport=udp")
                and not (scheme == "turns" and parsed.query == "transport=udp")
                and not any(c.isspace() for c in relay)
            )
            parsed.port
        except ValueError:
            valid = False
        if not valid:
            raise HTTPException(503, "INVALID_TURN_ORIGIN")
        servers.append(
            {"urls": [relay], "username": username, "credential": credential}
        )
    return {"iceServers": servers}
