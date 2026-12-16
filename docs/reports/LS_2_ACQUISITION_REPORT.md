# AFET360 — LS-2 Kontrollü Veri Edinimi Raporu

**Tarih:** 2026-12-15  
**Aşama:** LS-2 — Historical Landslide Inventory  
**Branch:** `antigravity/landslide-ls2-historical-inventory`  
**Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

## 1. Kaynak ve Transfer Bütçesi Muhasebesi

Tüm LS-2 dış veri edinimleri **CPU-only, ≤ 2 thread, ≤ 2 GiB RAM, toplam ≤ 50 MiB transfer, SoilGrids ≤ 15 MiB, açılmış arşiv ≤ 512 MiB** sınırları içinde ve Git/Graphify dışındaki `.local/landslide/quarantine/` karantina dizininde yürütülmüştür.

| Kaynak | İşlem | HTTP | Transfer (Bayt) | Lisans | Checksum / Bütünlük | Durum |
|---|---|---|---:|---|---|---|
| **Zenodo 15017591** (`Turkiye_Eastern_Black_Sea_LSE_Database.zip`) | Metadata + kontrollü indirme | `200` / `206` | `5.677.777` + `5.599` (meta) | **CC BY 4.0** (doğrulandı) | MD5 `7f3f6f0b1aea228962df140f50408a97` (EXACT), SHA-256 `bfb098e9b6b5059320ae76c45bbf198132d8cbfe5c8a1b6b643ff2254d39239c` | **EDİNİLDİ VE DOĞRULANDI** |
| **ISRIC SoilGrids 2.0 (250 m)** Doğu Karadeniz Rize çekirdek pilotu (`40.4..41.0°E, 40.8..41.2°N`) | 24 GeoTIFF (`clay`, `sand`, `silt`, `bdod` × `0-5cm`, `30-60cm` × `mean`, `Q0.05`, `Q0.95`) | `200` (24/24) | `612.154` (`597,8 KiB`) | **CC BY 4.0** | 24/24 SHA-256 manifest (`soilgrids_manifest.json`) | **EDİNİLDİ VE DOĞRULANDI** |
| **NASA COOLR / GLC** (Türkiye altkümesi) | Read-only uç nokta probu | DNS hata (`curl 6`), `404`, CKAN timeout | `~2.400` | Public Domain (US Gov) | Ulaşılamadı | **`ACCESS_UNREACHABLE_BLOCKED`** |
| **Kahramanmaraş (`Zenodo 18532071`, `17662343`, DOI `10.1038/s41597-026-08188-x`)** | Yalnız read-only metadata/lisans denetimi (**ham indirme YAPILMADI**) | `200` (3/3) | `42.718` (`6.111 + 5.080 + 31.527`) | Zenodo API `license: null`; Crossref makale `CC BY 4.0` | Ham dosya indirilmedi | **`LICENSE_REVIEW_REQUIRED`** |
| **TOPLAM YENİ DIŞ TRANSFER** | Tüm metadata + veri + problar | — | **`6.340.648 B` (`6,05 MiB`)** | — | Bütçe: `≤ 50 MiB` (`%12,1` kullanım) | **BÜTÇE İÇİNDE** |

## 2. Zenodo 15017591 Arşiv Güvenliği Denetimi

`validate_zip_archive_safety()` çıktısı:
- `is_safe`: **`True`**
- `member_count`: **`137`**
- `total_compressed_bytes`: `5.640.575 B`
- `total_uncompressed_bytes`: **`10.203.456 B` (`9,73 MiB` ≪ `512 MiB`)**
- `max_compression_ratio`: `5.66` (zip-bomb eşiği `100.0`)
- `violations`: `()` — path traversal (`..`, mutlak yol), symlink veya bozuk üye tespit edilmemiştir.

## 3. Kahramanmaraş Eş-Sismik Envanteri Lisans Denetimi (Ham İndirme Yok)

- **Zenodo `18532071` (`v2.0.0`, `Coseismic_and_Preseismic_Landslides_Inventory_2023_EQ_Turkiye.zip`, `36.059.870 B`):** `access_right: "open"`, ancak `metadata.license: null`, `metadata.rights: null`.
- **Zenodo `17662343` (`v1.0.0`, `Coseismic_Landslides_Inventory_2023_EQ_Turkiye.zip`, `20.738.572 B`):** `access_right: "open"`, ancak `metadata.license: null`, `metadata.rights: null`.
- **Crossref DOI `10.1038/s41597-026-08188-x` (*Scientific Data*):** Makale lisansı `https://creativecommons.org/licenses/by/4.0` (`CC BY 4.0`).
- **Karar:** Yayıncı makale lisansı ile Zenodo veri seti lisansı otomatik olarak özdeş varsayılamaz. Her iki Zenodo kaydı **`LICENSE_REVIEW_REQUIRED`** (`production_ingestion_eligible=false`) olarak korunmuştur; makalede bildirilen `20.270` eş-sismik ve `4.495` deprem öncesi sayıları AFET360 edinilmiş kayıt sayısı değildir.

## 4. NASA COOLR / GLC Erişim Engeli

- `maps.nccs.nasa.gov` DNS çözümlemesi başarısız oldu (`curl exit 6`).
- `data.nasa.gov/resource/dd9e-wu2v.json` eski Socrata uç noktası `HTTP 404` döndürdü.
- `data.nasa.gov/api/3/action/package_search?q=COOLR+landslide` CKAN sorgusu 15 sn zaman aşımına uğradı.
- Başarısız erişim veri yokluğu olarak sunulmamış, **`ACCESS_UNREACHABLE_BLOCKED`** olarak kaydedilmiştir.
