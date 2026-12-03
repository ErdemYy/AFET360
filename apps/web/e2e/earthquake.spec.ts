import { expect, test, type Page } from "@playwright/test";

const base = process.env.AFET360_EQ_E2E_URL;
const apiPath = "**/api/earthquake/overview";
test.skip(!base, "Set AFET360_EQ_E2E_URL to a local frontend with the EQ-7R runtime.");

async function checkOverflow(page: Page) {
  expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth)).toBeLessThanOrEqual(1);
}

async function checkContrast(page: Page) {
  const failures = await page.locator(".eq").evaluate((root) => {
    const palette = getComputedStyle(root);
    const light = (name: string) => {
      const hex = palette.getPropertyValue(name).trim().slice(1);
      const channels = [0, 2, 4].map((index) => parseInt(hex.slice(index, index + 2), 16) / 255);
      const linear = channels.map((value) => value <= 0.04045 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4);
      return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2];
    };
    const pairs = [["--text", "--base"], ["--text", "--panel"], ["--text", "--raised"],
      ["--sub", "--base"], ["--sub", "--panel"], ["--sub", "--raised"], ["--sub", "--map-bg"],
      ["--accent", "--panel"], ["--accent", "--accent-bg"], ["--research", "--research-bg"],
      ["--good", "--good-bg"], ["--limited", "--limited-bg"], ["--magnitude", "--panel"]];
    return pairs.filter(([foreground, background]) => {
      const values = [light(foreground), light(background)];
      return (Math.max(...values) + 0.05) / (Math.min(...values) + 0.05) < 4.5;
    });
  });
  expect(failures).toEqual([]);
}

