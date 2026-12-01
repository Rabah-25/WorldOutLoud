import test from "node:test";
import assert from "node:assert/strict";
import { connect } from "../dashboard/src/services/rtc.js";

test("viewer negotiates a real receive-only video track and closes on rejection", async () => {
  let closed = false,
    direction;
  globalThis.RTCPeerConnection = class {
    constructor(config) { assert.deepEqual(config,{iceServers:[{urls:['stun:stun.cloudflare.com:3478']}]}); }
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
        if(path==='/rtc/config')return {iceServers:[{urls:['stun:stun.cloudflare.com:3478']}]};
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

test('unauthorized ICE configuration never creates a peer',async()=>{
  globalThis.RTCPeerConnection=class {constructor(){assert.fail('Peer must not be created before authorization');}};
  await assert.rejects(connect(async()=>{throw Error('unauthorized');},'view',null,()=>{}),/unauthorized/);
});

test('canceling ICE closes the peer and removes gathering listeners',async()=>{
 const listeners=new Map();let closed=false;const abort=new AbortController();
 globalThis.RTCPeerConnection=class {
  iceGatheringState='gathering';localDescription={sdp:'offer'};
  addTransceiver(){} async createOffer(){return {sdp:'offer',type:'offer'};} async setLocalDescription(){queueMicrotask(()=>abort.abort());}
  addEventListener(k,v){listeners.set(k,v);}removeEventListener(k){listeners.delete(k);}close(){closed=true;}
 };
 await assert.rejects(connect(async()=>({iceServers:[]}),'view',null,()=>{},{},abort.signal),e=>e.name==='AbortError');
 assert.equal(closed,true);assert.equal(listeners.size,0);
});
