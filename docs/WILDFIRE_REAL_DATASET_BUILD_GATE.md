# AFET360 — Gerçek ML Veri Seti İnşa Kapısı (`WILDFIRE_REAL_DATASET_BUILD_GATE`)

- **Tarih:** 9 Aralık 2026
- **Güncel Karar (`REAL_SCIENTIFIC` — `RETROSPECTIVE_EXPLANATORY`):** **`BLOCKED`** (`real_dataset_generation_allowed = false`)
- **Güncel Karar (`REAL_SCIENTIFIC` — `STRICT_AS_OF_FORECAST_RESEARCH`):** **`INSUFFICIENT_PUBLICATION_EVIDENCE`** (`real_dataset_generation_allowed = false`, `strict_as_of = 0`)
- **Kesin Yasak (Bu Fazda Yapılmadı):** Nihai negatif etiket üretimi (`0`), nihai dataset dondurma, gerçek model eğitimi (`0`), hiperparametre ayarı (`0`), gerçek kalibrasyon (`0`), nihai holdout değerlendirmesi (`0`).

> **Değişmez Bilimsel İlkeler:**
> - **Bilinmeyen kapsama negatif değildir (`Unknown coverage is not negative`).**
> - **Termal tespitler benzersiz fiziksel yangınlar değildir (`Thermal detections are not unique physical fires`).**

---

## 1. 13+1 Bilimsel Veri Seti İnşa Kapısının Güncel Durumu

| Kapı | Açıklama | Güncel Durum | Kanıt / Kalan Gereksinim |
| --- | --- | --- | --- |
| `G01_ACQUISITION_PACKAGES` | 31 paket edinim durumu | **`BLOCKED_VIIRS`** | `pkg-01` (birincil+warmup), `pkg-02` (`990/990`), `pkg-03` (`232/232`) TAMAM; `pkg-04..pkg-31` Colab `IN_PROGRESS` |
| `G02_ARCHIVE_COMPLETENESS` | Global bilimsel arşiv tamlığı | **`BLOCKED_VIIRS`** | Yerel kaynaklar donduruldu; global VIIRS coverage bekleniyor |
| `G03_SOURCE_CHECKSUMS` | Uçtan uca SHA-256 doğrulaması | **`PARTIAL`** | Yerel kaynaklar `100%` SHA-256 doğrulandı; Colab VIIRS shard import SHA-256 bekleniyor |
| `G04_METEOROLOGY_COVERAGE` | Çok yıllı Open-Meteo ERA5 + CDS ERA5-Land | **`READY`** | Open-Meteo `40/40`, CDS `60/60` birincil + `3/3` 2020-Q4 warm-up tam |
| `G05_VEGETATION_COVERAGE` | NASA VNP13A1 `v002` `2021–2025` | **`READY`** | `230/230` (2021–2025) + `2` pre-2021 = `232/232` SHA-256 TAM |
| `G06_THERMAL_COVERAGE` | FIRMS VIIRS `2018–2025` termal arşivi | **`READY`** | `1.360/1.360` pencere (`10.412` AOI tespiti), `0` bozuk/mükerrer |
| `G07_OBSERVATION_MASK_COVERAGE` | Çok yıllı VIIRS L2 swath coverage ledger | **`BLOCKED_VIIRS`** | Yerel `14` pilot çifti; global `8.193` çift Colab'da `IN_PROGRESS` |
| `G08_TEMPORAL_SEMANTICS` | Tam arşiv zamansal semantik doğrulaması | **`PARTIAL`** | Yerel kaynaklar doğrulandı; VIIRS coverage zaman damgaları bekleniyor |
| `G09_LICENCE_ELIGIBILITY` | Tüm kaynakların lisans uygunluğu | **`READY`** | 9/9 kaynak açık araştırma/kamu lisansı doğrulamalı |
| `G10_FEATURE_QUALITY` | 46 özellik kalite denetimi | **`PARTIAL`** | `41/46` VIIRS-bağımsız özellik hazır/staged (`40` + `1` split-fit); `5/46` `BLOCKED_VIIRS` |
| `G11_LABEL_ELIGIBILITY` | 8 koşullu fail-closed etiket uygunluk defteri | **`BLOCKED_VIIRS`** | `negative_label_count = 0`; 8 koşulun tamamı global VIIRS ledger gerektirir |
| `G12_SPLIT_AND_LEAKAGE` | Kronolojik/mekânsal split & cluster sızıntı kapısı | **`BLOCKED_VIIRS`** | Gerçek etiketli aday örnek matrisi olmadan çalıştırılmaz |
| `G13_GOVERNANCE_APPROVAL` | Global WF-4A kapanışı + kullanıcı WF-4B açık onayı | **`BLOCKED_VIIRS`** | Global WF-4A `IN_PROGRESS — WAITING_FOR_VIIRS` |
| `G14_STRICT_AS_OF_PUBLICATION_EVIDENCE` | `STRICT_AS_OF_FORECAST_RESEARCH` yayın kanıtı | **`BLOCKED_SCIENTIFIC_VALIDATION`** | GFS `strict_as_of = 0/990`, VNP13A1 `pub = UNKNOWN`, ERA5 retrospektif |

