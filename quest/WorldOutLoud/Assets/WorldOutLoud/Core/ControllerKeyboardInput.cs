namespace WorldOutLoud
{
    // This editor has no HTTP/authentication callbacks. Done only closes a field.
    public sealed class ControllerKeyboardInput
    {
        const string Letters = "1234567890qwertyuiopasdfghjkl@zxcvbnm.-_";
        const string Symbols = "!\"#$%&'()*+,-./:;<=>?@[\\]^_`{|}~01234567";
        public string Value { get; private set; }
        public bool Uppercase { get; private set; }
        public bool SymbolLayout { get; private set; }
        public ControllerKeyboardInput(string initial) { Value = initial ?? ""; }
        public string Label(int key)
        {
            if (key < 40) return (SymbolLayout ? Symbols : Uppercase ? Letters.ToUpperInvariant() : Letters)[key].ToString();
            return new[] { "Shift", SymbolLayout ? "ABC" : "123", "Space", "Back", "Done" }[key - 40];
        }
        public bool Press(int key)
        {
            if (key == 44) return true;
            if (key == 40) Uppercase = !Uppercase;
            else if (key == 41) SymbolLayout = !SymbolLayout;
            else if (key == 43) { if (Value.Length > 0) Value = Value.Substring(0, Value.Length - 1); }
            else if (Value.Length < 256) Value += key == 42 ? " " : Label(key);
            return false;
        }
        public void Clear() { Value = ""; }
    }
}
