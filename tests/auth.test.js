import test from "node:test";
import assert from "node:assert/strict";
import { AuthSession } from "../dashboard/src/services/auth.js";

test("Supabase login, serialized refresh and sign-out clear in-memory tokens", async () => {
  const calls = [];
  const auth = new AuthSession(async (path, options) => {
    calls.push([path, options]);
    if (path.endsWith("logout")) return new Response("{}");
    return Response.json({
      access_token: path.endsWith("refresh") ? "refreshed-jwt" : "jwt",
      refresh_token: "refresh",
      expires_in: path.endsWith("refresh") ? 3600 : 1,
    });
  });
  await auth.signIn("student@example.test", "password");
  const tokens = await Promise.all([auth.accessToken(), auth.accessToken()]);
  assert.deepEqual(tokens, ["refreshed-jwt", "refreshed-jwt"]);
  assert.equal(calls.filter(([path]) => path.endsWith("refresh")).length, 1);
  await auth.signOut();
  await assert.rejects(auth.accessToken(), /sign-in/);
  assert.equal(auth.session, null);
});

test("failed refresh cannot silently retain an authenticated session", async () => {
  let changes = 0;
  const auth = new AuthSession(
    async (path) =>
      path.endsWith("login")
        ? Response.json({
            access_token: "jwt",
            refresh_token: "r",
            expires_in: 1,
          })
        : Response.json(
            { detail: "AUTH_CREDENTIALS_REJECTED" },
            { status: 401 },
          ),
    () => changes++,
  );
  await auth.signIn("student@example.test", "password");
  await assert.rejects(auth.accessToken(), /AUTH_CREDENTIALS/);
  assert.equal(auth.session, null);
  assert.equal(changes, 3);
});

test("a pending login response cannot restore a signed-out session", async () => {
  let respond;
  const auth = new AuthSession(
    () => new Promise((resolve) => (respond = resolve)),
  );
  const pending = auth.signIn("a@example.test", "password");
  auth.clear();
  respond(
    Response.json({
      access_token: "old-jwt",
      refresh_token: "old-refresh",
      expires_in: 3600,
    }),
  );
  await assert.rejects(pending, /AUTH_SESSION_CHANGED/);
  assert.equal(auth.session, null);
});

test('a stale refresh network failure cannot clear a newer login', async()=>{
 let fail;
 const auth=new AuthSession(async path=>{
  if(path.endsWith('refresh'))return new Promise((resolve,reject)=>{fail=reject;});
  return Response.json({access_token:'new-jwt',refresh_token:'r',expires_in:3600});
 });
 await auth.signIn('a@example.test','password');
 auth.session.expiresAt=0;
 const pending=auth.accessToken();
 await auth.signIn('b@example.test','password');
 fail(new Error('network failed'));
 await assert.rejects(pending,/network/);
 assert.equal(await auth.accessToken(),'new-jwt');
});
import { requestError } from "../dashboard/src/services/auth.js";

test("HTTP failures identify the endpoint without exposing query text", () => {
  assert.equal(requestError('/api/observations?q=private',502,undefined).message,'/api/observations: HTTP 502 — Request failed');
  assert.match(requestError('/api/auth/login',401,'AUTH_CREDENTIALS_REJECTED').message,/HTTP 401.*AUTH_CREDENTIALS_REJECTED/);
});

test("a stopped tunnel HTML response reports its HTTP status without signing in", async () => {
  const auth = new AuthSession(async () => ({ok:false,status:530,json:async()=>{throw new SyntaxError('HTML response');}}));
  await assert.rejects(auth.signIn('test@example.test','test-only'),/\/api\/auth\/login: HTTP 530/);
  assert.equal(auth.session,null);
});

test("an HTTP 200 HTML challenge never creates an authenticated session", async () => {
  const auth=new AuthSession(async()=>({ok:true,status:200,json:async()=>{throw new SyntaxError('HTML');}}));
  await assert.rejects(auth.signIn('test@example.test','test-only'),/Invalid authentication response/);
  assert.equal(auth.session,null);
});
