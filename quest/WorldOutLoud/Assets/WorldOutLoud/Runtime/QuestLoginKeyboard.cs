using System.Collections;
using UnityEngine;

namespace WorldOutLoud
{
    // App-rendered controller keyboard: no Android IME or shared native text buffer.
    // Entered text is rendered separately from Session.Status (which is diagnostic).
    public static class QuestLoginKeyboard
    {
        public static bool Visible { get; private set; }
        public static IEnumerator Edit(QuestSession session, int generation, LoginDraft draft, bool secure)
        {
            var camera = UnityEngine.Camera.main;
            if (camera == null) { session.Status = "BLOCKED: XR camera unavailable"; yield break; }
            var input = new ControllerKeyboardInput(secure ? draft.Password : draft.Email);
            var board = new GameObject("Private login keyboard");
            Visible = true;
            var rig = Object.FindFirstObjectByType<OVRCameraRig>();
            void Recenter() { board.transform.SetPositionAndRotation(camera.transform.position + camera.transform.forward * 1.2f - camera.transform.up * .2f, camera.transform.rotation); }
            Recenter();
            var font = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
            var background = GameObject.CreatePrimitive(PrimitiveType.Quad);
            Object.Destroy(background.GetComponent<Collider>());
            background.transform.SetParent(board.transform, false);
            background.transform.localPosition = new Vector3(0, .02f, .015f);
            background.transform.localScale = new Vector3(1.2f, .85f, 1);
            var backdrop = new Material(font.material);
            backdrop.mainTexture = Texture2D.whiteTexture;
            backdrop.color = new Color(.02f, .025f, .04f, 1);
            background.GetComponent<MeshRenderer>().sharedMaterial = backdrop;
            TextMesh Text(string name, string text, Vector3 position, float size)
            {
                var item = new GameObject(name);
                item.transform.SetParent(board.transform, false);
                item.transform.localPosition = position;
                var mesh = item.AddComponent<TextMesh>();
                mesh.font = font; mesh.fontSize = 48; mesh.characterSize = size;
                mesh.anchor = TextAnchor.MiddleCenter; mesh.alignment = TextAlignment.Center;
                mesh.text = text;
                mesh.GetComponent<MeshRenderer>().sharedMaterial = font.material;
                return mesh;
            }
            Text("Instructions", secure ? "PASSWORD (masked)" : "EMAIL", new Vector3(0, .38f, 0), .016f);
            Text("Controls", "Point + right trigger or stick + A | X back | Y done | B cancel", new Vector3(0, .31f, 0), .008f);
            var field = Text("Private field", "", new Vector3(0, .24f, 0), .014f);
            var keys = new TextMesh[45];
            for (int i = 0; i < keys.Length; i++)
            {
                var position = i < 40 ? new Vector3((i % 10 - 4.5f) * .11f, .12f - (i / 10) * .11f, 0)
                    : new Vector3((i - 42) * .22f, -.32f, 0);
                keys[i] = Text("Key", input.Label(i), position, i < 40 ? .02f : .012f);
            }
            int selected = 0;
            double nextMove = 0;
            session.Status = secure ? "App password keyboard. 123 changes symbols only. Y: close."
                : "App email keyboard. Point/trigger or stick/A. Y: close.";
            try
            {
                // Consume the button which opened the editor, including held triggers.
                while (generation == session.Generation && Pressed()) yield return null;
                yield return null;
                while (generation == session.Generation)
                {
                    if (OVRInput.GetDown(OVRInput.Button.SecondaryThumbstick)) Recenter();
                    var axis = OVRInput.Get(OVRInput.Axis2D.PrimaryThumbstick);
                    if (Time.realtimeSinceStartupAsDouble >= nextMove && axis.sqrMagnitude > .3f)
                    {
                        int column = selected < 40 ? selected % 10 : (selected - 40) * 2;
                        int row = selected < 40 ? selected / 10 : 4;
                        if (Mathf.Abs(axis.x) > Mathf.Abs(axis.y)) column = (column + (axis.x > 0 ? (row == 4 ? 2 : 1) : (row == 4 ? 8 : 9))) % 10;
                        else row = (row + (axis.y > 0 ? 4 : 1)) % 5;
                        selected = row == 4 ? 40 + column / 2 : row * 10 + column;
                        nextMove = Time.realtimeSinceStartupAsDouble + .2;
                    }
                    if (axis.sqrMagnitude < .1f) nextMove = 0;
                    int hover = -1;
                    var hand = rig != null ? rig.rightControllerAnchor : null;
                    if (hand != null)
                    {
                        var ray = new Ray(hand.position, hand.forward);
                        var plane = new Plane(board.transform.forward, board.transform.position);
                        if (plane.Raycast(ray, out float distance) && distance < 3)
                        {
                            var point = board.transform.InverseTransformPoint(ray.GetPoint(distance));
                            for (int i = 0; i < keys.Length; i++)
                            {
                                var delta = point - keys[i].transform.localPosition;
                                if (Mathf.Abs(delta.x) < (i < 40 ? .05f : .10f) && Mathf.Abs(delta.y) < .05f) { hover = i; break; }
                            }
                        }
                    }
                    for (int i = 0; i < keys.Length; i++)
                    {
                        keys[i].text = input.Label(i);
                        keys[i].color = i == hover ? Color.cyan : i == selected ? Color.yellow : Color.white;
                    }
                    field.text = secure ? new string('*', Mathf.Min(input.Value.Length, 48))
                        : input.Value.Substring(Mathf.Max(0, input.Value.Length - 48));
                    bool done = OVRInput.GetDown(OVRInput.Button.Four);
                    if (OVRInput.GetDown(OVRInput.Button.Three)) input.Press(43);
                    if (OVRInput.GetDown(OVRInput.Button.One)) done |= input.Press(selected);
                    if (OVRInput.GetDown(OVRInput.RawButton.RIndexTrigger) && hover >= 0) done |= input.Press(hover);
                    if (done)
                    {
                        draft.Set(secure, input.Value);
                        break;
                    }
                    yield return null;
                }
            }
            finally
            {
                Visible = false;
                field.text = "";
                input.Clear();
                Object.Destroy(board);
                Object.Destroy(backdrop);
            }
        }

        static bool Pressed() => OVRInput.Get(OVRInput.Button.One) || OVRInput.Get(OVRInput.Button.Three)
            || OVRInput.Get(OVRInput.Button.Four) || OVRInput.Get(OVRInput.RawButton.RIndexTrigger);
    }
}
