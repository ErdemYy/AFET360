import { expect, test } from "@playwright/test";
import { isolatedStack } from "./stack";

test.use({ launchOptions: { args:["--enable-unsafe-swiftshader"] } });

const aoiId = "00000000-0000-4000-a000-000000000001";
const gridId = "00000000-0000-4000-a000-000000000002";
const grid5Id = "00000000-0000-4000-a000-000000000003";
const area = { type:"Polygon", coordinates:[[[27,36],[29,36],[29,38],[27,38],[27,36]]] };
const point = { type:"Point", coordinates:[28,37] };
const feature = (id: string, properties: Record<string, unknown> = {}) => ({ type:"Feature", id, geometry:area, properties });
const collection = (features: ReturnType<typeof feature>[]) => ({ type:"FeatureCollection", features });
const gridFixture = (id: string, resolution: number) => ({
  details:{ grid_id:id, aoi_id:aoiId, version:"1", srid:32635, resolution_m:resolution, cell_count:101, role:"PRIMARY" },
  created_at:"2026-06-01T08:00:00Z", checksum:"fixture",
});

test("workspace pages grid data, inspects a cell, and supports neutral basemap", async ({ page, request }) => {
  const stack = await isolatedStack();
  try {
    const offsets: number[] = [];
    const errors: string[] = [];
    page.on("pageerror", (error) => errors.push(error.message));
    await page.route("https://tiles.openfreemap.org/**", async (route) => route.abort("failed"));
    await page.route("**/api/research/geospatial/**", async (route) => {
      const url = new URL(route.request().url());
      const path = url.pathname;
      if (path.endsWith("/aois")) return route.fulfill({ json:collection([feature(aoiId, { key:"mugla-research", version:"1", details:{bounds:[27,36,29,38]} })]) });
      if (path.endsWith("/grids")) return route.fulfill({ json:{ items:[gridFixture(gridId,10000),gridFixture(grid5Id,5000)] } });
      if (path.endsWith("/layers")) return route.fulfill({ json:{ items:[] } });
      if (path.endsWith("/lookup")) return route.fulfill({
        json:{ status:url.searchParams.get("latitude") === "36" ? "BOUNDARY_TIE" : "OUTSIDE_AOI", cell_id:null },
      });
      if (path.endsWith("/cells")) {
        const offset = Number(url.searchParams.get("offset"));
        offsets.push(offset);
        const cells = Array.from({ length:offset === 0 ? 100 : 1 }, (_,i) =>
          feature("00000000-0000-4000-a000-" + String(offset+i+10).padStart(12,"0")));
        return route.fulfill({ json:collection(cells) });
      }
      if (path.endsWith("/summary")) return route.fulfill({ json:{
        weather_sampling:"NOT_SAMPLED", observation_coverage:"UNKNOWN", as_of_eligible:false, forecast_runs:0,
        sampled_locations:0, earthquakes:0, firms_detections:0,
      } });
      if (path.includes("/cells/")) return route.fulfill({ json:feature(path.split("/").at(-1)!, {
        centroid:point, representative_point:point, full_area_m2:100000000, clipped_area_m2:38000000,
        resolution_m:10000, aoi_fraction:.38, row:2, column:1,
      }) });
      return route.continue();
    });
    await page.goto(stack.baseWeb);
    await expect(page.getByTestId("grid-count")).toHaveText("101");
    expect(offsets).toEqual([0,100]);
    await expect(page.locator(".basemap-message")).toBeVisible({timeout:15000});
    await expect(page.getByRole("link",{name:"© OpenStreetMap contributors"})).toBeVisible();
    await page.getByRole("button",{name:"Grid listesi",exact:true}).click();
    await page.locator(".record-list button").first().click();
    await expect(page.getByRole("heading",{name:"Grid hücresi",exact:true})).toBeVisible();
    await expect(page.getByText("38 km²",{exact:true})).toBeVisible();
    await expect(page.getByText("Örneklenmedi",{exact:true})).toBeVisible();
    await page.getByRole("button",{name:"Seçimi temizle"}).click();
    await page.getByLabel("Grid çözünürlüğü").selectOption("5000");
    await expect.poll(() => offsets).toEqual([0,100,0,100]);
    await expect(page.getByTestId("grid-count")).toHaveText("101");
    await page.getByRole("button",{name:"Açık tema",exact:true}).click();
    await page.reload();
    await expect(page.getByTestId("workspace")).toHaveAttribute("data-theme","light");
    await page.getByRole("button",{name:"Dili değiştir",exact:true}).click();
    await expect(page.getByRole("link",{name:"Main Map",exact:true})).toBeVisible();
    await page.getByRole("button",{name:"Search",exact:true}).click();
    await page.getByLabel("Latitude, longitude or record ID").fill("0, 0");
    await page.getByRole("dialog").getByRole("button",{name:"Search",exact:true}).click();
    await expect(page.getByText("OUTSIDE_AOI · Outside AOI")).toBeVisible();
    await page.getByLabel("Latitude, longitude or record ID").fill("36, 27");
    await page.getByRole("dialog").getByRole("button",{name:"Search",exact:true}).click();
    await expect(page.getByText(/BOUNDARY_TIE/)).toBeVisible();
    await page.keyboard.press("Escape");
    await expect(page.getByRole("dialog")).toBeHidden();
    for (const size of [{width:768,height:1024},{width:390,height:844}]) {
      await page.setViewportSize(size);
      for (const locale of ["en","tr"]) {
        await expect(page.locator("html")).toHaveAttribute("lang",locale);
        const links = page.getByRole("navigation").getByRole("link");
        await expect(links).toHaveCount(6);
        await expect.poll(() => links.evaluateAll((items) => items.filter((link) => {
          const text = link.querySelector("span")!;
          const range = document.createRange();
          range.selectNodeContents(text);
          const lines = Array.from(range.getClientRects());
          const box = link.getBoundingClientRect();
          const topbar = link.closest(".topbar")!;
          const brand = topbar.querySelector(".workspace-brand")!.getBoundingClientRect();
          const actions = topbar.querySelector(".top-actions")!.getBoundingClientRect();
          return !text.textContent?.trim() || !lines.length || box.top < Math.max(brand.bottom,actions.bottom)
            || box.left < 0 || box.right > innerWidth || lines.some((line) =>
              line.left < box.left || line.right > box.right || line.top < box.top || line.bottom > box.bottom
              || !link.contains(document.elementFromPoint(line.x + line.width/2,line.y + line.height/2)));
        }).map((link) => link.textContent)), { message: `Navigation at ${size.width}px (${locale})` }).toEqual([]);
        await page.locator(".locale-button").click();
      }
    }
    await page.getByRole("navigation").getByRole("link",{name:"Data Quality"}).click();
    await expect(page.getByRole("heading",{name:"Data Quality",exact:true})).toBeVisible();
    await page.getByRole("navigation").getByRole("link",{name:"Data Sources"}).click();
    await expect(page.getByRole("heading",{name:"Data Sources",exact:true})).toBeVisible();
    await page.getByRole("navigation").getByRole("link",{name:"Main Map"}).click();
    await page.getByRole("button",{name:"Layer panel",exact:true}).click();
    await expect(page.locator(".layer-panel")).toBeVisible();
    await page.keyboard.press("Escape");
    await expect(page.locator(".layer-panel")).toBeHidden();
    expect((await request.get(stack.baseWeb + "/api/research/operations/jobs")).status()).toBe(404);
    expect((await request.get(stack.baseWeb + "/api/research/geospatial/status?url=https://example.org")).status()).toBe(422);
    expect((await request.get(stack.baseWeb + "/api/research/geospatial/status")).status()).toBe(200);
    expect(errors).toEqual([]);
  } finally {
    await stack.close();
  }
});
