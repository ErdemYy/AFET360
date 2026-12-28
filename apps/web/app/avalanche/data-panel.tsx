import dynamic from "next/dynamic";
import { useEffect, useState } from "react";
import type { Preferences } from "../workspace/catalog";
import type { Translate } from "../workspace/strings";
import { queries } from "../../lib/avalanche";
import { angles, query, records, useRead, type Row } from "./read";
import { Chart, Fields, getRows, Records, value } from "./records";
import type { ScreenId } from "./screens";

const Atlas = dynamic(() => import("./atlas"), { ssr: false });
const metrics = [
  ["geography/provinces", "İl sınırları", "Province boundaries"],
  ["terrain/tiles", "DEM paftaları", "DEM tiles"],
  ["events", "Kanonik olaylar", "Canonical events"],
  ["susceptibility/release-candidates", "PRA adayları", "PRA candidates"],
  ["triggers/observations", "Saatlik gözlemler", "Hourly observations"],
  ["runout/tracks", "Güzergâhlar", "Tracks"],
  ["exposure/buildings", "Bina maruziyet kayıtları", "Building exposure records"],
  ["verification/overview", "Hazırlığı incelenen ürünler", "Products under review"],
];
function Metric({ spec, t }: { spec: string[]; t: Translate }) {
  const [path, tr, en] = spec;
  const { data, error, retry } = useRead(query(path, { limit: 1 }));
  return (
    <div>
      <span>{t(tr, en)}</span>
      {error ? (
        <button onClick={retry}>
          {error} · {t("Yeniden dene", "Retry")}
        </button>
      ) : !data ? (
        <span>…</span>
      ) : data.database_status === "CONNECTED_EMPTY" ? (
        <small>{t("Bağlı · Kayıt yok", "Connected · No records")}</small>
      ) : (
        <strong>{value(data.persisted_record_count, t)}</strong>
      )}
    </div>
  );
}
function Summary({ t, data }: { t: Translate; data: Row }) {
  return (
    <>
      <div className="met-kpis">
        {metrics.map((spec) => (
          <Metric key={spec[0]} spec={spec} t={t} />
        ))}
      </div>
      <details>
        <summary>{t("Sözleşme ve bilimsel sınırlar", "Contract and scientific limits")}</summary>
        <Fields t={t} row={data} />
      </details>
    </>
  );
}
type Props = {
  screen: ScreenId;
  dark: boolean;
  preferences: Preferences;
  endpoint: string;
  title: string;
  t: Translate;
};
export function DataPanel({ screen, dark, preferences, endpoint, title, t }: Props) {
  const keys = queries[endpoint];
  const map = screen === "atlas" || endpoint === "susceptibility/release-candidates";
  const [draft, edit] = useState<Record<string, string>>({ bbox: map ? "25,35,45,43" : "" });
  const [params, apply] = useState(draft);
  const [offset, page] = useState(0);
  const [month, setMonth] = useState("");
  const [angle, select] = useState(angles[0]);
  const [search, find] = useState("");
  useEffect(() => {
    const timer = setTimeout(() => {
      apply(draft);
      page(0);
    }, 350);
    return () => clearTimeout(timer);
  }, [draft]);
  const support = map && endpoint === "terrain/province-summaries";
  const limit = endpoint === "geography/provinces" || support ? 100 : 20;
  const boundaries = useRead(
    support && params.bbox ? query("geography/provinces", { limit, bbox: params.bbox }) : "",
  );
  const visibleProvinces = new Set(records(boundaries.data?.items).map((r) => r.province_id));
  const outside = map && keys.includes("bbox") && !params.bbox;
  const scenario =
    endpoint === "runout/scenarios" ||
    (keys.includes("scenario_id") && !endpoint.startsWith("susceptibility"));
  const url = query(endpoint, { ...params, limit, offset, ...(scenario ? { scenario_id: angle } : {}) });
  const { data, error, retry } = useRead(outside ? "" : url);
  const filters: Record<string, string> = {
    pilot_id: t("Pilot kodu", "Pilot ID"),
    episode_id: t("Dönem kodu", "Episode ID"),
    province_code: t("İl kodu", "Province code"),
    tile_id: t("Pafta", "Tile"),
    track_id: t("Güzergâh", "Track"),
    scenario_id: t("Senaryo kodu", "Scenario ID"),
    starting_zone_group: t("Başlangıç grubu", "Release group"),
    evidence_status: t("Kanıt durumu", "Evidence status"),
    assessment_status: t("Destek durumu", "Assessment status"),
  };
  const rows = data
    ? getRows(data, endpoint).filter(
        (r) =>
          (!support || visibleProvinces.has(r.province_id)) &&
          (!month || String(r.month_number) === month) &&
          (endpoint !== "runout/scenarios" || r.scenario_id === angle) &&
          (!search ||
            JSON.stringify(r)
              .toLocaleLowerCase(preferences.locale)
              .includes(search.toLocaleLowerCase(preferences.locale))),
      )
    : [];
  const next = data?.next_offset;
  const choices = (k: string) =>
    Array.from(
      new Set(
        records(data?.items)
          .map((r) => r[k])
          .filter((x): x is string => typeof x === "string"),
      ),
    );
  const empty = data?.database_status === "CONNECTED_EMPTY";
  const comparison = endpoint === "exposure/scenario-comparison";
  const name = t("Yeniden dene", "Retry");
  return (
    <section className="met-card">
      <div className="met-card-head">
        <div>
          <h2>{title}</h2>
          {data?.method_version != null && <p>{String(data.method_version)}</p>}
        </div>
      </div>
      <div className="met-controls">
        {scenario && (
          <label>
            {t("Ulaşım açısı", "Travel angle")}
            <select
              value={angle}
              onChange={(e) => {
                select(e.target.value);
                page(0);
              }}
            >
              {angles.map((a) => (
                <option key={a}>{a}</option>
              ))}
            </select>
          </label>
        )}
        {keys
          .filter((k) => filters[k] && !(k === "scenario_id" && scenario))
          .map((k) => (
            <label key={k}>
              {filters[k]}
              <input
                list={k}
                value={draft[k] ?? ""}
                placeholder={k === "province_code" ? "TR-…" : k}
                onChange={(e) => edit({ ...draft, [k]: e.target.value })}
              />
              <datalist id={k}>
                {choices(k).map((x) => (
                  <option key={x} value={x} />
                ))}
              </datalist>
            </label>
          ))}
        {endpoint === "snow/climatology" && (
          <label>
            {t("Ay", "Month")}
            <select onChange={(e) => setMonth(e.target.value)}>
              <option value="">{t("Tümü", "All")}</option>
              {Array.from({ length: 12 }, (_, i) => (
                <option key={i}>{i + 1}</option>
              ))}
            </select>
          </label>
        )}
        {[
          "sources",
          "events/sources",
          "susceptibility/release-candidates",
          "verification/label-readiness",
          "geography/provinces",
        ].includes(endpoint) && (
          <label>
            {t("Sayfada ara", "Search page")}
            <input type="search" value={search} onChange={(e) => find(e.target.value)} />
          </label>
        )}
      </div>
      {map && (
        <>
          {support && boundaries.error && (
            <button onClick={boundaries.retry}>
              {boundaries.error} · {name}
            </button>
          )}
          <Atlas
            endpoint={endpoint}
            rows={rows}
            dark={dark}
            preferences={preferences}
            t={t}
            move={(bbox) => edit((old) => (old.bbox === bbox ? old : { ...old, bbox }))}
          />
          <p>
            {support &&
              t(
                "İl özeti · Gri sınır yetersiz destek, turkuaz sınır araştırma kapsamı. İl içindeki fiziksel destek alanını göstermez. ",
                "Province summary · Grey indicates insufficient support, turquoise indicates research coverage. Boundaries do not delineate physical support within provinces. ",
              )}
            {keys.includes("bbox") || support
              ? params.bbox
              : t(
                  "Harita alanından bağımsız kayıtlar · METADATA_ONLY",
                  "Records independent of viewport · METADATA_ONLY",
                )}
          </p>
        </>
      )}
      {endpoint === "runout/terrain-profiles" && (
        <p className="met-caption">
          {t(
            "Profil örneklerinde güzergâh boyunca ölçülen mesafe ile başlangıçtan yatay uzaklık ayrı verilir.",
            "Profile samples distinguish along-track distance from horizontal displacement.",
          )}
        </p>
      )}
      {comparison && (
        <div className="met-kpis">
          {angles.map((a) => (
            <div key={a}>
              {a}
              {rows
                .filter((r) => r.scenario_id === a)
                .map((r, i) => (
                  <span key={i}>
                    {String(r.starting_zone_group)} · {t("Bina", "Buildings")}{" "}
                    {value(r.unique_exposed_buildings, t)}
                  </span>
                ))}
              {!rows.some((r) => r.scenario_id === a) && <span>—</span>}
            </div>
          ))}
        </div>
      )}
      {endpoint === "susceptibility/release-candidates" && (
        <p className="met-caption">
          {t(
            "Sınıflama pafta sınırına göre yapılır. API bu kayıtlarda pilot AOI sansür durumunu vermiyor.",
            "Grouped by tile boundary. Pilot AOI censoring is unavailable for these records.",
          )}
        </p>
      )}
      {endpoint === "triggers/observations" && (
        <p className="met-caption">
          {t(
            "Saatlik SWE grafiği için bir pilot seçin. Aynı satırdaki ölçümler aynı hücre ve UTC saatine aittir.",
            "Choose one pilot for hourly SWE. Measurements in one row share a cell and UTC hour.",
          )}
        </p>
      )}
      {endpoint === "triggers/compound" && (
        <p>
          {t(
            "Dönem göstergeleri. Eş zamanlı koşullar için aynı hücre ve UTC saatindeki gözlemleri inceleyin.",
            "Episode indicators. Inspect observations for the same grid cell and UTC hour to assess coincidence.",
          )}
        </p>
      )}
      <div role="status">
        {outside ? (
          t("Kapsam dışında", "Outside coverage")
        ) : error ? (
          <div className="met-message">
            {error} · {t("Veriye erişilemiyor", "Data unavailable")} <button onClick={retry}>{name}</button>
          </div>
        ) : !data ? (
          <div className="met-message" aria-busy="true">
            {t("Veriler yükleniyor…", "Loading records…")}
          </div>
        ) : empty ? (
          <div className="met-message">
            CONNECTED_EMPTY ·{" "}
            {t(
              "Veritabanı bağlı. Bu tabloya aktarılmış kayıt yok.",
              "Connected. No persisted records for this table.",
            )}{" "}
            {rows.length > 0 && t("Yalnız yöntem tanımı gösteriliyor.", "Showing method definitions only.")}
          </div>
        ) : null}
      </div>
      {data &&
        (!support || boundaries.data) &&
        (endpoint === "overview" ? (
          <Summary data={data} t={t} />
        ) : (
          <>
            {rows.length > 0 ? (
              <div key={url + search + angle}>
                {endpoint === "geography/coverage" && (
                  <div className="met-kpis">
                    {[
                      "valid_dem_area_km2",
                      "unassessed_area_km2",
                      "missing_tile_count",
                      "coverage_fraction",
                    ].map((k, i) => (
                      <div key={k}>
                        {t(
                          ["Geçerli DEM · km²", "DEM dışı · km²", "Eksik pafta", "DEM oranı"][i],
                          ["Valid DEM · km²", "Outside DEM · km²", "Missing tiles", "DEM fraction"][i],
                        )}
                        <strong>{value(rows[0][k], t)}</strong>
                      </div>
                    ))}
                  </div>
                )}
                <Chart endpoint={endpoint} rows={rows} t={t} />
                <Records rows={rows} endpoint={endpoint} t={t} />
              </div>
            ) : (
              !empty && <p className="met-message">{t("Bu seçim için kayıt yok.", "No matching records.")}</p>
            )}
            {(offset > 0 || typeof next === "number") && (
              <div className="met-pager">
                <span>
                  {t("Başlangıç", "Offset")} {offset} · {rows.length} {t("satır", "rows")}
                </span>
                <button disabled={!offset} onClick={() => page(Math.max(0, offset - limit))}>
                  {t("Önceki", "Previous")}
                </button>
                <button
                  disabled={typeof next !== "number"}
                  onClick={() => typeof next === "number" && page(next)}
                >
                  {t("Sonraki", "Next")}
                </button>
              </div>
            )}
            <p className="av-caption">
              {t(
                "— Eksik veya hesaplanmamış değer. Kaynak, zaman, sürüm ve belirsizlik için kayıt ayrıntılarını açın.",
                "— Missing or uncomputed. Expand records for source, time, revision and uncertainty.",
              )}
            </p>
            {records(data.items).length > 0 && (
              <details>
                <summary>{t("Yanıt bilgisi", "Response metadata")}</summary>
                <code>{endpoint}</code>
                <Fields row={Object.fromEntries(Object.entries(data).filter(([k]) => k !== "items"))} t={t} />
              </details>
            )}
          </>
        ))}
    </section>
  );
}
