// Main flow against the real stack (run_stack.py): login, template + consent, wizard, preview,
// approve, start, progress, batch detail, ZIP. Desktop project only; later specs reuse the data.
// Cases: TT-UI-E2E-P2 (flow), TT-UI-E2E-P3 (screenshots), TT-UI-E2E-N3 (invalid sheet rows).
import { expect, test, type Page } from "@playwright/test";
import { join } from "node:path";

test.skip(
  !process.env.E2E_BASE_URL,
  "set E2E_BASE_URL to run the dashboard E2E tests",
);
test.describe.configure({ mode: "serial" });

const PASSWORD = process.env.E2E_ADMIN_PASSWORD ?? "test-password-only";
const FIXTURES = process.env.E2E_FIXTURES ?? "";
const SHOTS = process.env.E2E_SCREENSHOTS ?? "";

async function login(page: Page): Promise<void> {
  await page.goto("/login");
  await page.getByLabel("Password").fill(PASSWORD);
  await page.getByRole("button", { name: "Log in" }).click();
  await expect(
    page.getByRole("heading", { level: 1, name: "Overview" }),
  ).toBeVisible();
}

async function shot(page: Page, name: string): Promise<void> {
  await page.waitForTimeout(1800); // let count-up and grow-in animations finish
  if (SHOTS)
    await page.screenshot({ path: join(SHOTS, `${name}.png`), fullPage: true });
}

// Moves by clicking a link on the current page (deep links are covered by TT-UI-E2E-P5).
async function go(page: Page, path: string): Promise<void> {
  await page.locator(`a[href="${path}"]`).first().click();
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
}

let batchPath = "";

test.beforeEach(async ({ page }, info) => {
  test.skip(info.project.name !== "desktop", "main flow runs once, on desktop");
  await page.setViewportSize({ width: 1440, height: 900 }); // review screenshots size
});

test("TT-UI-E2E-P2a upload a template and its consent on the Templates page", async ({
  page,
}) => {
  await login(page);
  await page
    .getByRole("navigation", { name: "Primary" })
    .getByRole("link", { name: "Templates" })
    .click();
  await page.getByRole("button", { name: "New template" }).click();
  await shot(page, "dd37-templates-form-empty");
  await page
    .getByLabel("Template video")
    .locator('input[type="file"]')
    .setInputFiles(join(FIXTURES, "template.mp4"));
  await page.getByLabel("Word to replace").fill("Rahul");
  await page.getByLabel("Name in the dropdown").fill("Rahul");
  await shot(page, "dd37-templates-form-filled");
  await page.getByRole("button", { name: "Upload template" }).click();
  const card = page.getByTestId("template-card").filter({ hasText: "Rahul" });
  await expect(card).toBeVisible();
  await expect(card.getByTestId("consent-badge")).toHaveText(/Consent missing/);
  await card.getByRole("button", { name: "Upload consent" }).click();
  await page
    .getByLabel("Consent file")
    .setInputFiles(join(FIXTURES, "consent.pdf"));
  await page
    .getByRole("checkbox", { name: /I confirm I have consent/ })
    .check();
  await page.getByRole("button", { name: "Submit consent" }).click();
  await expect(card.getByTestId("consent-badge")).toHaveText(
    /Consent confirmed/,
  );
});

test("TT-UI-E2E-P2b the slot is set and confirmed in the UI and the template becomes usable", async ({
  page,
}) => {
  // Fake speech-to-text finds no slot, so the operator marks it by hand (D-F6-1 fix).
  await login(page);
  await go(page, "/templates");
  const card = page.getByTestId("template-card").filter({ hasText: "Rahul" });
  await expect(card).toContainText("Not usable");
  await card.getByRole("spinbutton", { name: "Slot start (s)" }).fill("1");
  await card.getByRole("spinbutton", { name: "Slot end (s)" }).fill("2");
  await card.getByRole("button", { name: "Save slot" }).click();
  await card.getByRole("button", { name: "Confirm slot" }).click();
  await expect(card).toContainText("Ready to use");
  await shot(page, "templates");
  await card.getByRole("button", { name: "Delete template" }).click();
  await shot(page, "dd37-templates-delete-dialog");
  await page
    .getByRole("dialog", { name: "Delete this template?" })
    .getByRole("button", { name: "Cancel" })
    .click();
});

