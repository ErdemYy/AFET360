# AFET360 — AVALANCHE-1 (AV-1) Ulusal Coğrafi ve Arazi Altyapısı Edinim Planı (`AVALANCHE_1_ACQUISITION_PLAN`)

**Durum:** `PLANNED_NOT_STARTED` (Kullanıcı açık başlangıç onayı olmadan başlatılmaz)  
**Hedef Faz:** `AV-1 — Ulusal Coğrafi ve Arazi Altyapısı`

## 1. Amaç

81 il ulusal çerçevesini koruyarak, Türkiye'nin gerçek çığ araştırma alanlarını (Doğu Anadolu, Doğu Karadeniz/Kaçkarlar, Toroslar ve diğer yüksek dağlık kütleler) Copernicus DEM GLO-30 (`30 m`) ve ESA WorldCover (`10 m`) verileriyle fiziksel olarak tanımlamak; mevcut yerel paftaları tekrar indirmeden yeniden kullanmak ve `LOW_PHYSICAL_SUSCEPTIBILITY_CLIMATE_TERRAIN` ile `DATA_INSUFFICIENT_UNASSESSED` statülerini il/alt-bölge bazında ayırmak.

## 2. Sıfır Tekrar İndirme (Mevcut Yerel Varlıkların Yeniden Kullanımı)

- `geoBoundaries ADM1 TUR` (81 il, `780.043,46 km²`, MET-1): **0 B** (salt okunur yeniden kullanım).
- `Copernicus DEM GLO-30` Muğla 6 pafta (Phase 3C) ve Rize/Doğu Karadeniz 2 pafta (`N40_00_E040_00`, `N41_00_E040_00`, LS-3): **0 B** (salt okunur yeniden kullanım).
- `ESA WorldCover 2021 10 m` mevcut 5 pilot paftası (DROUGHT-5): **0 B** (salt okunur yeniden kullanım).
- `ERA5-Land` aylık `sd`/`sde` klimatolojik kar zarfı (DROUGHT-6R): **0 B** (yalnız makro-klimatolojik kar varlığı taraması için salt okunur yeniden kullanım; günlük kararlılık olarak kullanılmaz).

## 3. Önerilen AV-1 Edinim Kapsamı ve Kaynak Bütçesi

| Paket | Kaynak | Lisans | Kapsam | Önerilen Bütçe |
| --- | --- | --- | --- | --- |
| **Paket 1A (Öncelikli Pilot Koridorlar)** | Copernicus DEM GLO-30 Public (AWS Open Data HTTPS, TLS açık) | Copernicus DEM Lisansı (`OPEN_VERIFIED`) | Doğu Anadolu öncelikli paftaları (Van/Bahçesaray, Bitlis, Hakkâri, Erzurum/Bayburt: ~12–16 pafta, mevcut Rize hariç) + Toroslar pilot paftaları (~4–6 pafta) | `<= 450 MiB` (pilot) veya tam ulusal dağ kuşağı için ayrı onaylı `<= 1,5 GiB` |
| **Paket 1B (Orman / Örtü Maskesi)** | ESA WorldCover 2021 v200 (`10 m`) | `CC-BY-4.0` (`OPEN_VERIFIED`) | Doğu Anadolu ve Doğu Karadeniz öncelikli paftaları (DR-5'te mevcut olmayanlar) | `<= 250 MiB` |

**Önerilen AV-1 Toplam Transfer Bütçesi:** Pilot aşama için `<= 700 MiB` (veya ulusal tüm dağlık 1°×1° paftalar için `<= 1,8 GiB`), Peak OS RSS `<= 2 GiB`, CPU-only `<= 2` thread, streaming SHA-256 doğrulama ve kalıcı transfer defteri.

## 4. AV-1 Çıktıları ve Bilimsel Kapılar

1. Yükselti, eğim (`28°–55°` aday başlangıç bandı), bakı, eğrilik ve pürüzlülük (TRI) türetimleri (yalnız dosya URI + SHA-256 DB kaydı, `0 BYTEA`).
2. 81 ilin tamamı için dürüst sınıflandırma: `HIGH_PRIORITY_ALPINE_RESEARCH`, `MODERATE_MOUNTAIN_RESEARCH`, `LOW_PHYSICAL_SUSCEPTIBILITY_CLIMATE_TERRAIN`, `DATA_INSUFFICIENT_UNASSESSED`.
3. `av_0002_national_terrain` additive migration (`afet360_app` yalnız `SELECT`) ve salt okunur arazi/coğrafya API genişlemesi.
4. `apps/web/` değişikliği `0`; canlı tahmin, ML eğitimi ve resmî uyarı kapalı kalır.
