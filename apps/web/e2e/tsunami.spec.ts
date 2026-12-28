import { queries } from "../lib/tsunami";
import { expect, test } from "@playwright/test";
import { screens, screenHref, type ScreenId } from "../app/tsunami/screens";
import { isolatedStack } from "./stack";

test("tsunami navigation, research boundaries and preferences", async ({ page }) => {
  test.setTimeout(180000);
  const stack = process.env.TS_FE_PREVIEW ? undefined : await isolatedStack();
  const base = stack?.baseWeb ?? "http://127.0.0.1:3181";
  try {
    await page.goto(base + "/");
    await page.getByRole("button", { name: "Afetler" }).click();
    await page.locator('a[href="/tsunami"]').click();
    await expect(page.locator("h1")).toHaveText(screens.overview.title[0]);
    await page.keyboard.press("Tab");
    await expect(page.locator(":focus-visible")).toHaveCount(1);
    await page.locator(".eq-actions button").first().click();
    await page.locator(".eq-actions button").last().click();
    for (const id of Object.keys(screens) as ScreenId[]) {
      await page.goto(base + screenHref(id));
      await expect(page.locator(".tsunami")).toHaveAttribute("data-theme", "light");
      await expect(page.locator("h1")).toHaveText(screens[id].title[1]);
      await expect(page.locator(".met-states")).toContainText("official_tsunami_warning=false");
      await expect(page.locator(".met-card[aria-busy=false]")).toBeVisible();
      if (process.env.TS_FE_PREVIEW) {
        for (const [, , name] of screens[id].panels) {
          await page.locator(".ts-tabs").getByRole("button", { name, exact: true }).click();
          await expect(page.locator(".met-card h2")).toHaveText(name);
          await expect(page.locator(".met-card > .met-caption").first()).toContainText("CONNECTED_");
        }
      }
    }
    await page.setViewportSize({ width: 320, height: 800 });
    await page.goto(base + "/tsunami/atlas");
    await page.locator(".eq-rail-toggle").click();
    await page.keyboard.press("Escape");
    await expect(page.locator(".eq-rail-toggle")).toBeFocused();
    if (process.env.TS_FE_PREVIEW) {
      await expect(page.locator(".met-map canvas")).toBeVisible();
      for (const name of ["Zoom in", "Zoom out", "Fit Türkiye"])
        await page.getByRole("button", { name, exact: true }).click();
    }
  } finally {
    await stack?.close();
  }
});

test("tsunami rejects malformed filters and recovers from test-only outages", async ({ page }) => {
  const stack = process.env.TS_FE_PREVIEW ? undefined : await isolatedStack();
  const base = stack?.baseWeb ?? "http://127.0.0.1:3181";
  try {
    for (const status of [422, 503]) {
      await page.route("**/api/tsunami/overview", (route) => route.fulfill({ status, json: {} }), {
        times: 1,
      });
      await page.goto(base + "/tsunami");
      await expect(page.locator(".met-card [role=alert]")).toContainText(
        status === 422 ? "HTTP 422" : "DB_UNAVAILABLE",
      );
      await page.locator(".met-card [role=alert] button").click();
      await expect(page.locator(".met-card > .met-caption").first()).toContainText("CONNECTED_");
    }
    const bad = await page.request.get(base + "/api/tsunami/coastal-segments?bbox=50,40,20,30");
    expect(bad.status()).toBe(422);
    if (process.env.TS_FE_PREVIEW) {
      const spec = await (await page.request.get("http://127.0.0.1:8181/openapi.json")).json();
      const prefix = "/api/v1/tsunami/";
      const paths = Object.keys(spec.paths).filter((p) => p.startsWith(prefix));
      expect(paths).toHaveLength(60);
      for (const path of paths) {
        const endpoint = path.slice(prefix.length) as keyof typeof queries;
        expect(Object.keys(spec.paths[path])).toEqual(["get"]);
        expect(spec.paths[path].get.parameters?.map((p: { name: string }) => p.name) ?? []).toEqual(
          queries[endpoint],
        );
      }
    }
  } finally {
    await stack?.close();
  }
});
