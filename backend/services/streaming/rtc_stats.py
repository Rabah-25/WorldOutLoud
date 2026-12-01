"""Owner-only transport diagnostics; never return candidate addresses or SDP."""


async def transport_evidence(pc):
    stats = await pc.getStats()
    trans = [
        {
            "dtls_state": x.dtlsState,
            "bytes_received": x.bytesReceived,
            "bytes_sent": x.bytesSent,
        }
        for x in stats.values()
        if x.type == "transport"
    ]
    pairs = []
    for t in pc.getTransceivers():
        # aiortc 1.14 has no public selected-pair stats; this is read-only diagnostic introspection.
        nominated = getattr(
            t.receiver.transport.transport._connection, "_nominated", {}
        )
        for pair in nominated.values():
            value = {
                "local_type": pair.local_candidate.type,
                "remote_type": pair.remote_candidate.type,
                "protocol": pair.local_candidate.transport,
            }
            if value not in pairs:
                pairs.append(value)
    inbound = [x for x in stats.values() if x.type == "inbound-rtp"]
    return {
        "packets_lost": sum(getattr(x, "packetsLost", 0) for x in inbound),
        "jitter_rtp_units": [getattr(x, "jitter", None) for x in inbound],
        "transport": trans,
        "selected_pairs": pairs,
        "inbound_rtp_packets": sum(
            x.packetsReceived for x in stats.values() if x.type == "inbound-rtp"
        ),
    }
