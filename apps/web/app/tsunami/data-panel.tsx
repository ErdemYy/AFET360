import dynamic from "next/dynamic";
import { useState } from "react";
import { listKeys, records, type Endpoint, type ResponseData, type Row } from "../../lib/tsunami";
import { query, useRead } from "./read";
import { columns, Fields, label, value } from "./fields";
import { Charts } from "./charts";
import type { Context } from "./atlas";
import type { ScreenId } from "./screens";
const Atlas = dynamic(() => import("./atlas"), { ssr: false });
type Props = Context & { screen: ScreenId; endpoint: Endpoint; title: string };

function Summary({ context }: { context: Context }) {
  const { t } = context;
  const coast = useRead("coastline-summary");
  const history = useRead("history/atlas-summary");
  const pilots = useRead(query("propagation/runs"));
  const stations = useRead(query("sea-level/stations"));
  const quality = useRead("data-quality");
  const limits = useRead("limitations");
  const s = coast.data?.summary;
  const values = [
    [t("Doğrulanmış kıyı ili", "Verified coastal provinces"), s?.verified_coastal_provinces, coast],
    [t("Deniz sistemi", "Marine systems"), coast.data?.persisted_marine_systems, coast],
    [
      t("Doğrulanmış tarihsel olay", "Verified historical events"),
      history.data?.items?.[0]?.verified_unique_tsunami_event_count,
      history,
    ],
    [t("Mareograf kaydı", "Station records"), stations.data?.total_count, stations],
    [t("Araştırma koşusu", "Research runs"), pilots.data?.total_count, pilots],
    [t("Kayıtlı sınırlama", "Listed limitations"), limits.data?.items?.length, limits],
  ] as const;
  return (
    <>
      <div className="met-kpis">
        {values.map(([name, v, result]) => (
          <div key={name}>
            <strong>
              {result.error ? (
                <button onClick={result.retry}>{result.error} ↻</button>
              ) : !result.data ? (
                "…"
              ) : typeof v === "number" && v > 0 ? (
                v
              ) : (
                "—"
              )}
            </strong>
            <small>{name}</small>
          </div>
        ))}
      </div>
      <Atlas endpoint="overview" rows={[]} {...context} />
      <details>
        <summary>{t("Veri kalitesi ve açık sınırlamalar", "Data quality and open limitations")}</summary>
        {[quality, limits].map((r, i) =>
          r.error ? (
            <button key={i} onClick={r.retry}>
              {r.error} ↻
            </button>
          ) : (
            <ul key={i}>
              {r.data?.items?.map((row, j) => (
                <li key={j}>
                  {String(row.dimension ?? row.category)} · {String(row.status ?? row.severity)} —{" "}
                  {String(row.blocking_gap ?? row.summary)}
                </li>
              ))}
            </ul>
          ),
        )}
      </details>
    </>
  );
}

