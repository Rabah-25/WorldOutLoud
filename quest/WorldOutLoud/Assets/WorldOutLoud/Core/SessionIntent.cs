namespace WorldOutLoud
{
    // User intent survives OS pause regardless of camera/session callback order.
    public sealed class SessionIntent
    {
        public bool Requested { get; private set; }
        bool resume;
        public void Request() { Requested=true;resume=false; }
        public void Stop() { Requested=false;resume=false; }
        public void Pause(bool production) { resume=production && Requested; }
        public bool TakeResume() { bool value=resume;resume=false;return value; }
    }
}
