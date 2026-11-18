namespace WorldOutLoud
{
    // RAM-only input snapshots. Never include these values in diagnostics or files.
    public sealed class LoginDraft
    {
        public string Email { get; private set; } = "";
        public string Password { get; private set; } = "";
        public bool Ready => Email.Length > 2 && Email.IndexOf('@') > 0
            && Email.IndexOf('@') < Email.Length - 1 && Password.Length > 0;
        public void Set(bool password, string value)
        {
            if (password) Password = value ?? "";
            else Email = (value ?? "").Trim();
        }
        public void Clear() { Email = ""; Password = ""; }
    }
}
