# AFET360 — LS-3 Heyelan Footprint Arazi ve SoilGrids Zenginleştirme Raporu

**Tarih:** 2026-12-16  
**Aşama:** LS-3 — Footprint Terrain & SoilGrids Enrichment (`rize_ebs_pilot_v1`)  
**Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

---

## 1. Kapsam Muhasebesi (Gerçek Zenodo 15017591 — `10.206` Poligon)

Toplam `10.206` poligonun **yalnızca gerçek Rize pilot DEM kapsamındaki `1.211` kaydı** zenginleştirilmiştir. Kapsam dışındaki `8.995` kayıt kesinlikle sıfır değerle doldurulmamış, `OUT_OF_PILOT_COVERAGE` olarak ayrılmıştır.

| Epizot | Toplam Poligon | Pilot Kapsamında | Pilot Dışında |
|---|---:|---:|---:|
| `Kaptanpasa_2015` | `67` | **`67`** | `0` |
| `Kaptanpasa_2017` | `1.142` | **`1.142`** | `0` |
| `Of` | `295` | **`2`** | `293` |
| `Besikduzu_2016` | `719` | `0` | `719` |
| `Dogankent_2020` | `5.957` | `0` | `5.957` |
| `Hopa_2012` | `26` | `0` | `26` |
| `Hopa_2015` | `1.367` | `0` | `1.367` |
| `Persembe` | `633` | `0` | `633` |
| **Toplam** | **`10.206`** | **`1.211`** | **`8.995`** |

---

## 2. Footprint Boyutu vs 30 m DEM Piksel Desteği (Kritik Bilimsel Bulgu)

- Bir GLO-30 pikseli `30 m × 30 m = 900 m²` alan kaplar.
- Minimum güvenilir zonal destek eşiği **`4` piksel (`3.600 m²`)** olarak belirlenmiştir.
- Pilot içindeki `1.211` heyelan ayak izinin **`800` tanesi (`%66,06`)** `4` pikselden küçüktür ve açıkça `insufficient_pixel_support = True` olarak işaretlenmiştir.
- **Sonuç:** Tek piksel değerleriyle sahte yüksek hassasiyet iddiası oluşturulmamıştır; küçük sığ heyelanlar için `slope-unit` düzeyinde modelleme ve/veya yüksek çözünürlüklü DTM ihtiyacı belgelenmiştir.

---

## 3. SoilGrids 2.0 (250 m Native) Entegrasyonu ve DEM Deniz Maskesi Çapraz Kontrolü

- **Çözünürlük korunumu:** SoilGrids 2.0 rasterları **30 m'ye yeniden örneklenmemiştir**; her footprint için native `250 m` pikseli `representative_point()` üzerinden okunmuş, `mean`, `Q0.05` ve `Q0.95` ayrı alanlarda (`0–5 cm` ve `30–60 cm`) saklanmıştır.
- **Bağımsız GLO-30 deniz maskesi (`elevation <= 0 m`) çapraz kontrolü:**
  - Bağımsız maske olmadan: `27.110` geçerli toprak, `0` doğrulanmış su, `17.145` çözümlenmemiş sıfır-kodlu piksel.
  - GLO-30 `elevation <= 0 m` deniz maskesiyle: `27.110` geçerli toprak, **`10.808` doğrulanmış Karadeniz su pikseli**, **`6.337` kalan çözümlenmemiş sıfır-kodlu piksel** (kıyı şeridi, kentsel/yapılı alanlar, dere yatakları ve yüksek çıplak kaya alanları).
- **Açık eksiklikler:** MTA 1:100.000/1:25.000 jeoloji/litoloji (`PURCHASE_REQUIRED`) ve geoteknik parametreler (kohezyon, içsel sürtünme açısı) mevcut değildir; uydurma proxy sınıfları üretilmemiştir.
- **Artefakt SHA-256 (`rize_pilot_footprint_enrichment_v1.json`):** `db6b8a85ad5d67041d0396b246f518c03adb17f7b3352c9109fd5cd4ffc4e98a`.
