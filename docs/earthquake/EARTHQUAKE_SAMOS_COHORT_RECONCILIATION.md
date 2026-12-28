# AFET360 — 2020 Sisam–İzmir 184 / 186 Örneklem Uzlaştırma Raporu (EQ-BE1)

- **Fiziksel Ana Şok:** 30 Ekim 2020 Sisam–İzmir ($M_w$ `6.99`)
- **Kanonik Ana Şok Kimliği:** `6a9bd4ed-02b3-5326-82a6-5f6370d407c6` (`isc`, `2020-10-30T11:51:27.322000Z`, `37.9051°N, 26.7559°E`)
- **Kaynak Kesiti:** `eq2-aegean-v1` (`11.026` kanonik olay, $M \ge 3.5$, `90` gün pencere)

---

## 1. Olay Kimliği Düzeyinde Kök Neden (184 vs. 186)

Önceki EQ-6 arşiv özeti (`eq6_scientific_studies_summary.json`) ile EQ-7R aktarım kanıtı (`scripts/import_earthquake_archives.py`) arasındaki `184` vs. `186` uygun artçı sayısı farkı, katalog bozulması veya sağlayıcı kaybı değil, **iki açık parametre ve kimlik üretimi sorunundan** kaynaklanmıştır:

1. **Mekânsal Yarıçap Farkı:**
   - Eski EQ-6 özeti (`eq6_scientific_studies_summary.json`): `spatial_radius_km = 60.0` → `188` aday, **`184`** uygun artçı ($M \ge 3.5$).
   - EQ-7R aktarıcısı (`scripts/import_earthquake_archives.py`): `spatial_radius_km = 70.0` → `190` aday, **`186`** uygun artçı ($M \ge 3.5$).
2. **`sequence_id` Kimlik Çarpışması:**
   - `build_reference_sequence()` fonksiyonu `sequence_id` değerini `uuid5(ns, f"seq:{sequence_key}:{snapshot_label}:{mainshock_id}:{mc_threshold}")` ile ürettiği için `spatial_radius_km` kimliğe yansımıyordu; dolayısıyla `60 km` (`184`) ve `70 km` (`186`) aynı `sequence_id = 21ff3bbe-5f83-52b6-b38f-c9e596000973` kimliğinde çarpıştı.

### Farkı Oluşturan Kesin 2 Olay (Haversine Mesafesi `60 km < d <= 70 km`)

Her iki olay da aynı kanonik kesitte (`eq2-aegean-v1`), aynı ana şoka göre (`37.9051°N, 26.7559°E`) ölçülmüştür:

| # | Kanonik Olay Kimliği | Sağlayıcı / Olay ID | UTC Zamanı | $\Delta t$ (gün) | Konum | Derinlik | Büyüklük | Haversine Mesafe (km) | Pencere Konumu |
| --- | --- | --- | --- | ---: | --- | ---: | --- | ---: | --- |
| 1 | `f9d74226-7474-5060-b4da-14b4ce640744` | `emsc` / `20201102_0000091` | `2020-11-02T07:57:06.200Z` | `2.8373` | `38.15°N, 27.37°E` | `5.0 km` | `3.7 ml` | **`60.2893 km`** | Eğitim `[0.1, 30]` |
| 2 | `7a52987a-1048-5237-88ad-33aa448ea5cf` | `emsc` / `20201106_0000192` | `2020-11-06T20:57:28.900Z` | `7.3792` | `37.87°N, 26.06°E` | `1.0 km` | `3.9 ml` | **`61.1946 km`** | Eğitim `[0.1, 30]` |

- `60 km` kümesinde olup `70 km` kümesinde olmayan olay sayısı: **`0`**.
- Değerlendirme penceresi `(30, 90]` içindeki olay sayısı her iki yarıçapta da **`14`** olarak **değişmemektedir**.

---

## 2. Duyarlılık Karşılaştırması (60 km vs. 70 km)

| Metrik | Eski EQ-6 (`60.0 km`) | EQ-BE1 Kanonik v2 (`70.0 km`) | Bilimsel Etki |
| --- | ---: | ---: | --- |
| Aday / Uygun Artçı | `188` / `184` | `190` / `186` | `+2` sınır olayı (`60.29 km`, `61.19 km`) |
| Eğitim `[0.1, 30]` / Holdout `(30, 90]` | `130` / `14` | `132` / `14` | Holdout örneklemi birebir aynı |
| Omori–Utsu Durumu | `VALID` | `VALID` | Değişmedi |
| Temporal ETAS Durumu | `REJECTED_SUPERCRITICAL` | `REJECTED_SUPERCRITICAL` | Değişmedi |
| Poisson Eval LL | `-240.2941` | `-244.0937` | Küçük taban hız farkı |
| Omori Eval LL / IGPE | `-41.1403` / `+14.2253` | `-40.5812` / `+14.5366` | Her ikisinde de en iyi model `OMORI_UTSU` |

---

## 3. Bilimsel Çözüm ve Sürümleme Kararı

- **Eski Artefakt Koruması:** `.local/research/earthquake/eq6_scientific_studies_summary.json` (`2020_Samos_Izmir_M3.5`, `60.0 km`, `184`, `sequence_id = 21ff3bbe-5f83-52b6-b38f-c9e596000973`) salt-okunur tarihsel kanıt olarak değiştirilmeden korunmuştur.
- **Yeni Çakışmasız Kohort Sürümü:** Gardner & Knopoff (1974) ampirik mekânsal penceresi $M_w = 6.99$ için $R_{\text{GK}} = 10^{0.1238 \times 6.99 + 0.983} = 70.53\text{ km}$ olduğundan, EQ-BE1 çalışma zamanında yarıçapı kimliğinde açıkça taşıyan **`2020_Samos_Izmir_M3.5_R70km_v2`** (`spatial_radius_km = 70.0`, `186` uygun artçı) kohortu üretilip kalıcılaştırılmıştır.
- **Belirsizlik ve Sınır Notu:** Yarıçap seçimi (`60 km` vs. `70 km`) sınır bölgesindeki 2 olayı etkiler; ancak bilimsel karar (`Omori VALID`, `ETAS REJECTED_SUPERCRITICAL`, `best_model_by_ll = OMORI_UTSU`, `eval_n = 14`) her iki yarıçapta da kararlıdır.
