"""Classify observed adapters; never assume a hotspot subnet or change the network."""

import ipaddress


def report(adapters, listeners=(), firewalls=()):
    interfaces = []
    for adapter in adapters:
        row = dict(adapter)
        row["usable_ipv4"] = []
        for value in adapter.get("ipv4", []):
            try:
                ip = ipaddress.ip_address(value)
            except ValueError:
                continue
            if ip.version == 4 and not (
                ip.is_loopback or ip.is_link_local or ip.is_unspecified
            ):
                row["usable_ipv4"].append(str(ip))
        text = (
            adapter.get("alias", "") + " " + adapter.get("description", "")
        ).casefold()
        row["kind"] = (
            "hotspot"
            if "wi-fi direct" in text
            else "virtual"
            if any(
                x in text
                for x in (
                    "vmware",
                    "hyper-v",
                    "vethernet",
                    "vpn",
                    "tap-",
                    "wireguard",
                    "loopback",
                )
            )
            else "uplink"
            if any(adapter.get("gateway") or []) and row["usable_ipv4"]
            else "lan"
        )
        interfaces.append(row)
    hotspots = [
        ip
        for row in interfaces
        if row["kind"] == "hotspot"
        for ip in row["usable_ipv4"]
    ]
    return {
        "firewall_profiles": list(firewalls),
        "firewall_status": "observed profiles; UDP media reachability unverified"
        if firewalls
        else "unavailable; no firewall changes made",
        "interfaces": interfaces,
        "hotspot_addresses": hotspots,
        "hotspot_status": "candidate gateway detected; Quest association NOT verified"
        if hotspots
        else "no usable hotspot IPv4 detected",
        "listeners": list(listeners),
        "tls": "NOT-RUN; requires an explicitly configured trusted HTTPS origin",
        "media": "NOT-RUN; requires authenticated RTP and changing viewer frames",
    }


if __name__ == "__main__":
    import json
    import sys

    data = json.load(sys.stdin)
    print(
        json.dumps(
            report(data["adapters"], data["listeners"], data.get("firewalls", []))
        )
    )
