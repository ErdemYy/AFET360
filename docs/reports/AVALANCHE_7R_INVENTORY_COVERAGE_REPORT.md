# AFET360 — AVALANCHE-7R OSM Envanter Kapsamı, Tamlık ve Geometri QA Raporu

**Tarih:** 27 Aralık 2026 · **Kaynak:** 6 Pilot Overpass ODbL-1.0 (`0 B` tekrar indirme, `6/6` SHA-256 doğrulamalı)

## 1. Sorgu Başarısı vs Envanter Tamlığı Ayrımı

OpenStreetMap Overpass API sorgusunun HTTP 200 dönmesi, o bölgedeki gerçek bina/altyapı envanterinin eksiksiz olduğunu kanıtlamaz (Herfort et al., 2023). AV-7R'de 5 ayrı durum tanımlanmıştır:

1. `QUERY_SUCCESS_INVENTORY_COMPLETENESS_UNKNOWN`
2. `QUERY_SUCCESS_NO_MAPPED_ASSETS`
3. `PARTIAL_SOURCE_COVERAGE`
4. `ACQUISITION_FAILED`
5. `NOT_ACQUIRED`

## 2. Pilot Bazlı Sorgu Bbox, Dönen Geometri Kapsamı ve Bbox Taşması

| Pilot | Bina Envanter Statüsü | Sorgu Bbox (`km²`) | Dönen Geometri Zarfı (`km²`) | Bbox Dışına Taşan Bina | Bbox Dışına Taşan Yol |
| --- | --- | ---: | ---: | ---: | ---: |
| `hakkari_cilo` | `QUERY_SUCCESS_NO_MAPPED_ASSETS` | `184,7363` | `326,9763` | `0` | `7` |
| `van_bahcesaray` | `QUERY_SUCCESS_INVENTORY_COMPLETENESS_UNKNOWN` | `192,3906` | `281,6840` | `0` | `12` |
| `bayburt_uzengili` | `QUERY_SUCCESS_INVENTORY_COMPLETENESS_UNKNOWN` | `244,2811` | `593,4282` | `0` | `22` |
| `rize_kackar` | `QUERY_SUCCESS_INVENTORY_COMPLETENESS_UNKNOWN` | `348,5871` | `636,5519` | `0` | `9` |
| `erzurum_palandoken` | `QUERY_SUCCESS_INVENTORY_COMPLETENESS_UNKNOWN` | `173,2271` | `20.913,4813` | `43` | `78` |
| `toroslar_aladaglar` | `QUERY_SUCCESS_INVENTORY_COMPLETENESS_UNKNOWN` | `196,8489` | `266,3178` | `1` | `29` |

**Hakkâri Cilo `0` Bina Açıklaması:** Overpass sorgusu `32` OSM öğesi (`0` bina, `2` yerleşim noktası, `30` yol, `0` kritik altyapı) ile başarıyla tamamlanmıştır. Bu sonuç `QUERY_SUCCESS_NO_MAPPED_ASSETS` olup bölgede hiç yapı bulunmadığını değil, OSM'de haritalanmış bina kaydı bulunmadığını gösterir.

## 3. Geometri ve Yol Muhasebesi QA

- **Binalar (`4.482`):** `4.475` `BUILDING_FOOTPRINT_POLYGON` + `7` `BUILDING_POINT_NODE` ayrı tutulmuştur; `4` relation üye yolu tekilleştirilmiş, `17` multipolygon `inner` avlusu (`erzurum_palandoken`) dış poligondan çıkarılmıştır; `0` onarılamaz bozuk geometri.
- **Yollar (`4.048`, `1.495,992 km`):** Tüm 4 senaryo × 2 grupta bireysel kesişim toplamı ile dissolve edilmiş benzersiz geometrik kesişim uzunluğu ayrı hesaplanmış ve `road_overlap_delta_m = 0,00 m` doğrulanmıştır (`521` tek yönlü/çift şeritli yol adayı `is_oneway_dual_carriageway_candidate` ile işaretlenmiştir; yeraltı tünel kesişimi `0,00 m`). Yol kesişimi gerçek yol kapanması veya hasar değildir.
