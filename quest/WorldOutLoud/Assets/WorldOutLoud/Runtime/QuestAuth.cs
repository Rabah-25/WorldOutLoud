using System;
using System.Collections;
using System.Text;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;
using UnityEngine;
using UnityEngine.Networking;

namespace WorldOutLoud
{
    // Session tokens exist in RAM only. The owner-selected production APK embeds its account.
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

                Accept(request.downloadHandler.text);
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
            session.Status = "Authenticating production account";
            using var request = Request(session, "/api/auth/login", new { email = session.Production.Email, password = session.Production.Password });
            yield return request.SendWebRequest();
            if (generation != session.Generation) yield break;
            if (request.result != UnityWebRequest.Result.Success)
            { session.Status = "Production authentication unavailable: HTTP " + request.responseCode; yield break; }
            AcceptProduction(session, request.downloadHandler.text);
        }
        void AcceptProduction(QuestSession session, string json)
        {
            bool valid = false;
            try { Accept(json); valid = QuestProduction.ValidIssuer(AccessToken) && !string.IsNullOrEmpty(refreshToken) && expiresAt > Time.realtimeSinceStartupAsDouble; }
            catch (Exception) { }
            if (!valid) { AccessToken = null; refreshToken = null; session.Status = "Production authentication response rejected"; }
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
                                AccessToken = null; refreshToken = null;
                                session.Status = "Production authentication lost; reconnecting";
                                yield return new WaitForSecondsRealtime(5);
                                continue;
                            }
                            session.StopSession();
                            session.Status = "Supabase session expired; sign in again";
                            yield break;
                        }

                        if (session.Production != null) AcceptProduction(session, request.downloadHandler.text);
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
