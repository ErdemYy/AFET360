import { expect, test } from "vitest";
import { series } from "../app/drought/charts";
import { screens } from "../app/drought/screens";
import contract from "./drought-contract.json";
import { parseResult } from "./drought";

test("all research panels have read contracts", () => {
  expect(Object.keys(contract)).toHaveLength(190);
  expect(Object.keys(screens)).toHaveLength(12);
  for (const screen of Object.values(screens)) {
    for (const [key] of screen.panels) expect(contract[key]).toBeDefined();
  }
});

test("pages distinguish missing values, empty storage and static metadata", () => {
  const page = { database_status:"CONNECTED_EMPTY", items:[{source_id:"fixture"}], total_count:1, next_offset:null, limit:1, offset:0 };
  expect(parseResult("sources",page)).toEqual(page);
  expect(()=>parseResult("sources",{...page,items:"bad"})).toThrow();
  expect(()=>parseResult("model-status",null)).toThrow();
});

test("SPI groups do not combine entities or convert gaps to zero", () => {
  const rows = [0,null,NaN,-1].map((spi_value,i)=>({ entity_id:"A", ym:"2021-0"+(i+1),spi_value }));
  const data = series([...rows,{...rows[0],entity_id:"B"}],"spi_value");
  expect(data.size).toBe(2);
  expect([...data.get("A")!.values()]).toEqual([0,null,null,-1]);
  expect(series([...rows,rows[0]],"spi_value").get("A")?.get("2021-01")).toBeNull();
});
