# AFET360 — MODEL-01R Orman Yangını WF-DATASET-R3 Kanıt ve Hazırlık Raporu

**Tarih:** 30 Aralık 2026  
**Dal / Worktree:** `antigravity/model01-national-shared-data` · `AFET360-Model-01` (PR #73)  
**Kanıt Sınıflandırması:** **`USER_PROVIDED_KAGGLE_EXECUTION_EVIDENCE`**  
**Model Hazırlık Statüsü:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** (`MODEL_NOT_TRAINED`, `NOT_CALIBRATED`, `forecast_active=false`, `official_warning=false`)

---

## 1. Kanıt Kaynağı ve Bağımsız Doğrulama Sınırı

Bu rapordaki `WF-DATASET-R3` üretim metrikleri, proje sahibi (kullanıcı) tarafından gerçek Kaggle yürütmesi tamamlanmış notebook çıktıları olarak doğrudan sağlanmıştır.

- **Bağımsız Google Drive Denetimi:** **`YAPILMADI` (`drive_files_independently_verified = false`)**. Bu oturumda Google Drive üzerindeki Parquet/manifest dosyaları indirilmemiş ve bağımsız SHA-256 doğrulamasından geçirilmemiştir; bu nedenle Drive dosyaları bağımsız doğrulanmış gibi raporlanmaz.
- **İzolasyon Koruması:**
  - Mevcut **PR #69** üzerinde `0` değişiklik yapılmıştır (`pr69_modified = false`).
  - Google Drive arşivi değiştirilmemiştir (`drive_archive_modified = false`).
  - Kaggle notebook yeniden çalıştırılmamıştır (`notebook_rerun = false`).
  - Ham VIIRS yeniden indirmesi **`0 B`** olarak korunmuştur (`raw_viirs_redownload_bytes = 0`).
  - Yeni model eğitimi yapılmamıştır (`model_trained = false`).

---

## 2. Kullanıcı Tarafından Sağlanan WF-DATASET-R3 Yürütme Çıktıları

| Metrik | Sağlanan Değer | Not / Doğrulama Kuralı |
| --- | ---: | --- |
| **Dataset Stage** | **`DATASET_COMPLETE`** | Kullanıcı tarafından sağlanan Kaggle çıktısı |
| **İşlenen VIIRS Çiftleri** | **`8.189 / 8.189`** | `%100,0` |
| **Tamamlanan Partisyon** | **`36 / 36`** | `%100,0` |
| **Benzersiz Örnek Sayısı** | **`227.168`** | Etiket toplamı: `595 + 156.835 + 69.738 = 227.168` |
| **Pozitif Etiket** | **`595`** | Geçerli etiketler içinde `%0,3779` pozitif oranı |
| **Geçerli Negatif Etiket** | **`156.835`** | Geçerli etiket toplamı: `157.430` |
| **Belirsiz veya Hariç Tutulan** | **`69.738`** | Eğitim/değerlendirme pozitif-negatif setinden ayrı tutulur |
| **Bağımsız Yangın Olay Grubu** | **`439`** | Olay grubu bazlı sızıntısız ayrım |
| **Train Split** | **`123.372`** | Toplamın `%54,31`'i |
| **Validation Split** | **`40.986`** | Toplamın `%18,04`'ü |
| **Test Split** | **`40.986`** | Toplamın `%18,04`'ü |
| **Spatial Holdout Split** | **`21.824`** | Toplamın `%9,61`'i (Split toplamı: `227.168`) |
| **Temporal Leakage** | **`0`** | Sıfır zamansal sızıntı |
| **Event-Group Leakage** | **`0`** | Sıfır olay-grubu sızıntısı |
| **Spatial Leakage** | **`0`** | Sıfır mekânsal sızıntı |
| **Spatial Coverage Complete** | **`true`** | Muğla pilot sınırları içinde tam mekânsal kapsam |
| **Ham VIIRS Yeniden İndirme** | **`0 B`** | Sıfır ek transfer |
| **Model Eğitimi** | **`false`** | `MODEL_NOT_TRAINED` |
| **Readiness Statüsü** | **`REVIEW_REQUIRED_WITH_LIMITATIONS`** | Aşağıdaki açık sınırlar korunur |

---

## 3. Korunan Bilimsel ve Güvenlik Sınırları

1. **Muğla Pilot Sınırı:** `WF-DATASET-R3` yalnızca **Muğla pilot bölgesi** için üretilmiştir. Ulusal 81 il orman yangını eğitim veri seti değildir ve Türkiye geneline doğrudan genellenemez.
2. **Ciddi Sınıf Dengesizliği:** Geçerli etiketler arasında yalnızca `595` pozitif örneğe karşılık `156.835` geçerli negatif örnek (`~1 : 263,6` oranı, `%0,3779` pozitif prevalans) bulunmaktadır. MODEL-02 aşamasında `ROC-AUC` tek başına yeterli kabul edilemez; `PR-AUC`, olay-grubu bazlı recall, Brier skoru, güvenilirlik (reliability) diyagramı ve kalibrasyon zorunludur.
3. **Eksik Uydu ve Operasyonel NWP Girdileri:**
   - Çok yıllı uydu bitki stresi indeksleri (**VCI / VHI**) eksiktir.
   - Çok yıllı **operasyonel NWP tahmin arşivi** (reanaliz olmayan strict-as-of tahmin girdisi) eksiktir.
4. **Güvenlik Kapısı Koruması (LightGBM):**
   - Güvenlik açığı taraması (`uv-audit` / `pip-audit`) kapsamında tanımlanan **LightGBM güvenlik engeli kaldırılmamıştır** ve hiçbir güvenlik kapısı gevşetilmemiştir.
   - MODEL-02 aşamasında orman yangını baseline denemeleri yalnızca güvenlik denetiminden geçmiş, zafiyet içermeyen kütüphanelerle (ör. `scikit-learn` Logistic Regression / Random Forest veya güvenlik açığı giderilmiş güncel GBDT sürümleri) ve izole ML araştırma ortamında yapılacaktır.
5. **MODEL-02 Ön Koşulu:** `WF-P1` üzerinde gerçek eğitim başlatılmadan önce Drive üzerindeki `WF-DATASET-R3` dosyalarının bağımsız SHA-256 ve şema doğrulamasının yapılması ve kullanıcı açık onayının alınması gereklidir.