---

## 2. Negatif Etiket (`OBSERVED_NEGATIVE`) İçin 8 Fail-Closed Koşul (Değişmez)

`WILDFIRE_LABEL_ELIGIBILITY.md` sözleşmesine göre bir hücre-zaman birimi yalnızca şu 8 koşul **birlikte** `PASS` olduğunda `OBSERVED_NEGATIVE` olabilir:
1. `temporal_completeness_verified = True` ve `partial_window_block = False`
2. `pass_count > 0`
3. `valid_pixel_count >= 50` ve `low_pixel_coastal_rejected = False`
4. `fire_mask_valid = True`
5. `cloud_fraction <= 0.25`
6. `spatial_coverage_fraction >= 0.70`
7. `len(target_cluster_ids) == 0`
8. `acquisition_complete = True`

---

## 3. Colab VIIRS Tamamlandığında Kalan İşlemler (Bağımlılık Sırasıyla)

1. **Sharded Export İndirme & Karantina Doğrulama (`WILDFIRE_FINAL_VIIRS_IMPORT_RUNBOOK.md`):** Tüm `pkg-04..pkg-31` index + shard ZIP + SHA-256 doğrulaması, kümülatif mükerrer tespiti ve yerel 14 pilot çifti deduplikasyonu.
2. **Global VIIRS Coverage Ledger İnşası & Uzlaştırma:** `2021–2025` tüm `229` primary / `813` sensitivity hücreleri için `24/48/72s` outcome pencere sürekliliği ve `G01/G02/G03/G07/G08` kapılarının doğrulanması.
3. **Global WF-4A Kapanışı & Kullanıcı Onayı (`G13`):** Global WF-4A `ACCEPTED / CLOSED` onayı ve WF-4B gerçek veri seti inşası için açık kullanıcı onayı.
4. **Kalan 5 VIIRS-Bağımlı Özelliğin Hesaplanması:** `4` `HISTORICAL_THERMAL` + `1` `OBSERVATION_COVERAGE` özelliğinin coverage ledger bağlamında üretilmesi.
5. **Etiket Uygunluğu (`G11`) ve `TargetClusterRecord` Oluşturma:** 8 fail-closed koşulla `POSITIVE` / `OBSERVED_NEGATIVE` / `UNKNOWN` / `INSUFFICIENT_OBSERVATION` etiketlerinin ayrıştırılması.
6. **7 Staging Tablosunun + 5 VIIRS Özelliğinin Birleştirilmesi & Split Sızıntı Denetimi (`G12`):** `2021–2023` eğitim / `2024` doğrulama / `2025` kör test kronolojik split (artı mekânsal blok holdout), `vnp13a1_ndvi_seasonal_anomaly` klimatolojisinin **yalnızca eğitim split'inde** fit edilmesi, `cluster_id` ve `horizon purge` denetimi.
7. **Nihai Dataset Freeze (`WILDFIRE_DATASET_MANIFEST`) → Kullanıcı Onayıyla WF-4C Model Eğitimi & Kalibrasyon.**
