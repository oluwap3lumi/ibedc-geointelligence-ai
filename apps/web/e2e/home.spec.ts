import { expect, test } from "@playwright/test";

test("loads the app shell, navigates with the palette, and toggles theme", async ({ page }) => {
  await page.route("**/api/v1/filters/options**", async (route) => {
    const url = new URL(route.request().url());
    const region = url.searchParams.get("region");
    const hub = url.searchParams.get("business_hub_id");
    await route.fulfill({
      json: {
        states: ["OYO", "OGUN", "KWARA"],
        regions: ["REGION ALPHA", "REGION BETA"],
        business_hubs: region ? [{ id: "H-01", name: "Synthetic Hub" }] : [],
        feeders: hub ? [{ id: "F-01", name: "Synthetic Feeder" }] : [],
        statuses: ["active", "inactive"],
        conditions: ["good", "bad", "unknown"],
        voltage_levels: ["11kv", "other"],
        feeder_pillar_metering: ["metered", "unmetered", "unknown"],
      },
    });
  });
  await page.goto("/");

  await expect(
    page.getByRole("heading", {
      level: 1,
      name: "Command Centre",
    }),
  ).toBeVisible();
  await expect(page.getByRole("navigation", { name: "Primary navigation" })).toBeVisible();

  await page.getByLabel("State").selectOption("OYO");
  await expect(page).toHaveURL(/state=OYO/);
  await page.getByLabel("Region").selectOption("REGION ALPHA");
  await expect(page).toHaveURL(/region=REGION(?:\+|%20)ALPHA/);
  await page.getByLabel("Business Hub").selectOption("H-01");
  await expect(page).toHaveURL(/business_hub_id=H-01/);
  await page.getByLabel("Feeder", { exact: true }).selectOption("F-01");

  await page.keyboard.press("Control+k");
  await expect(page.getByRole("dialog", { name: "Command palette" })).toBeVisible();
  await page.getByRole("option", { name: /asset register/i }).click();
  await expect(page).toHaveURL(/\/assets\?/);
  await expect(page).toHaveURL(/feeder_id=F-01/);
  await expect(page.getByRole("heading", { level: 1, name: "Asset Register" })).toBeVisible();

  await page.getByRole("button", { name: /switch to light theme/i }).click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
});
