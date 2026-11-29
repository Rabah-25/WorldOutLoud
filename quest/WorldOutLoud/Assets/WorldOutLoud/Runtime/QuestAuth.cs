using System;
using System.Collections;
using System.Text;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;
using UnityEngine;
using UnityEngine.Networking;

namespace WorldOutLoud
{
    // Access tokens stay in RAM. Production refresh grants are encrypted with Android Keystore.
    public sealed class QuestAuth : MonoBehaviour
    {
        public string AccessToken { get; private set; }

        // Render only. Never copy this field into Status or diagnostic snapshots.
        internal string InputPreview { get; private set; } = "";
        internal bool Editing { get; private set; }
        internal bool NeedsEnrollment { get; private set; }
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
            using var player = new AndroidJavaClass("com.unity3d.player.UnityPlayer");
            using var activity = player.GetStatic<AndroidJavaObject>("currentActivity");
            for (int index = 0; index < 2; index++)
            {
                bool password = index == 1;
                session.Status = password ? (french ? "Mot de passe" : "Password") : "Email";
                Editing = true;
                using var field = new AndroidJavaObject("org.worldoutloud.quest.QuestLoginEditor", activity, password, french);
                try
                {
                    while (generation == session.Generation)
                    {
                        string state = field.Call<string>("state");
                        if (state == "confirmed")
                        {
                            draft.Set(password, field.Call<string>("result"));
                            break;
                        }
                        if (state != "editing" || OVRInput.GetDown(OVRInput.Button.Two))
                        {
                            session.Status = state == "unavailable" ? "Keyboard unavailable. X: retry." : "Cancelled. X: retry.";
                            yield break;
                        }
                        InputPreview = field.Call<string>("preview");
                        yield return null;
                    }
                }
                finally
                {
                    field.Call("close");
                    InputPreview = "";
                    Editing = false;
                }
                if (generation != session.Generation) yield break;
            }
            if (!draft.Ready) yield break;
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

                if (session.Production == null) Accept(request.downloadHandler.text);
                else if (generation == session.Generation) AcceptProduction(session, request.downloadHandler.text);
                if (generation != session.Generation) SignOut(session);
            }
        }

#if WORLDOUTLOUD_HIL
        internal void HilAccept(string json) => Accept(json);
#endif
        internal IEnumerator SignInProduction(QuestSession session)
        {
            AccessToken = null; refreshToken = null;
            int generation = session.Generation;
            string remembered = AccountStore("load");
            NeedsEnrollment = string.IsNullOrEmpty(remembered);
            if (NeedsEnrollment)
            {
                if (session.Active) yield break;
                yield return SignIn(session);
                yield break;
            }
            session.Status = "Authenticating production account";
            using var request = Request(session, "/api/auth/refresh", new { refresh_token = remembered });
            yield return request.SendWebRequest();
            if (generation != session.Generation) yield break;
            if (request.result != UnityWebRequest.Result.Success)
            {
                CheckEnrollment(request.responseCode);
                session.Status = NeedsEnrollment ? "Production sign-in required. X: sign in." :
                    "Production authentication unavailable: HTTP " + request.responseCode;
                yield break;
            }
            AcceptProduction(session, request.downloadHandler.text);
        }

        void CheckEnrollment(long status)
        {
            if (status != 400 && status != 401 && status != 403) return;
            AccountStore("clear");
            NeedsEnrollment = true;
        }

        static string AccountStore(string action, string value = null)
        {
            try
            {
                using var player = new AndroidJavaClass("com.unity3d.player.UnityPlayer");
                using var activity = player.GetStatic<AndroidJavaObject>("currentActivity");
                using var store = new AndroidJavaClass("org.worldoutloud.quest.QuestAccountStore");
                if (action == "load") return store.CallStatic<string>(action, activity);
                if (action == "save") return store.CallStatic<bool>(action, activity, value) ? "saved" : null;
                store.CallStatic(action, activity);
            }
            catch (Exception) { }
            return null;
        }

        void AcceptProduction(QuestSession session, string json)
        {
            bool valid = false;
            try { Accept(json); valid = session.Production.ValidAccount(AccessToken) && !string.IsNullOrEmpty(refreshToken) && expiresAt > Time.realtimeSinceStartupAsDouble; }
            catch (Exception) { }
            if (valid && AccountStore("save", refreshToken) == "saved")
            { NeedsEnrollment = false; return; }
            AccountStore("clear");
            AccessToken = null; refreshToken = null;
            NeedsEnrollment = true;
            session.Status = valid ? "Secure account storage unavailable. X: retry." : "Production account rejected. X: sign in.";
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
            while (session.Active)
            {
                if (!SignedIn && session.Production != null)
                {
                    yield return session.ResolveProduction();
                    if (session.ProductionResolved) yield return SignInProduction(session);
                    if (NeedsEnrollment) { session.StopSession(); session.Status = "Production sign-in required. X: sign in."; yield break; }
                    if (!SignedIn) { yield return new WaitForSecondsRealtime(5); continue; }
                }
                if (!SignedIn) yield break;
                if (expiresAt - Time.realtimeSinceStartupAsDouble < 60)
                {
                    using (var request = Request(session, "/api/auth/refresh", new { refresh_token = refreshToken }))
                    {
                        yield return request.SendWebRequest();
                        if (request.result != UnityWebRequest.Result.Success)
                        {
                            if (session.Production != null)
                            {
                                CheckEnrollment(request.responseCode);
                                AccessToken = null; refreshToken = null;
                                session.Status = "Production authentication lost; reconnecting";
                                yield return new WaitForSecondsRealtime(5);
                                continue;
                            }
                            session.StopSession();
                            session.Status = "Supabase session expired; sign in again";
                            yield break;
                        }

                        if (session.Production != null)
                        {
                            AcceptProduction(session, request.downloadHandler.text);
                            if (NeedsEnrollment) { session.StopSession(); session.Status = "Production sign-in required. X: sign in."; yield break; }
                        }
                        else Accept(request.downloadHandler.text);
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
            if (session.Production == null && !string.IsNullOrEmpty(token))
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
