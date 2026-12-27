# AFET360 — AVALANCHE-3 Sentinel-1 Islak Kar Fizibilite Raporu

**Tarih:** 27 Aralık 2026 · **Koleksiyon:** `sentinel-1-grd` (MPC STAC) · **Nihai Statü:** **`WET_SNOW_PROCESSING_NOT_READY`**

---

## 1. 6 Pilot Bölgede 10 Kapılı Fizibilite Denetimi

Tüm 6 pilot bölge için (`van_bahcesaray`, `bayburt_uzengili`, `rize_kackar`, `erzurum_palandoken`, `hakkari_cilo`, `toroslar_aladaglar`) gerçek `sentinel-1-grd` STAC katalog araması yapılmış ve **6/6 pilotta** aynı göreli yörünge (`sat:relative_orbit`), aynı yörünge yönü (`sat:orbit_state`) ve polarizasyon eşliği (`VV/VH`) sağlayan gerçek kış + kar örtüsüz yaz referans çiftleri doğrulanmıştır.

Ancak yerel ortamda ESA SNAP veya eşdeğer tam SAR radyometrik kalibrasyon, benek (speckle) filtreleme, Range-Doppler arazi düzeltmesi (RTC), co-registration, layover maskesi, radar gölge maskesi ve yerel geliş açısı (local incidence angle) hattı **kurulu değildir**.

## 2. Fail-Closed Karar

- Ham SAR görüntü farkından bilimsel ıslak kar haritası **üretilmemiştir** (`wet_snow_map_generated=false`).
- Tüm 6 pilot `WET_SNOW_PROCESSING_NOT_READY` olarak kaydedilmiştir.
- Sentinel-1 görüntüsü otomatik olarak çığ enkazı veya çığ oluşum kanıtı değildir (`sar_proves_avalanche_debris=false`).
