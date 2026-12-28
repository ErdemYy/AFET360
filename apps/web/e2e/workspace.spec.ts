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
    for (const size of [{width:320,height:844},{width:768,height:1024},{width:390,height:844}]) {
      await page.setViewportSize(size);
      for (const locale of ["en","tr"]) {
        await expect(page.locator("html")).toHaveAttribute("lang",locale);
        const links = page.getByRole("navigation").getByRole("link");
        await expect(links).toHaveCount(7);
        expect(await links.evaluateAll(items => items.map(item => item.getAttribute("href")))).toEqual([
          "/", "/?mode=wildfire", "/?mode=weather", "/?mode=earthquake", "/?mode=quality", "/?mode=sources", "/avalanche",
        ]);
        await expect(page.getByRole("navigation").getByRole("link", { name: locale === "tr" ? "Çığ Araştırmaları" : "Avalanche Research", exact: true })).toHaveAttribute("href", "/avalanche");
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

// 1x1 transparent PNG for deterministic terrain tile tests
const tinyPng = Buffer.from(
  "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII=",
  "base64",
);

test("workspace supports 3D terrain, overlays, terrain inspector, sample, and profile", async ({ page }) => {
  const stack = await isolatedStack();
  try {
    const errors: string[] = [];
    page.on("pageerror", (error) => errors.push(error.message));
    await page.route("https://tiles.openfreemap.org/**", async (route) => route.abort("failed"));
    await page.route("**/api/research/geospatial/**", async (route) => {
      const url = new URL(route.request().url());
      const path = url.pathname;
      if (path.endsWith("/aois")) return route.fulfill({ json: collection([feature(aoiId, { key: "mugla-research", version: "1", details: { bounds: [27, 36, 29, 38] } })]) });
      if (path.endsWith("/grids")) return route.fulfill({ json: { items: [gridFixture(gridId, 10000)] } });
      if (path.endsWith("/layers")) return route.fulfill({ json: { items: [] } });
      if (path.endsWith("/cells")) {
        return route.fulfill({ json: collection([feature("00000000-0000-4000-a000-000000000010")]) });
      }
      if (path.endsWith("/summary")) return route.fulfill({ json: {
        weather_sampling: "NOT_SAMPLED", observation_coverage: "UNKNOWN", as_of_eligible: false, forecast_runs: 0,
        sampled_locations: 0, earthquakes: 0, firms_detections: 0,
      } });
      if (path.includes("/cells/")) return route.fulfill({ json: feature(path.split("/").at(-1)!, {
        centroid: point, representative_point: point, full_area_m2: 100000000, clipped_area_m2: 100000000,
        resolution_m: 10000, aoi_fraction: 1.0, row: 1, column: 1,
      }) });
      return route.continue();
    });
    await page.route("**/api/research/terrain/**", async (route) => {
      const url = new URL(route.request().url());
      const path = url.pathname;
      if (path.endsWith("/status")) {
        return route.fulfill({ json: {
          status: "TERRAIN_AVAILABLE", datasets: 1, assets: 4, assets_present_on_disk: 4, assets_missing_on_disk: 0,
          grid_summaries: 1042, automatic_collection_enabled: false, surface_type: "DSM", vertical_datum: "EGM2008", processing_crs: "EPSG:32635",
        } });
      }
      if (path.endsWith("/display/manifest")) {
        return route.fulfill({ json: {
          status: "DISPLAY_READY", dataset_id: "00000000-0000-4000-a000-000000000099",
          product_id: "COP-DEM_GLO-30-DGED", product_version: "GLO-30-Public-COG-v1",
          surface_type: "DSM", vertical_datum: "EGM2008", vertical_crs: "EPSG:3855",
          nominal_resolution_m: 30, style_version: "terrain_display_v1", tile_crs: "EPSG:3857",
          min_zoom: 6, max_zoom: 13, bounds_wgs84: [27.0, 36.0, 29.0, 38.0],
          encoding: "terrarium", license_ref: "https://spacedata.copernicus.eu/",
          attribution: "© DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA",
          layers: {
            "dem-terrarium": { asset_id: "a1", tile_url: "/api/v1/terrain/tiles/dem-terrarium/{z}/{x}/{y}.png", encoding: "terrarium" },
            elevation: { asset_id: "a1", tile_url: "/api/v1/terrain/tiles/elevation/{z}/{x}/{y}.png", unit: "m" },
            slope: { asset_id: "a2", tile_url: "/api/v1/terrain/tiles/slope/{z}/{x}/{y}.png", unit: "deg" },
            aspect: { asset_id: "a3", tile_url: "/api/v1/terrain/tiles/aspect/{z}/{x}/{y}.png", unit: "deg" },
            hillshade: { asset_id: "a4", tile_url: "/api/v1/terrain/tiles/hillshade/{z}/{x}/{y}.png" },
          },
          contours_url: "/api/v1/terrain/contours", profile_url: "/api/v1/terrain/profile",
        } });
      }
      if (path.includes("/tiles/")) {
        return route.fulfill({ status: 200, contentType: "image/png", body: tinyPng });
      }
      if (path.endsWith("/contours")) {
        return route.fulfill({ json: { type: "FeatureCollection", features: [{ type: "Feature", id: "c1", geometry: { type: "LineString", coordinates: [[27.5, 36.8], [28.5, 37.2]] }, properties: { elevation_m: 500, interval_m: 200 } }] } });
      }
      if (path.includes("/grids/") && path.includes("/cells/")) {
        return route.fulfill({ json: {
          grid_id: gridId, cell_id: "00000000-0000-4000-a000-000000000010", raster_dataset_id: "00000000-0000-4000-a000-000000000099",
          algorithm_version: "terrain_v1", source_revision_id: "rev", provenance_id: "prov",
          product_id: "COP-DEM_GLO-30-DGED", product_version: "GLO-30-Public-COG-v1",
          surface_type: "DSM", vertical_datum: "EGM2008", quality_status: "AVAILABLE", inclusion_policy: "PIXEL_CENTER_IN_CELL",
          coverage: { expected_pixel_count: 1000, valid_elevation_pixels: 990, nodata_elevation_pixels: 10, valid_elevation_fraction: 0.99, valid_slope_pixels: 985, valid_slope_fraction: 0.985, valid_aspect_pixels: 960, flat_pixel_count: 25, undefined_aspect_pixels: 15, valid_aspect_fraction: 0.96 },
          elevation_m: { min: 120.5, max: 1450.2, mean: 680.4, median: 650.0, std: 240.1, range: 1329.7, p10: 250.0, p90: 1120.0 },
          slope_deg: { min: 0.0, max: 52.3, mean: 16.4, median: 14.2, std: 9.8, p90: 31.5, flat_pixel_fraction: 0.025 },
          aspect_deg: { circular_mean: 215.4, mean_resultant_length: 0.62, mean_sin: -0.36, mean_cos: -0.5, dominant_sector: "SW", reliable_direction: true },
          license_ref: "https://spacedata.copernicus.eu/", attribution: "© DLR / Airbus / ESA", computed_at: "2026-06-01T08:00:00Z",
        } });
      }
      if (path.endsWith("/sample")) {
        return route.fulfill({ json: {
          status: "AVAILABLE", dataset_id: "00000000-0000-4000-a000-000000000099",
          product_id: "COP-DEM_GLO-30-DGED", product_version: "GLO-30-Public-COG-v1",
          surface_type: "DSM", longitude: 28.36, latitude: 37.21, projected_x: 620000, projected_y: 4120000,
          projected_crs: "EPSG:32635", vertical_datum: "EGM2008", method: "bilinear", aspect_method: "nearest_only",
          elevation_m: 672.4, slope_deg: 11.2, aspect_deg: 184.0, is_flat: false, disclaimer: "Copernicus DEM GLO-30 is a DSM.",
        } });
      }
      if (path.endsWith("/profile")) {
        return route.fulfill({ json: {
          status: "AVAILABLE", dataset_id: "00000000-0000-4000-a000-000000000099",
          surface_type: "DSM", vertical_datum: "EGM2008", total_distance_m: 12000, sample_count: 3, valid_samples: 3,
          min_elevation_m: 100, max_elevation_m: 900, elevation_gain_m: 800,
          points: [
            { index: 0, distance_m: 0, longitude: 28.1, latitude: 37.1, elevation_m: 100, slope_deg: 5 },
            { index: 1, distance_m: 6000, longitude: 28.2, latitude: 37.15, elevation_m: 500, slope_deg: 18 },
            { index: 2, distance_m: 12000, longitude: 28.3, latitude: 37.2, elevation_m: 900, slope_deg: 12 },
          ],
          disclaimer: "Copernicus DEM GLO-30 is a DSM.",
        } });
      }
      return route.continue();
    });

    await page.goto(stack.baseWeb);
    await expect(page.getByTestId("terrain-layer-group")).toBeVisible();
    await expect(page.getByTestId("copernicus-attribution")).toBeVisible();

    // 2D -> 3D toggle and exaggeration
    await page.getByTestId("toggle-3d").click();
    await expect(page.getByTestId("exaggeration-select")).toBeVisible();
    await page.getByTestId("exaggeration-select").selectOption("2");
    await expect(page.getByTestId("terrain-legend")).toContainText("2×");

    // Elevation -> Slope exclusivity + Hillshade + Contours
    await page.getByTestId("terrain-toggle-elevation").check();
    await expect(page.getByTestId("terrain-toggle-elevation")).toBeChecked();
    await page.getByTestId("terrain-toggle-slope").check();
    await expect(page.getByTestId("terrain-toggle-slope")).toBeChecked();
    await expect(page.getByTestId("terrain-toggle-elevation")).not.toBeChecked();
    await page.getByTestId("terrain-toggle-hillshade").check();
    await page.getByTestId("terrain-toggle-contours").check();
    await expect(page.getByTestId("terrain-legend")).toContainText("Horn");
    await expect(page.getByTestId("terrain-legend")).toContainText("200 m");

    // Grid cell Terrain Inspector tab
    await page.getByRole("button", { name: "Grid listesi", exact: true }).click();
    await page.locator(".record-list button").first().click();
    await page.locator(".inspector-tabs").getByRole("button", { name: "Topografya", exact: true }).click();
    await expect(page.getByTestId("grid-terrain-inspector")).toBeVisible();
    await expect(page.getByTestId("grid-terrain-inspector")).toContainText("DSM (DTM değil)");
    await expect(page.getByTestId("grid-terrain-inspector")).toContainText("GB");

    // Point Sample & Elevation Profile panels
    await page.getByRole("button", { name: "Topografik nokta örnekleme", exact: true }).click();
    await expect(page.getByTestId("terrain-sample-panel")).toBeVisible();
    await page.getByRole("button", { name: "Arazi profili çiz", exact: true }).click();
    await expect(page.getByTestId("elevation-profile-panel")).toBeVisible();

    expect(errors).toEqual([]);
  } finally {
    await stack.close();
  }
});
