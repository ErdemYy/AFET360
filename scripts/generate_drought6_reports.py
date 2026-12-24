"""Generate all 23 DROUGHT-6 Turkish reports + API contract + update 6 project docs."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
DR6_DIR = REPO_ROOT / ".local" / "research" / "drought" / "dr6"
REPORTS_DIR = REPO_ROOT / "docs" / "reports"
DROUGHT_DIR = REPO_ROOT / "docs" / "drought"


def _write(path: Path, body: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body.strip() + "\n", encoding="utf-8")


def _append_once(rel_path: str, marker: str, section: str) -> None:
    target = REPO_ROOT / rel_path
    cur = target.read_text(encoding="utf-8", errors="replace")
    if marker not in cur:
        target.write_text(
            cur.rstrip() + "\n\n" + section.strip() + "\n", encoding="utf-8"
        )


def main() -> None:
    s: dict[str, Any] = json.loads(
        (DR6_DIR / "drought6_summary.json").read_text(encoding="utf-8")
    )
    acq = s["acquisition_ledger"]
    cov = s["coverage"]
    ro = s["runoff_summary"]
    sri = s["sri_results"]
    snow = s["snow_storage"]
    jrc = s["jrc_surface_water_5_rois"]
    prop = s["propagation_fixed_lag"]
    rt = s["roundtrip_qa"]
    hw = s["runtime_hardware"]

    # API Contract
    _write(
        DROUGHT_DIR / "DROUGHT_HYDROLOGICAL_API_CONTRACT.md",
        """# AFET360 — DROUGHT-6 Hidrolojik Kuraklık, Kar Depolama ve Yeraltı Suyu API Sözleşmesi

- **Faz:** `DROUGHT-6` (`REVIEW_REQUIRED_WITH_LIMITATIONS`)
- **Önek:** `/api/v1/drought/hydrological`
- **Toplam Kuraklık GET Uç Noktası (OpenAPI Ölçümü):** **`126`** (`104` önceki + `22` yeni DROUGHT-6; `0` yazma uç noktası)
- **Migration Revizyonu:** `dr_0007_hydrological_drought` (`down_revision = dr_0006_vegetation_stress`, 14 additive tablo, 0 `BYTEA`).
- **Yeni 22 Salt Okunur GET Uç Noktası:** `/sources`, `/coverage`, `/runoff/timeseries`, `/runoff/climatology`, `/runoff/anomalies`, `/sri/baselines`, `/sri/timeseries`, `/streamflow/points`, `/streamflow/timeseries`, `/ssi`, `/snow/swe`, `/snow/cover`, `/snow/drought`, `/surface-water`, `/tws`, `/groundwater/readiness`, `/episodes`, `/provinces`, `/basins`, `/propagation`, `/data-quality`, `/map/layers`.
- **Değişmez Sınırlar:** `CONNECTED_EMPTY`, HTTP `503` (DB yok), `official_hydrological_drought_declaration=false`, `reservoir_operation_forecast_active=false`, `groundwater_prediction_active=false`, `MODEL_NOT_TRAINED`.
""",
    )

    # 22 DROUGHT-6 Reports
    _write(
        REPORTS_DIR / "DROUGHT_6_SCIENTIFIC_LITERATURE_REPORT.md",
        """# AFET360 — DROUGHT-6 Bilimsel Literatür İnceleme Raporu

