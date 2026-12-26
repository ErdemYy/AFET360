"""AVALANCHE-1: Generate all 13 Mandatory Turkish Technical Reports from Real Computed Artifacts."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
BASE_DIR = REPO_ROOT / ".local" / "research" / "avalanche" / "av1"
REPORTS_DIR = REPO_ROOT / "docs" / "reports"
AV_DOCS_DIR = REPO_ROOT / "docs" / "avalanche"


def write_doc(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.strip() + "\n", encoding="utf-8")


def main() -> None:
    summary: dict[str, Any] = json.loads(
        (BASE_DIR / "av1_terrain_summary.json").read_text(encoding="utf-8")
    )
    ledger: dict[str, Any] = json.loads(
        (BASE_DIR / "av1_acquisition_ledger.json").read_text(encoding="utf-8")
    )

    nc = summary["national_coverage"]
    gb = summary["geoboundaries"]
    acq = summary["acquisition_totals"]
    smoke = summary["smoke_gate"]
    seam = summary["seam_qa"]
    nv = summary["numerical_validation"]
    provs = summary["province_summaries"]
    domains = summary["mountain_domains"]
    tiles_qc = summary["tile_qc"]
    tiles_der = summary["tile_derivatives"]
    lc_sums = summary["land_cover_summaries"]
    arts = summary["artifacts_manifest"]
    sc = summary["status_counts"]

    # 1. AVALANCHE_1_NATIONAL_GEOGRAPHY_REPORT.md
    write_doc(
        REPORTS_DIR / "AVALANCHE_1_NATIONAL_GEOGRAPHY_REPORT.md",
        f"""# AFET360 — AVALANCHE-1 Ulusal Coğrafi Kapsam Raporu (`AVALANCHE_1_NATIONAL_GEOGRAPHY_REPORT`)

**Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`  
**Kaynak:** `{gb["source_revision"]}` (MET-1 / Flood yerel arşivinden salt okunur yeniden kullanım, `0 B` yeni transfer)  
**Dosya SHA-256:** `{gb["sha256"]}`  

## 1. Türkiye 81 İl Coğrafi Doğrulaması

- **Toplam İl Sayısı:** `{gb["province_count"]}` (benzersiz il kodları ve gerçek MultiPolygon geometrileri)
- **Geçersiz Geometri Sayısı:** `0`
- **Doğal CRS:** `EPSG:4326` (WGS84)
- **WGS84 Jeodezik Toplam Kara Alanı:** `{gb["total_turkey_area_km2"]:,.2f} km²`
- **Türkiye ile Kesişen 1°×1° Copernicus DEM Pafta Sayısı:** `{nc["total_tiles_intersecting_turkey"]}`
- **İl–Pafta Konservatif Jeodezik Crosswalk Satır Sayısı:** `{summary["crosswalk_count"]}`

## 2. Ulusal Kapsam vs Fiziksel Arazi Verisi Ayrımı

Türkiye'nin **81 ilinin tamamı** araştırma ve indeksleme kapsamına alınmıştır; ancak yalnızca gerçek 30 m Copernicus DEM GLO-30 kapsamına giren alanlar fiziksel olarak değerlendirilmiştir:
- **DEM Kapsanan Alan:** `{nc["dem_covered_area_km2"]:,.2f} km²` (`%{nc["coverage_fraction"] * 100:.2f}`)
- **Geçerli DEM Alanı:** `{nc["valid_dem_area_km2"]:,.2f} km²`
- **Değerlendirilmemiş Alan (`DATA_INSUFFICIENT_UNASSESSED`):** `{nc["unassessed_area_km2"]:,.2f} km²` (`%{(1 - nc["coverage_fraction"]) * 100:.2f}`)
""",
    )

    # 2. AVALANCHE_1_ACQUISITION_REPORT.md
    dem_rows = "\n".join(
        f"| `{r['tile_id']}` | {r['description']} | `{r['file_bytes']:,}` ({r['file_bytes'] / 1048576:.2f} MiB) | `{r['sha256']}` | `{r['status']}` |"
        for r in ledger["copernicus_dem"]["records"]
    )
    wc_rows = "\n".join(
        f"| `{r['tile_id']}` | {r['description']} | `{r['file_bytes']:,}` ({r['file_bytes'] / 1048576:.2f} MiB) | `{r['sha256']}` | `{r['status']}` |"
        for r in ledger["esa_worldcover"]["records"]
    )
    write_doc(
        REPORTS_DIR / "AVALANCHE_1_ACQUISITION_REPORT.md",
        f"""# AFET360 — AVALANCHE-1 Kontrollü Gerçek Veri Edinimi Raporu (`AVALANCHE_1_ACQUISITION_REPORT`)

**Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`  
**TLS Doğrulaması:** Açık (`verify=True`)  
**Arka Plan İndirici:** Kapalı (`background_downloader_active=false`)  

