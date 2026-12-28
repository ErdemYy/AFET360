# AFET360 — LS-2 Kontrollü Tarihsel Envanter ve Toprak Pilotu Edinim Planı

**Tarih:** 15 Aralık 2026 · **Durum:** `PLANNED_PENDING_LS2_APPROVAL`  
**Önemli:** LS-0/LS-1 kapsamında toplu tarihsel heyelan envanteri veya ulusal DEM indirilmemiştir.

## 1. Öncelikli Akademik Envanterler (LS-0R Zenodo API Metadata Doğrulaması)

| Kaynak | Zenodo Kaydı | Version DOI | Concept DOI | Dosya & Boyut | MD5 | Lisans (Zenodo API) | LS-2 Kararı |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **A. Doğu Karadeniz Yağış Tetiklemeli Envanter** (Çömert, Tanyaş, Lombardo & Görüm, 2025; `10.1016/j.enggeo.2025.108258`) | `15017591` (`Version.1`) | `10.5281/zenodo.15017591` | `10.5281/zenodo.15017590` | `Turkiye_Eastern_Black_Sea_LSE_Database.zip` (**`5,41 MiB`** / `5.677.777 B`) | `7f3f6f0b1aea228962df140f50408a97` | **`cc-by-4.0`** (`OPEN_WITH_ATTRIBUTION`) | **LS-2 Birincil Kontrollü Edinim Adayı** (`production_ingestion_eligible=true`) |
| **B1. Kahramanmaraş 2023 Eş-Sismik Envanter v2.0.0** (Görüm et al., 2026; `10.1038/s41597-026-08188-x`) | `18532071` (`v2.0.0`) | `10.5281/zenodo.18532071` | `10.5281/zenodo.17662342` | `Coseismic_and_Preseismic_Landslides_Inventory_2023_EQ_Turkiye.zip` (**`34,39 MiB`** / `36.059.870 B`) | `e5f66c193d3abd0a784d64893743168c` | **`null` (Belirtilmemiş)** | **`LICENSE_REVIEW_REQUIRED`** — Fail-closed (`production_ingestion_eligible=false`) |
| **B2. Kahramanmaraş 2023 Eş-Sismik Envanter v1.0.0** | `17662343` (`v1.0.0`) | `10.5281/zenodo.17662343` | `10.5281/zenodo.17662342` | `Coseismic_Landslides_Inventory_2023_EQ_Turkiye.zip` (**`19,78 MiB`** / `20.738.572 B`) | `930c1de2255d3ce29c07308e21eef2d6` | **`null` (Belirtilmemiş)** | **`LICENSE_REVIEW_REQUIRED`** — Fail-closed (`production_ingestion_eligible=false`) |

**Bilimsel Uyarılar:**
- Görüm et al. (2026) yayınında bildirilen **20.270 eş-sismik** ve **4.495 deprem öncesi** poligon sayısı yalnızca yayın literatür bilgisidir; **AFET360 tarafından edinilmiş veya doğrulanmış kayıt sayısı değildir**.
- `18532071` ve `17662343` kayıtlarında Zenodo API `license: null` döndüğü için, lisans metni (`CC BY 4.0` / non-commercial / no-redistribution durumu) açıkça doğrulanmadan production ingest yapılmayacaktır.
- Doğu Karadeniz (`15017591`) yalnızca bölgesel bir olay envanteridir; Türkiye geneli 81 il MTA envanterinin ikamesi değildir.

## 2. SoilGrids 2.0 Küçük Pilot Altküme Fizibilitesi (LS-2/LS-3)

- **Kaynak:** ISRIC SoilGrids 2.0 (`CC BY 4.0`, `DOI: 10.5194/soil-7-217-2021`, WCS HTTP 200 doğrulandı).
- **Pilot stratejisi:** Doğu Karadeniz pilot bbox'ı için yalnız temel 250 m katmanlar (`clay`, `sand`, `silt`, `bdod` — `0–5 cm` ve `30–60 cm` + Q05/Q95 belirsizlik bantları, tahmini `~8–15 MiB`).
- **Bilimsel sınırlar:**
  1. SoilGrids 2.0 istatistiksel yüzey toprağı tahminidir; doğrudan ölçülmüş geoteknik kayma parametreleri ($c'$, $\phi'$, doygun hidrolik iletkenlik) **değildir**.
  2. 250 m SoilGrids katmanını 30 m DEM grid'ine yeniden örneklemek (resampling) **gerçek 30 m bilgi çözünürlüğü üretmez**.
  3. MTA ulusal jeoloji verisi lisans engelli olduğundan litoloji katmanı yokken **uydurma litoloji sınıfı oluşturulmaz**.

## 3. LS-2 Bütçe ve Edinim Kapıları
- Toplam LS-2 başlangıç indirimi (`15017591` + NASA COOLR TR filtresi + küçük SoilGrids pilotu): **~20–30 MiB** (CPU-only, ≤ 2 thread, ≤ 2 GiB RAM, SHA-256 + MD5 manifestli, `.local/landslide/` altında, Git ve Graphify dışı).
