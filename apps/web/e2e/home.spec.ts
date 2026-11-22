import { expect, test } from "@playwright/test";

test("loads the app shell, navigates with the palette, and toggles theme", async ({ page }) => {
  await page.goto("/");

  await expect(
    page.getByRole("heading", {
      level: 1,
      name: "Command Centre",
    }),
  ).toBeVisible();
  await expect(page.getByRole("navigation", { name: "Primary navigation" })).toBeVisible();

  await page.keyboard.press("Control+k");
  await expect(page.getByRole("dialog", { name: "Command palette" })).toBeVisible();
  await page.getByRole("option", { name: /asset register/i }).click();
  await expect(page).toHaveURL(/\/assets$/);
  await expect(page.getByRole("heading", { level: 1, name: "Asset Register" })).toBeVisible();

  await page.getByRole("button", { name: /switch to light theme/i }).click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
});
