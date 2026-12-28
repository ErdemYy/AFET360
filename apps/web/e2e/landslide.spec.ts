import {expect,test} from "@playwright/test";
import {isolatedStack} from "./stack";
test.use({launchOptions:{args:["--enable-unsafe-swiftshader"]}});
let stack:Awaited<ReturnType<typeof isolatedStack>>|undefined;
let base:string;
test.beforeAll(async()=>{
 if(process.env.AFET360_LANDSLIDE_WEB)base=process.env.AFET360_LANDSLIDE_WEB;
 else {stack=await isolatedStack();base=stack.baseWeb;}
});
test.afterAll(async()=>{await stack?.close();});
const pack=(data:unknown)=>({module:"landslide",hazard_type:"LANDSLIDE",contract_version:"landslide-ls0.v1",phase:"LS-4",data_origin:"DERIVED",concept_class:"METADATA_FOUNDATION",capability_state:"RESEARCH_ONLY",generated_at:"2026-12-16T10:00:00Z",forecast_active:false,official_warning:false,research_only:true,record_count:1,limitations:["TEST_FIXTURE"],data});

test("national workspace, four widths, seven routes, keyboard and theme",async({page})=>{
 const errors:string[]=[];
 page.on("pageerror",e=>errors.push(e.message));
 for(const width of [1440,768,390,320]){
  await page.setViewportSize({width,height:900});
  await page.goto(base+"/landslide");
  await expect(page.getByText("10.206",{exact:true})).toBeVisible();
  if(width===320){
   await page.getByRole("button",{name:"Dili İngilizceye değiştir"}).click();
   await page.getByRole("button",{name:"Light theme"}).click();
   await expect(page.locator(".landslide")).toHaveAttribute("data-theme","light");
   await expect(page.getByRole("heading",{level:1})).toHaveText("Landslide Research");
   await page.getByRole("button",{name:"System theme"}).click();
  }
  if(width<900){
    const toggle=page.locator(".eq-rail-toggle");
    await toggle.click();
    await expect(page.locator(".eq-rail-links a")).toHaveCount(8);
    await page.keyboard.press("Escape");
    await expect(toggle).toBeFocused();
  }
  expect(await page.locator(".eq-header").evaluate(el=>el.clientHeight)).toBeLessThan(80);
  expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
 }
 await page.setViewportSize({width:1440,height:960});
 for(const route of ["atlas","history","terrain","triggers","analysis","sources"]){
  await page.locator('.eq-rail a[href="/landslide/'+route+'"]').click();
  await expect(page).toHaveURL(base+"/landslide/"+route);
  await expect(page.locator("h1")).toBeVisible();
  if(route==="atlas"){
    await expect(page.locator("select option")).toHaveCount(82);
    await page.locator("select").selectOption("TR-53");
    await page.getByRole("button",{name:"Fit Türkiye"}).click();
    await expect(page.locator("select")).toHaveValue("");
    await expect(page.getByText(/COG · METADATA_ONLY/)).toBeVisible();
  }
  if(route==="terrain"){
    await page.locator("select").selectOption("slope_deg");
    await expect(page.locator("select")).toHaveValue("slope_deg");
    await expect(page.getByText("4.430",{exact:true}).or(page.getByText("4430",{exact:true}))).toBeVisible();
  }
  if(route==="analysis")await expect(page.locator("details summary").filter({hasText:/PASS|PARTIAL|BLOCKED/})).toHaveCount(13);
  if(route==="sources")await expect(page.getByText("ACCESS_UNREACHABLE_BLOCKED",{exact:true})).toBeVisible();
 }
 expect(errors).toEqual([]);
});
test("inventory filters, connected empty and unavailable",async({page})=>{
 await page.route("**/api/landslide/events?*",route=>route.fulfill({json:pack({database_status:"CONNECTED_EMPTY",total_matching:0,events:[]})}));
 await page.route("**/api/landslide/inventory?*",route=>route.fulfill({status:503}));
 await page.goto(base+"/landslide/history");
 await expect(page.getByText(/Bağlı · Sorguda kayıt yok/).first()).toBeVisible();
 const filtered=page.waitForRequest(r=>r.url().includes("events?")&&r.url().includes("province_id=TR-53"));
 await page.getByRole("combobox",{name:"İl",exact:true}).selectOption("TR-53");
 await filtered;
 await page.getByRole("button",{name:"Kaynak envanteri"}).click();
 await expect(page.locator("section").filter({hasText:"Sorgu sonuçları"}).getByText(/HTTP 503/)).toBeVisible();
});
test("separate hourly periods and YEAR block",async({page})=>{
 const requested:string[]=[];
 await page.route("**/api/landslide/episodes/*/weather?*",route=>{
   const url=new URL(route.request().url());
   const period=url.searchParams.get("period_class");
   requested.push(url.pathname);
   const series=[{valid_time_utc:period==="EVENT_PERIOD"?"2015-08-24T01:00:00Z":"2015-08-23T22:00:00Z",period_class:period,precipitation_mm:2,soil_moisture_0_7cm:null,as_of_eligible:false,is_station_observation:false}];
   return route.fulfill({json:pack({episode_id:"hopa_2015",database_status:"CONNECTED_POPULATED",series})});
 });
 await page.goto(base+"/landslide/triggers");
 await expect(page.locator(".ls-series")).toHaveCount(2);
 await page.locator("select").selectOption("hopa_2012");
 await expect(page.getByText(/BLOCKED · Yalnızca yıl/)).toBeVisible();
 await expect(page.locator(".ls-series")).toHaveCount(0);
 expect(requested.some(p=>p.includes("hopa_2012"))).toBe(false);
});
test("proxy rejects invalid query and write, main workspace remains accessible",async({request,page})=>{
 expect((await request.get(base+"/api/landslide/events?limit=5000")).status()).toBe(422);
 expect((await request.post(base+"/api/landslide/sources")).status()).toBe(405);
 await page.goto(base+"/");
 await expect(page.locator(".workspace")).toBeVisible();
 await page.getByRole("button", { name: "Afetler" }).click();
 for(const width of [1440,768,390,320]){
  await page.setViewportSize({width,height:900});
  const entry=page.getByRole("link",{name:"Heyelan araştırmaları"});
  await expect(entry).toBeVisible();
  expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
 }
 await page.getByRole("link",{name:"Heyelan araştırmaları"}).click();
 await expect(page).toHaveURL(base+"/landslide");
});
