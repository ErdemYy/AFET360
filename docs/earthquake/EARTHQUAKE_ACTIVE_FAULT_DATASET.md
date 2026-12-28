# AFET360 Deprem Modülü — Aktif Fay Veri Seti ve Bölgesel Envanter Raporu (EQ-3)

**Veri Seti Kodu:** `gem-gaf-db-harmonized-v1` · **Sabitlenmiş Commit:** `56816508ad92fd6846dad1163b1c8c01376a2cd1`  
**Lisans:** `CC-BY-SA-4.0` · **DOI:** `10.1177/8755293020944182` (Styron & Pagani, 2020)

---

## 1. Gerçekleştirilen Veri Edinimi ve Kapsam Özeti

| Metrik | Gerçekleşen Değer |
| --- | --- |
| Ham Dosya | `geojson/gem_active_faults_harmonized.geojson` (`10.622.730` bayt / `10,13 MiB`) |
| Ham Dosya SHA-256 | `37babb516edfac22b5ae91744495d8546b3ae4676b4d4f68cc77da8222df20e1` |
| Toplam Dış Ağ Transferi | **10,16 MiB** (`gem_active_faults_harmonized.geojson` + `LICENSE.txt` + `README.md`; bütçe: 50 MiB) |
| Global Fay Özelliği | **13.696** `LineString` |
| **Tamponlu Ege Kapsamı (`24.5–32.0°E, 34.5–41.0°N`)** | **215 geçerli segment** (`0` geçersiz reddedildi, `0` onarım gerekti, `0` çift geometri) |
| **`eq-aoi-aegean-v1` Kesişen Segment** | **181 segment** |
| **`eq-aoi-mugla-offshore-v1` Kesişen Segment** | **47 segment** |
| Toplam Jeodezik Fay Uzunluğu (Tamponlu Ege) | **11.211,35 km** |
| Geometri Revizyon Kaydı | **430** (`215 RAW_IMMUTABLE` + `215 DERIVED_AOI_CLIPPED`) |
| Tamponlu Kırpılmış GeoJSON Boyutu | `144.196` bayt (`0,14 MiB` < `2 MiB` API sınırı) |
| Alım Süresi / Tepe Python RAM | `1,77 s` (yalnızca alım) / `173,84 MiB` (tam 11.026 olaylık pilot dahil) |

---

## 2. Bölgesel Alt-Kaynak ve Kinematik Dağılım

- **Bölgesel Katalog Dağılımı (`catalog_name`):** `EMME` (**173**), `SHARE` (**41**), `Bird 2003` (**1**).
- **Kinematik Tip Dağılımı (`slip_type`):** `Normal` (**114**), `Dextral-Normal` (**38**), `Dextral` (**32**), `Sinistral-Normal` (**20**), `Sinistral` (**8**), `Dextral-Reverse` (**1**), `Reverse` (**1**), `Subduction_Thrust` (**1**).

---

## 3. Eksik Öznitelik ve Belirsizlik Şeffaflığı

Hiçbir eksik öznitelik `0` veya sentetik değerle doldurulmamıştır (`None` olarak korunur):

| Öznitelik | Eksik Segment Sayısı (`/ 215`) | Açıklama |
| --- | ---: | --- |
| `fault_name` | 215 | Harmonized şemada isim alanı yerine `catalog_id` (`ME_TRCS...`, `ME_GRCS...`) taşınır |
| `accuracy_scale_denominator` | 215 | Harmonized şemada yer almaz |
| `epistemic_quality` | 41 | SHARE alt-kaynak segmentlerinde boş |
| `net_slip_rate` | 17 | Belirli açık deniz/bölgesel segmentlerde ölçüm yok |
| `average_dip`, `average_rake`, `upper_seis_depth`, `lower_seis_depth` | 1'er | `Bird 2003` dalma-batma sınır segmentinde eksik |