test.describe("Live EQ-7R archive", () => {
  test("validates the overview, navigation, catalogue selection and research restrictions", async ({ page, request }, info) => {
    const errors: string[] = [];
    const external: string[] = [];
    page.on("pageerror", (error) => errors.push(error.message));
    page.on("console", (message) => { if (message.type() === "error") errors.push(message.text()); });
    page.on("response", (response) => { if (response.status() >= 400) errors.push(`${response.status()} ${response.url()}`); });
    page.on("request", (item) => {
      if (/^https?:/.test(item.url()) && new URL(item.url()).origin !== base) external.push(item.url());
    });
    await page.setViewportSize({ width: 1440, height: 900 });
    const start = Date.now();
    await page.goto(`${base}/earthquake`);
    await expect(page.getByTestId("canonical-count")).toHaveText("48.934");
    const readyMs = Date.now() - start;
    await expect(page.getByRole("heading", { name: "Deprem Araştırmaları" })).toBeVisible();
    await expect(page.getByText("9 kaynak kapısı · 4 engelli")).toBeVisible();
    await expect(page.getByText("23 yetenek")).toBeVisible();
    await expect(page.getByText("PUBLIC_SERVING_FAIL_CLOSED_REQUIRED")).toBeVisible();
    await page.getByText("Uyarı ve zaman kapsamı", { exact: true }).click();
    await expect(page.getByText("official_early_warning=false")).toBeVisible();
    await expect(page.getByText(/kesin deprem tahmini üretmez/)).toBeVisible();
    const selector = page.getByRole("combobox", { name: "Katalog snapshot’ı" });
    await expect(selector).toHaveValue("eq4-mugla-offshore-lowmag-v2");
    await selector.selectOption("eq2-aegean-v1");
    await expect(page.getByTestId("canonical-count")).toHaveText("11.026");
    await expect(page.getByRole("img", { name: /Ege bölgesi,/ })).toBeVisible();
    await selector.selectOption("eq4-mugla-offshore-lowmag-v1");
    await expect(page.getByTestId("canonical-count")).toHaveText("43.872");
    await page.reload();
    await expect(page.getByTestId("canonical-count")).toHaveText("43.872");
    await selector.selectOption("eq4-mugla-offshore-lowmag-v2");
    await page.getByRole("link", { name: "Kaynak sicilini incele" }).click();
    await expect(page).toHaveURL(/#sources$/);
    const sources = page.locator("#sources");
    await expect(sources.getByText("Engelli", { exact: true })).toHaveCount(4);
    const afad = sources.locator("summary").filter({ hasText: "AFAD" });
    await afad.focus();
    await page.keyboard.press("Enter");
    await expect(sources.getByText("Kalıcı saklama ve yeniden dağıtım hakları doğrulanmadı.")).toBeVisible();
    await expect(afad).toBeFocused();
    await page.getByRole("link", { name: "Bilimsel Kaynak Merkezi" }).click();
    await expect(page).toHaveURL(/\/earthquake\/sources\?snapshot=eq4-mugla-offshore-lowmag-v2$/);
    await expect(page.getByRole("heading", { name: "Bilimsel Kaynak Merkezi" })).toBeVisible();
    await page.getByRole("link", { name: "Bilimsel Yetenekler", exact: true }).click();
    await page.locator("#capabilities summary").filter({ hasText: "Bilimsel sınırlar" }).click();
    await expect(page.getByText("Uygulanmadı", { exact: true })).toBeVisible();
    const proxy = await request.get(`${base}/api/earthquake/overview`);
    expect(proxy.ok()).toBe(true);
    expect(proxy.headers()["cache-control"]).toBe("private, no-store");
    const data = await proxy.json();
    expect(data.capabilities).toMatchObject({ official_warning: false, official_early_warning: false,
      as_of_eligible: false, automatic_collection_enabled: false });
    expect(data.acquisitions.items.every((item: object) => !("raw_sha256" in item))).toBe(true);
    expect((await request.get(`${base}/api/earthquake/overview`, { headers: { "Sec-Fetch-Site": "cross-site" } })).status()).toBe(403);
    expect((await request.post(`${base}/api/earthquake/overview`)).status()).toBe(405);
    expect((await request.get(`${base}/earthquake/atlas`)).status()).toBe(200);
    expect((await request.get(`${base}/?mode=earthquake`)).ok()).toBe(true);
    expect(errors).toEqual([]);
    expect(external).toEqual([]);
    await info.attach("local-timings", { body: JSON.stringify({ firstCatalogueReadyMs: readyMs }),
      contentType: "application/json" });
  });

  test("renders responsive screenshots, locales and themes and honors reduced motion", async ({ page }, info) => {
    const cases = [
      { width: 1920, height: 1080, language: "tr", theme: "dark" },
      { width: 1440, height: 900, language: "tr", theme: "dark" },
      { width: 1280, height: 800, language: "en", theme: "light" },
      { width: 768, height: 1024, language: "tr", theme: "light" },
      { width: 390, height: 844, language: "en", theme: "dark" },
    ];
    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.goto(`${base}/earthquake`);
    await expect(page.getByTestId("canonical-count")).toHaveText("48.934");
    for (const size of cases) {
      await page.setViewportSize({ width: size.width, height: size.height });
      await page.reload();
      await expect(page.getByTestId("canonical-count")).toBeVisible();
      const workspace = page.locator(".eq");
      if (await workspace.getAttribute("lang") !== size.language) {
        await page.getByRole("button", { name: /Dili İngilizceye değiştir|Switch language to Turkish/ }).click();
      }
      if (await workspace.getAttribute("data-theme") !== size.theme) {
        await page.getByRole("button", { name: /Açık tema|Koyu tema|Light theme|Dark theme/ }).click();
      }
      await expect(workspace).toHaveAttribute("lang", size.language);
      await expect(workspace).toHaveAttribute("data-theme", size.theme);
      await expect(page.locator("html")).toHaveAttribute("lang", size.language);
      await expect(page.getByTestId("canonical-count")).toHaveText(size.language === "tr" ? "48.934" : "48,934");
      await expect(page.getByRole("combobox")).toBeVisible();
      await checkOverflow(page);
      await checkContrast(page);
      expect(await page.locator(".eq-actions button").first().evaluate((element) => getComputedStyle(element).transitionDuration)).toBe("0s");
      await page.screenshot({ path: info.outputPath(`overview-${size.width}-${size.language}-${size.theme}.png`) });
    }
    await page.reload();
    await expect(page.getByTestId("canonical-count")).toHaveText("48,934");
    await page.keyboard.press("Tab");
    await expect(page.getByRole("link", { name: "Skip to content" })).toBeFocused();
    await page.keyboard.press("Enter");
    await expect(page.getByRole("main")).toBeFocused();
  });
});

test.describe("Browser network fixtures", () => {
  test("shows loading, retries bounded failures, and never invents a count", async ({ page }) => {
    let release!: () => void;
    const hold = new Promise<void>((resolve) => { release = resolve; });
    let calls = 0;
    await page.route(apiPath, async (route) => {
      calls++;
      await hold;
      await route.fulfill({ status: 503, json: { error: "unavailable" } });
    });
    try {
      await page.goto(`${base}/earthquake`);
      await expect(page.getByText("Araştırma verileri yükleniyor")).toBeVisible();
    } finally {
      release();
    }
    await expect(page.getByText("Yerel araştırma API’sine bağlanılamadı.")).toBeVisible();
    expect(calls).toBe(2);
    await expect(page.getByTestId("canonical-count")).toHaveCount(0);
    await expect(page.getByRole("combobox")).toHaveCount(0);
  });

  test("distinguishes invalid data, empty archive and offline stale data", async ({ page, request, context }) => {
    const upstream = await request.get(`${base}/api/earthquake/overview`);
    const fixture = await upstream.json();
    await page.route(apiPath, (route) => route.fulfill({ json: { ...fixture, runs: "invalid" } }));
    await page.goto(`${base}/earthquake`);
    await expect(page.getByText(/API yanıtı bilimsel veri sözleşmesiyle uyuşmuyor/)).toBeVisible();
    await expect(page.getByTestId("canonical-count")).toHaveCount(0);

    await page.unroute(apiPath);
    await page.route(apiPath, (route) => route.fulfill({ json: { ...fixture, runs: [], analyses: [], completeness: [] } }));
    await page.getByRole("button", { name: "Yeniden dene" }).click();
    await expect(page.getByTestId("canonical-count")).toHaveText("—");
    await expect(page.getByText(/tamlık analizi kaydı bulunamadı/)).toBeVisible();
    await expect(page.getByText(/AOI sınırı bulunamadı/)).toBeVisible();

    await context.setOffline(true);
    await expect(page.getByText(/Tarayıcı çevrimdışı.*Son doğrulanan/)).toBeVisible();
    await expect(page.getByTestId("canonical-count")).toHaveText("—");
    await page.unroute(apiPath);
    await context.setOffline(false);
    await expect(page.getByTestId("canonical-count")).toHaveText("48.934");
  });
});
