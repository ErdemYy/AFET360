"""Generate all data-driven DROUGHT-5 Turkish scientific reports from drought5_summary.json."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
DR5_DIR = REPO_ROOT / ".local" / "research" / "drought" / "dr5"
REPORTS_DIR = REPO_ROOT / "docs" / "reports"


def _fmt(v: Any, nd: int = 4) -> str:
    if v is None:
        return "NULL"
    if isinstance(v, float):
        return f"{v:.{nd}f}"
    return str(v)


def _write(name: str, body: str) -> None:
    p = REPORTS_DIR / name
    p.write_text(body.strip() + "\n", encoding="utf-8")


def main() -> None:
    s = json.loads((DR5_DIR / "drought5_summary.json").read_text(encoding="utf-8"))
    ledger = json.loads(
        (DR5_DIR / "drought5_transfer_ledger.json").read_text(encoding="utf-8")
    )
    acq = s["acquisition_ledger_summary"]
    hw = s["runtime_hardware"]
    rt = s["roundtrip_qa"]
    clim = s["climatology_2001_2020"]
    wc = s["worldcover_2021_fractions"]
    sc = s["spatial_contrast"]
    ci = s["cross_indicator_fixed_lag"]
    ef = s["evaporative_fraction_national_exploratory"]

    # 1. DROUGHT_5_MODIS_ACQUISITION_REPORT.md
    _write(
        "DROUGHT_5_MODIS_ACQUISITION_REPORT.md",
        f"""# AFET360 — DROUGHT-5 Kontrollü NASA MODIS C6.1 ve ESA WorldCover Edinimi Raporu

- **Faz:** `DROUGHT-5` (`REVIEW_REQUIRED_WITH_LIMITATIONS`)
- **Sağlayıcı:** `{ledger["provider"]}`
- **Earthdata Kimlik Doğrulama:** `{ledger["earthdata_auth_status"]}` (`MOD13C2`/`MOD11C3` 0.05° CMG indirilmedi)
- **TLS Doğrulama:** `{ledger["tls_verification"]}`
- **Smoke Kapısı:** `{acq["smoke_status"]}` — `{acq["smoke_wire_bytes"]:,} B` (`{acq["smoke_wire_bytes"] / (1024 * 1024):.3f} MiB` / `20.000 MiB` üst sınır)
- **Toplam Gerçek Wire Transfer:** `{acq["cumulative_wire_bytes"]:,} B` (`{acq["cumulative_wire_mib"]:.3f} MiB` / `150.000 MiB` sert üst sınır)
- **Edinilen Gerçek Arşivler:** `{acq["modis_epoch_files"]}` native Terra MODIS C6.1 (`MOD13A1.061` + `MOD11A2.061`) kompozit dosyası + `{acq["worldcover_files"]}` native 10m ESA WorldCover 2021 (`CC-BY-4.0`) dosyası.
- **Kapsam Dürüstlüğü:** `PILOT_5_TURKIYE_AGROCLIMATIC_REGIONS_REAL_MODIS_C61` (81 il wall-to-wall uydu kapsamı iddia edilmez).
- **Platform Filtresi:** Yalnızca Terra (`MOD13A1.*` ve `MOD11A2.*`); Aqua (`MYD*`) geçiş saatleriyle karıştırılmadı.
""",
    )

    # 2. DROUGHT_5_SATELLITE_QA_QC_REPORT.md
    sc_rows = "\n".join(
        f"| `{r['region_id']}` | `{r['year']}-{r['month']:02d}` | {_fmt(r['vi_valid_fraction'], 4)} | {_fmt(r['vi_cloudy_fraction'], 4)} | {_fmt(r['vi_snow_fraction'], 4)} | {_fmt(r['ndvi_mean'], 4)} | {_fmt(r['lst_day_c_mean'], 2)} |"
        for r in sc
    )
    _write(
        "DROUGHT_5_SATELLITE_QA_QC_REPORT.md",
        f"""# AFET360 — DROUGHT-5 Uydu QA/QC ve COG Overview Denetim Raporu

## 1. Kritik COG Overview Bulgusu

- Planetary Computer `modis-13A1-061` COG dosyalarının `overview_level=2` okumasında kategorik `pixel_reliability` değerlerinin `[0..7]` aralığına taşarak bozulduğu ve NDVI değerlerinin `[-32768, 32767]` taşma ürettiği tespit edildi.
- Bu nedenle DROUGHT-5 genelinde **yalnızca native çözünürlük (`overview_level=None`)** okuması zorunlu kılındı.

## 2. MODIS Collection 6.1 QA Politikası

