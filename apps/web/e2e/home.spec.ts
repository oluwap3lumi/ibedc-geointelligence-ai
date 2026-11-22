import { expect, test } from "@playwright/test";

test("loads the Phase 2 design-system showcase and toggles theme", async ({ page }) => {
  await page.goto("/");

  await expect(
    page.getByRole("heading", {
      level: 1,
      name: "See the network. Know the evidence.",
    }),
  ).toBeVisible();
  await expect(page.getByText(/data foundation verified/i)).toBeVisible();

  await page.getByRole("button", { name: /switch to light theme/i }).click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
});
