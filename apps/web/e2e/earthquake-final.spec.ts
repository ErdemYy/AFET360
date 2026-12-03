import { expect, test } from "@playwright/test";

const base = process.env.AFET360_EQ_E2E_URL;
test.skip(!base, "Set AFET360_EQ_E2E_URL to the local production frontend.");

test("all research routes offer a keyboard skip target and a mobile navigation disclosure", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  for (const route of ["", "/atlas", "/seismicity", "/clustering", "/aftershocks", "/ground-motion", "/sources"]) {
    await page.goto(`${base}/earthquake${route}`);
    await page.keyboard.press("Tab");
    const skip = page.getByRole("link", { name: "İçeriğe geç" });
    await expect(skip).toBeFocused();
    await page.keyboard.press("Enter");
    await expect(page.getByRole("main")).toBeFocused();
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(390);
    const menu = page.getByRole("navigation", { name: "Deprem araştırma menüsü" });
    const toggle = menu.getByRole("button");
    await expect(toggle).toHaveAttribute("aria-expanded", "false");
    await toggle.focus();
    await page.keyboard.press("Space");
    await expect(toggle).toHaveAttribute("aria-expanded", "true");
    await page.keyboard.press("Tab");
    await expect(menu.getByRole("link").first()).toBeFocused();
    await page.keyboard.press("Escape");
    await expect(toggle).toHaveAttribute("aria-expanded", "false");
    await expect(toggle).toBeFocused();
  }
  const menu = page.getByRole("navigation", { name: "Deprem araştırma menüsü" });
  const toggle = menu.getByRole("button");
  await page.keyboard.press("Space");
  const capabilities = menu.getByRole("link", { name: "Bilimsel Yetenekler" });
  await capabilities.focus();
  await page.keyboard.press("Enter");
  await expect(page).toHaveURL(/#capabilities$/);
  await expect(page.locator("#capabilities h2")).toBeInViewport();
  await expect(toggle).toContainText("Bilimsel Yetenekler");
});

test("snapshot selection participates in browser history and the Atlas link preserves scope", async ({ page }) => {
  await page.goto(`${base}/earthquake`);
  const selection = page.getByRole("combobox", { name: "Katalog snapshot’ı" });
  await expect(selection).toHaveValue("eq4-mugla-offshore-lowmag-v2");
  await selection.selectOption("eq2-aegean-v1");
  await expect(page).toHaveURL(/snapshot=eq2-aegean-v1$/);
  await selection.selectOption("eq4-mugla-offshore-lowmag-v1");
  await page.goBack();
  await expect(selection).toHaveValue("eq2-aegean-v1");
  await page.goForward();
  await expect(selection).toHaveValue("eq4-mugla-offshore-lowmag-v1");
  await page.getByRole("link", { name: "Deprem Atlasını Aç" }).click();
  await expect(page).toHaveURL(/atlas\?snapshot=eq4-mugla-offshore-lowmag-v1$/);
});

test("the persisted Omori chart exposes keyboard samples and the underlying values", async ({ page }) => {
  await page.goto(`${base}/earthquake/aftershocks`);
  const plot = page.locator("#aftershock-models .lab-chart").first();
  const point = plot.getByRole("slider", { name: "Grafik noktasını incele" });
  await expect(point).toHaveAttribute("aria-valuetext", /.+/);
  const first = await point.getAttribute("aria-valuetext");
  await point.focus();
  await page.keyboard.press("End");
  await expect(point).not.toHaveAttribute("aria-valuetext", first!);
  await page.keyboard.press("Home");
  await expect(point).toHaveAttribute("aria-valuetext", first!);
  const values = plot.getByText("Grafik değerleri", { exact: true });
  await values.focus();
  await page.keyboard.press("Enter");
  await expect(plot.getByRole("table")).toBeVisible();
});