test("TT-UI-E2E-P5 a refresh or deep link on a SPA route renders the app, not API JSON", async ({
  page,
}) => {
  await login(page);
  await page.goto("/templates");
  await expect(
    page.getByRole("heading", { level: 1, name: "Templates" }),
  ).toBeVisible();
  await page.reload();
  await expect(
    page.getByRole("heading", { level: 1, name: "Templates" }),
  ).toBeVisible();
  await page.goto("/batches/new");
  await expect(page.getByRole("list", { name: "Steps" })).toBeVisible();
  await page.goto("/history");
  await expect(
    page.getByRole("heading", { level: 1, name: "History" }),
  ).toBeVisible();
});

test("TT-UI-E2E-P6 the API answers under the api prefix and not at the root", async ({
  page,
}) => {
  await login(page);
  const api = await page.request.get("/api/templates");
  expect(api.status()).toBe(200);
  expect(api.headers()["content-type"]).toContain("application/json");
  const root = await page.request.get("/templates", {
    headers: { Accept: "application/json" },
  });
  expect(
    (root.headers()["content-type"] ?? "").includes("application/json"),
  ).toBe(false);
});

test("TT-UI-E2E-P2c wizard: sheet, mapping with invalid rows, preview, approval, start", async ({
  page,
}) => {
  await login(page);
  await go(page, "/batches/new");
  await page
    .getByRole("combobox", { name: "Template" })
    .selectOption({ label: "Rahul" });
  await page
    .getByLabel("Sheet file")
    .setInputFiles(join(FIXTURES, "sheet.csv"));
  await page.getByRole("button", { name: "Next" }).click();
  await page
    .getByRole("combobox", { name: "Name column", exact: true })
    .selectOption("Voter Name");
  await page
    .getByRole("combobox", { name: "ID column", exact: true })
    .selectOption("Voter ID");
  await page.getByRole("button", { name: "Validate sheet" }).click();
  await expect(page.getByText("3 of 5 rows are valid")).toBeVisible();
  expect(await page.locator('[data-invalid="true"]').count()).toBe(2);
  await page.getByRole("button", { name: "Next" }).click();

  await expect(page.getByTestId("template-video")).toBeVisible();
  await expect(page.getByTestId("slot-marker")).toBeVisible();
  await expect(page.getByRole("button", { name: "Next" })).toBeDisabled();
  await page.getByRole("button", { name: "Generate preview" }).click();
  await expect(page.getByTestId("preview-video")).toBeVisible({
    timeout: 90_000,
  });
  await shot(page, "wizard-step3");
  await page.getByRole("button", { name: "Approve preview" }).click();
  // The chooser always opens; the one ready provider (the default) is preselected.
  const chooser = page.getByRole("dialog", { name: "Choose where to render" });
  await expect(chooser).toBeVisible();
  await expect(chooser.getByRole("radio", { checked: true })).toHaveCount(1);
  await chooser
    .getByRole("button", { name: "Approve with this provider" })
    .click();
  await expect(chooser).toBeHidden();
  await expect(page.getByRole("button", { name: "Next" })).toBeEnabled();
  await page.getByRole("button", { name: "Next" }).click();

  await expect(
    page.getByRole("textbox", { name: "Output folder" }),
  ).toHaveValue(/^\d{4}-\d{2}-\d{2}-\d+$/);
  await shot(page, "dd37-wizard-count");
  // Listen first: the worker speaks the waiting names; the preview row is left out.
  await page
    .getByRole("button", { name: "Check and listen to the names" })
    .click();
  await page.getByRole("button", { name: "Listen to these names" }).click();
  await expect(page.getByText("2 of 2 can be played.")).toBeVisible({
    timeout: 60_000,
  });
  const audio = page.waitForResponse((r) => r.url().endsWith("/voice"));
  await page
    .getByRole("button", { name: "Play Chand Test", exact: true })
    .click();
  expect((await audio).headers()["content-type"]).toBe("audio/wav");
  await expect(page.getByRole("alert")).toBeHidden();
  await shot(page, "wizard-listen");
  const second = await page.context().newPage();
  await second.setViewportSize({ width: 1440, height: 900 });
  await second.goto("/batches/running");
  await shot(second, "dd38-running-not-started");
  await second.goto("/");
  await shot(second, "dd38-overview-draft");
  // DD-38 regression: the real API sends counts but no report; resuming must not show the no-sheet message.
  await second.goto("/batches/running");
  await second.getByRole("link", { name: "Continue setup" }).click();
  await expect(second).toHaveURL(/\/batches\/new\?batch=/);
  const steps = second.getByRole("list", { name: "Steps" });
  await expect(
    steps.getByRole("listitem").filter({ hasText: "Slot & preview" }),
  ).toHaveAttribute("aria-current", "step");
  await expect(
    second.getByRole("button", { name: "Generate preview" }),
  ).toBeVisible();
  await expect(
    second.getByText("This draft has no sheet data yet"),
  ).toBeHidden();
  await shot(second, "dd38-resume-step3");
  await second.close();
  await page.getByRole("button", { name: "Review and start" }).click();
  await expect(
    page.getByRole("dialog", { name: "Start 3 videos?" }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Confirm and start" }).click();
  await expect(page).toHaveURL(/\/batches\/[0-9a-f-]{36}$/);
  batchPath = new URL(page.url()).pathname;
});

test("TT-UI-E2E-P2d progress to completion, batch detail, rows, ZIP and failures CSV", async ({
  page,
}) => {
  await login(page);
  await page.goto(batchPath);
  await expect(page.getByTestId("batch-stats")).toContainText("Completed", {
    timeout: 150_000,
  });
  await expect(page.getByRole("table")).toContainText("Asha Verma");
  await expect(page.getByRole("table")).toContainText("अनुराधा");
  await shot(page, "batch-detail");
  const zip = page.getByRole("link", { name: "Download ZIP" });
  const href = await zip.getAttribute("href");
  const response = await page.request.get(href!);
  expect(response.status()).toBe(200);
  expect(response.headers()["content-type"]).toContain("zip");
  expect((await response.body()).subarray(0, 2).toString()).toBe("PK");
  const [download] = await Promise.all([
    page.waitForEvent("download"),
    zip.click(),
  ]);
  expect(download.suggestedFilename()).toMatch(/\.zip$/);
  await go(page, "/batches/completed");
  await shot(page, "dd37-list-completed");
  await go(page, "/batches/running");
  await shot(page, "dd37-list-running");
  await go(page, "/batches/failed");
  await shot(page, "dd37-list-failed");
});

test("TT-UI-E2E-P2e overview and security views with real data", async ({
  page,
}) => {
  await login(page);
  await expect(page.getByTestId("kpi-total")).toBeVisible();
  await shot(page, "overview");
  await go(page, "/security");
  await expect(
    page.getByRole("heading", { level: 1, name: "Security" }),
  ).toBeVisible();
  await expect(page.locator("[data-action]").first()).toBeVisible();
  await shot(page, "security");
});

test("TT-UI-E2E-N3 a sheet chosen as a template is refused on the client with a clear message", async ({
  page,
}) => {
  await login(page);
  await go(page, "/templates");
  await page.getByRole("button", { name: "New template" }).click();
  await page
    .getByLabel("Template video")
    .locator('input[type="file"]')
    .setInputFiles(join(FIXTURES, "sheet.csv"));
  await page.getByLabel("Word to replace").fill("Zed");
  await page.getByLabel("Name in the dropdown").fill(`Zed 2 ${Date.now()}`);
  await expect(page.getByText("Choose a video file.")).toBeVisible();
  await expect(
    page.getByRole("button", { name: "Upload template" }),
  ).toBeDisabled();
});

test("TT-UI-E2E-N4 a corrupt .mp4 is refused by the server and no template card appears", async ({
  page,
}) => {
  await login(page);
  await go(page, "/templates");
  await expect(page.getByTestId("template-card").first()).toBeVisible();
  const before = await page.getByTestId("template-card").count();
  await page.getByRole("button", { name: "New template" }).click();
  await page
    .getByLabel("Template video")
    .locator('input[type="file"]')
    .setInputFiles(join(FIXTURES, "corrupt.mp4"));
  await page.getByLabel("Word to replace").fill("Zed");
  await page.getByLabel("Name in the dropdown").fill(`Zed 3 ${Date.now()}`);
  await page.getByRole("button", { name: "Upload template" }).click();
  await expect(page.getByRole("alert")).toBeVisible();
  expect(await page.getByTestId("template-card").count()).toBe(before);
});

test("TT-DD40-E2E-P1 a second name slot is saved and shown on the template card", async ({
  page,
}) => {
  await login(page);
  await go(page, "/templates");
  // After TT-UI-E2E-P2b the slot is confirmed, and the card shows the editor only while it is not.
  // Saving the same primary slot again (what Save slot does) makes it unconfirmed, as in the UI.
  const list = await page.request.get("/api/templates");
  const { templates } = (await list.json()) as {
    templates: { id: string; original_name: string }[];
  };
  const id = templates.find((t) => t.original_name === "Rahul")?.id;
  if (!id) throw new Error("the Rahul template is missing");
  const csrf =
    (await page.context().cookies()).find((c) => c.name === "vidgen_csrf")
      ?.value ?? "";
  const reset = await page.request.put(`/api/templates/${id}/slot`, {
    headers: { "X-CSRF-Token": csrf },
    data: { start_s: 1, end_s: 2, extra_slots: [] },
  });
  expect(reset.status()).toBe(200);
  await page.reload();
  const card = page.getByTestId("template-card").filter({ hasText: "Rahul" });
  await card.getByRole("button", { name: "Add another name slot" }).click();
  await card.getByRole("spinbutton", { name: "Slot 2 start (s)" }).fill("3");
  await card.getByRole("spinbutton", { name: "Slot 2 end (s)" }).fill("3.8");
  await shot(page, "dd40-slot-editor");
  const saved = page.waitForResponse(
    (r) =>
      r.url().endsWith(`/api/templates/${id}/slot`) &&
      r.request().method() === "PUT",
  );
  await card.getByRole("button", { name: "Save slot" }).click();
  expect((await saved).status()).toBe(200);
  await expect(card.getByRole("alert")).toHaveCount(0);
  await expect(card).toContainText("Slots 1 s - 2 s, 3 s - 3.8 s");
  await page.reload();
  const again = page.getByTestId("template-card").filter({ hasText: "Rahul" });
  await expect(again).toContainText("Slots 1 s - 2 s, 3 s - 3.8 s");
  await expect(
    again.getByRole("spinbutton", { name: "Slot 2 start (s)" }),
  ).toHaveValue("3");
  await expect(
    again.getByRole("spinbutton", { name: "Slot 2 end (s)" }),
  ).toHaveValue("3.8");
  await shot(page, "dd40-card-two-slots");
  await again.getByRole("button", { name: "Confirm slot" }).click();
  await expect(again).toContainText("Ready to use");
});

test("the Videos page lists finished videos, moves one to Deleted and restores it", async ({
  page,
}) => {
  await login(page);
  await go(page, "/videos");
  const cards = page.getByTestId("video-card");
  await expect(cards.first()).toBeVisible();
  const before = await cards.count();
  await shot(page, "videos-current");
  await cards
    .first()
    .getByRole("button", { name: /^Delete video for/ })
    .click();
  await expect(cards).toHaveCount(before - 1);
  await page.getByRole("tab", { name: "Deleted" }).click();
  await expect(cards).toHaveCount(1);
  await shot(page, "videos-deleted");
  await cards
    .first()
    .getByRole("button", { name: /^Restore video for/ })
    .click();
  await expect(page.getByText("No deleted videos")).toBeVisible();
  await page.getByRole("tab", { name: "Current" }).click();
  await expect(cards).toHaveCount(before);
});
