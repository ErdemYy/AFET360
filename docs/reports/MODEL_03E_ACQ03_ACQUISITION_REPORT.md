# AFET360 — MODEL-03E-ACQ-03: Gerçek SoilGrids 2.0 Pilot ve Ulusal Edinim Raporu

**Tarih:** 2027-01-02 · **Durum:** **`COMPLETE_81_PROVINCES_12_LAYERS_250M`** · **Bulut Aktarımı:** `0 B`

---

## 1. İki Aşamalı Kontrollü Edinim Özeti

### Aşama A — Kahramanmaraş Temsili Pilotu (Rize Dışı, `<= 10 MiB` Tavan)
- **Seçim Gerekçesi:** `MODEL-03E-ACQ-01` kapsamında edinilen `9.571` sismik heyelan poligonunun (`Zenodo 20532878`) merkez üssü (`36.5°–37.5° E`, `37.0°–38.0° N`; Akdeniz & Güneydoğu Anadolu geçişi).
- **İndirilen Paket:** `12 / 12` GeoTIFF (`6` özellik × `2` derinlik, native `250 m` `EPSG:152160`).
- **Gerçek Transfer:** **`1,8158 MiB`** (`1.904.051 B` ≤ `10,0000 MiB`).
- **Pilot QA Sonucu:** **`PASS`** (`12/12` `qa_passed = True`; `167.917` geçerli toprak pikselinde `clay + sand + silt` ortalaması **`%100,00`** [`%99,9 – %100,1`]).

### Aşama B — Ulusal Türkiye `250 m` IGH Edinim (`<= 160 MiB` Toplam Tavan)
- **Akıllı Kara Paftalaması:** Türkiye'nin `81` il sınır kutusuyla kesişen **`34`** adet `200 km × 200 km` native `250 m` IGH paftası oluşturuldu; saf açık deniz paftaları atlanarak bant genişliği korundu ve **çözünürlük asla düşürülmedi (`250 m` korundu)**.
- **İndirilen Ulusal Paket:** `12` katman × `34` pafta = **`408`** ulusal GeoTIFF (`0` hata, `0` eksik katman).
- **Toplam Doğrulanmış Paket:** `12` pilot + `408` ulusal = **`420 / 420` GeoTIFF** (`failed_count = 0`).
- **Kümülatif Transfer:** **`158,9796 MiB`** (`166.702.167 B` ≤ `160,0000 MiB`; kalan bütçe **`1,0204 MiB`**).

---

## 2. Tamamlanan Ulusal Katman Matrisi (`12 / 12`)

| Katman ID | Özellik | Derinlik | Doğrulanmış Pafta | Durum |
| --- | --- | --- | :---: | :---: |
| `clay_0-5cm_mean` | Kil (`%`) | `0–5 cm` | `34 / 34` | `VERIFIED_COMPLETE` |
| `sand_0-5cm_mean` | Kum (`%`) | `0–5 cm` | `34 / 34` | `VERIFIED_COMPLETE` |
| `silt_0-5cm_mean` | Silt (`%`) | `0–5 cm` | `34 / 34` | `VERIFIED_COMPLETE` |
| `bdod_0-5cm_mean` | Hacim ağırlığı (`g/cm³`) | `0–5 cm` | `34 / 34` | `VERIFIED_COMPLETE` |
| `soc_0-5cm_mean` | Organik karbon (`g/kg`) | `0–5 cm` | `34 / 34` | `VERIFIED_COMPLETE` |
| `cfvo_0-5cm_mean` | Kaba parça (`%_vol`) | `0–5 cm` | `34 / 34` | `VERIFIED_COMPLETE` |
| `clay_30-60cm_mean` | Kil (`%`) | `30–60 cm` | `34 / 34` | `VERIFIED_COMPLETE` |
| `sand_30-60cm_mean` | Kum (`%`) | `30–60 cm` | `34 / 34` | `VERIFIED_COMPLETE` |
| `silt_30-60cm_mean` | Silt (`%`) | `30–60 cm` | `34 / 34` | `VERIFIED_COMPLETE` |
| `bdod_30-60cm_mean` | Hacim ağırlığı (`g/cm³`) | `30–60 cm` | `34 / 34` | `VERIFIED_COMPLETE` |
| `soc_30-60cm_mean` | Organik karbon (`g/kg`) | `30–60 cm` | `34 / 34` | `VERIFIED_COMPLETE` |
| `cfvo_30-60cm_mean` | Kaba parça (`%_vol`) | `30–60 cm` | `34 / 34` | `VERIFIED_COMPLETE` |

---

## 3. Kesintiye Dayanıklı Arşivleme ve Atomik Kontrol

- Tüm ham GeoTIFF'ler Git dışındaki `.local/research/soil/model03e_acq03/raw/{pilot_kahramanmaras,national_igh_250m}/` dizinlerine `.tif.part` atomik yazımı, TIFF başlık doğrulaması ve bağımsız SHA-256 ile kaydedilmiştir.
- `.local/research/soil/model03e_acq03/checkpoint.json` atomik olarak güncellenmiş, duplicate download engeli doğrulanmıştır.
- Makine-okunur kaynak manifesti SHA-256: `47b681ea317258337e731f66f473b89b3185ebe68326627953c7824bfdf1a764`.
