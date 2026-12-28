import { expect, test } from "@playwright/test";
import { isolatedStack } from "./stack";

test("seven research modules share a map, backend and history", async ({ page }) => {
  const stack = await isolatedStack();
  try {
    await page.addInitScript(() => localStorage.setItem("afet360-workspace-preferences-v1",
      JSON.stringify({ basemap: false, locale: "en", theme: "light" })));
    await page.goto(stack.baseWeb);
    await page.setViewportSize({ width: 1440, height: 960 });
    const provinces = page.getByRole("combobox", { name: "Province reference", exact: true });
    await expect(provinces.locator("option")).toHaveCount(82);
    await provinces.selectOption("TR-48");
    await provinces.selectOption("");
    const menu = page.getByRole("button", { name: "Hazards", exact: true });
    const dialog = page.getByRole("dialog");
    for (const name of ["earthquake", "flood", "landslide", "meteorology", "drought", "avalanche", "tsunami"]) {
      await menu.click();
      await expect(dialog).toContainText("81 provinces");
      await expect(dialog.getByRole("link")).toHaveCount(7);
      await dialog.locator('a[href="/' + name + '"]').click();
      await expect(page).toHaveURL(stack.baseWeb + "/" + name);
      await expect(page.locator("h1").first()).toBeVisible();
      await expect(page.locator("html")).toHaveAttribute("lang", "en");
      await page.goBack();
      await expect(menu).toBeVisible();
    }
    await page.goForward();
    await expect(page).toHaveURL(stack.baseWeb + "/tsunami");
    await page.goBack();
    await stack.dbRelay.setEnabled(false);
    const result = await page.request.get(stack.baseWeb + "/api/integration");
    const summary = await result.json();
    expect(summary.status.error).toBe("DB_UNAVAILABLE");
    expect(summary.geography.data.data_status).toBe("METADATA_ONLY");
  } finally {
    await stack.close();
  }
});
