import { test, expect } from "@playwright/test";
import { isolatedStack } from "./stack";
import { screens, screenHref, type ScreenId } from "../app/avalanche/screens";
test("avalanche navigation, language, theme, empty responses and retry", async ({ page }) => {
  const stack = process.env.AV_FE_LOCAL_QA === "1" ? undefined : await isolatedStack();
  const origin = stack?.baseWeb ?? "http://127.0.0.1:3191";
  try {
    await page.route("**/api/avalanche/**", (route) =>
      route.fulfill({ json: { database_status: "CONNECTED_EMPTY", items: [] } }),
    );
    await page.goto(origin);
    await page.getByRole("button", { name: "Afetler" }).click();
    await page.locator('a[href="/avalanche"]').first().click();
    await expect(page.locator(".avalanche h1")).toBeVisible();
    await page.getByRole("button", { name: "Dili İngilizceye değiştir" }).click();
    await page.getByRole("button", { name: "Light theme" }).click();
    await expect(page.locator(".avalanche")).toHaveAttribute("data-theme", "light");
    await page.setViewportSize({ width: 390, height: 844 });
    await page.locator(".eq-rail-toggle").click();
    await page.keyboard.press("Escape");
    await expect(page.locator(".eq-rail-toggle")).toBeFocused();
    await page.locator(".eq-rail-toggle").click();
    await page.locator('.eq-rail a[href="/avalanche/history"]').click();
    await expect(page).toHaveURL(origin + "/avalanche/history");
    await expect(page.locator("h1")).toHaveText("Historical inventory");
    await expect(page.getByText(/Connected\. No persisted/)).toBeVisible();
    let unavailable = true;
    await page.route("**/api/avalanche/events*", (route) =>
      unavailable ? route.fulfill({ status: 503, json: {} }) : route.fallback(),
    );
    await page.reload();
    await expect(page.getByRole("button", { name: "Retry" })).toBeVisible();
    unavailable = false;
    await page.getByRole("button", { name: "Retry" }).click();
    await expect(page.getByText(/Connected\. No persisted/)).toBeVisible();
    await page.route("**/api/avalanche/events*", (route) =>
      route.fulfill({
        json: {
          database_status: "CONNECTED_POPULATED",
          items: [
            {
              event_year: 2020,
              province_code: "QA",
              location_uncertainty_m: null,
              evidence_status: "UNVERIFIED_REPORT",
            },
          ],
        },
      }),
    );
    await page.reload();
    await expect(
      page
        .locator("tbody td")
        .filter({ hasText: /^2020$/ })
        .first(),
    ).toBeVisible();
    await expect(page.locator('td > span[title="Missing or not computed"]').first()).toHaveText("—");
    for (const id of Object.keys(screens) as ScreenId[]) {
      await page.goto(origin + screenHref(id));
      await expect(page.locator("h1")).toHaveText(screens[id].title[1]);
      await expect(page.locator(".avalanche")).toHaveAttribute("data-theme", "light");
      expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
    }
  } finally {
    await stack?.close();
  }
});