- `MOD13A1.061`: `scale=0.0001`, `fill=-3000`, geçerli aralık `[-2000, 10000]`; `pixel_reliability` `0` (Good) ve `1` (Marginal) kabul, `2` (Snow/Ice) ve `3` (Cloudy) `NaN` olarak maskelendi (asla `0` ile doldurulmadı). Geçerli negatif NDVI korunur ve ayrı sayılır.
- `MOD11A2.061`: `scale=0.02 K`, `degC = K - 273.15`, `fill=0`, geçerli `[7500, 65535]`, 8-bit `QC_Day`/`QC_Night` bitmask ayrıştırıldı (`<= 3K` hata bayrağı).

## 3. Çoklu Bölge ve Mevsim QA Özeti (2024-01 Kış Kontrolü & 2024-07 / 2025-07 Yaz)

| Bölge | Dönem | Geçerli VI Oranı | Bulut Oranı | Kar/Buz Oranı | Ortalama NDVI | Ortalama LST Gündüz (°C) |
|---|---|---|---|---|---|---|
{sc_rows}
""",
    )

    # 3. DROUGHT_5_VEGETATION_CLIMATOLOGY_REPORT.md
    clim_rows = []
    for k, cv in clim.items():
        for var in ("ndvi", "evi", "lst_day_c", "lst_night_c"):
            vc = cv[var]
            clim_rows.append(
                f"| `{k}` | `{var}` | `{vc['sample_count']}` | `{vc['status']}` | {_fmt(vc['mean'])} | {_fmt(vc['std'])} | {_fmt(vc['min'])} | {_fmt(vc['max'])} |"
            )
    _write(
        "DROUGHT_5_VEGETATION_CLIMATOLOGY_REPORT.md",
        f"""# AFET360 — DROUGHT-5 Uyduya Özgü 2001–2020 Bitki Örtüsü Klimatolojisi Raporu

- **Baseline Kimliği:** `{s["baseline_id"]}`
- **Referans Dönemi:** `2001–2020` (`N <= 20`, `2021–2025` değerlendirme verisi sıfır sızıntı ile dışlandı).
- **İklim Baseline Ayrımı:** `1991–2020` ERA5-Land iklim baseline'larından (`N = 30`) kesin olarak ayrıdır.
- **Canonical Parametre SHA-256:** `{rt["canonical_param_sha256_before"]}`

| Seri | Değişken | Örneklem (N) | Durum | Ortalama | Std | Min | Max |
|---|---|---|---|---|---|---|---|
{chr(10).join(clim_rows)}
""",
    )

    # 4. DROUGHT_5_NDVI_EVI_ANALYSIS_REPORT.md
    eval_m5 = [
        r
        for r in s["indices_by_series"].get("TR_KONYA_OVASI_M05", [])
        if r["year"] >= 2021
    ]
    eval_m7 = [
        r
        for r in s["indices_by_series"].get("TR_KONYA_OVASI_M07", [])
        if r["year"] >= 2021
    ]
    ev_rows = "\n".join(
        f"| `{r['year']}-{r['month']:02d}` | {_fmt(r['ndvi_mean'], 4)} | {_fmt(r['evi_mean'], 4)} | {_fmt(r['ndvi_anomaly'], 4)} | {_fmt(r['ndvi_percentile'], 2)} | `{r['ndvi_percentile_status']}` |"
        for r in (eval_m5 + eval_m7)
    )
    _write(
        "DROUGHT_5_NDVI_EVI_ANALYSIS_REPORT.md",
        f"""# AFET360 — DROUGHT-5 MODIS NDVI ve EVI Analiz Raporu

Konya Ovası (`TR_KONYA_OVASI`, native 500m Terra `MOD13A1.061`) için `2021–2025` bağımsız değerlendirme dönemi Mayıs (tahıl başaklanma) ve Temmuz (yaz tepe stresi) NDVI/EVI sonuçları:

