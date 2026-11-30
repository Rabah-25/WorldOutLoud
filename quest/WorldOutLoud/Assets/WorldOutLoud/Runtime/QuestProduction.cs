using System;
using System.Security.Cryptography;
using System.Text;
using Newtonsoft.Json.Linq;
using UnityEngine;

namespace WorldOutLoud
{
    // The build pins a project and an account fingerprint. The device holds its own session.
    public sealed class QuestProduction
    {
        public const string Project = "ggwckgaqubsxaztmgian";
        internal const string Discovery = "https://worldoutloud-production-dashboard.all-rights-reserved.workers.dev/api/quest/discovery";
        string accountHash;
        internal string Instance { get; private set; }
        public static QuestProduction Load()
        {
            var asset = Resources.Load<TextAsset>("WorldOutLoudProduction");
            if (asset == null) throw new InvalidOperationException("Production account configuration missing");
            var value = JObject.Parse(asset.text);
            var accountHash = (string)value["account_sha256"];
            if ((string)value["project_ref"] != Project || (string)value["discovery_url"] != Discovery ||
                accountHash == null || !System.Text.RegularExpressions.Regex.IsMatch(accountHash, "^[0-9a-f]{64}$"))
                throw new InvalidOperationException("Production account configuration invalid");
            return new QuestProduction { accountHash = accountHash };
        }
        public bool ReadDiscovery(string json, out string endpoint)
        {
            endpoint = null;
            try
            {
                var value = JObject.Parse(json);
                var url = (string)value["backend_url"];
                if ((string)value["project_ref"] != Project || (string)value["environment"] != "production" ||
                    !DateTimeOffset.TryParse((string)value["expires_at"], out var expiry) || expiry <= DateTimeOffset.UtcNow ||
                    !Uri.TryCreate(url, UriKind.Absolute, out var uri) || uri.Scheme != "https" ||
                    uri.UserInfo.Length != 0 || uri.Query.Length != 0 || uri.Fragment.Length != 0 || uri.AbsolutePath != "/" || !uri.IsDefaultPort ||
                    !uri.Host.EndsWith(".trycloudflare.com", StringComparison.Ordinal) || string.IsNullOrEmpty((string)value["backend_instance"])) return false;
                Instance = (string)value["backend_instance"];
                endpoint = url.TrimEnd('/'); return true;
            }
            catch (Exception) { return false; }
        }
        public bool CheckBackend(string json)
        {
            try
            {
                var value = JObject.Parse(json);
                return (string)value["supabase_project_ref"] == Project && (string)value["supabase_host"] == Project + ".supabase.co" && (string)value["deployment_environment"] == "production" &&
                    (string)value["backend_instance"] == Instance && (bool?)value["supabase_configured"] == true && (bool?)value["read_only"] == false;
            }
            catch (Exception) { return false; }
        }
        internal bool ValidAccount(string token)
        {
            // Additional project assertion only; server still independently verifies JWT/auth/RLS.
            try
            {
                string part = token.Split('.')[1].Replace('-', '+').Replace('_', '/');
                part = part.PadRight((part.Length + 3) / 4 * 4, '=');
                var claims = JObject.Parse(Encoding.UTF8.GetString(Convert.FromBase64String(part)));
                var email = (string)claims["email"];
                if (string.IsNullOrWhiteSpace(email)) return false;
                using var sha = SHA256.Create();
                var actual = BitConverter.ToString(sha.ComputeHash(Encoding.UTF8.GetBytes(email.Trim().ToLowerInvariant()))).Replace("-", "").ToLowerInvariant();
                return (string)claims["iss"] == "https://" + Project + ".supabase.co/auth/v1" &&
                    (string)claims["aud"] == "authenticated" && actual == accountHash;
            }
            catch (Exception) { return false; }
        }
    }
}
