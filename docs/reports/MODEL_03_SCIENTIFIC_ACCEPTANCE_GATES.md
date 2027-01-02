# AFET360 — MODEL-03 Bilimsel Kabul Kapıları (Scientific Acceptance Gates)

- **Tarih:** 1 Ocak 2027
- **Temel İlke:** Yazılım CI başarısı (`19/19 PASS`) **bilimsel doğrulama** veya **operasyonel yeterlilik** anlamına gelmez. Bir araştırma ürününün bir üst olgunluk kademesine geçmesi için aşağıdaki somut bilimsel kapıların tamamını bağımsız veri üzerinde geçmesi zorunludur.

---

## 1. Evrensel Bilimsel Kabul Kapıları (Tüm 8 Afet İçin Zorunlu)

1. **Veri Provenance & Lisans:** Tüm girdi dosyalarında bağımsız streaming SHA-256 doğrulaması, açık/izinli lisans kaydı ve bulut aktarım kısıtı (`LOCAL_RESEARCH_ONLY` ihlali = `0`).
2. **Sıfır Sızıntı (Zero Leakage):** Kronolojik split + embargo, mekânsal/havza/olay gruplu CV, preprocessing/imputation/climatology/calibration yalnızca eğitim diliminde fit edilir; bağımsız test seti model/hiperparametre/eşik seçimine **asla** girmez.
3. **Baseline Geçme (Baseline Beat):** Her aday model, alana özgü bilimsel referans modelini (Persistence, Climatology, Homogeneous Poisson, Slope Frequency Ratio vb.) bağımsız testte anlamlı biçimde geçmelidir.
4. **Serialization & Tekrarlanabilirlik:** `allow_pickle=false` NPZ/JSON kayıt, reload prediction parity `<= 1e-6`, sabit tohum, gerçek OS Peak RSS ve duvar süresi kaydı.
5. **Bilimsel Dürüstlük Bayrakları:** Kalibrasyon ve operasyonel as-of doğrulaması kanıtlanmadıkça `NOT_CALIBRATED`, `forecast_active=false`, `official_warning=false` ve `lightgbm_blocked=true` değiştirilemez.

---

## 2. Afet Bazlı Özel Bilimsel Kabul ve Blok Kaldırma Kapıları

| Afet / Ürün | Mevcut Durum | Blok Kaldırma / Kabul Eşiği | Yasaklanan İddialar |
| --- | --- | --- | --- |
| **Kuraklık (`DR-P2`)** | Hazır (`0 B`, onay bekliyor) | `81` il + `115` havzada train-only indeks refit + `embargo >= max(L, k-1)` + Persistence/Climatology'yi `2021–2025` testte geçme | Sabit `1991–2020` fit'ini sıfır-sızıntılı sunmak; SEAS5 mevsimsel NWP iddia etmek |
| **Orman Yangını (`WF-P1R`)** | Pilot Araştırma | Validation-only kalibrasyon (`ECE < 0,05`), olay-bazlı hit rate & PR-AUC iyileşmesi, Muğla dışı en az `2` bağımsız ilde mekânsal test + as-of NWP doğrulaması | Muğla pilotunu ulusal model sunmak; geçmiş ERA5 ile operasyonel tahmin iddia etmek |
| **Deprem (`EQ-P1/P2`)** | Yerel İstatistiksel | Açık ulusal katalog (`0` ISC sızıntısı), kronolojik ileri pencere log-likelihood & N-test/S-test PASS | Kesin deprem zamanı, yeri veya büyüklüğü tahmini (`EQ-P5/P6` kalıcı yasak) |
| **Heyelan (`LS-P1`)** | Rize Pilot PU | Rize dışı en az `2` ilde doğrulanmış envanter, `>= 10` pozitif `5 km` blok, bağımsız mekânsal holdout, PU veya doğrulanmış gözlem kapsamı | Etiketsiz yamaçları gerçek negatif saymak; Rize pilotunu ulusal model sunmak |
| **Tsunami (`TS-P1..P3`)** | Açık Deniz Fiziksel | `TS-P2`: `>= 10` bağımsız mareograf çifti (varış + polarite); `TS-P3`: dikey datum uzlaştırılmış kıyı DTM + kıyı batimetrisi + nonlineer ıslanma/kuruma çözücüsü | Açık deniz genliğini kıyı run-up/inundation sunmak; `n=3` ile genel doğrulama |
| **Çığ (`AV-P1..P4`)** | Topografik PRA | `AV-P2`: konum-doğrulanmış tarihsel çığ poligonları; `AV-P3`: günlük kar paketi stratigrafisi/zayıf katman ölçümü; `AV-P4`: kopma derinliği + dinamik çözücü kalibrasyonu | PRA'yı resmî tehlike bölgesi sunmak; aylık SWE'yi günlük kar stabilitesi saymak |
| **Meteoroloji (`MET-P1`)** | **`BLOCKED` (`4/105`)** | `105 / 105 VERIFIED_COMPLETE` günlük ERA5 + 81 il `2021–2025` bağımsız test + prospektif as-of NWP doğrulaması | `6` istasyon pilotunu ulusal `MET-P1` saymak; reanalizi operasyonel NWP sunmak |
| **Sel / Taşkın (`FL-P1..P4`)** | **`OPERATIONAL_BLOCKED`** | `FL-P1/P2`: `>= 300` onaylı kanonik olay, `>= %50` kesin poligon, doğrulanmış gözlem kapsamı; `FL-P3`: DSİ AGİ / GloFAS ayrımı; `FL-P4`: çıplak zemin DTM + hidrolik model | `FL-HYDRO-RESEARCH` morfometrisini `FL-P1` ML veya doğrulanmış su basması sunmak; GloFAS'ı AGİ ölçümü saymak |
