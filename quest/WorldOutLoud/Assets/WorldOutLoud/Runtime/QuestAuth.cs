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
            session.Status = session.Config.language == "fr" ? "Connexion Supabase : e-mail" : "Supabase sign-in: email";
            var email = TouchScreenKeyboard.Open("", TouchScreenKeyboardType.EmailAddress, false, false, false, false, "Email");
            if (email == null)
            {
                session.Status = "BLOCKED: native login keyboard unavailable";
                yield break;
            }

            while (email.status == TouchScreenKeyboard.Status.Visible)
            {
                if (generation != session.Generation) { email.active = false; yield break; }
                yield return null;
            }
            if (generation != session.Generation) yield break;
            if (email.status != TouchScreenKeyboard.Status.Done)
                yield break;
            session.Status = session.Config.language == "fr" ? "Mot de passe Supabase" : "Supabase password";
            var password = TouchScreenKeyboard.Open("", TouchScreenKeyboardType.Default, false, false, true, false, "Password");
            if (password == null)
            {
                session.Status = "BLOCKED: native secure keyboard unavailable";
                yield break;
            }

            while (password.status == TouchScreenKeyboard.Status.Visible)
            {
                if (generation != session.Generation) { password.text = ""; password.active = false; yield break; }
                yield return null;
            }
            if (generation != session.Generation) yield break;
            if (password.status != TouchScreenKeyboard.Status.Done)
                yield break;
            using (var request = Request(session, "/api/auth/login", new { email = email.text, password = password.text }))
            {
                password.text = "";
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