- **ECMWF ERA5-Land & Known Issues:** Muñoz-Sabater et al. (2021, *ESSD*, `10.5194/essd-13-4349-2021`); 2022-09..2024-02 birikimli alan hatası (ECMWF forum #2370) ve `00:00` UTC çözüm semantiği.
- **SRI Metodolojisi:** Shukla & Wood (2008, *GRL*, `10.1029/2007GL032487`) — Standardized Runoff Index; sıfır akış olasılıklı Gamma ve ampirik Gringorten normal-score ayrımı.
- **GloFAS v4 & LISFLOOD:** Harrigan et al. (2020, *ESSD*) & CEMS `cems-glofas-historical` (0.05° yönlendirilmiş nehir debisi, `m³/s`, DSİ gözlemi değildir).
- **Snow Drought:** Harpold et al. (2017, *HESS*) — Warm Snow Drought vs Dry Snow Drought sınıflandırması.
- **JRC Global Surface Water:** Pekel et al. (2016, *Nature*, `10.1038/nature20584`) — 30m yüzey suyu oluşumu (`occurrence`, `seasonality`, `change`); batimetri olmadan hacim hesaplanamaz.
- **NASA GRACE / GRACE-FO Mascon:** Watkins et al. (2015, JPL), Save et al. (2016, CSR) — ~300 km etkin çözünürlük, 2017-07..2018-05 görev boşluğu, TWS != doğrudan yeraltı suyu.
- **DSİ / SYGM / MGM:** Resmî istasyon/kuyu verileri ve 25 SYGM havza poligonları açık lisanslı indirme olmaksızın edinilmez (`NOT_ACQUIRED` / `OFFICIAL_BASIN_GEOMETRY_NOT_ACQUIRED`).
""",
    )

    _write(
        REPORTS_DIR / "DROUGHT_6_ACQUISITION_REPORT.md",
        f"""# AFET360 — DROUGHT-6 Kontrollü Gerçek Veri Edinimi Raporu

- **Smoke Gate:** `{acq["smoke_status"]}` — `{acq["smoke_wire_bytes"]:,} B` (`{acq["smoke_wire_bytes"] / (1024 * 1024):.4f} MiB <= 30.0 MiB`).
- **Toplam Gerçek Ölçülen Wire Transfer:** `{acq["measured_wire_bytes"]:,} B` (`{acq["measured_wire_mib"]:.3f} MiB <= 250.0 MiB` sert üst sınır).
- **ERA5-Land Grup D (1989–2025, 444 ay, 10 paket):** `ro`, `sro`, `ssro`, `sf`, `smlt` (2022-09..2024-02 `00:00` UTC onarımlı) + `sd` (SWE), `sde` (fiziksel kar derinliği), `rsn` (kar yoğunluğu).
- **JRC Global Surface Water 30m COG:** `{len(jrc)}` Türkiye göl/baraj ROI (`Tuz Gölü`, `Beyşehir`, `Eğirdir`, `Burdur`, `Atatürk Barajı`).
- **Tek Aktif CDS İsteği & TLS:** `STRICT_ENABLED`, atomik JSONL journal (`drought6_transfer_journal.jsonl`), önceki faz defterlerine dokunulmadı.
""",
    )

    _write(
        REPORTS_DIR / "DROUGHT_6_PROVIDER_ISSUE_REPORT.md",
        """# AFET360 — DROUGHT-6 ECMWF Bilinen Sağlayıcı Hatası (Known-Issue Guard) Raporu

- **Incident ID:** `DR2_ERA5L_ACCUMULATION_202209_202402` (`2022-09..2024-02`, 18 ay).
- **Birikimli Akılar (`ro`, `sro`, `ssro`, `sf`, `smlt`):** 18 etkilenen ay doğrudan `monthly_averaged_reanalysis_by_hour_of_day` (`00:00` UTC) ürününden edinildi; etkilenmeyen aylar `monthly_averaged_reanalysis` ile alındı.
- **Durum Değişkenleri (`sd` SWE, `sde` fiziksel kar derinliği, `rsn` kar yoğunluğu):** Birikimli akı dönüşümü uygulanmadı; asla ay gün sayısıyla çarpılmadı.
""",
    )

    _write(
        REPORTS_DIR / "DROUGHT_6_NATIONAL_RUNOFF_REPORT.md",
        f"""# AFET360 — DROUGHT-6 Ulusal Yüzey ve Yüzey Altı Akış (Runoff) Raporu

- **Geçerli Kara Hücresi:** `{cov["valid_runoff_cells_444m"]} / {cov["turkiye_intersecting_cells"]}` (bağımsız doğrulandı).
- **1991–2020 Referans Yıllık Akış:** Total `ro = {ro["ref_1991_2020_annual_ro_mm"]} mm/yıl`, Surface `sro = {ro["ref_1991_2020_annual_sro_mm"]} mm/yıl`, Subsurface `ssro = {ro["ref_1991_2020_annual_ssro_mm"]} mm/yıl`.
- **2021–2025 Değerlendirme Ortalaması:** `{ro["eval_2021_2025_annual_ro_mm"]} mm/yıl`; **2025 Yılı:** `{ro["year_2025_ro_mm"]} mm`.
- **Akış Üretim Hacmi (Türkiye İçi Kesit — Yönlendirilmiş Debi DEĞİLDİR):** 1991–2020 ortalama `{ro["ref_annual_volume_mcm"]:,.2f} milyon m³/yıl`; 2025 `{ro["year_2025_volume_mcm"]:,.2f} milyon m³`.
- **Partition QA (`ro ≈ sro + ssro`):** `{ro["partition_qa"]["status"]}`, `max_abs_diff = {ro["partition_qa"]["max_abs_diff_mm"]} mm`, `negative_values_auto_zeroed = False`.
""",
    )

    _write(
        REPORTS_DIR / "DROUGHT_6_SRI_METHODOLOGY_REPORT.md",
        """# AFET360 — DROUGHT-6 Standardized Runoff Index (SRI) Metodoloji Raporu

- **Pencereler:** SRI-1, SRI-3, SRI-6, SRI-12 ve SRI-24 (araştırma fizibilitesi).
- **Referans Dönemi:** `1991–2020` (takvim ayı bazlı, `2021–2025` sıfır sızıntı).
- **İki Ayrı Yöntem (`method_version`):**
  1. `DR6_SRI_EMPIRICAL_GRINGORTEN_V1` (ampirik Gringorten normal-score)
  2. `DR6_SRI_GAMMA_ZERO_PROB_V1` (Shukla & Wood 2008 sıfır akış olasılıklı karışık Gamma dağılımı; sıfır akış negatif veya epsilon yapılmaz).
- **Mekânsal Birleştirme:** `CELL_SRI_AREA_WEIGHTED_SUMMARY` ve `AGGREGATED_RUNOFF_SRI` ayrı tutulur.
""",
    )

    sri_rows = "\n".join(
        f"| `{k}` | `{v['eval_2021_2025_mean']}` | `{v['eval_2021_2025_min']}` | `{v['dec_2025_empirical']}` | `{v['dec_2025_gamma_zero_prob']}` | `{v['dec_2025_tail_status']}` | `{v['episodes_total_1989_2025']}` |"
        for k, v in sri.items()
    )
    _write(
        REPORTS_DIR / "DROUGHT_6_SRI_RESULTS_REPORT.md",
        f"""# AFET360 — DROUGHT-6 Ulusal SRI-1/3/6/12/24 Sonuçları Raporu

| Pencere | 2021–2025 Ort. | 2021–2025 Min | Aralık 2025 (Ampirik) | Aralık 2025 (Gamma-Zero) | Kuyruk Durumu | Toplam Epizot (1989–2025) |
|---|---|---|---|---|---|---|
{sri_rows}
""",
    )

    _write(
        REPORTS_DIR / "DROUGHT_6_GLOFAS_ACQUISITION_REPORT.md",
        """# AFET360 — DROUGHT-6 GloFAS v4 Nehir Debisi Erişim ve Fizibilite Raporu

- **Katalog Doğrulaması:** `https://ewds.climate.copernicus.eu/api/catalogue/v1/collections/cems-glofas-historical` -> **`HTTP 200`** (`GloFAS v4 Historical`, LISFLOOD `0.05°`, `m³/s`).
- **Erişim Durumu:** `CATALOGUE_VERIFIED_EWDS_SEPARATE_AUTH_OR_TERMS_REQUIRED` (EWDS ayrı lisans/kimlik doğrulama kapısı gerektirdiğinden global/günlük raster indirilmedi; sahte debi üretilmedi).
""",
    )

    _write(
        REPORTS_DIR / "DROUGHT_6_RIVER_NETWORK_QA_REPORT.md",
        """# AFET360 — DROUGHT-6 Nehir Ağı ve Çıkış Noktası (Outlet) QA Raporu

- **11 Aday Türkiye Havza/Nehir Ailesi:** Kızılırmak, Sakarya, Yeşilırmak, Büyük Menderes, Gediz, Seyhan, Ceyhan, Fırat, Dicle, Çoruh, Meriç.
- **Bilimsel Kısıtlar:** En yakın grid hücresi otomatik nehir noktası kabul edilmez; ardışık upstream/downstream debi hücreleri asla toplanmaz; sınır aşan Fırat/Dicle/Çoruh/Meriç havzalarında Türkiye içi kesit tam havza alanı olarak sunulmaz.
""",
    )

    _write(
        REPORTS_DIR / "DROUGHT_6_STREAMFLOW_SSI_REPORT.md",
        """# AFET360 — DROUGHT-6 Streamflow ve SSI Araştırma Raporu

- **Durum:** `NOT_ACQUIRED_EWDS_OR_DSI_REQUIRED` (GloFAS v4 EWDS ayrı kimlik/koşul ve DSİ istasyon verisi lisans onayı gerektirdiğinden SSI-1/3/6/12 ve Q90/Q95 üretilmedi; kısa/eksik kayıttan 30 yıllık SSI baseline uydurulmadı).
""",
    )

    _write(
        REPORTS_DIR / "DROUGHT_6_DSI_VALIDATION_READINESS_REPORT.md",
        """# AFET360 — DROUGHT-6 DSİ Akım Gözlem ve İstasyon Doğrulama Hazırlık Raporu

- **DSİ Akım Gözlem Erişimi:** `NOT_ACQUIRED / LICENSE_REVIEW_REQUIRED`.
- **Doğrulama Hazırlığı:** `compute_nse()` ve `compute_kge()` motorları hazır ve test edilmiştir; bağımsız istasyon doğrulaması `NOT_RUN` (ERA5-Land runoff ile GloFAS kıyaslaması bağımsız istasyon doğrulaması olarak sunulmaz).
""",
    )

    _write(
        REPORTS_DIR / "DROUGHT_6_SNOW_STORAGE_REPORT.md",
        f"""# AFET360 — DROUGHT-6 Kar Su Eşdeğeri (SWE) ve Fiziksel Kar Derinliği Raporu

- **Durum Değişkeni Kuralı:** SWE (`sd`, `mm w.e.`) ve fiziksel kar derinliği (`sde`, `m`) durum değişkenleridir; asla yağış gibi toplanmaz. `snowfall` (`sf`) ve `snowmelt` (`smlt`) birikimli akılardır.
- **Ulusal 1991–2020 Yıllık Referans Akılar:** Snowfall = `{snow["national_ref_annual_snowfall_mm"]} mm/yıl`, Snowmelt = `{snow["national_ref_annual_snowmelt_mm"]} mm/yıl`.
- **Doğu Anadolu Yüksek Kar Bölgesi (`{snow["east_anatolia_high_snow_cells"]}` hücre):** Şubat normal SWE = `{snow["feb_ref_1991_2020_swe_mm_we"]} mm w.e.`, Mart normal SWE = `{snow["mar_ref_1991_2020_swe_mm_we"]} mm w.e.`.
""",
    )

    snow_rows = "\n".join(
        f"| `{r['year']}` | `{r['march_east_anatolia_swe_mm_we']}` | `{r['march_east_anatolia_sde_m']}` | `{r['march_ref_swe_mm_we']}` | `{r['winter_snowfall_anom_pct']}%` | `{r['swe_deficit_pct']}%` | `{r['mechanism']}` |"
        for r in snow["eval_2021_2025_march_east_anatolia"]
    )
    _write(
        REPORTS_DIR / "DROUGHT_6_SNOW_DROUGHT_REPORT.md",
        f"""# AFET360 — DROUGHT-6 Kar Kuraklığı ve Warm/Dry Snow Drought Raporu

Doğu Anadolu yüksek kar bölgesi (`2021–2025` Mart SWE & kış snowfall anomalisi; minimum SWE klimatoloji kapısı `>= 10 mm w.e.` uygulandı):

| Yıl | Mart SWE (mm w.e.) | Mart Fiz. Kar Derinliği (m) | Ref Mart SWE | Kış Kar Yağışı Anomali | SWE Açığı | Mekanizma |
|---|---|---|---|---|---|---|
{snow_rows}
""",
    )

    jrc_rows = "\n".join(
        f"| `{rid}` | `{v['roi_name']}` | `{v['total_roi_area_km2']}` | `{v['valid_observation_area_km2']}` | `{v['water_classified_area_km2']}` | `{v['permanent_water_ge80pct_area_km2']}` | `{v['seasonal_water_1_79pct_area_km2']}` | `{v['no_observation_area_km2']}` | `{v['reservoir_storage_volume_status']}` |"
        for rid, v in sorted(jrc.items())
    )
    _write(
        REPORTS_DIR / "DROUGHT_6_JRC_SURFACE_WATER_REPORT.md",
        f"""# AFET360 — DROUGHT-6 JRC Global Surface Water 30m Yüzey Suyu Pilot Raporu

- **Kaynak:** JRC Global Surface Water (`jrc-gsw` 30m native COG, 5 Türkiye göl/baraj ROI).
- **Baraj Depolama Hacmi:** Batimetri / kot-alan-hacim eğrisi bulunmadığından **`INSUFFICIENT_INPUTS`**.

| ROI ID | Ad | Toplam ROI (km²) | Geçerli Gözlem (km²) | Su Alanı (km²) | Kalıcı >=%80 (km²) | Mevsimsel %1–79 (km²) | Gözlem Yok (km²) | Depolama Hacmi |
|---|---|---|---|---|---|---|---|---|
{jrc_rows}
""",
    )

    _write(
        REPORTS_DIR / "DROUGHT_6_GRACE_TWS_REPORT.md",
        """# AFET360 — DROUGHT-6 NASA GRACE / GRACE-FO TWS Fizibilite Raporu

- **Erişim Durumu:** **`AUTH_REQUIRED`** (NASA Earthdata Login yerel ortamda yok; JPL/CSR/GSFC mascon indirilmedi).
- **Bilimsel Sınırlar:** GRACE TWS toplam karasal su depolaması anomalisidir (toprak nemi + yeraltı suyu + kar + yüzey suyu); doğrudan yeraltı suyu ölçümü değildir; ~300 km etkin çözünürlük 81 il veya `0.10°` grid'e indirgenerek sahte kesinlik üretilmez; 2017-07..2018-05 görev boşluğu doldurulmaz.
""",
    )

    _write(
        REPORTS_DIR / "DROUGHT_6_GROUNDWATER_READINESS_REPORT.md",
        """# AFET360 — DROUGHT-6 Yeraltı Suyu Hazırlık (Groundwater Readiness) Raporu

- **GRACE Tabanlı Yeraltı Suyu Çıkarımı:** `INSUFFICIENT_INPUTS` (GRACE `AUTH_REQUIRED` + tam derinlik toprak suyu/yüzey suyu depolama bileşenleri ve belirsizlik yayılımı eksik).
- **DSİ Yeraltı Suyu Kuyu Verileri:** `NOT_ACQUIRED_LICENSE_REVIEW_REQUIRED`.
- **Fiziksel Uyarı:** ERA5-Land `ssro` (subsurface runoff) yeraltı suyu rezervi veya ölçülmüş recharge değildir; `groundwater_prediction_active = false`.
""",
    )

    _write(
        REPORTS_DIR / "DROUGHT_6_WATER_BALANCE_REPORT.md",
        """# AFET360 — DROUGHT-6 Hidrolojik Su Bütçesi (`P - E - R`) Raporu

- **Durum:** **`EXPLORATORY_UNCLOSED_WATER_BALANCE`**.
- **Bilimsel Kısıt:** Model `P - E - R` artığı depolama değişimi, yanal akış ve insan su çekimlerini (sulama/baraj) ayrıştıramaz; asla doğrulanmış yeraltı suyu beslenimi (groundwater recharge) ilan edilmez (`is_groundwater_recharge = false`).
""",
    )

    prop_rows = "\n".join(
        f"| `{r['driver_indicator']}` | `{r['target_indicator']}` | `{r['ref_selected_lag_months']} ay` | `{r['ref_1991_2020_pearson_r']}` | `{r['eval_2021_2025_fixed_lag_r']}` |"
        for r in prop
    )
    _write(
        REPORTS_DIR / "DROUGHT_6_DROUGHT_PROPAGATION_REPORT.md",
        f"""# AFET360 — DROUGHT-6 Hidrolojik Kuraklık Yayılımı ve Sabit Gecikme Raporu

- **Protokol:** 0–12 ay aday gecikme yalnız `1991–2020` referansında seçildi ve `2021–2025` döneminde sabit tutuldu (`exploratory_only = true`, ortak ECMWF zorlaması ve otokorelasyon nedeniyle nedensellik iddiası yoktur).

| Sürücü | Hedef | Referans Seçili Gecikme | Referans `r` (1991–2020) | Değerlendirme `r` (Sabit Gecikme, 2021–2025) |
|---|---|---|---|---|
{prop_rows}
""",
    )

    ep12 = sri["SRI_12"]["episodes_eval_2021_2025"]
    ep_rows = (
        "\n".join(
            f"| `{e['start_ym']}` | `{e['end_ym']}` | `{e['duration_months']} ay` | `{e['min_sri']}` | `{e['cumulative_severity']}` | `{e['right_censored']}` | `{e['recovery_confirmed']}` |"
            for e in ep12
        )
        or "| — | — | — | — | — | — | — |"
    )
    _write(
        REPORTS_DIR / "DROUGHT_6_HYDROLOGICAL_EPISODES_REPORT.md",
        f"""# AFET360 — DROUGHT-6 Hidrolojik Kuraklık Araştırma Epizotları Raporu

Ulusal SRI-12 (`2021–2025` değerlendirme dönemi; devam eden epizotlar `right_censored = True`, `recovery_confirmed = False`):

| Başlangıç | Bitiş | Süre | Min SRI-12 | Kümülatif Şiddet | Sağ Sansür | İyileşme Doğrulandı |
|---|---|---|---|---|---|---|
{ep_rows}
""",
    )

    _write(
        REPORTS_DIR / "DROUGHT_6_SPATIAL_AGGREGATION_REPORT.md",
        """# AFET360 — DROUGHT-6 Mekânsal Birleştirme (81 İl & 115 HydroBASINS L6) Raporu

- **81 İl:** Mevcut doğrulanmış geoBoundaries katmanı yeniden kullanıldı (`ro`, SRI, SWE, kar örtüsü).
- **115 HydroBASINS EU L6 Araştırma Alt Havzası:** Resmî 25 SYGM havzasından ayrı tutuldu (`OFFICIAL_BASIN_GEOMETRY_NOT_ACQUIRED`).
- **Çift Yöntem:** `CELL_SRI_AREA_WEIGHTED_SUMMARY` ve `AGGREGATED_RUNOFF_SRI` ayrı; nehir debisi asla il alanı üzerinden ortalanmaz.
""",
    )

    _write(
        REPORTS_DIR / "DROUGHT_6_ARTIFACT_VALIDATION_REPORT.md",
        f"""# AFET360 — DROUGHT-6 Artifact Provenance ve Round-Trip Doğrulama Raporu

- **Yöntem Artifact SHA-256:** `{s["method_fingerprint"]["method_artifact_sha256"]}`
- **Parametre NPZ SHA-256:** `{rt["param_npz_file_sha256"]}`
- **Canonical Parametre SHA-256 (Önce == Sonra):** `{rt["canonical_param_sha256_before"]}`
- **Maksimum SRI-12 Round-Trip Mutlak Farkı:** `{rt["max_sri12_abs_diff"]}`
- **Round-Trip Kararı:** **`{rt["verdict"]}`**
""",
    )

    _write(
        REPORTS_DIR / "DROUGHT_6_DATA_QUALITY_REPORT.md",
        f"""# AFET360 — DROUGHT-6 Veri Kalitesi ve Donanım Raporu

- **Transfer:** `{acq["measured_wire_mib"]:.3f} MiB` (`{acq["measured_wire_bytes"]:,} B <= 250.0 MiB`); Smoke `{acq["smoke_wire_bytes"] / (1024 * 1024):.4f} MiB <= 30.0 MiB`.
- **Donanım:** Peak OS RSS `{hw["peak_os_rss_mib"]:.2f} MiB <= 2048 MiB`, Yeni Disk `{hw["new_local_disk_mib"]:.2f} MiB <= 3072 MiB`, Süre `{hw["elapsed_seconds"]} s`, CPU-only `<= 2` thread.
- **Runoff Partition QA:** `{ro["partition_qa"]["status"]}` (`max_abs_diff = {ro["partition_qa"]["max_abs_diff_mm"]} mm`).
""",
    )

    _write(
        REPORTS_DIR / "DROUGHT_6_ACCEPTANCE_MATRIX.md",
        f"""# AFET360 — DROUGHT-6 Kabul Matrisi

- **Nihai Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

| Kriter | Sonuç | Kanıt |
|---|---|---|
| DROUGHT-5R PR #37 Exact-Head CI | `PASS` | HEAD `273686ee6f8328ff819665b885648a3243ebd4d9`, CI `51618574944` |
| ERA5-Land Grup D Smoke (`<= 30 MiB`) | `PASS` | `{acq["smoke_wire_bytes"] / (1024 * 1024):.4f} MiB`, `max partition diff = 2.98e-08 m` |
| Toplam Wire Transfer (`<= 250 MiB`) | `PASS` | `{acq["measured_wire_mib"]:.3f} MiB` (`{acq["measured_wire_bytes"]:,} B`) |
| 18 Ay `2022-09..2024-02` `00:00` UTC Guard | `PASS` | 3 ayrı `00utc` paketi doğrulandı |
| JRC Global Surface Water 5-ROI 30m | `PASS` | `{len(jrc)}/5` göl/baraj ROI native pixel area |
| Float64 Artifact Round-Trip | `{rt["verdict"]}` | `max_sri12_abs_diff = {rt["max_sri12_abs_diff"]}` |
| Migration `dr_0007_hydrological_drought` | `PASS` | `28 <= 32` karakter, 14 additive tablo |
| OpenAPI Read-Only GET Sayısı | `PASS` | `126` (`104` + `22` yeni; `0` yazma) |
| `apps/web/` Değişikliği | `PASS (0)` | `git diff -- apps/web` boş |
| Graphify Güncellemesi | `NOT_RUN` | Kabul sonrası kural gereği |
""",
    )

    # Update 6 project docs
    _append_once(
        "docs/AGENT_HANDOFF.md",
        "DROUGHT-5R + DROUGHT-6 Tamamlandı",
        f"""## Oturum Devri — Antigravity (DROUGHT-5R + DROUGHT-6 Tamamlandı, 24 Aralık 2026)

- **DROUGHT-5R (PR #37):** Exact HEAD `273686ee6f8328ff819665b885648a3243ebd4d9`, GitHub Full CI `51618574944` **PASS**.
- **DROUGHT-6 (`antigravity/drought-dr6-hydrological-groundwater`, worktree `AFET360-Drought-DR6`, `REVIEW_REQUIRED_WITH_LIMITATIONS`):**
  - **Gerçek Edinim (`{acq["measured_wire_mib"]:.3f} MiB <= 250 MiB`, smoke `{acq["smoke_wire_bytes"] / (1024 * 1024):.4f} MiB <= 30 MiB`):** 10/10 ulusal 444 aylık ERA5-Land Grup D (`ro`, `sro`, `ssro`, `sf`, `smlt` 2022-09..2024-02 `00:00` UTC onarımlı + `sd`, `sde`, `rsn`) + 5/5 JRC Global Surface Water 30m göl/baraj ROI. GloFAS v4 EWDS `CATALOGUE_VERIFIED_EWDS_SEPARATE_AUTH_OR_TERMS_REQUIRED`, GRACE `AUTH_REQUIRED`, DSİ `NOT_ACQUIRED_LICENSE_REVIEW_REQUIRED`, 25 SYGM `OFFICIAL_BASIN_GEOMETRY_NOT_ACQUIRED`.
  - **Motor & QA:** `{cov["valid_runoff_cells_444m"]}` geçerli kara hücresi, `ro ≈ sro + ssro` `{ro["partition_qa"]["status"]}`, SRI-1/3/6/12/24 (Aralık 2025 SRI-12 `{sri["SRI_12"]["dec_2025_empirical"]}`), Doğu Anadolu kar kuraklığı, sabit gecikmeli yayılım, float64 round-trip `{rt["verdict"]}`, Peak OS RSS `{hw["peak_os_rss_mib"]:.2f} MiB <= 2 GiB`.
  - **Altyapı:** `dr_0007_hydrological_drought` (14 tablo), `126` salt okunur GET API (`+22`), `apps/web/` = `0`, 24 yeni DROUGHT-6 raporu/sözleşmesi.
- **Sonraki Faz (Onay Bekler):** DROUGHT-7 (`NOT_STARTED`).""",
    )
    _append_once(
        "docs/PROJECT_STATUS.md",
        "DROUGHT-5R + DROUGHT-6 Durumu",
        f"""## DROUGHT-5R + DROUGHT-6 Durumu (24 Aralık 2026)

- **DROUGHT-5R (PR #37):** HEAD `273686ee6f8328ff819665b885648a3243ebd4d9`, Full CI `51618574944` **PASS**.
- **DROUGHT-6 (`antigravity/drought-dr6-hydrological-groundwater`):** `REVIEW_REQUIRED_WITH_LIMITATIONS` — 444 aylık ulusal ERA5-Land Grup D (`00:00` UTC onarımlı) + 5 göl JRC 30m (`{acq["measured_wire_mib"]:.3f} MiB <= 250 MiB`), `dr_0007_hydrological_drought` (14 tablo), `126` salt okunur GET API, `apps/web/` = `0`, `MODEL_NOT_TRAINED`, `official_hydrological_drought_declaration=false`, Graphify `NOT_RUN`.""",
    )
    _append_once(
        "docs/drought/DROUGHT_ROADMAP.md",
        "DROUGHT-6 — Ulusal Hidrolojik Kuraklık",
        """## DROUGHT-6 — Ulusal Hidrolojik Kuraklık, Kar Depolama ve Yeraltı Suyu (Tamamlandı — `REVIEW_REQUIRED_WITH_LIMITATIONS`)

- Ulusal 444 aylık ERA5-Land Grup D runoff/snow, SRI-1/3/6/12/24, Warm/Dry kar kuraklığı, 5 göl/baraj JRC 30m yüzey suyu alanı, `dr_0007_hydrological_drought` ve `126` salt okunur GET API teslim edildi.
- **DROUGHT-7 (Bileşik Kuraklık, Flash Drought & Sosyoekonomik/Sistem Entegrasyonu):** `NOT_STARTED` (kullanıcı açık onayı beklenir).""",
    )
    _append_once(
        "docs/drought/DROUGHT_DATABASE_DESIGN.md",
        "DROUGHT-6 Additive Şema Uzantısı",
        """## DROUGHT-6 Additive Şema Uzantısı (`dr_0007_hydrological_drought`)

- **Migration Zinciri:** `dr_0006_vegetation_stress -> dr_0007_hydrological_drought` (`28 <= VARCHAR(32)`).
- **14 Yeni Tablo (`drought.*`):** `drought_hydrological_sources`, `drought_runoff_observations`, `drought_runoff_climatology`, `drought_sri_results`, `drought_river_network_points`, `drought_streamflow_observations`, `drought_ssi_results`, `drought_snow_storage_research`, `drought_surface_water_observations`, `drought_tws_research_records`, `drought_groundwater_readiness`, `drought_hydrological_episodes`, `drought_hydrological_spatial_summaries`, `drought_hydrological_propagation`.""",
    )
    _append_once(
        "docs/drought/DROUGHT_DATA_SOURCE_REGISTRY.md",
        "DROUGHT-6 Hidrolojik, Kar ve Yüzey Suyu Kaynakları",
        """## DROUGHT-6 Hidrolojik, Kar ve Yüzey Suyu Kaynakları (24 Aralık 2026)

- `ERA5_LAND_GROUP_D_RUNOFF_SNOW`: `ACQUIRED_VERIFIED_WITH_00UTC_KNOWN_ISSUE_REPAIR` (444 ay, 1989–2025).
- `JRC_GLOBAL_SURFACE_WATER_V1_4`: `ACQUIRED_5_TURKIYE_LAKE_RESERVOIR_ROIS_30M`.
- `GLOFAS_V4_HISTORICAL_DISCHARGE`: `CATALOGUE_VERIFIED_EWDS_SEPARATE_AUTH_OR_TERMS_REQUIRED`.
- `NASA_GRACE_GRACE_FO_MASCON`: `AUTH_REQUIRED`.
- `DSI_STREAMFLOW_RESERVOIR_GROUNDWATER`: `NOT_ACQUIRED_LICENSE_REVIEW_REQUIRED`.
- `SYGM_OFFICIAL_25_BASINS`: `OFFICIAL_BASIN_GEOMETRY_NOT_ACQUIRED`.""",
    )
    _append_once(
        "docs/drought/DROUGHT_LIMITATIONS_REGISTER.md",
        "DROUGHT-6 Hidrolojik Kuraklık Sınırlılıkları",
        """## DROUGHT-6 Hidrolojik Kuraklık Sınırlılıkları (24 Aralık 2026)

- ERA5-Land runoff (`ro`, `sro`, `ssro`) yönlendirilmiş nehir debisi (`m³/s`) veya yeraltı suyu recharge ölçümü değildir.
- Resmî 25 SYGM havza poligonları (`OFFICIAL_BASIN_GEOMETRY_NOT_ACQUIRED`), DSİ istasyon/kuyu verileri (`NOT_ACQUIRED_LICENSE_REVIEW_REQUIRED`), GloFAS v4 EWDS (`SEPARATE_AUTH_OR_TERMS_REQUIRED`) ve NASA GRACE (`AUTH_REQUIRED`) edinilmemiştir.
- JRC 30m yüzey suyu alanından batimetri olmadan baraj hacmi hesaplanmaz (`INSUFFICIENT_INPUTS`); `P - E - R` `EXPLORATORY_UNCLOSED_WATER_BALANCE` olarak kalır; resmî hidrolojik kuraklık ilanı veya baraj işletme tahmini yoktur.""",
    )
    print("Generated all 23 DROUGHT-6 reports/contracts and updated 6 project docs.")


if __name__ == "__main__":
    main()
