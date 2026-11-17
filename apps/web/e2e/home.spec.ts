import { expect, test } from "@playwright/test";

test("loads the Phase 0 application shell", async ({ page }) => {
  await page.goto("/");

  await expect(
    page.getByRole("heading", {
      level: 1,
      name: "Trusted utility intelligence starts with governed data.",
    }),
  ).toBeVisible();
  await expect(page.getByText(/real asset data remains private/i)).toBeVisible();
});