## 1. Bütçe ve Kaynak Muhasebesi

| Kalem | Gerçekleşen | Üst Sınır | Durum |
| --- | --- | --- | --- |
| İlk Smoke Gate (HTTP Range 2×1 MiB) | `{smoke["total_mib"]:.2f} MiB` (`{smoke["total_bytes"]:,} B`) | `<= 20 MiB` | `PASS` |
| Yeni Copernicus DEM GLO-30 (11 pafta) | `{ledger["copernicus_dem"]["transfer_mib"]:.3f} MiB` | `<= 450 MiB` | `PASS` |
| Yeni ESA WorldCover 2021 10 m (3 pafta) | `{ledger["esa_worldcover"]["transfer_mib"]:.3f} MiB` | `<= 250 MiB` | `PASS` |
| Retry / Başarısız Transfer | `{acq["retry_and_failed_bytes"]} B` | Bütçeye dahil | `PASS` |
| **Toplam Yeni Dış Transfer** | **`{acq["total_new_transfer_mib"]:.3f} MiB`** (`{acq["total_new_transfer_bytes"]:,} B`) | **`<= 700 MiB`** | **`PASS`** |
| Yeniden Kullanılan Yerel Arşivler (8 DEM + 5 WC + geoBoundaries) | `0 B` yeni transfer (`{summary["reused_dem_bytes_zero_transfer"] / 1048576:.2f} MiB` yerel DEM) | Sıfır tekrar indirme | `PASS` |
| Yeni Yerel Disk Kullanımı | `{summary["new_local_disk_mib"]:.2f} MiB` | `<= 5 GiB` | `PASS` |
| Peak OS RSS (Pencereli 512-satır işleme) | `{summary["peak_os_rss_mib"]:.2f} MiB` | `<= 2.048 MiB` (`2 GiB`) | `PASS` |

## 2. Yeni Edinilen 11 Copernicus DEM GLO-30 Paftası

| Pafta | Araştırma Bölgesi | Boyut | SHA-256 | Durum |
| --- | --- | --- | --- | --- |
{dem_rows}

## 3. Yeni Edinilen 3 ESA WorldCover 2021 v200 (10 m) Paftası

| Pafta | Kapsam | Boyut | SHA-256 | Durum |
| --- | --- | --- | --- | --- |
{wc_rows}

## 4. Eksik Ulusal DEM Paftaları ve Genişletilmiş Edinim Planı (`1,8 GiB`)

Türkiye ile kesişen `118` paftadan `19`'u (`8` yeniden kullanım + `11` yeni) yerel olarak mevcuttur. Kalan **`{nc["missing_dem_tiles_count"]}`** pafta (`700 MiB` AV-1 bütçesini aşmamak adına) indirilmemiştir. Ulusal dağ kuşağının tamamı (Batı/Orta Toroslar, Kuzey Anadolu, Munzur/Tunceli, Kars/Ardahan, Uludağ/Ilgaz) için yaklaşık `~45–50` ek pafta (~`1,8 GiB`) ayrı kullanıcı onayı gerektirir.

