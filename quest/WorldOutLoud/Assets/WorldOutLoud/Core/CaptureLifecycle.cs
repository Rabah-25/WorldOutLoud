namespace WorldOutLoud
{
    // Generation ties asynchronous inference to one consented camera lifetime.
    public sealed class CaptureLifecycle
    {
        public bool Active { get; private set; }
        public int Generation { get; private set; }
        public long Frames { get; private set; }
        public void Begin() { Generation++; Frames = 0; Active = true; }
        public void Stop() { Generation++; Frames = 0; Active = false; }
        public void Copied() { if (Active) Frames++; }
        public bool Current(int generation) => Active && generation == Generation;
    }
}
