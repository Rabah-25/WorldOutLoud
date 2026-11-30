// Local authored fixtures only. No credentials, pictures or provider calls.
export async function checkPrivateViews(p, origin, assert) {
  let searches = 0,
    deleted = 0,
    asked = 0;
  await p.route("**/api/**", async (r) => {
    const u = new URL(r.request().url()),
      path = u.pathname;
    let body = {};
    if (path === "/api/rtc/config") body = { iceServers: [] };
    else if (path === "/api/rtc")
      return r.fulfill({
        status: 409,
        json: { detail: "No live camera for this user" },
      });
    else if (path.endsWith("/config"))
      body = {
        deployment_environment: "disposable",
        supabase_configured: true,
      };
    else if (path.endsWith("/auth/login"))
      body = {
        access_token: "fixture",
        refresh_token: "fixture",
        expires_in: 3600,
      };
    else if (path.endsWith("/status"))
      body = {
        stream: false,
        metrics: { saved: 0, received: 0 },
        ocr: false,
        detector: false,
      };
    else if (path.endsWith("/questions")) body = [];
    else if (path.endsWith("/observations")) {
      if (u.searchParams.get("q") === "printed") searches++;
      body = [
        {
          id: "fixture",
          timestamp: "2026-01-01T12:00:00Z",
          text: "Printed test sign",
          objects: [{ label: "sign", confidence: 0.9 }],
        },
      ];
    } else if (path.endsWith("/image"))
      return r.fulfill({ status: 404, body: "" });
    else if (path.endsWith("/fixture") && r.request().method() === "DELETE")
      deleted++;
    else if (path.endsWith("/ask")) {
      asked++;
      body = { answer: "Printed test sign", supporting_observations: [] };
    }
    return r.fulfill({ json: body });
  });
  await p.goto(origin);
  await p
    .getByRole("combobox", { name: "Language / Langue" })
    .selectOption("en");
  await p.getByLabel("Email", { exact: true }).fill("fixture@example.test");
  await p.getByLabel("Password", { exact: true }).fill("fixture");
  await p.getByRole("button", { name: "Sign in with Supabase" }).click();
  await p.getByRole("button", { name: "Sign out" }).waitFor();
  await p.locator("nav button").nth(1).click();
  await p.getByRole("button", { name: "Watch live" }).click();
  await p
    .getByRole("alert")
    .filter({ hasText: "Confirm consent first" })
    .waitFor();
  await p.getByRole("checkbox", { name: "I have consent" }).check();
  await p.getByRole("button", { name: "Watch live" }).click();
  await p
    .getByText("No live camera for this account", { exact: true })
    .waitFor();
  assert.equal(await p.locator(".live").count(), 0);
  await p.locator("nav button").nth(2).click();
  await p.getByLabel("Text or meaning").fill("printed");
  await p.getByRole("button", { name: "Search memory" }).click();
  await p.getByRole("button", { name: "View details" }).click();
  await p.getByRole("dialog").waitFor();
  await p.keyboard.press("Escape");
  assert.equal(await p.getByRole("dialog").count(), 0);
  p.once("dialog", (d) => d.dismiss());
  await p.getByRole("button", { name: "Delete" }).click();
  assert.equal(deleted, 0);
  await p.waitForTimeout(3300);
  assert.ok(searches >= 2, "Filtered memory must auto-refresh without a manual reload");
  await p.locator("nav button").nth(3).click();
  await p.getByLabel("Question or search text").fill("Read the sign");
  await p.getByRole("button", { name: "Ask", exact: true }).click();
  await p.locator(".reply").filter({ hasText: "Printed test sign" }).waitFor();
  assert.equal(asked, 1);
  await p.locator("nav button").nth(5).click();
  await p.getByRole("button", { name: "Sign out" }).click();
  await p.getByRole("button", { name: "Sign in with Supabase" }).waitFor();
  console.log(
    "Local fixture: account, memory search, detail focus, cancel deletion, typed answer, logout passed",
  );
}
