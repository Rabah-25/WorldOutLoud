import test from "node:test";
import assert from "node:assert/strict";
import { connect } from "../web/rtc.js";

test("viewer negotiates a real receive-only video track and closes on rejection", async () => {
  let closed = false,
    direction;
  globalThis.RTCPeerConnection = class {
    iceGatheringState = "complete";
    localDescription = { sdp: "offer-sdp" };
    addTransceiver(kind, options) {
      assert.equal(kind, "video");
      direction = options.direction;
    }
    async createOffer() {
      return { type: "offer", sdp: "offer-sdp" };
    }
    async setLocalDescription() {}
    async setRemoteDescription() {}
    close() {
      closed = true;
    }
  };
  await assert.rejects(
    connect(
      async (path, options) => {
        assert.equal(JSON.parse(options.body).role, "view");
        throw Error("unauthorized");
      },
      "view",
      null,
      () => {},
    ),
  );
  assert.equal(direction, "recvonly");
  assert.equal(closed, true);
});
