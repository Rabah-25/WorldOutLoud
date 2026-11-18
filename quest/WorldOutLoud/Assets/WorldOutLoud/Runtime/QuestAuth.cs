using System;
using System.Collections;
using System.Text;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;
using UnityEngine;
using UnityEngine.Networking;

namespace WorldOutLoud
{
    // Supabase session tokens exist in RAM only. Never save passwords or refresh tokens.
    public sealed class QuestAuth : MonoBehaviour
    {
        public string AccessToken { get; private set; }

        string refreshToken;
        double expiresAt;
        Coroutine refreshing;
        public bool SignedIn => !string.IsNullOrEmpty(AccessToken);

        public IEnumerator SignIn(QuestSession session)
        {
            Clear();
            int generation = session.Generation;
            var draft = new LoginDraft();
            bool french = session.Config.language == "fr";
            // A opening online mode must be released before it can confirm anything.
            yield return WaitForButtonsReleased();
            yield return EditField(session, generation, draft, false);
            while (generation == session.Generation)
            {
                session.Status = french
                    ? "Connexion : X e-mail, Y mot de passe.\nA confirmer (apres les deux). B annuler."
                    : "Sign-in: X email, Y password.\nA confirm (after both). B cancel.";
                yield return WaitForButtonsReleased();
                while (generation == session.Generation)
                {
                    if (OVRInput.GetDown(OVRInput.Button.Three))
                    {
                        yield return EditField(session, generation, draft, false);
                        break;
                    }
                    if (OVRInput.GetDown(OVRInput.Button.Four))
                    {
                        yield return EditField(session, generation, draft, true);
                        break;
                    }
                    if (OVRInput.GetDown(OVRInput.Button.One))
                    {
                        if (draft.Ready) goto Confirmed;
                        session.Status = french ? "E-mail et mot de passe requis. X/Y modifier."
                            : "Email and password required. X/Y to edit.";
                    }
                    yield return null;
                }
            }
            draft.Clear();
            yield break;

        Confirmed:
            if (generation != session.Generation) { draft.Clear(); yield break; }
            session.Status = french ? "Connexion en cours" : "Signing in";
            using (var request = Request(session, "/api/auth/login", new { email = draft.Email, password = draft.Password }))
            {
                draft.Clear();
                yield return request.SendWebRequest();
                if (request.result != UnityWebRequest.Result.Success)
                {
                    session.Status = "Supabase sign-in failed: " + request.responseCode;
                    yield break;
                }

                Accept(request.downloadHandler.text);
                if (generation != session.Generation) SignOut(session);
            }
        }

        static IEnumerator WaitForButtonsReleased()
        {
            while (OVRInput.Get(OVRInput.Button.One) || OVRInput.Get(OVRInput.Button.Three)
                || OVRInput.Get(OVRInput.Button.Four)) yield return null;
            // Consume the keyboard-closing frame before accepting a new GetDown.
            yield return null;
        }

        static IEnumerator EditField(QuestSession session, int generation, LoginDraft draft, bool secure)
        {
            yield return WaitForButtonsReleased();
            if (generation != session.Generation) yield break;
            session.Status = secure ? "Password keyboard; close then A to confirm / Y to edit"
                : "Email keyboard; close then Y for password / X to edit";
            var keyboard = TouchScreenKeyboard.Open(secure ? draft.Password : draft.Email,
                secure ? TouchScreenKeyboardType.Default : TouchScreenKeyboardType.EmailAddress,
                false, false, secure, false, secure ? "Password" : "Email");
            if (keyboard == null)
            {
                session.Status = "BLOCKED: native keyboard unavailable";
                yield break;
            }
            // Native keyboards can retain Done briefly on open/layout transitions.
            // Capture a value before opening another keyboard: Android shares its buffer.
            double opened = Time.realtimeSinceStartupAsDouble;
            double closedSince = -1;
            string value = secure ? draft.Password : draft.Email;
            while (generation == session.Generation)
            {
                value = keyboard.text ?? "";
                bool visible = keyboard.status == TouchScreenKeyboard.Status.Visible
                    || keyboard.active || TouchScreenKeyboard.visible;
                if (visible || Time.realtimeSinceStartupAsDouble - opened < .5)
                    closedSince = -1;
                else if (closedSince < 0) closedSince = Time.realtimeSinceStartupAsDouble;
                else if (Time.realtimeSinceStartupAsDouble - closedSince >= .5) break;
                yield return null;
            }
            if (generation == session.Generation && keyboard.status != TouchScreenKeyboard.Status.Canceled)
                draft.Set(secure, value);
            keyboard.active = false;
            keyboard.text = "";
            value = null;
            // No network request is ever issued from a keyboard status callback.
            yield return WaitForButtonsReleased();
        }

        void Accept(string json)
        {
            var result = JObject.Parse(json);
            AccessToken = (string)result["access_token"];
            refreshToken = (string)result["refresh_token"];
            expiresAt = Time.realtimeSinceStartupAsDouble + (double)result["expires_in"];
        }

        public void StartRefresh(QuestSession session)
        {
            if (refreshing != null)
                StopCoroutine(refreshing);
            refreshing = StartCoroutine(Refresh(session));
        }

        IEnumerator Refresh(QuestSession session)
        {
            while (session.Active && SignedIn)
            {
                if (expiresAt - Time.realtimeSinceStartupAsDouble < 60)
                {
                    using (var request = Request(session, "/api/auth/refresh", new { refresh_token = refreshToken }))
                    {
                        yield return request.SendWebRequest();
                        if (request.result != UnityWebRequest.Result.Success)
                        {
                            session.StopSession();
                            session.Status = "Supabase session expired; sign in again";
                            yield break;
                        }

                        Accept(request.downloadHandler.text);
                    }
                }

                yield return new WaitForSecondsRealtime(5);
            }
        }

        UnityWebRequest Request(QuestSession session, string path, object body)
        {
            var request = new UnityWebRequest(session.Config.server_url.TrimEnd('/') + path, "POST");
            request.uploadHandler = new UploadHandlerRaw(Encoding.UTF8.GetBytes(JsonConvert.SerializeObject(body)));
            request.downloadHandler = new DownloadHandlerBuffer();
            request.timeout = 20;
            request.SetRequestHeader("Content-Type", "application/json");
            return request;
        }

        public void SignOut(QuestSession session)
        {
            var token = AccessToken;
            Clear();
            if (!string.IsNullOrEmpty(token))
                StartCoroutine(Revoke(session, token));
        }

        IEnumerator Revoke(QuestSession session, string token)
        {
            using (var request = Request(session, "/api/auth/logout", new { }))
            {
                request.SetRequestHeader("Authorization", "Bearer " + token);
                yield return request.SendWebRequest();
            }
        }

        void Clear()
        {
            AccessToken = null;
            refreshToken = null;
            if (refreshing != null)
                StopCoroutine(refreshing);
            refreshing = null;
        }
    }
}
