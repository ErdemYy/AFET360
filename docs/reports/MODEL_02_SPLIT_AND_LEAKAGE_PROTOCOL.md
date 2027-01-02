# AFET360 — MODEL-02 Split, Embargo ve Sızıntı Önleme Protokolü

**Tarih:** 30 Aralık 2026  
**Kaynak Kod:** `scripts/afet360_training/splits.py`

## 1. Değişmez Split İlkeleri

1. **Test İzolasyonu:** Nihai test verisi hiperparametre seçimi, eşik ayarı, ölçekleme veya olasılık kalibrasyonu için **asla** kullanılmaz.
2. **Fold-Specific Preprocessing:** `FoldStandardScaler` ve tüm normalizasyon/imputation işlemleri yalnızca eğitim fold'unda fit edilir, validasyon ve test'e salt-dönüşüm uygulanır.
3. **Sıfır Sızıntı Doğrulaması (`verify_zero_leakage`):** Her çalıştırma öncesi indeks ayrıklığı, zaman sırası, olay grubu ayrıklığı ve mekânsal holdout ayrıklığı programatik olarak doğrulanır.

## 2. Ürün Bazlı Protokoller

- **`DR-P1` (Kuraklık):** `DROUGHT-9R` protokolü korunur (`1991–2015` train / `2016–2020` val / `2021–2025` test), temporal embargo $\max(L, k-1)$. Sabit `1991–2020` retrospektif indeks sonuçları ile yalnız eğitim döneminde fit edilen indeks sonuçları ayrı raporlanır.
- **`WF-P1` (Orman Yangını):** `WF-DATASET-R3` (`439` bağımsız olay grubu, `0` temporal/event/spatial leakage). Sınıf ağırlıklandırma veya yeniden örnekleme yalnızca eğitim fold'unda uygulanır. `69.738` belirsiz/hariç örnek kesinlikle negatif yapılmaz. Gelecek veya hedef pencere içi gerçekleşmiş gözlemler girdi olarak kullanılmaz.
- **`EQ-P1_P2` (Deprem):** İleriye dönük sabit bilgi cutoff'u; yalnız doğrulanmış `15` artçı dizisi üzerinde değerlendirme.
- **`LS-P1` (Heyelan Rize PU):** 5-katlı `5 km` mekânsal blok çapraz doğrulama (`spatial_block_kfold`); etiketsiz yamaç birimleri asla gerçek negatif kabul edilmez (`negative_label_count=0`).
