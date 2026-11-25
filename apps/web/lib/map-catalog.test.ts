import { afterEach, describe, expect, it, vi } from "vitest";
import { coordinate, dateRange, features, readPreferences, sourceWindow } from "../app/workspace/catalog";

afterEach(() => vi.unstubAllGlobals());

describe("map catalogue", () => {
  it("keeps UTC ranges bounded and validates WGS84 coordinates", () => {
    expect(dateRange("2024-01-01","2024-12-31")).toEqual({ start:"2024-01-01T00:00:00.000Z", end:"2025-01-01T00:00:00.000Z" });
    expect(dateRange("2024-01-01","2025-01-01")).toBeNull();
    expect(dateRange("2024-02-30","2024-03-01")).toBeNull();
    expect(dateRange("2024-05-01","2024-04-30")).toBeNull();
    expect(coordinate("37.13, 28.34")).toEqual([28.34,37.13]);
    expect(coordinate("91, 28.34")).toBeNull();
    expect(sourceWindow(null)).toBeNull();
    expect(sourceWindow("2017-07-20T22:31:11.260Z")?.end).toBe("2017-07-20T22:31:12.260Z");
  });

  it("normalizes stored preferences and preserves explicitly disabled layers", () => {
    expect(readPreferences('{"theme":"unknown","locale":"de","resolution":5000,"left":false,"visibility":{"grid":false,"aoi":"yes","fake":true}}')).toMatchObject({
      theme:"dark", locale:"tr", resolution:5000, left:false, visibility:{grid:false},
    });
    expect(readPreferences("{").theme).toBe("dark");
  });

  it("resumes at the same offset after 413 and deduplicates across pages", async () => {
    const calls: number[][] = [];
    const fetchMock = vi.fn(async (url: string) => {
      const query = new URL(url,"http://localhost").searchParams;
      const limit = Number(query.get("limit")), offset = Number(query.get("offset"));
      calls.push([offset,limit]);
      if (limit === 100) return new Response(null,{status:413});
      const count = offset ? 4 : 50;
      return Response.json({features:Array.from({length:count},(_,i) => ({id:String(i + (offset ? offset - 1 : 0))}))});
    });
    vi.stubGlobal("fetch",fetchMock);
    const result = await features("geospatial/grids/example/cells",{},new AbortController().signal);
    expect(calls).toEqual([[0,100],[0,50],[50,50]]);
    expect(result.data.features).toHaveLength(53);
    expect(result.partial).toBe(false);
  });

  it("labels incomplete pages and propagates cancellation", async () => {
    const fetchMock = vi.fn().mockResolvedValueOnce(Response.json({features:Array.from({length:100},(_,id)=>({id:String(id)}))}));
    fetchMock.mockResolvedValueOnce(new Response(null,{status:429}));
    vi.stubGlobal("fetch",fetchMock);
    expect(await features("test",{},new AbortController().signal)).toMatchObject({partial:true});
    const controller = new AbortController();
    fetchMock.mockImplementationOnce(() => { controller.abort(); throw controller.signal.reason; });
    await expect(features("test",{},controller.signal)).rejects.toMatchObject({name:"AbortError"});
  });
});
