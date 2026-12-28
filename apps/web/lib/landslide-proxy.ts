const fixed = new Set([
  "capabilities","taxonomy","scientific-readiness","geography/overview","model-status","geography/coverage",
  "geography/pilot-areas","geography/crs-zones","map/layers","events/statistics","inventory/statistics","coverage",
  "terrain/overview","terrain/factors","terrain/coverage","terrain/quality","episodes",
  ...["spatiotemporal","episode-distribution","terrain-associations","trigger-associations","readiness","limitations"].map(k=>"analysis/"+k)
]);
const paged="limit offset ";
const rules = new Map(Object.entries({
  sources:"scope acquisition_status eligible_only","geography/provinces":paged+"region utm_zone bbox",
  events:paged+"province_id rainfall_episode_id bbox trigger_type sort_by","events/geojson":"bbox limit",
  inventory:paged+"province_id rainfall_episode_id source_dataset_id sort_by","data-quality":"source_dataset_id",
  "terrain/assets":paged+"factor_id asset_role","terrain/slope-units":paged+"pilot_id bbox"
}));
const detail=/^(?:geography\/provinces\/TR-\d{2}(?:\/geometry)?|events\/[^/]+(?:\/(?:geometry|sources))?|inventory\/[^/]+(?:\/terrain)?|terrain\/(?:assets|slope-units)\/[^/]+|episodes\/[^/]+(?:\/(?:weather|antecedent-factors|temporal-evidence))?)$/;
function bounds(raw:string){
  if(!/^-?\d{1,3}(?:\.\d{1,8})?(,-?\d{1,3}(?:\.\d{1,8})?){3}$/.test(raw))return false;
  const [w,s,e,n]=raw.split(",").map(Number);
  return w>=-180&&s>=-90&&w<e&&s<n&&e<=180&&n<=90;
}
export function target(parts:string[],query:URLSearchParams){
  if(parts.some(p=>!/^[a-zA-Z0-9][a-zA-Z0-9_.:-]{0,127}$/.test(p)))return null;
  const path=parts.join("/");
  if(!fixed.has(path)&&!rules.has(path)&&!detail.test(path))return null;
  const weather=path.startsWith("episodes/")&&parts[2]==="weather";
  const keys=(rules.get(path)??(weather?paged+"period_class":"")).split(" ");
  for(const [key,value] of query){
    if(!key||!keys.includes(key)||query.getAll(key).length!==1)return null;
    if(key==="bbox"){if(!bounds(value))return null;continue;}
    if(!/^[\p{L}\d][\p{L}\d_.: -]{0,127}$/u.test(value))return null;
    if(key==="limit"&&(!/^[1-9]\d{0,2}$/.test(value)||Number(value)>(weather?500:path==="events/geojson"?250:100)))return null;
    if(key==="offset"&&(!/^\d{1,6}$/.test(value)||(path==="geography/provinces"&&Number(value)>81)))return null;
    if(key==="province_id"&&!/^TR-(0[1-9]|[1-7]\d|8[01])$/.test(value))return null;
    if(key==="period_class"&&!["EVENT_PERIOD","PRE_EVENT_ANTECEDENT","POST_EVENT_CONTEXT"].includes(value))return null;
  }
  return path;
}
// Registry metadata may describe restricted products. Never pass raw attributes, credentials or storage pointers.
export function publicValue(key:string,value:unknown){
  if(/raw_|token|password|secret|auth.*details|file_path|storage|local_path|uri$|api_key|details_json|^__proto__$/i.test(key))return undefined;
  if(typeof value==="string"&&/(?:[a-z]:[\\/]|\\\\|(?:^|\s)\/(?:home|mnt|tmp|var|users|opt|root|data)\/|https?:\/\/|localhost|127\.0\.0\.1|bearer\s)/i.test(value))return undefined;
  return value;
}
