import { describe, expect, it } from "vitest";
import { stateName, translator } from "../app/workspace/strings";
import {
  defaultTerrainOpacity,
  defaultTerrainVisibility,
  opaqueTerrainOverlays,
  sectorLabel,
  terrainLayerName,
  terrainOverlayOrder,
} from "../app/workspace/terrain";

describe("terrain workspace helpers", () => {
  it("localizes terrain layer names and compass sectors in TR and EN", () => {
    const tr = translator("tr");
    const en = translator("en");
    expect(terrainLayerName(tr, "elevation")).toBe("Yükseklik (DEM)");
    expect(terrainLayerName(en, "elevation")).toBe("Elevation (DEM)");
    expect(terrainLayerName(tr, "hillshade")).toBe("Gölgeli Arazi");
    expect(terrainLayerName(en, "contours")).toBe("Contours");

    expect(sectorLabel(tr, "NE")).toBe("KD");
    expect(sectorLabel(en, "NE")).toBe("NE");
    expect(sectorLabel(tr, "SW")).toBe("GB");
    expect(sectorLabel(tr, null)).toBe("Belirsiz");
    expect(sectorLabel(en, null)).toBe("Undefined");
  });

  it("keeps terrain overlays off by default and enforces opaque raster exclusivity set", () => {
    expect(terrainOverlayOrder).toEqual(["elevation", "slope", "aspect", "hillshade", "contours"]);
    for (const id of terrainOverlayOrder) {
      expect(defaultTerrainVisibility[id]).toBe(false);
      expect(defaultTerrainOpacity[id]).toBeGreaterThan(0);
    }
    expect(opaqueTerrainOverlays.has("elevation")).toBe(true);
    expect(opaqueTerrainOverlays.has("slope")).toBe(true);
    expect(opaqueTerrainOverlays.has("aspect")).toBe(true);
    expect(opaqueTerrainOverlays.has("hillshade")).toBe(false);
    expect(opaqueTerrainOverlays.has("contours")).toBe(false);
  });

  it("localizes terrain scientific quality and availability statuses", () => {
    const tr = translator("tr");
    const en = translator("en");
    expect(stateName(tr, "TERRAIN_AVAILABLE")).toBe("Arazi hazır");
    expect(stateName(en, "TERRAIN_AVAILABLE")).toBe("Terrain available");
    expect(stateName(tr, "ASSET_MISSING")).toBe("Raster varlığı eksik");
    expect(stateName(en, "OUTSIDE_RASTER")).toBe("Outside raster");
    expect(stateName(tr, "NO_DATA")).toBe("Veri Bulunmuyor");
  });
});
