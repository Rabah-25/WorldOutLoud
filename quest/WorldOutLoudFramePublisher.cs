using System.Collections;
using UnityEngine;
using UnityEngine.Networking;

// Attach in Meta's official CameraViewer scene. Assign the REAL camera output
// texture through SetCameraTexture once permission and camera startup succeed.
// This uploads selected snapshots; it is NOT the WebRTC video implementation.
public sealed class WorldOutLoudFramePublisher : MonoBehaviour
{
    [SerializeField] private string serverUrl = "https://YOUR_COMPUTER:8000";
    [SerializeField] private string sessionToken;
    private Texture cameraTexture;
    private bool consent;

    public void SetCameraTexture(Texture texture) { cameraTexture = texture; }
    public void SetConsent(bool granted) { consent = granted; }
    public void SetSessionToken(string token) { sessionToken = token; }

    private IEnumerator Start()
    {
        while (enabled)
        {
            if (consent && cameraTexture != null && sessionToken.Length >= 24)
                yield return Publish();
            yield return new WaitForSeconds(2);
        }
    }

    private IEnumerator Publish()
    {
        var target = RenderTexture.GetTemporary(640, 480, 0);
        var previous = RenderTexture.active;
        var image = new Texture2D(640, 480, TextureFormat.RGB24, false);
        byte[] jpeg;
        try
        {
            Graphics.Blit(cameraTexture, target);
            RenderTexture.active = target;
            image.ReadPixels(new Rect(0, 0, 640, 480), 0, 0);
            image.Apply();
            jpeg = image.EncodeToJPG(80);
        }
        finally
        {
            RenderTexture.active = previous;
            RenderTexture.ReleaseTemporary(target);
            Destroy(image);
        }
        using (var request = new UnityWebRequest(serverUrl.TrimEnd('/') + "/api/frame", "POST"))
        {
            request.uploadHandler = new UploadHandlerRaw(jpeg);
            request.downloadHandler = new DownloadHandlerBuffer();
            request.SetRequestHeader("Content-Type", "image/jpeg");
            request.SetRequestHeader("Authorization", "Bearer " + sessionToken);
            request.timeout = 15;
            yield return request.SendWebRequest();
            if (request.result != UnityWebRequest.Result.Success)
                Debug.LogWarning("WorldOutLoud frame upload failed: " + request.responseCode);
        }
    }
}
