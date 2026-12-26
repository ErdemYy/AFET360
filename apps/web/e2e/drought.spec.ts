import { expect, test } from "@playwright/test";
import { isolatedStack } from "./stack";

test.use({ launchOptions: { args: ["--enable-unsafe-swiftshader"] } });

test("drought research keeps metadata separate and handles outages, filters and missing months", async ({page, request}) => {
  const stack = await isolatedStack();
  try {
    const root = stack.baseWeb + "/drought";
    const api = stack.baseWeb + "/api/drought/";
    expect((await request.get(api+"unknown")).status()).toBe(404);
    expect((await request.get(api+"sources?other=1")).status()).toBe(422);
    expect((await request.get(api+"grids/test/cells?bbox=-90,0,90,90")).status()).toBe(422);
    await page.addInitScript(()=>localStorage.setItem("afet360-workspace-preferences-v1",JSON.stringify({basemap:false})));
    await page.setViewportSize({width:390,height:844});
    await page.goto(root+"/readiness");
    await expect(page.locator(".dr-source")).toContainText("METADATA_ONLY");
    await expect(page.locator(".dr-source")).toContainText("CONNECTED_EMPTY");
    await expect(page.locator(".met-states")).toContainText("MODEL_NOT_TRAINED");
    await page.getByRole("button",{name:"Sonraki"}).click();
    await expect(page.getByRole("button",{name:"Önceki"})).toBeEnabled();
    const menu = page.locator(".eq-rail-toggle");
    await menu.click();
    await page.keyboard.press("Escape");
    await expect(menu).toBeFocused();
    await menu.click();
    await page.locator('.eq-rail a[href="/drought/atlas"]').click();
    await page.getByRole("button",{name:"Yakınlaştır"}).click();
    await page.getByRole("button",{name:"Türkiye görünümü"}).click();
    await page.locator(".eq-actions button").first().click();
    await page.locator(".eq-actions button").last().click();
    await expect(page.locator(".drought")).toHaveAttribute("lang","en");
    await expect(page.locator(".drought")).toHaveAttribute("data-theme","light");
    await page.route("**/api/drought/compound/flash/pilot-regions*",route=>route.fulfill({json:{
      database_status:"CONNECTED_EMPTY",status:"PENDING_PROVIDER_QUEUE",availability:"NOT_AVAILABLE"
    }}));
    await page.goto(root+"/flash-drought");
    await expect(page.locator(".met-card")).toContainText("PENDING_PROVIDER_QUEUE");
    await expect(page.locator(".met-card")).toContainText("NOT_AVAILABLE");
    await expect(page.locator(".met-chart")).toHaveCount(0);
    stack.dbRelay.setEnabled(false);
    await page.goto(root+"/meteorological");
    await expect(page.getByText(/DB_UNAVAILABLE/)).toBeVisible({timeout:15000});
    stack.dbRelay.setEnabled(true);
    await page.getByRole("button",{name:"Yeniden dene"}).click();
    await expect(page.locator(".dr-source")).toContainText("CONNECTED_EMPTY");
    await expect(page.locator(".met-chart")).toHaveCount(0);
    await page.route("**/api/drought/meteorological/spi/timeseries*",route=>route.fulfill({json:{
      database_status:"CONNECTED_POPULATED",limit:24,offset:0,total_count:3,next_offset:null,
      items:[-1,null,0].map((spi_value,i)=>({ym:"2021-0"+(i+1),entity_id:"fixture",window_months:3,spi_value}))
    }}));
    await page.locator('[name="window_months"]').fill("3");
    await page.getByRole("button",{name:"Filtrele"}).click();
    await expect(page.locator(".met-chart rect")).toHaveCount(2);
    await expect(page.locator(".dr-source")).toContainText("CONNECTED_WITH_DATA");
  } finally { await stack.close(); }
});
