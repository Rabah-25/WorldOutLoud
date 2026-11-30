# Run WorldOutLoud

## Start the laptop

1. Connect the laptop and Quest to the same Wi-Fi network for the presentation. You can use the existing Windows Mobile Hotspot if it is already configured. Keep the laptop awake and connected to the internet.
2. Open PowerShell and run:

   ```powershell
   Set-Location 'C:\Users\Lenovo\Documents\VrProject\WorldOutLoud'
   .\scripts\start-worldoutloud-live.ps1 -Port 8004
   ```

3. Wait for `VERIFIED HTTPS`, or `Reusing verified production backend and HTTPS` if the backend is already running. The command serves the dashboard and FastAPI and starts or reuses the existing Cloudflare tunnel. A new tunnel may take a minute to appear at the stable discovery address. Leave the terminal open when it has started the services.

Use the existing installed Quest APK. There is no ordinary startup step in Unity and there is no phone APK. The launcher uses your existing private local configuration and verifies the pinned production project. Gemini runs under the configured Free-tier guard. Startup with a new process requires 3 GiB of available RAM.

## Start the headset and dashboard

1. Put on the Quest and open WorldOutLoud. The enrolled Quest should sign in automatically. If a previously enrolled session is rejected, press **X** and use the original Meta keyboard to enter the regular production email and password. Confirm email with **Next** and password with **Done**. Accept camera and microphone requests through the normal system dialogs.
2. Open the [permanent dashboard](https://worldoutloud-production-dashboard.all-rights-reserved.workers.dev) in Chrome on the laptop or phone. Sign in with the same production account. Select **Live Vision**, confirm consent and click **Watch live**. The dashboard at the `VERIFIED HTTPS` address printed by the launcher serves the current laptop build, including the new forward-surface display. That address changes on tunnel restarts.
3. To demonstrate vision, point at a nonpersonal object. With consent, toggle the **right grip** until the Quest shows **Cloud images ON**, then ask Gemini what it sees. Try a separate distance question. The Quest can report the approximate distance to a forward surface even when its object identity is uncertain.
4. Open **Visual Memory** to see selected photos and **History** for saved conversations. The app saves useful frames as they are selected, so allow time for a new observation to appear. Click the **left thumbstick** to switch the Quest between English and French.

## Check a problem

- **Dashboard says no live camera**. Keep the Quest worn and awake, and wait for **Camera video connected (WebRTC)** in WorldOutLoud. Check that both devices use the same production account. If both can sign in but video still fails, check that they are on the same Wi-Fi or hotspot used for the presentation. HTTPS signaling and WebRTC media use different network paths.
- **Gemini hears you but cannot see**. Verify **Cloud images ON**, center the object, and wait for a fresh camera frame. Leave image sharing off if the scene contains personal information or people who have not consented.
- **Launcher reports a RAM or Gemini limit**. Read the exact message. Close unused laptop apps normally for RAM. Provider availability depends on the verified Free project and its current quotas.
- **Permanent dashboard signs in but cannot stream or show newer images**. Run the laptop startup command again, wait for a verified tunnel and reload the dashboard. The launcher can reuse the running backend and replace an unreachable Quick Tunnel. The verified tunnel address printed in the terminal serves the full dashboard directly while the permanent address catches up.

If Gemini reports `GEMINI_FREE_ELIGIBILITY_NOT_VERIFIED`, use normal Chrome to verify project `gen-lang-client-0825900537` in Google AI Studio. Confirm no paid billing, the same existing key, and unchanged displayed quotas. Then run this operator-confirmed renewal from the project folder:

```powershell
.\.venv\Scripts\python.exe -m scripts.renew_gemini_free_receipt --confirm-free-unchanged
```

The receipt lasts 24 hours. If the key or quotas changed, update the local verification evidence before renewing. A failed renewal leaves the existing guard in effect.

To check that the existing backend is reachable without starting duplicates:

```powershell
.\scripts\start-worldoutloud-live.ps1 -Port 8004 -Check
```

## Stop

Press **B** on Quest to stop camera and voice. Press **A** to start them again. To shut down the laptop backend and its tunnel, press **Ctrl+C** in the terminal that started the launcher. If the current launcher was started in the background, use its recorded shutdown marker from the project folder:

```powershell
$session = Get-Content -Raw .\tmp\live-endpoint.json | ConvertFrom-Json
if ($session.local_url -eq 'http://127.0.0.1:8004' -and
    $session.stop_file -like "$PWD\tmp\live-*\stop.request") {
    Set-Content -LiteralPath $session.stop_file -Value 'Owner requested stop'
}
```

Stopping the session does not delete saved observations or conversation history.
