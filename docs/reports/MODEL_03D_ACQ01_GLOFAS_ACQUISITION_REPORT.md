# AFET360 — MODEL-03D-ACQ-01: Ulusal GloFAS v5 Edinim ve Bütçe Kapısı Raporu

- **Tarih:** 1 Ocak 2027
- **Durum:** **`SMOKE_VERIFIED_NATIONAL_PAUSED_BUDGET_GATE`** *(Ulusal edinim tamamlanmamıştır; `1/1` smoke `VERIFIED_COMPLETE`, `0/46` ulusal yıllık paket `NOT_SUBMITTED` — 46 yıllık projeksiyon `300 MiB` bütçesini aştığı için kapsam sessizce küçültülmeden kullanıcı onayı beklenmektedir.)*

---

## 1. Gerçekleşen Pilot Smoke İndirimi (`<= 10 MiB` Sınırı)

| Alan | Gerçek Değer |
| --- | --- |
| Paket ID | `smoke_2024_07` (`2024-07`, `31` gün, `area=[44.0, 23.0, 34.0, 48.0]`) |
| EWDS Request ID | `271d2f49-61b8-4454-b586-8f751b76ed5f` |
| Durum | **`VERIFIED_COMPLETE`** |
| Sıkıştırılmış ZIP Boyutu | **`2.123.014 B`** (`2,0247 MiB` <= `10 MiB`) |
| Açılmış NetCDF Boyutu (`data_version-5.0_consolidated.nc`) | **`2.122.527 B`** (`2,0242 MiB` — NetCDF4 dahili sıkıştırmalı) |
| ZIP SHA-256 | `69e1d4d0af571d45d96c825ec8041886d8a6e754cdbf2756b0d09f74e52470f3` |
| NetCDF SHA-256 | `fc17af2f6983f78b0a3f61f16ed88b3188a9e8c96de97af5fe2dcd28c60d1b87` |

---

## 2. 46 Yıllık (`1980–2025`) Gerçek Hacim Projeksiyonu ve Bütçe Kapısı

`smoke_2024_07` (`31` gün = `2,0247 MiB`) ölçümünden hesaplanan gerçek ulusal hacim:
- **1 tam yıl (`365,25` gün, `200×500` grid):** `~23,85 MiB`
- **46 tam yıl (`1980–2025`, `16.802` gün) sıkıştırılmış transfer:** **`~1.097,37 MiB` (~`1,07 GiB`)**
- **46 tam yıl açılmış NetCDF disk boyutu:** **`~1.097,12 MiB` (~`1,07 GiB`)**
- **`300 MiB` Bütçe Kontrolü:** **`projected_46yr_fits_300mib_budget = FALSE`** (`3,66×` bütçe aşımı).

### Kullanıcı Onayı Bekleyen Seçenekler (Sessiz Kapsam Küçültme Yapılmadı)
1. **Seçenek A (Önerilen — Tam 46 Yıl `1980–2025`, Türkiye + Sınır Aşan `[34..44°N, 23..48°E]`):** Toplam EWDS transfer tavanını **`1,20 GiB`** olarak onaylayın ve `run-loop` ile `46` yıllık paketi çekin.
2. **Seçenek B (`<= 300 MiB` Sınırında — Son `12` Yıl `2014–2025`, Tam Sınır Aşan Kapsam):** `12` yıl × `~23,85 MiB` ≈ **`~286 MiB <= 300 MiB`** *(1980–2013 hariç kalır)*.
3. **Seçenek C (`~555 MiB` — Yalnız Türkiye Siyasi BBox `[35,7..42,2°N, 25,5..44,9°E]`, 46 Yıl):** Hücre sayısı `~%50` azalır (`~555 MiB`), ancak sınır aşan memba (Meriç/Bulgaristan, Fırat/Dicle/Aras) bağlamı kaybolur ve yine `> 300 MiB` olur.

---

## 3. Tamamlanan `WF-P1R` Gerçek Kaggle Eğitimi Envanter Kaydı

*(Not: Aşağıdaki değerler kullanıcı tarafından sağlanan doğrulanmış Kaggle sonuç raporuna dayalı envanter kaydıdır; uzak Google Drive model dosyaları yerel oturumda yeniden indirilip bağımsız olarak doğrulanmamıştır. Yeni bir WF eğitimi başlatılmamıştır.)*

- **Run ID:** `wf-p1r-20270101T152426Z-48e16fb2` · **Durum:** `COMPLETED_WF_P1R_RESEARCH_RUN`
- **Seçilen Algoritma:** `random_forest_undersampled_prior_corrected` (`uncalibrated`)
- **Veri & Artifact:** `36/36` partisyon, `227.168` örnek, `34` Drive artifact, round-trip sapması **`1.4432899320127035e-15`** (`<= 1e-6`)
- **Performans:** Test PR-AUC **`0,016808`** (`WF-P1`: `0,014280`), Spatial Holdout PR-AUC **`0,038574`** (`WF-P1`: `0,027450`), F2 Recall **`0,280488`**, Precision **`0,039049`**, Brier Score **`0,002912`** (`WF-P1`: `0,031287`), Brier Skill Score **`0,006385`**.
- **Korunan Sınırlar:** Muğla pilot araştırma kapsamı, `NOT_CALIBRATED`, `forecast_active=false`, `official_warning=false`.
