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

        // Render only. Never copy this field into Status or diagnostic snapshots.
        internal string InputPreview { get; private set; } = "";
        internal bool Editing { get; private set; }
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

        IEnumerator EditField(QuestSession session, int generation, LoginDraft draft, bool secure)
        {
            yield return WaitForButtonsReleased();
            if (generation != session.Generation) yield break;
            bool french = session.Config.language == "fr";
            session.Status = secure ? (french ? "Mot de passe" : "Password") : (french ? "E-mail" : "Email");
            TouchScreenKeyboard.hideInput = false;
            var keyboard = TouchScreenKeyboard.Open(secure ? draft.Password : draft.Email,
                secure ? TouchScreenKeyboardType.Default : TouchScreenKeyboardType.EmailAddress,
                false, false, secure, false, secure ? "Password" : "Email");
            if (keyboard == null)
            {
                session.Status = "BLOCKED: native keyboard unavailable";
                yield break;
            }
            // A layout or focus transition cannot finish the editor. Only the user's
            // separate controller Y press after dismissing the overlay accepts it.
            string value = secure ? draft.Password : draft.Email;
            Editing = true;
            bool wasVisible = false;
            bool controllerReady = false;
            while (generation == session.Generation)
            {
                bool visible = keyboard.status == TouchScreenKeyboard.Status.Visible
                    || keyboard.active || TouchScreenKeyboard.visible;
                if (visible)
                {
                    wasVisible = true;
                    controllerReady = false;
                    value = keyboard.text ?? value;
                }
                else if (wasVisible && Application.isFocused && OVRManager.hasInputFocus)
                {
                    if (keyboard.status == TouchScreenKeyboard.Status.Canceled) break;
                    if (keyboard.status == TouchScreenKeyboard.Status.Done && !string.IsNullOrEmpty(keyboard.text))
                        value = keyboard.text;
                    if (controllerReady && OVRInput.GetDown(OVRInput.Button.Two)) break;
                    session.Status = session.Config.language == "fr"
                        ? "Clavier ferme. Y : garder la saisie. B : annuler."
                        : "Keyboard closed. Y: keep entry. B: cancel.";
                    if (controllerReady && OVRInput.GetDown(OVRInput.Button.Four))
                    {
                        draft.Set(secure, value);
                        break;
                    }
                    if (!OVRInput.Get(OVRInput.Button.Four) && !OVRInput.Get(OVRInput.Button.Two)) controllerReady = true;
                }
                InputPreview = secure ? new string('*', value.Length) : value;
                yield return null;
            }
            InputPreview = "";
            Editing = false;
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
