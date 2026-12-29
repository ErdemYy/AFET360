# AFET360 — INTEGRATION-03 Regresyon ve Playwright Test Muhasebesi Raporu

**Tarih:** 29 Aralık 2026  
**Dal:** `antigravity/integration-03-live0-foundation` (Taban: PR #67 `ae5b978266f809c6501c8a2fcaeec343980ff6bd`, PR #66 `689ed627308e4c00b08adb4fc1473e735ed15ef9` gerçek atasal doğrulamalı)  
**Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`**

---

## 1. INTEGRATION-02'de Başarısız Olan Üç Deprem Testinin ve 15 Artçı 404'ün Kök Nedeni ve Çözümü

### Kök Neden
`INTEGRATION-01R` populator'ı (`scripts/integration01r_research_db_populate.py`) yalnızca `scripts/import_earthquake_archives.py` (EQ-7R) adımını çağırmıştı. Bu nedenle:
- **EQ-BE2 (`scripts/populate_eq_be2.py`):** `APPROXIMATE_SPARSE_KNN_MST` büyük Ege kümeleme çalışması (`N=11.026`), Tinti-Mulargia kesikli MLE tahminleri, 30 zamansal tamlık penceresi, ikinci fay boş modeli (`HOMOGENEOUS_SPATIAL_POISSON`) ve 5 artçı dizisinin 6.656 üyesi ile 15 gözlem histogramı veritabanına yazılmamıştı.
- **EQ-BE3 (`scripts/persist_eshm20_hazard.py` / `persist_eshm20_numerical_bundle`):** `INTEGRATION-01R` raporunda bahsedilen ESHM20 yalnızca EQ-6'nın 4 metadata satırı (`science.earthquake_hazard_research_records`) olarak aktarılmış; gerçek `eshm20_numerical_bundle.json` içindeki **252 sayısal tehlike eğrisi** (`science.earthquake_numerical_hazard_curves`) ve **8 native-grid COG raster metadata kaydı** (`science.earthquake_numerical_hazard_rasters`) birleşik veritabanına aktarılmamıştı.
- **EQ-BE4 (`scripts/run_eq_be4_studies.py`):** 5 artçı dizisinin STAI tanıları, Omori-Utsu ortak bootstrap belirsizlikleri ve duyarlılık ızgaraları (`15` çalışma, `science.earthquake_aftershock_uncertainty_studies`) veritabanına yazılmamıştı.

### Çözüm (Sahte Veri Yok, Test Beklentisi Düşürülmedi, Yapay 200 Yok)
`scripts/integration01r_research_db_populate.py` içine gerçek modüler EQ-BE2, EQ-BE3 (`persist_eshm20_numerical_bundle`) ve EQ-BE4 (`run_all_eq_be4_studies`) adımları eklendi ve izole PostGIS (`afet360_test_research`) üzerinde gerçek arşivlerle çalıştırıldı:

| Başarısız Kontrol (INTEGRATION-02) | Önceki Durum (PR #67) | Sonraki Durum (INTEGRATION-03) | Gerçek Veritabanı / API Kanıtı |
| --- | --- | --- | --- |
| `earthquake-integration.spec.ts:53` (`APPROXIMATE_SPARSE_KNN_MST`) | **FAIL** (0 kayıt) | **ÇÖZÜLDÜ** | `run_id=c497bae9-35c9-5fdc-87cf-722cb9061b7a`, `11.026` olay, `117` küme, `11.026` üyelik (`ARI=0,985`, `AMI=0,9897`) |
| `earthquake-integration.spec.ts:98` (252 ESHM20 eğri + 8 raster) | **FAIL** (`0` eğri, `0` raster) | **ÇÖZÜLDÜ** | `science.earthquake_numerical_hazard_curves = 252`, `science.earthquake_numerical_hazard_rasters = 8` (`pg_dump`/`pg_restore` paritesi PASS) |
| `earthquake-research.spec.ts:27` (`LIVE_PERSISTED` ESHM20 eğrileri) | **FAIL** (0 eğri) | **ÇÖZÜLDÜ** | `252` gerçek `LIVE_PERSISTED` ESHM20 eğrisi + `39/57` dolu Deprem statik GET (`0` 404, `0` 5xx) |
| 5 Artçı Dizisi × (`observed-series`, `stai`, `uncertainty`) = 15 sorgu | **15/15 HTTP 404** | **15/15 HTTP 200 (`0` 404)** | `6.656` üye + `15` gözlem serisi + `15` EQ-BE4 çalışması (`2019_Denizli_Bozkurt_M3.5` dürüstçe `INSUFFICIENT_SAMPLE`) |

---

## 2. Standart Playwright Koşusunda Atlanan 33 Testin Ayrı Muhasebesi

`apps/web/e2e/*.spec.ts` altında toplam **56** Playwright testi bulunur (`23` standart CI'da geçen + `33` atlanan = `56`). Atlanan testler asla başarılı sayılmaz:

| Dosya | Test Sayısı | Standart CI Durumu | Atlama Koşulu / Nedeni | Çalıştırılabilirlik Sınıflandırması |
| --- | ---: | :---: | --- | --- |
| `earthquake.spec.ts` | 4 | SKIP | `process.env.AFET360_EQ_E2E_URL` tanımlı değil | Opt-in dolu Deprem DB + yerel sunucuyla çalıştırılabilir |
| `earthquake-atlas.spec.ts` | 4 | SKIP | `process.env.AFET360_EQ_E2E_URL` tanımlı değil | Opt-in dolu Deprem DB + yerel sunucuyla çalıştırılabilir |
| `earthquake-research.spec.ts` | 7 | SKIP | `process.env.AFET360_EQ_E2E_URL` tanımlı değil | Opt-in dolu Deprem DB + EQ-BE3 ESHM20 ile çalıştırılabilir |
| `earthquake-aftershocks.spec.ts` | 5 | SKIP | `process.env.AFET360_EQ_E2E_URL` tanımlı değil | Opt-in dolu Deprem DB + EQ-BE2/BE4 ile çalıştırılabilir |
| `earthquake-integration.spec.ts` | 4 | SKIP | `process.env.AFET360_EQ_E2E_URL` tanımlı değil | Opt-in dolu Deprem DB + EQ-BE2/BE3 ile çalıştırılabilir |
| `earthquake-final.spec.ts` | 3 | SKIP | `process.env.AFET360_EQ_E2E_URL` tanımlı değil | Opt-in dolu Deprem DB + yerel sunucuyla çalıştırılabilir |
| `earthquake-labs.spec.ts` | 5 | SKIP | `AFET360_EQ_E2E_URL` + 1 testte onaylı 3B arazi kataloğu ön koşulu | 4'ü opt-in dolu DB ile; 1'i (`3B terrain`) onaylı arazi kataloğu olmadan atlanır |
| `meteorology.spec.ts` (1/5 test) | 1 | SKIP | `process.env.AFET360_METEOROLOGY_QA` (yerel ekran görüntüsü QA yakalama) | Yalnız yerel QA görsel yakalama modunda çalıştırılır |
| **Atlanan Toplam** | **33** | **SKIP** | `32` Deprem opt-in + `1` Meteoroloji yerel QA | **Standart CI: 23 PASS, 33 SKIP, 0 FAIL** |