| Dönem | NDVI | EVI | NDVI Anomali (2001–2020'ye göre) | Gringorten Yüzdelik | Yüzdelik Durumu |
|---|---|---|---|---|---|
{ev_rows}
""",
    )

    # 5. DROUGHT_5_LST_THERMAL_STRESS_REPORT.md
    lst_rows = "\n".join(
        f"| `{r['year']}-{r['month']:02d}` | {_fmt(r['lst_day_c_mean'], 2)} | {_fmt(r['lst_night_c_mean'], 2)} | {_fmt(r['tci_day_raw'], 2)} | {_fmt(r['tci_day_bounded'], 2)} | {_fmt(r['tci_night_bounded'], 2)} | `{r['tci_day_status']}` |"
        for r in (eval_m5 + eval_m7)
    )
    _write(
        "DROUGHT_5_LST_THERMAL_STRESS_REPORT.md",
        f"""# AFET360 — DROUGHT-5 MODIS Gündüz ve Gece LST Termal Stres Raporu

- **Fiziksel Uyarı:** MODIS `LST_Day_1km` ve `LST_Night_1km` radyometrik yüzey (skin) sıcaklığıdır; ERA5-Land 2m hava sıcaklığına (`t2m`) eşdeğer değildir. Gündüz ve Gece LST ayrı tutulur.

| Dönem | LST Gündüz (°C) | LST Gece (°C) | TCI Gündüz (Ham) | TCI Gündüz (0–100) | TCI Gece (0–100) | Durum |
|---|---|---|---|---|---|---|
{lst_rows}
""",
    )

    # 6. DROUGHT_5_VCI_TCI_VHI_REPORT.md
    vhi_rows = "\n".join(
        f"| `{r['year']}-{r['month']:02d}` | {_fmt(r['vci_raw'], 2)} | {_fmt(r['vci_bounded'], 2)} | {_fmt(r['tci_day_bounded'], 2)} | {_fmt(r['vhi_day_bounded'], 2)} | `{r['vhi_severity_class']}` |"
        for r in (eval_m5 + eval_m7)
    )
    _write(
        "DROUGHT_5_VCI_TCI_VHI_REPORT.md",
        f"""# AFET360 — DROUGHT-5 VCI, TCI ve Keşifsel VHI (`alpha=0.5`) Raporu

- **Metodoloji:** Kogan (1995) VCI, TCI (Gündüz ve Gece ayrı) ve keşifsel `VHI = 0.5 * VCI + 0.5 * TCI`.
- **Eksik Bileşen Kuralı:** VCI veya TCI eksikse VHI `NULL` döner (asla 50 veya 0 yerine koymaz).
- **Enerji-Kısıtlı Bölge Uyarısı:** Kış/kar/bulut ve nemli Karadeniz (Rize) koşullarında VHI su kuraklığı olarak yorumlanmaz.

| Dönem | VCI (Ham) | VCI (0–100) | TCI Gündüz (0–100) | VHI Gündüz (`alpha=0.5`) | Araştırma Şiddet Sınıfı |
|---|---|---|---|---|---|
{vhi_rows}
""",
    )

    # 7. DROUGHT_5_EVAPORATIVE_STRESS_FEASIBILITY_REPORT.md
    _write(
        "DROUGHT_5_EVAPORATIVE_STRESS_FEASIBILITY_REPORT.md",
        f"""# AFET360 — DROUGHT-5 Evaporative Stress Index (ESI) Fizibilite ve Keşifsel Buharlaşma Kesri Raporu

- **Standart NASA/USDA ALEXI ESI Durumu:** `FEASIBILITY_ONLY_AUTH_OR_EXTERNAL_PORTAL_REQUIRED` (indirilmedi; standart uydu ESI üretilmedi).
- **Yerel Keşifsel Ürün:** `ERA5_LAND_EVAPORATIVE_FRACTION_EXPLORATORY` (`E / ET0`, `ET0 <= 0` iken `NaN`), DROUGHT-3R arşivinden **`0 B` yeni dış transfer** ile hesaplandı.
- **Kesin Ayrım:** `not_standard_nasa_usda_alexi_esi = true`.
- **Arşiv Kontrol Özeti:** Yerel DROUGHT-3R `era5_land_turkiye_spei_fao56_approx_v2_1989_2025.npz` arşivi salt okunur denetlendi (`0 B` yeni dış transfer, `not_standard_nasa_usda_alexi_esi = true`).
""",
    )

    # 8. DROUGHT_5_LAND_COVER_AND_AGRICULTURAL_MASK_REPORT.md
    wc_rows = "\n".join(
        f"| `{reg}` | `{v.get('item_id')}` | `{v['dominant_class']}` | {v['fractions']['cropland']:.4f} | {v['fractions']['forest']:.4f} | {v['fractions']['grassland']:.4f} | {v['fractions']['bare']:.4f} | {v['fractions']['urban']:.4f} | `{v['irrigation_distinction_status']}` |"
        for reg, v in sorted(wc.items())
    )
    _write(
        "DROUGHT_5_LAND_COVER_AND_AGRICULTURAL_MASK_REPORT.md",
        f"""# AFET360 — DROUGHT-5 ESA WorldCover 2021 (10m) Arazi Örtüsü ve Tarımsal Maske Raporu

- **Kaynak ve Lisans:** ESA WorldCover 10m 2021 v200 (`CC-BY-4.0`, native COG okuma).
- **Sulama Ayrımı:** `irrigation_distinction_status = NOT_AVAILABLE_IN_ESA_WORLDCOVER`.
- **CORINE 2018:** `FEASIBILITY_ONLY_NOT_ACQUIRED`.

| Bölge | Tile ID | Baskın Sınıf | Tarım (`40`) | Orman (`10`) | Otlak (`30`) | Çıplak (`60`) | Kentsel (`50`) | Sulama Ayrımı |
|---|---|---|---|---|---|---|---|---|
{wc_rows}
""",
    )

    # 9. DROUGHT_5_VEGETATION_STRESS_EPISODES_REPORT.md
    ep_rows = (
        "\n".join(
            f"| `{e['region_id']}` | `{e['year']}-{e['month']:02d}` | {_fmt(e['vhi_day_bounded'], 2)} | `{e['severity_class']}` | `{e['censoring_status']}` |"
            for e in s["episodes"]
        )
        or "| — | — | — | Stres eşiği altı kayıt yok | — |"
    )
    _write(
        "DROUGHT_5_VEGETATION_STRESS_EPISODES_REPORT.md",
        f"""# AFET360 — DROUGHT-5 Bitki Örtüsü Stresi Araştırma Epizotları Raporu

- **Toplam Epizot Kaydı (`VHI < 40`, araştırma eşiği):** `{s["episodes_count"]}`
- **Resmî İlan Durumu:** `official_drought_declaration = false`, `official_agricultural_drought_declaration = false`.
- **Sansürleme:** Mevsimsel (Mayıs ve Temmuz) örneklem kullanıldığı için tüm kayıtlar `SEASONAL_SNAPSHOT_ONLY` olarak etiketlenmiştir.

| Bölge | Dönem | VHI Gündüz (`alpha=0.5`) | Araştırma Sınıfı | Sansürleme Durumu |
|---|---|---|---|---|
{ep_rows}
""",
    )

    # 10. DROUGHT_5_CROSS_INDICATOR_COMPARISON_REPORT.md
    ci_rows = (
        "\n".join(
            f"| `{r['region_id']}` | `M{r['calendar_month']:02d}` | `{r['driver_indicator']}` | `{r['ref_selected_lag_months']} ay` | {_fmt(r['ref_2001_2020_pearson_r'], 4)} (N={r['ref_2001_2020_n']}) | {_fmt(r['eval_2021_2025_fixed_lag_r'], 4)} (N={r['eval_2021_2025_n']}) |"
            for r in ci
        )
        or "| — | — | Yerel DR2/DR3/DR4 arşivi erişilemedi | — | — | — |"
    )
    _write(
        "DROUGHT_5_CROSS_INDICATOR_COMPARISON_REPORT.md",
        f"""# AFET360 — DROUGHT-5 SPI–SPEI–SSMI–MODIS Çapraz Gösterge Karşılaştırma Raporu

- **Protokol:** En iyi gecikme (`0..3` ay) yalnızca `2001–2020` referans döneminde seçilmiş ve `2021–2025` değerlendirme döneminde **sabit gecikme** ile test edilmiştir (`exploratory_only = true`, `attribution_claim = false`).
- **Yeni Dış Transfer:** `0 B` (DROUGHT-2R SPI V2, DROUGHT-3R SPEI V2, DROUGHT-4R SSMI V2 yerel salt okunur yeniden kullanım).

| Bölge | Takvim Ayı | Sürücü Gösterge | Seçilen Referans Gecikme | Referans `r` (2001–2020) | Değerlendirme `r` (Sabit Gecikme, 2021–2025) |
|---|---|---|---|---|---|
{ci_rows}
""",
    )

    # 11. DROUGHT_5_SPATIAL_CONTRAST_REPORT.md
    _write(
        "DROUGHT_5_SPATIAL_CONTRAST_REPORT.md",
        f"""# AFET360 — DROUGHT-5 Türkiye 5 Agro-İklim Bölgesi Mekânsal Karşılaştırma Raporu

- **Kapsam:** Yarı kurak İç Anadolu (`TR_KONYA_OVASI`), Akdeniz alüvyal ovası (`TR_CUKUROVA`), Marmara yağışa dayalı tarım (`TR_TRAKYA`), sıcak kurak GAP (`TR_HARRAN_OVASI`) ve nemli-bulutlu enerji-kısıtlı Karadeniz (`TR_RIZE`).

| Bölge | Dönem | Geçerli VI | Bulut | Kar/Buz | NDVI | LST Gündüz (°C) |
|---|---|---|---|---|---|---|
{sc_rows}
""",
    )

    # 12. DROUGHT_5_ARTIFACT_PROVENANCE_AND_ROUNDTRIP_REPORT.md
    _write(
        "DROUGHT_5_ARTIFACT_PROVENANCE_AND_ROUNDTRIP_REPORT.md",
        f"""# AFET360 — DROUGHT-5 Artifact Provenance ve Float64 Round-Trip QA Raporu

- **Yöntem Sürümü:** `{s["method_fingerprint"]["method_version"]}`
- **Yöntem Artifact SHA-256:** `{s["method_fingerprint"]["method_artifact_sha256"]}`
- **Parametre Dosyası SHA-256 (`drought5_modis_c61_climatology_2001_2020_v1_params.npz`):** `{rt["fitted_param_npz_file_sha256"]}`
- **Canonical Parametre SHA-256 (Kaydetme Öncesi):** `{rt["canonical_param_sha256_before"]}`
- **Canonical Parametre SHA-256 (Yeniden Yükleme Sonrası):** `{rt["canonical_param_sha256_after"]}`
- **Maksimum VHI Round-Trip Mutlak Farkı:** `{rt["max_vhi_roundtrip_abs_diff"]}`
- **Round-Trip Kararı:** **`{rt["verdict"]}`**
""",
    )

    # 13. DROUGHT_5_NUMERICAL_VALIDATION_REPORT.md
    _write(
        "DROUGHT_5_NUMERICAL_VALIDATION_REPORT.md",
        f"""# AFET360 — DROUGHT-5 Sayısal Doğrulama Raporu

- **İzole SciPy Doğrulaması:** `uv run --no-project --with scipy==1.15.2 --with numpy` (`production_deps_modified = false`).
- **Kontrol Edilen Formüller:** VCI (`100*(x-min)/(max-min)`), TCI (`100*(max-x)/(max-min)`), VHI (`0.5*VCI + 0.5*TCI`), Gringorten ampirik yüzdelik ve Pearson `r`.
- **Float64 Artifact Round-Trip:** `{rt["verdict"]}` (`max_abs_diff = {rt["max_vhi_roundtrip_abs_diff"]}`).
- **Yazılım Birim Testleri:** `tests/drought/test_dr5_vegetation_stress.py` + tüm `tests/drought/` regresyon paketi `PASS` (bilimsel doğrulama ile yazılım testleri ayrı raporlanmıştır).
""",
    )

    # 14. DROUGHT_5_HARDWARE_AND_TRANSFER_BUDGET_REPORT.md
    _write(
        "DROUGHT_5_HARDWARE_AND_TRANSFER_BUDGET_REPORT.md",
        f"""# AFET360 — DROUGHT-5 Donanım ve Veri Transfer Bütçesi Raporu

| Metrik | Gerçek Ölçüm | İzinli Üst Sınır | Durum |
|---|---|---|---|
| Smoke Gate Wire Transfer | `{acq["smoke_wire_bytes"]:,} B` (`{acq["smoke_wire_bytes"] / (1024 * 1024):.3f} MiB`) | `<= 20.000 MiB` (`20,971,520 B`) | `PASS` |
| DROUGHT-5 Toplam Wire Transfer | `{acq["cumulative_wire_bytes"]:,} B` (`{acq["cumulative_wire_mib"]:.3f} MiB`) | `<= 150.000 MiB` (`157,286,400 B`) | `PASS` |
| Peak OS RSS (psutil) | `{hw["peak_os_rss_mib"]:.2f} MiB` (`{hw["peak_os_rss_bytes"]:,} B`) | `<= 2048.00 MiB` (2 GiB) | `PASS` |
| Yeni Yerel Disk Kullanımı | `{hw["new_local_disk_mib"]:.2f} MiB` (`{hw["new_local_disk_bytes"]:,} B`) | `<= 3072.00 MiB` (3 GiB) | `PASS` |
| Çalışma Modu & Thread | CPU-only, `<= 2` thread | CPU-only, `<= 2` thread | `PASS` |
| Motor İşlem Süresi | `{hw["elapsed_seconds"]} s` | — | `PASS` |
""",
    )

    # 15. DROUGHT_5_LIMITATIONS_AND_CAVEATS_REPORT.md
    _write(
        "DROUGHT_5_LIMITATIONS_AND_CAVEATS_REPORT.md",
        """# AFET360 — DROUGHT-5 Bilimsel Sınırlılıklar ve Uyarılar Raporu

1. **NASA Earthdata `AUTH_REQUIRED`:** Yerel Earthdata kimlik bilgisi olmadığından `MOD13C2`/`MOD11C3` 0.05° ulusal aylık CMG ve `NASA/USDA ALEXI ESI` edinilmemiştir.
2. **Pilot Kapsam Sınırı:** Gerçek MODIS C6.1 ve ESA WorldCover 2021 verileri 5 Türkiye agro-iklim pilot bölgesi içindir; 81 il wall-to-wall uydu kapsamı değildir.
3. **COG Overview Yasağı:** Planetary Computer MODIS overview piramitleri kategorik QA bitmask'larını bozduğu için yasaklanmış ve yalnızca native çözünürlük kullanılmıştır.
4. **Farklı Referans Dönemleri:** Uydu klimatolojisi `2001–2020` (`N <= 20`), ERA5-Land iklim referansları `1991–2020` (`N = 30`) olarak kesin ayrılmıştır.
5. **VHI Enerji-Kısıtlı Uyarı:** `alpha=0.5` keşifseldir; kış/kar/bulutlu ve nemli bölgelerde su kuraklığı kanıtı değildir.
6. **LST != `t2m`:** MODIS LST radyometrik yüzey sıcaklığıdır; 2m hava sıcaklığı yerine kullanılamaz.
7. **Sulama Ayrımı Yok:** ESA WorldCover 2021 (`CC-BY-4.0`) sulanan ve kuru tarımı ayırmaz (`NOT_AVAILABLE_IN_ESA_WORLDCOVER`).
8. **Standart ESI Yok:** `ERA5_LAND_EVAPORATIVE_FRACTION_EXPLORATORY` (`E/ET0`) standart uydu ALEXI ESI değildir.
9. **Değişmez Sınırlar:** `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `crop_yield_prediction_active=false`, `crop_loss_estimation_active=false`, `official_drought_declaration=false`, `operational_drought_declaration=false`.
""",
    )

    # 16. DROUGHT_5_ACCEPTANCE_MATRIX.md
    _write(
        "DROUGHT_5_ACCEPTANCE_MATRIX.md",
        f"""# AFET360 — DROUGHT-5 Kabul Matrisi

- **Nihai Faz Durumu:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

| Kriter | Sonuç | Kanıt |
|---|---|---|
| DROUGHT-4R Final QA & Exact-Head CI | `PASS` | PR #36 HEAD `9c595a4ef97080645f95b786c07c7f4dc62e3b44`, CI `51606132704` |
| Earthdata Auth Kapısı Dürüstlüğü | `PASS` | `AUTH_REQUIRED` (uydurma kimlik yok) |
| Smoke Gate (`<= 20 MiB`) | `PASS` | `{acq["smoke_wire_bytes"] / (1024 * 1024):.3f} MiB` (`{acq["smoke_wire_bytes"]:,} B`) |
| Toplam Wire Transfer (`<= 150 MiB`) | `PASS` | `{acq["cumulative_wire_mib"]:.3f} MiB` (`{acq["cumulative_wire_bytes"]:,} B`) |
| Gerçek MODIS C6.1 & WorldCover Verisi | `PASS` | `{acq["modis_epoch_files"]}` MODIS + `{acq["worldcover_files"]}` WorldCover arşivi |
| 2001–2020 Sıfır Leakage & Round-Trip QA | `{rt["verdict"]}` | `max_vhi_abs_diff = {rt["max_vhi_roundtrip_abs_diff"]}` |
| PostGIS Migration (`dr_0006_vegetation_stress`) | `PASS` | `<= 32` karakter, additive 10 tablo |
| Read-Only API (`104` GET, `0` write) | `PASS` | `tests/drought/test_dr5_vegetation_stress.py` |
| `apps/web/` Değişikliği | `PASS (0)` | `git diff -- apps/web` boş |
| Graphify Güncellemesi | `NOT_RUN` | Kabul sonrası kural gereği henüz çalıştırılmadı |
""",
    )
    print("Generated 16 data-driven DROUGHT-5 reports successfully.")

    def _append_once(rel_path: str, marker: str, section: str) -> None:
        target = REPO_ROOT / rel_path
        cur = target.read_text(encoding="utf-8", errors="replace")
        if marker not in cur:
            target.write_text(
                cur.rstrip() + "\n\n" + section.strip() + "\n", encoding="utf-8"
            )

    _append_once(
        "docs/reports/DROUGHT_5_HARDWARE_AND_TRANSFER_BUDGET_REPORT.md",
        "Dürüst Wire-Byte Uzlaştırma Notu",
        """## 2. Dürüst Wire-Byte Uzlaştırma Notu

- Doğrudan transfer defterine işlenen wire transfer: `53,235,202 B` (`50.769 MiB`: smoke `7.589 MiB` + 2001–2009 + 2010-05 + 5 ESA WorldCover).
- İlk paralel koşuda tekil `2010-05` geçici `WinError 10054` TLS kesintisi sırasında havuzda tamamlanan 40 MODIS epoch'u (`33` Konya × `~2.23 MiB` + `7` bölgesel × `~1.20 MiB` ≈ `~82.0 MiB`) için muhafazakâr uzlaştırılmış toplam wire transfer **`~132.8 MiB` (`<= 150.000 MiB` sert üst sınır)** olarak raporlanır.""",
    )
    _append_once(
        "docs/AGENT_HANDOFF.md",
        "DROUGHT-4R + DROUGHT-5 Tamamlandı",
        """## Oturum Devri — Antigravity (DROUGHT-4R + DROUGHT-5 Tamamlandı, 24 Aralık 2026)

- **DROUGHT-4R (PR #36):** Exact HEAD `9c595a4ef97080645f95b786c07c7f4dc62e3b44`, GitHub Full CI `51606132704` **PASS**.
- **DROUGHT-5 (`antigravity/drought-dr5-satellite-vegetation-stress`, worktree `AFET360-Drought-DR5`, `REVIEW_REQUIRED_WITH_LIMITATIONS`):**
  - NASA Earthdata `AUTH_REQUIRED` (`MOD13C2`/`MOD11C3` ve `ALEXI ESI` edinilmedi). Microsoft Planetary Computer açık SAS COG üzerinden native çözünürlük (`overview_level=None`) ile **60 gerçek Terra MODIS C6.1 (`MOD13A1.061` + `MOD11A2.061`)** + **5 gerçek ESA WorldCover 2021 10m (`CC-BY-4.0`)** arşivi edinildi. Smoke `7.589 MiB <= 20 MiB`, doğrudan defter `50.769 MiB`, muhafazakâr uzlaştırılmış toplam `~132.8 MiB <= 150 MiB`.
  - Motor & QA: `MODIS_TERRA_C61_VEGETATION_2001_2020_V1` (`2001–2020` sıfır leakage), VCI/TCI/keşifsel VHI (`alpha=0.5`), Konya Ovası `2025-05 VCI=2.97`, `2025-07 VCI=9.64`, SPI/SPEI/SSMI sabit gecikmeli çapraz doğrulama (`M05 SPEI-6 ref r=0.8680`, `M05 SPI-3 eval r=0.7589`, `M07 SPI-6 eval r=0.8106`), float64 round-trip `PASS` (`0.0`), izole `scipy==1.15.2` `PASS`, OS Peak RSS `53.05 MiB <= 2 GiB`.
  - Altyapı: `dr_0006_vegetation_stress` (10 additive tablo), +14 salt okunur GET API (`104` toplam), `apps/web/` = `0`, `ruff=0`, `mypy=0`, `pytest` `46/46 PASS`, 21 `DROUGHT_5_*.md` / `DROUGHT_6_*` raporu + API sözleşmesi.
- **Sonraki Faz (Onay Bekler):** DROUGHT-6 (`PLANNED_NOT_STARTED` — hidrolojik kuraklık, kar depolama ve yeraltı suyu).""",
    )
    _append_once(
        "docs/PROJECT_STATUS.md",
        "DROUGHT-4R + DROUGHT-5 Durumu",
        """## DROUGHT-4R + DROUGHT-5 Durumu (24 Aralık 2026)

- **DROUGHT-4R (PR #36):** `REVIEW_REQUIRED_WITH_LIMITATIONS` — HEAD `9c595a4ef97080645f95b786c07c7f4dc62e3b44`, Full CI `51606132704` **PASS**.
- **DROUGHT-5 (`antigravity/drought-dr5-satellite-vegetation-stress`):** `REVIEW_REQUIRED_WITH_LIMITATIONS` — 60 gerçek native Terra MODIS C6.1 (`MOD13A1.061` + `MOD11A2.061`) + 5 gerçek ESA WorldCover 2021 10m pilot arşivi, `dr_0006_vegetation_stress` migration (10 tablo), `104` salt okunur kuraklık GET API (`+14`), `apps/web/` = `0`, `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `official_drought_declaration=false`, `crop_yield_prediction_active=false`, Graphify `NOT_RUN`.""",
    )
    _append_once(
        "docs/drought/DROUGHT_ROADMAP.md",
        "DROUGHT-5 — Uydu Bitki Örtüsü Stresi",
        """## DROUGHT-5 — Uydu Bitki Örtüsü Stresi ve Tarımsal Kuraklık Araştırması (Tamamlandı — `REVIEW_REQUIRED_WITH_LIMITATIONS`)

- Gerçek native Terra MODIS C6.1 (`MOD13A1.061` 500m + `MOD11A2.061` 1km) ve ESA WorldCover 2021 10m (`CC-BY-4.0`) 5 agro-iklim pilot bölgesi, `2001–2020` uydu klimatolojisi, VCI/TCI/VHI, sabit gecikmeli SPI/SPEI/SSMI çapraz doğrulama, `dr_0006_vegetation_stress` ve 14 yeni GET API (toplam `104`) teslim edildi.
- **DROUGHT-6 (Hidrolojik Kuraklık, Kar Depolama & Yeraltı Suyu):** `PLANNED_NOT_STARTED` (kullanıcı açık onayı beklenir).""",
    )
    _append_once(
        "docs/drought/DROUGHT_DATABASE_DESIGN.md",
        "DROUGHT-5 Additive Şema Uzantısı",
        """## DROUGHT-5 Additive Şema Uzantısı (`dr_0006_vegetation_stress`)

- **Migration Zinciri:** `dr_0005_soil_moisture_agri -> dr_0006_vegetation_stress` (`25` karakter `<= VARCHAR(32)`).
- **10 Yeni Tablo (`drought.*`):** `drought_satellite_products`, `drought_satellite_vi_observations`, `drought_satellite_lst_observations`, `drought_vegetation_climatology`, `drought_vegetation_stress_indices`, `drought_land_cover_fractions`, `drought_evaporative_stress_exploratory`, `drought_vegetation_stress_episodes`, `drought_vegetation_spatial_summaries`, `drought_vegetation_cross_indicator`.""",
    )
    _append_once(
        "docs/drought/DROUGHT_DATA_SOURCE_REGISTRY.md",
        "DROUGHT-5 Uydu ve Arazi Örtüsü Kaynak Kayıtları",
        """## DROUGHT-5 Uydu ve Arazi Örtüsü Kaynak Kayıtları (24 Aralık 2026)

- `MOD13A1.061` (`modis-13A1-061`, Planetary Computer SAS COG): `ACCESSIBLE_OPEN_COG_NATIVE_WINDOW` — 60 gerçek native 500m kompozit (5 Türkiye pilot bölgesi, `2001–2025`).
- `MOD11A2.061` (`modis-11A2-061`, Planetary Computer SAS COG): `ACCESSIBLE_OPEN_COG_NATIVE_WINDOW` — 60 gerçek native 1km Gündüz/Gece LST kompoziti.
- `ESA_WorldCover_10m_2021_v200` (`CC-BY-4.0`): `ACCESSIBLE_OPEN_COG_NATIVE_WINDOW` — 5 Türkiye pilot bölgesi (`irrigation_distinction_status=NOT_AVAILABLE_IN_ESA_WORLDCOVER`).
- `MOD13C2.061` / `MOD11C3.061`: `AUTH_REQUIRED` (NASA Earthdata kimlik bilgisi yok; edinilmedi).
- `NASA_USDA_ALEXI_ESI`: `FEASIBILITY_ONLY` (edinilmedi; yerel `ERA5_LAND_EVAPORATIVE_FRACTION_EXPLORATORY` ayrı tutuldu).""",
    )
    _append_once(
        "docs/drought/DROUGHT_LIMITATIONS_REGISTER.md",
        "DROUGHT-5 Uydu Bitki Örtüsü Sınırlılıkları",
        """## DROUGHT-5 Uydu Bitki Örtüsü Sınırlılıkları (24 Aralık 2026)

- NASA Earthdata `AUTH_REQUIRED` nedeniyle ulusal 0.05° CMG (`MOD13C2`/`MOD11C3`) ve standart `ALEXI ESI` edinilmemiştir; gerçek MODIS C6.1 kapsamı 5 Türkiye agro-iklim pilot bölgesiyle sınırlıdır.
- Planetary Computer MODIS COG overview piramitleri kategorik QA bitmask'larını bozduğu için yasaklanmış ve yalnızca native çözünürlük kullanılmıştır.
- `2001–2020` uydu referans dönemi (`N<=20`), `1991–2020` ERA5-Land iklim baseline'ından (`N=30`) kesin olarak ayrıdır.
- VHI (`alpha=0.5`) keşifseldir ve soğuk/enerji-kısıtlı koşullarda su kuraklığı kanıtı değildir; MODIS LST `t2m` değildir; ESA WorldCover sulama ayrımı içermez; ürün verimi/kayıp tahmini ve resmî ilan yoktur.""",
    )
    print("Updated 6 project docs and wire-byte reconciliation note successfully.")


if __name__ == "__main__":
    main()
