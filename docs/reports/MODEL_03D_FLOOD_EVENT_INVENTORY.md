# AFET360 — MODEL-03D: Türkiye ve Sınır Aşan Tarihsel Taşkın Envanteri Raporu

- **Tarih:** 1 Ocak 2027
- **Taranan Canlı CEMS Aktivasyonu:** **`1.075`** (`mapping.emergency.copernicus.eu/activations/api/activations/`)
- **Türkiye ve Sınır Aşan BBox (`25,5–45,0°E`, `35,5–42,5°N`) Taşkın Aktivasyonu:** **`4`**
- **Gerçek Edinilen Yüksek Çözünürlüklü Vektör Paketi:** **`2`** (`EMSR868 AOI01` & `AOI02`)

---

## 1. Copernicus EMS Rapid Mapping Tam Envanter Tablosu

| Kod | Ad | Ülke | Olay Zamanı (`eventTime`) | Aktivasyon Zamanı | AOI / Ürün | Yeni Dashboard API | Bilimsel Kullanım Durumu |
| --- | --- | --- | --- | --- | :-: | :-: | --- |
| **`EMSR868`** | Flood in Evros River basin, Greece *(Meriç sınır aşan koridoru)* | Greece (Meriç/Edirne sınırı) | `2026-02-18T22:00:00` | `2026-02-20T08:51:00` | `2` / `9` | `HTTP 200` | **EDİNİLDİ (`AOI01` + `AOI02` açık vektör ZIP)** |
| **`EMSR693`** | Flood in Burgas, Bulgaria *(İğneada/Rezovo sınırı)* | Bulgaria | `2023-09-05T20:00:00` | `2023-09-06T16:04:00` | `1` / `1` | `HTTP 200` | Açık doğrudan `downloadPath` boş (`metadata only`) |
| **`EMSR364`** | Flood in Arakli - Turkey | Türkiye | Eksik (`None`) | `2019-06-19T09:29:00` | `1` / **`0`** | `HTTP 403` | Yayınlanmış vektör ürünü yok (`n_products=0`) |
| **`EMSR277`** | Flood in Thrace - Greece *(Meriç sınırı)* | Greece | Eksik (`None`) | `2018-03-29T11:27:00` | `3` / `6` | `HTTP 403` | Eski portal arşivi (`HTTP 403`, indirme kapalı) |

---

## 2. Edinilen `EMSR868` Vektör Ayak İzlerinin Geodezik ve Katman Denetimi

Her iki paket WGS84 elipsoidi (`pyproj.Geod`) üzerinden denetlenmiştir:

### `EMSR868_AOI01_DEL_PRODUCT_v1.zip` (Orestiada / Meriç — `pilot-02-meric-ergene` sınırı)
- **Boyut / SHA-256:** `9.617.391 B` (`9,1719 MiB`) · `68fb9b9f5da7b64ea1e6f2df9ec10c15da1412278f4fa6cd452315988a69b406`
- **Gözlem AOI (`areaOfInterestA`):** `1` poligon, **`891,1874 km²`**, bbox `[26,23876, 41,24281, 26,63375, 41,67281]`
- **Taşkın Ayak İzi (`observedEventA`):** **`175`** poligon, **`26,0072 km²`**
- **Uydu Türetilmiş Derinlik (`floodDepthA`):** `1.943` poligon + `.tif`, `48,6930 km²`
- **Uydu Görüntü Kapsamı (`imageFootprintA`):** `2` sahne, `44.158,58 km²`

### `EMSR868_AOI02_DEL_PRODUCT_v2.zip` (Feres / Aşağı Meriç)
- **Boyut / SHA-256:** `12.996.526 B` (`12,3944 MiB`) · `17d16ed74443501dcfaf25730bcebaf2ee505bb333110858428ddfce92bff321`
- **Gözlem AOI (`areaOfInterestA`):** `1` poligon, **`746,5415 km²`**, bbox `[25,89171, 40,72989, 26,36167, 41,24448]`
- **Taşkın Ayak İzi (`observedEventA`):** **`608`** poligon, **`58,4465 km²`**
- **Uydu Türetilmiş Derinlik (`floodDepthA`):** `1.098` poligon + `.tif`, `103,9211 km²`
- **Uydu Görüntü Kapsamı (`imageFootprintA`):** `2` sahne, `44.960,84 km²`

---

## 3. Bilimsel Envanter Sınırları

- **DFO Kaba Poligonları (`61` kayıt):** Lisans belirsizliği (`CC-BY-4.0` vs `CC0-1.0`) ve kaba bölge poligonu (`COARSE_REGION_POLYGON`) yapısı nedeniyle piksel düzeyinde pozitif etiket olarak kullanılmamıştır.
- **Sınır Aşan Kapsam Dürüstlüğü:** `EMSR868`, Meriç/Evros sınır aşan nehir koridorunu kapsar (`pilot-02-meric-ergene` ile doğrudan komşu/örtüşen); Türkiye ulusal taşkın envanterini tek başına temsil etmez.
- **Kısıtlı Ulusal Kaynaklar:** AFAD, DSİ ve MGM resmî taşkın/akım envanterleri kurumsal izin kapısında tutulmuştur.
