# AFET360 — MODEL-03D-R: Gerçek Taşkın Etiketleri Kalite Kontrolü (`EMSR868`) ve 5-Sınıflı Sözleşme

- **Tarih:** 1 Ocak 2027
- **Uygulama Modülü:** [flood_readiness_expansion.py](file:///C:/Users/Erdem/Documents/AFET360-Model-02/scripts/afet360_training/flood_readiness_expansion.py) (`audit_emsr868_label_quality`)

---

## 1. `EMSR868` Pozitif Taşkın Poligonları Kalite Kontrolü

- **Olay Tekilleştirme Kuralı:** `EMSR868 AOI01` (Orestiada) ve `EMSR868 AOI02` (Feres) **aynı aktivasyona ve aynı fiziksel Meriç/Evros taşkın olayına (`2026-02-18`) aittir** → **`independent_physical_event_count = 1`** (asla `2` bağımsız olay olarak sayılmaz!).

| AOI | Poligon Sayısı | Geçerli Geometri | Geçersiz / Boş | Min Alan (`m²`) | Medyan Alan (`m²`) | Maks Alan (`m²`) | `FLOOD_OBSERVED` (`km²`) | `OBSERVED_NO_FLOOD` (`km²`) | Toplam AOI (`km²`) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `AOI01` | `175` | `175` | `0 / 0` | `2.713,25` | `17.213,04` | `7.789.169,52` | `26,0072` | `865,1802` | `891,1874` |
| `AOI02` | `608` | `608` | `0 / 0` | `5.762,35` | `16.502,46` | `7.722.050,82` | `58,4465` | `688,0950` | `746,5415` |
| **Toplam (`1` Olay)** | **`783`** | **`783`** | **`0 / 0`** | — | — | — | **`84,4537`** | **`1.553,2751`** | **`1.637,7289`** |

---

## 2. Doğrulanmış 5-Sınıflı Bilimsel Etiket Sözleşmesi

1. **`FLOOD_OBSERVED`** (`y = 1`): Doğrulanmış yüksek çözünürlüklü uydu/saha taşkın poligonu (`EMSR868 observedEventA`).
2. **`OBSERVED_NO_FLOOD`** (`y = 0`): Yalnızca doğrulanmış uydu gözlem AOI'si (`areaOfInterestA`) içinde, taşkın/kalıcı su/bulut dışı alan.
3. **`OUTSIDE_OBSERVATION_COVERAGE`** (hariç): AOI dışındaki tüm bölgeler (Türkiye'nin geri kalan `~780.043 km²`'si) — **asla negatif etiketlenmez** (`missing_record_is_never_negative=true`).
4. **`UNCERTAIN_CLOUD_OR_QUALITY`** (hariç): Bulut, SAR radar gölgesi/layover veya düşük kaliteli pikseller.
5. **`MODEL_HYDROLOGICAL_THRESHOLD_EXCEEDANCE`** (ayrı model sınıfı): GloFAS debi eşik aşımı — uydu veya saha gözlemiyle aynı doğruluk sınıfında değildir.

---

## 3. Ulusal Model İçin Gerekli Bağımsız Olay ve Coğrafi Çeşitlilik Planı

Ulusal `FL-P1`/`FL-P2` yeterliliği için (`FL3-ADEQ-01..04`):
- **Olay Sayısı:** En az `>= 300` bağımsız kanonik olay (veya bölgesel pilotlar için rejim başına en az `15–20` bağımsız olay).
- **Coğrafi ve Rejim Çeşitliliği:** Karadeniz dik kıyı ani selleri (Bozkurt/Rize/Giresun), Trakya/Çukurova ova nehir taşkınları (Meriç/Seyhan), Akdeniz konvektif kıyı taşkınları (Antalya/Muğla) ve Güneydoğu yarı-kurak ani selleri (Şanlıurfa/Adıyaman).
- **Doğrulanmış Negatifler:** Her olay için Sentinel-1 SAR / CEMS / GFM sahne kapsam maskesi (`imageFootprintA` + `areaOfInterestA`) ile kanıtlanmış `OBSERVED_NO_FLOOD` örneklemesi.
