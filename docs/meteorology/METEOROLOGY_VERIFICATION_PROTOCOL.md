# AFET360 Meteoroloji — Bilimsel Doğrulama ve Kalibrasyon Hazırlığı Protokolü (MET-9)

**Yöntem Sürümü:** `met9.verification_engine.v1`  
**Kaynak Modül:** `apps/api/afet360_api/meteorology/verification_engine.py`

## 1. 17 Kavramlık Bilimsel Taksonomi

AFET360 MET-9 aşağıdaki 17 kavramı kesin olarak birbirinden ayırır:
1. Deterministik meteorolojik tahmin doğrulaması
2. Ensemble meteorolojik tahmin doğrulaması
3. Eşik olay doğrulaması (`threshold_event_verification`)
4. Tahmin becerisi (`forecast_skill`)
5. Tahmin hatası (`forecast_error`)
6. Tahmin belirsizliği (`forecast_uncertainty`)
7. Kalibrasyon (`calibration`)
8. Güvenilirlik (`reliability`)
9. Çözünürlük (`resolution`)
10. Ayırt etme (`discrimination`)
11. Gözlem belirsizliği (`observational_uncertainty`)
12. Mekânsal temsiliyet (`spatial_representativeness`)
13. Tarihsel arşiv doğrulaması (`HISTORICAL_ARCHIVE_VERIFICATION`)
14. Katı karar-zamanı doğrulaması (`STRICT_AS_OF_VERIFICATION`)
15. İleriye dönük doğrulama (`PROSPECTIVE_VERIFICATION`)
16. Fiziksel afet doğrulaması (`physical_hazard_validation`) — **MGM/AFAD/ESWD envanteri olmadan KAPALI**
17. Resmî uyarı doğrulaması (`official_warning_validation`) — **KAPSAM DIŞI**

## 2. Eşleştirme ve Değişken Uyumluluğu Kuralları

- **Zaman Eşleştirme:** Kesin geçerlilik zamanı (`temporal_diff_seconds = 0`) önceliklidir; en yakın gözlem toleransı en fazla `±30 dakika` (`1800 s`) ile sınırlandırılır.
- **Mekânsal Eşleştirme:** En yakın grid hücresi (`NEAREST_GRID_CELL`) veya açık etiketli `BILINEAR_INTERPOLATION`. İstasyon rakımı (`station_elevation_m`) ve model orografisi (`model_orography_m`) ayrı saklanır; doğrulanmamış yükseklik düzeltmesi sessizce uygulanmaz.
- **Değişken Korumaları:**
  - Farklı birikim pencereleri (ör. 6 saatlik tahmin yağışı vs 24 saatlik istasyon yağışı) `ACCUMULATION_INTERVAL_MISMATCH` ile reddedilir.
  - Hamle (`gust`) ile sürekli rüzgâr (`sustained wind`) karşılaştırılmaz (`GUST_VS_SUSTAINED_WIND_MISMATCH`).
  - `NaN`/`Inf` ve `VALID` dışındaki QC kayıtları hesaplamaya alınmaz.

## 3. Matematiksel Doğrulama Motoru

- **Deterministik:** $\text{Bias} = \frac{1}{N}\sum(f_i - o_i)$, $\text{MAE} = \frac{1}{N}\sum|f_i - o_i|$, $\text{RMSE} = \sqrt{\frac{1}{N}\sum(f_i - o_i)^2}$, $\text{MedAE} = \text{median}(|f_i - o_i|)$, örneklem standart sapması (`ddof=1`, $N \le 1 \Rightarrow \text{NULL}$), Hyndman–Fan Type 7 hata yüzdelikleri, Pearson $r$ ($N < 3$ veya sabit seride `NULL`; hata metriği değildir).
- **Referans Beceri (Baseline Skill):** Persistence yalnız karar kesim anı (`initialization_time_utc`) ve öncesindeki gözlemlerden üretilir; gelecek gözlem kullanımı `ValueError` ile engellenir. Klimatoloji beceri skoru `baseline_frozen=false` iken üretilmez.
- **Kategorik (2×2):** Hit, Miss, False Alarm, Correct Negative, POD, FAR, CSI, Frequency Bias, Specificity. Sıfır paydada `NULL` döner (asla `0.0` zorlanmaz). Eşik-altı meteorolojik gözlem fiziksel afet negatif etiketi değildir (`negative_label_count = 0`).
- **Empirical ve Fair CRPS:** Sıralı $O(M \log M)$ kesin kapalı form:
  $$\text{CRPS}_{\text{emp}} = \frac{1}{M}\sum_{i=1}^{M}|x_i - y| - \frac{1}{2M^2}\sum_{i,j}|x_i - x_j|, \quad \text{CRPS}_{\text{fair}} = \frac{1}{M}\sum_{i=1}^{M}|x_i - y| - \frac{1}{2M(M-1)}\sum_{i,j}|x_i - x_j|$$
- **Brier Score & BSS:** Ham ensemble aşım oranı (`NOT_CALIBRATED`) ile ikili gözlem arasında hesaplanır; BSS yalnız bağımsız referans olasılığı ve sıfırdan büyük referans BS varsa üretilir.
- **Reliability Diagram:** Murphy (1973) kutulanmış ayrıştırması (`BINNED_APPROXIMATION`), küçük örneklemde kalibrasyon iddiası yasaktır (`calibration_claim_allowed = false`).
- **Rank Histogram:** Sabit üye sayısı $M$ için $M+1$ kutu, deterministik `DETERMINISTIC_MIDRANK_SPLIT` eşitlik bölüşümü.
- **Spread–Skill:** RMS ensemble spread (`ddof=1`) vs ensemble ortalaması RMSE.
- **Mekânsal FSS:** Roberts & Lean (2008) 2B ızgara komşuluk skoru sentetik testlerle doğrulanmıştır; 7 noktasal istasyon için `NOT_AVAILABLE_INSUFFICIENT_SPATIAL_REFERENCE` döner.
- **Belirsizlik:** Başlatma günü (initialization-day) küme blok bootstrap (%95 güven aralığı, istasyonlar arası gün-içi mekânsal korelasyonu korur).
- **Sızıntı Koruması:** Kronolojik `Train < Validation < Holdout` ayrımı ve en az 72 saat tahmin ufku ambargosu zorunludur.