const mapPanels = [
  "marine-systems",
  "coastal-segments",
  "coastal-provinces",
  "sea-level/stations",
  "history/field-surveys",
  "history/events",
  "history/runups",
  "source-mechanisms/seismic",
];
const facets = [
  "sea_basin",
  "verification_status",
  "temporal_precision",
  "source_mechanism",
  "source_dataset_id",
  "source_id",
  "category",
  "acquisition_status",
  "segment_class",
  "unit_type",
  "pilot_id",
  "pilot_coast_id",
  "basin",
  "nodal_plane",
  "sampling_resolution",
  "has_verified_marine_coastline",
  "vertical_datum",
  "series_id",
];
function Inventory({ data, context }: { data: ResponseData; context: Props }) {
  const { endpoint, t, screen } = context;
  const all = records(data);
  const [search, find] = useState("");
  const [filters, filter] = useState<Record<string, string>>({});
  const [page, go] = useState(0);
  const [selected, pick] = useState<Row>();
  const rows = (all ?? []).filter(
    (r) =>
      Object.entries(filters).every(([k, v]) => !v || String(r[k]) === v) &&
      (!search ||
        Object.entries(r).some(
          ([k, v]) => k !== "geometry" && String(v).toLowerCase().includes(search.toLowerCase()),
        )),
  );
  const current = selected && rows.includes(selected) ? selected : rows[0];
  const keys = Object.keys(data).filter(
    (k) =>
      !listKeys.some((key) => key === k) &&
      !["module", "database_status", "limit", "offset", "next_offset", "total_count"].includes(k),
  );
  const fields =
    columns[endpoint]?.split(" ") ??
    Object.keys(current ?? {})
      .filter((k) => !k.includes("sha256") && !k.endsWith("_json"))
      .slice(0, 3);
  const options = facets
    .map((k) => ({
      k,
      values: [
        ...new Set(
          all
            ?.map((r) => r[k])
            .filter((x) => x != null)
            .map(String),
        ),
      ],
    }))
    .filter((x) => x.values.length > 1);
  const table = ![
    "verification/classes",
    "inundation/readiness",
    "history/atlas-summary",
    "overview",
  ].includes(endpoint);
  const specific = keys.filter(
    (k) =>
      ![
        "phase",
        "review_status",
        "model_status",
        "readiness_status",
        "calibration_status",
        "forecast_active",
        "tsunami_1_status",
        "tsunami_2_status",
      ].includes(k) &&
      !k.startsWith("official_") &&
      !k.startsWith("validated_") &&
      !k.endsWith("_active") &&
      !k.endsWith("_claimed") &&
      !["operational_tsunami_forecast", "is_calibrated_probability"].includes(k),
  );
  return (
    <>
      {endpoint === "overview" && (
        <>
          <Summary context={context} />
          <Fields row={data} keys={["model_status", "readiness_status", "calibration_status"]} t={t} />
        </>
      )}
      {screen === "readiness" && endpoint === "model-readiness" && (
        <Fields
          row={data}
          t={t}
          keys={[
            "model_status",
            "readiness_status",
            "calibration_status",
            "forecast_active",
            "official_tsunami_warning",
            "validated_inundation_prediction",
          ]}
        />
      )}
      {data.inundation_model_status != null && (
        <div className="met-message">{String(data.inundation_model_status)}</div>
      )}
      {endpoint === "dem-tiles" && <h3>Copernicus GLO-30 · DSM</h3>}
      {screen === "exposure" && <code>COASTAL_BUFFER_RESEARCH_EXPOSURE_NON_SCENARIO</code>}
      {endpoint === "inundation/connected-screening" && (
        <code>CONNECTED_LOW_ELEVATION_COASTAL_SCREENING_NOT_HYDRODYNAMIC_INUNDATION</code>
      )}
      {["source-mechanisms", "propagation"].includes(screen) && (
        <p>{t("Koşullu araştırma · Tahmin değildir", "Conditional research · Not a forecast")}</p>
      )}
      {endpoint === "coastal-provinces" && all?.length === data.total_count && all && all.length > 0 && (
        <div className="met-kpis">
          {[
            [t("İl", "Provinces"), all.length],
            [t("Kıyı", "Coastal"), all.filter((r) => r.has_verified_marine_coastline === true).length],
            [t("İç kesim", "Inland"), all.filter((r) => r.has_verified_marine_coastline === false).length],
          ].map(([name, n]) => (
            <div key={name}>
              <strong>{n}</strong>
              {name}
            </div>
          ))}
        </div>
      )}
      {endpoint === "verification/metrics" && (
        <p className="met-message">
          {t(
            "Keşifsel varış zamanı için küçük örneklem. NULL değerler hesaplanmamış metrikleri gösterir.",
            "Small exploratory arrival sample. NULL marks uncomputed metrics.",
          )}
        </p>
      )}
      {["rasters", "bathymetry/catalog", "dem-tiles"].includes(endpoint) && (
        <p className="met-caption">
          METADATA_ONLY ·{" "}
          {t(
            "Piksel geçerliliği deniz piksel kapsamından ayrıdır.",
            "Pixel validity is distinct from marine coverage.",
          )}
        </p>
      )}
      {endpoint === "monitoring/bulletins" && (
        <p>
          {t("Yalnızca yetkili kurumların kaynak kayıtları", "Source records from official issuers only")}
        </p>
      )}
      {endpoint === "overview" && all && (
        <details>
          <summary>{t("Bilimsel ürün sınıfları", "Scientific product classes")}</summary>
          {value(all, "product_separation", t)}
        </details>
      )}
      {(!all || endpoint === "vertical-datums") && (
        <>
          <p className="met-caption">
            {String(data.phase)} ·{" "}
            {t("API sözleşmesi · aşamaya özgü bilgiler", "API contract · phase-specific information")}
          </p>
          <Fields row={data} keys={specific} t={t} />
        </>
      )}
      {!!all?.length && table && (
        <div className="met-controls">
          <label>
            {t("Bu sayfada ara", "Search this page")}
            <input
              type="search"
              value={search}
              onChange={(e) => {
                find(e.target.value);
                go(0);
              }}
            />
          </label>
          {options.map(({ k, values }) => (
            <label key={k}>
              {label(k, t)}
              <select
                value={filters[k] ?? ""}
                onChange={(e) => {
                  filter({ ...filters, [k]: e.target.value });
                  go(0);
                }}
              >
                <option value="">{t("Tümü", "All")}</option>
                {values.map((v) => (
                  <option key={v}>{v}</option>
                ))}
              </select>
            </label>
          ))}
          {current && rows.length > 1 && (
            <label>
              {t("Kayıt seç", "Select record")}
              <select
                value={rows.indexOf(current)}
                onChange={(e) => {
                  pick(rows[+e.target.value]);
                  go(Math.floor(+e.target.value / 10));
                }}
              >
                {rows.map((r, i) => (
                  <option key={i} value={i}>
                    {String(r[t("name_tr", "name_en")] ?? r[fields[0]] ?? i + 1)} · {i + 1}
                  </option>
                ))}
              </select>
            </label>
          )}
        </div>
      )}
      {mapPanels.includes(endpoint) && rows.length > 0 && (
        <Atlas
          {...context}
          rows={rows}
          select={(r) => {
            pick(r);
            go(Math.floor(rows.indexOf(r) / 10));
          }}
        />
      )}
      {all && !rows.length && (
        <div className="met-message" role="status">
          {all.length
            ? t("Bu sayfada eşleşme yok", "No matches on this page")
            : t(
                "Kayıt aktarılmadı. Tehlike düzeyi hakkında çıkarım yapılamaz.",
                "No records imported. Hazard remains undetermined.",
              )}
        </div>
      )}
      {current && endpoint === "history/atlas-summary" && (
        <details>
          <summary>{t("Özetin kaynağı ve kapsamı", "Summary source and scope")}</summary>
          <Fields row={current} t={t} />
        </details>
      )}
      {current && <Charts endpoint={endpoint} rows={rows} row={current} t={t} />}
      {current && table && (
        <>
          <div className="met-pager">
            <small>
              {t("Eşleşen kayıt", "Matching records")} · {rows.length}
            </small>
            {rows.length > 10 && (
              <>
                <button disabled={!page} onClick={() => go(page - 1)}>
                  ← {t("Önceki", "Previous")}
                </button>
                {page + 1} / {Math.ceil(rows.length / 10)}
                <button disabled={(page + 1) * 10 >= rows.length} onClick={() => go(page + 1)}>
                  {t("Sonraki", "Next")} →
                </button>
              </>
            )}
          </div>
          <div className="met-table-scroll" tabIndex={0} role="region" aria-label={context.title}>
            <table>
              <thead>
                <tr>
                  {fields.map((k) => (
                    <th key={k}>{label(k, t)}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {rows.slice(page * 10, page * 10 + 10).map((r, i) => (
                  <tr key={i} data-current={current === r}>
                    {fields.map((k, j) => (
                      <td key={k}>
                        {j ? (
                          value(r[k], k, t)
                        ) : (
                          <button aria-pressed={r === current} onClick={() => pick(r)}>
                            {value(k === "name_tr" ? (r[t("name_tr", "name_en")] ?? r[k]) : r[k], k, t)}
                          </button>
                        )}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
      {current && table && endpoint !== "overview" && (
        <details className="met-detail" open={screen === "sources" || endpoint === "history/field-surveys"}>
          <summary>
            {t("Seçili kaydın ayrıntıları", "Selected record details")} · {rows.indexOf(current) + 1}
          </summary>
          <Fields row={current} t={t} />
        </details>
      )}
      <details>
        <summary>
          {t("Kaynak ve sözleşme", "Provenance and contract")} · /{endpoint}
        </summary>
        <p>
          {t(
            "Kaynak metinleri özgün dilindedir. Verilmeyen zaman, geçerlilik, sürüm, kalite ve belirsizlik bilgileri bilinmiyor.",
            "Source text retains its original language. Unreported dates, validity, versions, quality and uncertainty are unknown.",
          )}
        </p>
        <Fields row={data} keys={keys} t={t} />
      </details>
    </>
  );
}
export function DataPanel(context: Props) {
  const { endpoint, title, t } = context;
  const [offset, set] = useState(0);
  const { data, error, retry } = useRead(query(endpoint, offset));
  const count = data?.items?.length ?? 0;
  return (
    <section className="met-card" aria-busy={!data && !error}>
      <div className="met-card-head">
        <h2>{title}</h2>
      </div>
      {error ? (
        <div className="met-message" role="alert">
          {error} ·{" "}
          {error === "HTTP 422"
            ? t("Geçersiz filtre veya alan", "Invalid filter or bounds")
            : error === "DB_UNAVAILABLE"
              ? t("Veritabanına erişilemiyor", "Database unavailable")
              : t("Yanıt alınamadı", "Response unavailable")}{" "}
          <button onClick={retry}>{t("Tekrar dene", "Retry")}</button>
        </div>
      ) : !data ? (
        <p role="status">{t("Yükleniyor", "Loading")}…</p>
      ) : (
        <>
          <p className="met-caption">
            {endpoint === "overview"
              ? t("Genel bakış sözleşmesi", "Overview contract")
              : t("Veritabanı", "Database")}{" "}
            · {data.database_status}
            {data.database_status === "CONNECTED_EMPTY" && records(data)?.length
              ? t(" · Sözleşme kataloğu", " · Contract catalogue")
              : ""}
            {data.payload_truncated ? " · PARTIAL_COVERAGE" : ""}
          </p>
          <Inventory key={offset} data={data} context={context} />
          {data.limit && (offset > 0 || offset + count < (data.total_count ?? 0)) ? (
            <div className="met-pager">
              <button disabled={!offset} onClick={() => set(0)}>
                {t("Başa dön", "First")}
              </button>
              <button
                disabled={!count || offset + count >= (data.total_count ?? 0)}
                onClick={() => set(offset + count)}
              >
                {t("Sonraki veri sayfası", "Next data page")}
              </button>
            </div>
          ) : null}
        </>
      )}
    </section>
  );
}