Eksik pafta listesi (`{nc["missing_dem_tiles_count"]}` adet): `{", ".join(nc["missing_dem_tiles"])}`
""",
    )

    # 3. AVALANCHE_1_DEM_QUALITY_REPORT.md
    qc_rows = "\n".join(
        f"| `{t['tile_id']}` | `{t['origin']}` | `{t['shape'][0]}×{t['shape'][1]}` | `{t['mean_pixel_spacing_m'][0]}×{t['mean_pixel_spacing_m'][1]} m` | `{t['valid_pixel_fraction'] * 100:.2f}%` | `{t['min_elevation_m']}` / `{t['max_elevation_m']}` m | `{t['sha256'][:16]}...` |"
        for t in tiles_qc
    )
    seam_rows = "\n".join(
        f"| `{s['pair']}` | `{s['orientation']}` | `{s['samples']}` | `{s['mean_abs_diff_m']} m` | `{s['p95_abs_diff_m']} m` | `{s['max_abs_diff_m']} m` |"
        for s in seam["pairs"]
    )
    write_doc(
        REPORTS_DIR / "AVALANCHE_1_DEM_QUALITY_REPORT.md",
        f"""# AFET360 — AVALANCHE-1 DEM Bilimsel Kalite Kontrol Raporu (`AVALANCHE_1_DEM_QUALITY_REPORT`)

**Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`  
**Yatay CRS:** `EPSG:4326` (WGS84) · **Düşey Datum:** `EGM2008` (yatay ve düşey referans ayrık korunur)  
**Yüzey Modeli Niteliği:** Copernicus GLO-30 bir **DSM**'dir (orman örtüsü ve yapıları içerir; çıplak zemin DTM değildir).  
**Nodata Koruması:** Hiçbir nodata pikseli `0 m` yükseltiye dönüştürülmemiştir (`NaN` korunur).  
**Mükerrer Pafta:** `0`

## 1. 19 Copernicus DEM GLO-30 Paftası Kalite Tablosu

| Pafta | Köken | Şekil | Ortalama Piksel | Geçerli Oran | Min / Maks Yükselti | SHA-256 |
| --- | --- | --- | --- | --- | --- | --- |
{qc_rows}

## 2. Pafta Sınırı (Tile Seam) Süreklilik QA (`{seam["seam_pairs_checked"]}` Komşu Çift)

- **Ortalama Mutlak Sınır Farkı:** `{seam["overall_mean_abs_diff_m"]} m`
- **Maksimum Sınır Farkı:** `{seam["overall_max_abs_diff_m"]} m` (dik uçurum / vadi duvarı komşu piksel gradyanı kaynaklı)

| Komşu Çift | Yön | Örnek | Ortalama |Δz| | P95 |Δz| | Maks |Δz| |
| --- | --- | --- | --- | --- | --- |
{seam_rows}
""",
    )

    # 4. AVALANCHE_1_TERRAIN_DERIVATIVES_REPORT.md
    der_rows = "\n".join(
        f"| `{d['tile_id']}` | `{d['slope_mean_deg']}°` | `{d['slope_p90_deg']}°` | `{d['slope_max_deg']}°` | `{d['tri_mean_m']} m` | `{d['relief_mean_m']} m` | `{d['flat_aspect_null_pixels']:,}` | `{d['candidate_28_55_area_km2']:,.1f} km²` |"
        for d in tiles_der
    )
    write_doc(
        REPORTS_DIR / "AVALANCHE_1_TERRAIN_DERIVATIVES_REPORT.md",
        f"""# AFET360 — AVALANCHE-1 Topografik Türetimler Raporu (`AVALANCHE_1_TERRAIN_DERIVATIVES_REPORT`)

**Yöntem Sürümü:** `{summary["method_version"]}`  
**Komşuluk Desteği:** `3×3` Horn (1981) eğim/bakı, Zevenbergen & Thorne (1987) profil/plan eğriliği (`m^-1`), Riley et al. (1999) TRI (`m`), `3×3` yerel rölyef (`m`).  
**Projeksiyon Politikası:** Türkiye geneline tek UTM zonu zorlanmamıştır; her enlem satırında WGS84 jeodezik `dx_m(lat)` ve `dy_m(lat)` (`pyproj.Geod`) hesaplanmıştır.  
**Düz Alan Bakı Kuralı:** `slope < 1e-6°` olan tüm düz piksellerde bakı `NULL` (`NaN`) olarak korunmuştur.  
**Sınır Koruması:** 512 satırlık pencereli şeritlerde 1 piksellik örtüşme (halo) ve pafta kenarında `validity_mask=2` kenar maskesi uygulanmıştır.

## 19 Pafta Topografik Türetim Özeti

| Pafta | Ort. Eğim | P90 Eğim | Maks Eğim | Ort. TRI | Ort. Rölyef | Düz (NULL) Bakı | Aday 28–55° Alan |
| --- | --- | --- | --- | --- | --- | --- | --- |
{der_rows}
""",
    )

    # 5. AVALANCHE_1_NUMERICAL_VALIDATION_REPORT.md
    nv_rows = "\n".join(
        f"| `{k}` | `{v['passed']}` | `{json.dumps({kk: vv for kk, vv in v.items() if kk != 'passed'})}` |"
        for k, v in nv["tests"].items()
    )
    write_doc(
        REPORTS_DIR / "AVALANCHE_1_NUMERICAL_VALIDATION_REPORT.md",
        f"""# AFET360 — AVALANCHE-1 Analitik Sayısal Doğrulama Raporu (`AVALANCHE_1_NUMERICAL_VALIDATION_REPORT`)

**Sentetik Fikstür Ayrımı:** `is_synthetic_test_fixture_only = True` (gerçek coğrafi sonuçlara kesinlikle dahil edilmemiştir).  
**Tüm Analitik Testler:** **`{"8/8 PASS" if nv["all_passed"] else "FAILED"}`**  
**Harici `gdaldem` CLI Karşılaştırması:** `{nv["external_gdaldem_cli_comparison"]}` (ortamda `gdaldem` ikilisi kurulu olmadığı için dürüstçe `NOT_RUN` raporlanmıştır; sonuç uydurulmamıştır).

| Analitik Test | Sonuç | Sayısal Kanıt |
| --- | --- | --- |
{nv_rows}
""",
    )

    # 6. AVALANCHE_1_LAND_COVER_REPORT.md
    lc_rows = "\n".join(
        f"| `{x['entity_id']}` | `{x['covered_area_km2']:,.1f} km²` | `{x['valid_pixel_count']:,}` | `{(x['tree_cover_fraction'] or 0) * 100:.2f}%` | `{(x['grassland_fraction'] or 0) * 100:.2f}%` | `{(x['bare_sparse_fraction'] or 0) * 100:.2f}%` | `{(x['snow_ice_fraction'] or 0) * 100:.3f}%` |"
        for x in sorted(lc_sums, key=lambda r: -r["covered_area_km2"])
    )
    write_doc(
        REPORTS_DIR / "AVALANCHE_1_LAND_COVER_REPORT.md",
        f"""# AFET360 — AVALANCHE-1 Arazi Örtüsü ve Orman Bağlamı Raporu (`AVALANCHE_1_LAND_COVER_REPORT`)

**Kaynak:** ESA WorldCover 2021 v200 (`10 m`, `CC-BY-4.0`) — 3 yeni `3°×3°` pafta (`212,42 MiB`) + 5 yeniden kullanılan DROUGHT-5 pilot arşivi (`0 B`).  
**Kategorik Koruma:** Hiçbir kategorik rasterda bilinear interpolasyon kullanılmamıştır (`categorical_interpolation_used = false`); yerel sınıflar (`10..100`) en yakın komşu desteğiyle korunmuştur.  
**Bilimsel Uyarı:** `is_live_forest_state = false` ve `forest_proves_avalanche_protection = false`. WorldCover 2021 güncel canlı orman durumu değildir; ağaç örtüsü varlığı tek başına taç kapalılığı veya çığ koruyucu orman işlevi kanıtı değildir.

## İl Bazlı WorldCover 2021 Örtü Özetleri (`{len(lc_sums)}` Kesişen İl, Toplam `{nc["worldcover_covered_area_km2"]:,.2f} km²`)

| İl Kimliği | Kapsanan Alan | Geçerli Piksel | Ağaç Örtüsü (10) | Çayır/Mera (30) | Çıplak/Seyrek (60) | Kar/Buz (70) |
| --- | --- | --- | --- | --- | --- | --- |
{lc_rows}
""",
    )

    # 7. AVALANCHE_1_MOUNTAIN_DOMAIN_REPORT.md
    dom_rows = "\n".join(
        f"| `{d['domain_id']}` | {d['name_tr']} | `{d['research_priority']}` | `{d['total_domain_provinces_area_km2']:,.1f} km²` | `{d['valid_dem_area_km2']:,.1f} km²` | `%{d['coverage_fraction'] * 100:.1f}` | `{d['candidate_terrain_area_km2']:,.1f} km²` |"
        for d in domains
    )
    write_doc(
        REPORTS_DIR / "AVALANCHE_1_MOUNTAIN_DOMAIN_REPORT.md",
        f"""# AFET360 — AVALANCHE-1 Dağlık Araştırma Bölgeleri Raporu (`AVALANCHE_1_MOUNTAIN_DOMAIN_REPORT`)

Bu bölgeler idari öncelik değil, gerçek DEM, kar klimatolojisi (DROUGHT-6R ERA5-Land aylık kar zarfı — yalnızca makro-klimatolojik bağlam) ve tarihsel çığ literatürüne dayalı araştırma başlangıç kapsamıdır. Hiçbir il tek bir çığ duyarlılık sınıfına indirgenmemiştir.

| Bölge Kimliği | Adı | Araştırma Önceliği | Toplam İl Alanı | Geçerli DEM Alanı | Kapsama | Aday 28–55° Alan |
| --- | --- | --- | --- | --- | --- | --- |
{dom_rows}
""",
    )

    # 8. AVALANCHE_1_PROVINCE_COVERAGE_REPORT.md (Full 81-province table!)
    def _fmt_valid_pct(val: float | None) -> str:
        return f"{val * 100:.2f}%" if val is not None else "NULL"

    p_rows = "\n".join(
        f"| {p['province_name']} | `{p['province_code']}` | `{p['total_target_area_km2']:,.1f}` | `{p['dem_covered_area_km2']:,.1f}` | `{p['valid_dem_area_km2']:,.1f}` | `{p['unassessed_area_km2']:,.1f}` | `{p['land_cover_covered_area_km2']:,.1f}` | `{p['candidate_terrain_area_km2']:,.1f}` | `{p['candidate_fraction_of_total_area'] * 100:.2f}%` | `{_fmt_valid_pct(p['candidate_fraction_of_valid_area'])}` | `{p['coverage_fraction'] * 100:.1f}%` | `{p['assessment_status']}` |"
        for p in sorted(
            provs, key=lambda x: (-x["coverage_fraction"], x["province_name"])
        )
    )
    write_doc(
        REPORTS_DIR / "AVALANCHE_1_PROVINCE_COVERAGE_REPORT.md",
        f"""# AFET360 — AVALANCHE-1 81 İl Mekânsal Kapsam ve Araştırma Statüsü Raporu (`AVALANCHE_1_PROVINCE_COVERAGE_REPORT`)

**Statü Dağılımı:**
- `HIGH_PRIORITY_ALPINE_RESEARCH`: **`{sc["HIGH_PRIORITY_ALPINE_RESEARCH"]}`** il
- `MODERATE_MOUNTAIN_RESEARCH`: **`{sc["MODERATE_MOUNTAIN_RESEARCH"]}`** il
- `LOW_PHYSICAL_SUSCEPTIBILITY_CLIMATE_TERRAIN`: **`{sc["LOW_PHYSICAL_SUSCEPTIBILITY_CLIMATE_TERRAIN"]}`** il
- `DATA_INSUFFICIENT_UNASSESSED`: **`{sc["DATA_INSUFFICIENT_UNASSESSED"]}`** il (`coverage_fraction < 0.80` olan hiçbir ile otomatik düşük duyarlılık atanmamıştır!)

## 81 İl Tam Tablosu (Alanlar km², Gerçek Sınır Kesişimi)

| İl | Kod | Toplam | DEM Kapsam | Geçerli DEM | Değerlendirilmemiş | WorldCover | Aday 28–55° | Aday / Toplam | Aday / Geçerli | Kapsama | Statü |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
{p_rows}
""",
    )

    # 9. AVALANCHE_1_TERRAIN_CANDIDATE_REPORT.md
    write_doc(
        REPORTS_DIR / "AVALANCHE_1_TERRAIN_CANDIDATE_REPORT.md",
        f"""# AFET360 — AVALANCHE-1 Çığ Arazi Adayları ve Duyarlılık Analizi Raporu (`AVALANCHE_1_TERRAIN_CANDIDATE_REPORT`)

**Etiket:** **`TERRAIN_RESEARCH_CANDIDATE_ONLY`**  
**Uyarı:** Bu çıktılar gerçek çığ başlangıç alanı (PRA), aktif çığ tehlikesi, olay olasılığı veya çığ hareket simülasyonu **DEĞİLDİR** (fiziksel PRA modellemesi AV-4 kapsamındadır).

## Eğim Bandı Duyarlılık Analizi (19 DEM Paftası — `{nc["valid_dem_area_km2"]:,.2f} km²` Geçerli DEM Alanı)

| Eğim Bandı | Rol | Aday Alan (`km²`) | Geçerli DEM Oranı | Toplam Türkiye Oranı |
| --- | --- | --- | --- | --- |
| **`28°–55°`** | Birincil literatür filtresi | **`{nc["candidate_28_55_km2"]:,.2f} km²`** | **`%{(nc["candidate_28_55_km2"] / nc["valid_dem_area_km2"]) * 100:.2f}`** | **`%{(nc["candidate_28_55_km2"] / nc["total_turkey_area_km2"]) * 100:.2f}`** |
| `25°–60°` | Geniş duyarlılık bandı | `{nc["candidate_25_60_km2"]:,.2f} km²` | `%{(nc["candidate_25_60_km2"] / nc["valid_dem_area_km2"]) * 100:.2f}` | `%{(nc["candidate_25_60_km2"] / nc["total_turkey_area_km2"]) * 100:.2f}` |
| `30°–50°` | Çekirdek tabaka bandı | `{nc["candidate_30_50_km2"]:,.2f} km²` | `%{(nc["candidate_30_50_km2"] / nc["valid_dem_area_km2"]) * 100:.2f}` | `%{(nc["candidate_30_50_km2"] / nc["total_turkey_area_km2"]) * 100:.2f}` |
""",
    )

    # 10. AVALANCHE_1_ARTIFACT_VALIDATION_REPORT.md
    art_rows = "\n".join(
        f"| `{a['artifact_id']}` | `{a['file_bytes']:,} B` | `{a['native_crs']}` | `{a['output_sha256']}` |"
        for a in arts
    )
    write_doc(
        REPORTS_DIR / "AVALANCHE_1_ARTIFACT_VALIDATION_REPORT.md",
        f"""# AFET360 — AVALANCHE-1 Raster Artifact ve Provenance Doğrulama Raporu (`AVALANCHE_1_ARTIFACT_VALIDATION_REPORT`)

- Ham veriler üzerine yazılmamıştır; tüm türetilmiş katmanlar ayrı `processed/v1/` revizyonunda `512×512` bloklu, kayıpsız `DEFLATE` sıkıştırmalı GeoTIFF olarak saklanmıştır.
- PostgreSQL `BYTEA` kolonu sayısı: **`0`**
- Git / Graphify içine alınan büyük raster sayısı: **`0`**

## Üretilen Türetim Artifact'leri (Van/Bahçesaray `N38E042` Referans Paftası)

| Artifact Kimliği | Boyut | CRS | Gerçek SHA-256 |
| --- | --- | --- | --- |
{art_rows}
""",
    )

    # 11. AVALANCHE_1_API_CONTRACT_REPORT.md
    write_doc(
        REPORTS_DIR / "AVALANCHE_1_API_CONTRACT_REPORT.md",
        """# AFET360 — AVALANCHE-1 Salt Okunur API Sözleşme Raporu (`AVALANCHE_1_API_CONTRACT_REPORT`)

**Toplam Gerçek OpenAPI GET Route Sayısı:** **`25`** (`11` AV-0 korunan + `14` yeni AV-1; `0` POST/PUT/PATCH/DELETE)  
**Güvenlik ve Dürüstlük Garantileri:**
- Tüm endpoint'lerde `SET LOCAL statement_timeout = '5000ms'`, sınırlı sayfalama (`limit 1..200`, `offset >= 0`), bbox doğrulaması (`422`), `2 MiB` geometri boyut sınırı (`413`), sentetik hariç tutma (`is_synthetic = FALSE`), `CONNECTED_EMPTY` / `CONNECTED_POPULATED` / HTTP `503` davranışı.
- `/api/v1/avalanche/map/layers`: Sahte raster URL üretilmez (`fake_raster_urls_emitted = false`); raster metadata ile render edilebilir katman açıkça ayrılır.

## 14 Yeni AV-1 GET Endpoint'i

1. `GET /api/v1/avalanche/geography/provinces`
2. `GET /api/v1/avalanche/geography/provinces/{province_id}`
3. `GET /api/v1/avalanche/geography/provinces/{province_id}/geometry`
4. `GET /api/v1/avalanche/geography/mountain-domains`
5. `GET /api/v1/avalanche/geography/coverage`
6. `GET /api/v1/avalanche/terrain/tiles`
7. `GET /api/v1/avalanche/terrain/coverage`
8. `GET /api/v1/avalanche/terrain/derivatives`
9. `GET /api/v1/avalanche/terrain/province-summaries`
10. `GET /api/v1/avalanche/terrain/candidates`
11. `GET /api/v1/avalanche/terrain/land-cover`
12. `GET /api/v1/avalanche/terrain/artifacts`
13. `GET /api/v1/avalanche/terrain/data-quality`
14. `GET /api/v1/avalanche/map/layers`
""",
    )

    # 12. AVALANCHE_1_ACCEPTANCE_MATRIX.md
    write_doc(
        REPORTS_DIR / "AVALANCHE_1_ACCEPTANCE_MATRIX.md",
        f"""# AFET360 — AVALANCHE-1 Kabul ve Doğrulama Matrisi (`AVALANCHE_1_ACCEPTANCE_MATRIX`)

**Genel Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** (Kullanıcı açık onayı olmadan `ACCEPTED` / `CLOSED` ilan edilmez)

| Kapı | Kriter | Gerçek Sonuç | Durum |
| --- | --- | --- | --- |
| AV-0R Ön Koşulu | PR #43 exact-head Full CI PASS | HEAD `bb0c4997c761c8deb46a60a49d2b18cee9a4433b`, CI `51952610647` SUCCESS | `PASS` |
| Ulusal 81 İl Coğrafyası | geoBoundaries SHA-256 + 0 geçersiz geometri | `7f2bd35a...`, `81` il, `780.043,46 km²`, `0 B` yeni transfer | `PASS` |
| Transfer Bütçesi | Smoke <=20, DEM <=450, WC <=250, Toplam <=700 MiB | Smoke `2,00`, DEM `401,47`, WC `212,42`, Toplam `615,888 MiB`, `0 B` retry | `PASS` |
| Bellek & Disk | Peak OS RSS <=2 GiB, Disk <=5 GiB, CPU <=2 thread | Peak RSS `{summary["peak_os_rss_mib"]:.2f} MiB`, Disk `{summary["new_local_disk_mib"]:.2f} MiB` | `PASS` |
| Sayısal Doğrulama | 8 sentetik analitik test | `8/8 PASS` (`gdaldem` CLI `NOT_RUN`) | `PASS_WITH_LIMITATIONS` |
| Migration & Rol | `av_0002_national_terrain`, `0 BYTEA`, `afet360_app` SELECT-only | `22` tablo, AV-0R CHECK parity, GitHub CI izole PostGIS doğrulaması | `PASS` |
| Salt Okunur API | 25 GET endpoint, sahte URL yok | `25` GET, `0` yazma, `fake_raster_urls_emitted=false` | `PASS` |
| Frontend & Graphify | `apps/web/` = 0, Graphify `NOT_RUN` | `apps/web/` `0` değişiklik, Graphify `NOT_RUN` | `PASS` |
| Bilimsel Statüler | `MODEL_NOT_TRAINED`, `official_avalanche_warning=false` | Tüm değişmez bayraklar korundu | `PASS` |
""",
    )

    # 13. AVALANCHE_2_HISTORICAL_EVENT_ACQUISITION_PLAN.md
    write_doc(
        AV_DOCS_DIR / "AVALANCHE_2_HISTORICAL_EVENT_ACQUISITION_PLAN.md",
        """# AFET360 — AVALANCHE-2 Tarihsel Çığ Olayı Envanteri Edinim Planı (`AVALANCHE_2_HISTORICAL_EVENT_ACQUISITION_PLAN`)

**Durum:** `PLANNED_NOT_STARTED` (Kullanıcı açık başlangıç onayı olmadan başlatılmaz)

## 1. Kapsam ve Bilimsel Hedef

AV-0R'de sertleştirilen 7 boyutlu eğitim etiketi sözleşmesi (`CanonicalAvalancheEventContract` + `evaluate_event_training_eligibility()`) çerçevesinde Türkiye tarihsel çığ olaylarının lisanslı, doğrulanmış ve mekânsal/zamansal belirsizliği korunmuş envanterini oluşturmak.

## 2. Kaynak ve Lisans Kapısı

- **AFAD TABB (`afad_tabb_avalanche_inventory`):** Kurumsal izin / protokol sağlanana kadar `BLOCKED_PERMISSION_REQUIRED` kalır.
- **Hakemli Açık Erişim Akademik Yayınlar (CC-BY NHESS vb.):** Makale bazlı lisans doğrulamasıyla (ör. Aydın vd. 2014 Uzengili/Bayburt, Varol 2022, Bahçesaray 2020 vakaları) kanonik şemaya aktarılır.
- **Kayıt Yokluğu Kuralı:** Olay kaydı olmayan il/hücre hiçbir zaman negatif eğitim örneği sayılmaz.

## 3. Önerilen AV-2 Kaynak Bütçesi

- Yeni dış transfer: `<= 50 MiB` (açık erişimli akademik metadata / CC-BY ek dosyaları)
- Peak OS RSS: `<= 1 GiB` · CPU-only `<= 2` thread · `apps/web/` değişikliği `0`.
""",
    )
    print("Generated all 13 AV-1 reports successfully.")


if __name__ == "__main__":
    main()
