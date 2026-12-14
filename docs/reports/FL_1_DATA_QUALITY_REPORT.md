# AFET360 — FL-1 Veri Kalitesi, Türkiye Kapsamı ve Lisans Raporu

**Tarih:** 14 Aralık 2026  
**Ajan:** Google Antigravity  
**Dal / PR:** `antigravity/flood-fl0-foundation` · Draft PR #10  

---

## 1. 81 İl Adı Doğrulaması (Sorun D Çözümü)

Önceki akışta `province_name_tr` ve `province_name_en` alanlarının ikisi de ham GeoJSON `shapeName` değerinden kopyalanıyordu.

Yeni kanonik referans tablosu `apps/api/afet360_api/flood/provinces_ref.py` (`TURKEY_PROVINCES_81`):
- 81 plaka kodunun (`01`–`81`) tamamını benzersiz olarak doğrular.
- Türkçe il adlarını tüm Türkçe karakterleri koruyarak (`Ç, Ğ, İ, Ö, Ş, Ü, ı, â`; örn. `İstanbul`, `İzmir`, `Şanlıurfa`, `Hakkâri`, `Muğla`, `Ağrı`, `Düzce`) saklar.
- İngilizce / uluslararası standart adları (`Istanbul`, `Izmir`, `Sanliurfa`, `Hakkari`, `Mugla`, `Agri`, `Duzce`) bağımsız ve doğrulanmış olarak ayırır (`25+` ilde TR/EN bilinçli ayrımı).
- `geoBoundaries-TUR-ADM1.geojson` dosyasındaki `81/81` özellik `VERIFIED_EXACT_MATCH`, `ST_IsValid=true`, `0` onarım, `0` çakışma (`>0,5 km²`), toplam alan `780.043,46 km²` olarak doğrulandı.

---

## 2. Gerçek Türkiye Kapsamı vs. Bölgesel Bbox Ayrımı (Sorun C Çözümü)

81 doğrulanmış il poligonunun birleşiminden (`unary_union` / `DERIVED_FROM_ADM1_UNION`, `NON_AUTHORITATIVE_OPEN`) türetilen ulusal sınır (`bbox: [25.6654, 35.8077, 44.8177, 42.1048]`, `is_valid=True`) ile gerçek mekânsal kesişimler hesaplandı:

| Veri Seti | `total_features_in_source` | `bbox_context_count` | `intersects_turkey` | `within_turkey` | `major_river_features` (`Strahler>=3`, TR) | Geçersiz / Onarılan |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **81 İl (`geoBoundaries ADM1`)** | 81 | 81 | 81 | 81 | — | 0 |
| **Resmî 25 Havza (SYGM)** | 25 (metadata) | — | — | — | — | `NOT_AVAILABLE` (geometri yok) |
| **HydroBASINS L6 (`v1c`)** | 2.240 | 239 (transboundary bbox) / 139 (political bbox) | **115** | **59** | — | 11 (onarılıp loglandı) |
| **HydroBASINS L8 (`v1c`)** | 25.315 | 2.416 (transboundary bbox) / 1.489 (political bbox) | **1.206** | **918** | — | 36 (onarılıp loglandı) |
| **HydroRIVERS (`v10`)** | 938.544 | 49.900 (political bbox) | **40.424** | **39.708** | **9.978** (bbox: 12.425) | 0 |

Önceki rapordaki `239` L6, `2.416` L8 ve `49.900` HydroRIVERS sayılarının bölgesel dikdörtgen bbox bağlamı olduğu; gerçek Türkiye sınırı ile kesişen kayıtların sırasıyla **`115`**, **`1.206`** ve **`40.424`** olduğu kanıtlanmıştır.

---

## 3. İl–Havza Crosswalk Doğrulaması

- Yöntem: `EPSG:3035` eşit-alan çoktan-çoğa kesişim (`compute_spatial_crosswalk`).
- Toplam bağlantı: **438** (**433** `VALID_OVERLAP`, **5** `SLIVER_MINOR` `<0,25 km²`).
- Sliver geometriler sessizce silinmez; `sliver_flag=true` ve `sliver_threshold_km2=0.25` gerekçesiyle saklanır.

---

## 4. Bilimsel Sınırlamalar ve Lisans Manifestleri

`.local/research/flood/fl1/manifests/` altında 4 yapısal manifest üretildi:
- `data_sources_manifest.json`
- `data_license_manifest.json`
- `data_lineage.json`
- `data_quality_report.json`

Korunan zorunlu bilimsel ve lisans sınırları:
1. **Copernicus DEM GLO-30 bir DSM'dir** (Digital Surface Model); çıplak zemin (DTM) veya batimetri olarak sunulmaz.
2. **HAND ve TWI** yalnızca hidrolojik arazi göstergeleridir; doğrulanmış taşkın olasılığı, su derinliği veya tahmin sonucu değildir.
3. **HydroBASINS / HydroRIVERS** akademik/araştırma lisanslıdır (`WWF HydroSHEDS`); ticari veya kamuya açık yeniden dağıtım izni varmış gibi davranılmaz ve Türkiye'nin resmî 25 SYGM havzasının yerine geçmez.
4. FL-1 kapsamında hiçbir taşkın modeli eğitilmemiştir ve gerçek zamanlı taşkın tahmini/uyarısı yapılmaz.
