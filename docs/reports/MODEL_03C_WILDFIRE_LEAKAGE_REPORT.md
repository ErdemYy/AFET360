# AFET360 — MODEL-03C Orman Yangını Veri Sözleşmesi ve Sızıntı Denetimi Raporu

- **Tarih:** 1 Ocak 2027 · **Veri Seti:** `WF-DATASET-R3` (`36` doğrulanmış Parquet partisyonu, Google Drive salt okunur)

---

## 1. Korunan Kanonik Veri Sözleşmesi

- `227.168` toplam örnek: **`595` pozitif**, **`156.835` geçerli negatif**, **`69.738` hariç belirsiz** (`NULL`/belirsiz etiketler asla negatif örneğe dönüştürülmez).
- `439` bağımsız yangın olay grubu · `21.824` mekânsal holdout satırı · `17` sütunlu kanonik sözleşme · `44` feature allowlist (`veg_vci`/`veg_vhi` uydurulmaz).
- `checkpoint_latest.json` → `batch_commit_journal` streaming SHA-256 doğrulaması zorunludur.

---

## 2. Sızıntı & Zamansal Kullanılabilirlik Kontrolleri

| Kontrol | Kural / Kanıt | Durum |
| --- | --- | :---: |
| Hedef & Giriş Ayrımı | `observation_time`, `information_cutoff_time` ve `24h` hedef penceresi ayrıştırılır; aktif yangın tespiti giriş özelliği olarak kullanılmaz | **PASS** |
| Olay Grubu Sızıntısı | `make_event_grouped_folds` tüm pozitif olay gruplarını tek fold'a atar (`0` olay sızıntısı; `test_event_grouped_folds_have_zero_event_leakage` PASS) | **PASS** |
| Zamansal Embargo | Mevcut `72 saat` embargo korunur | **PASS** |
| Mekânsal Holdout | `grid_id` ayrımı `spatial_leakage_count = 0` ile zorunlu | **PASS** |
| Preprocessing & Örnekleme | Medyan tamamlama, ölçekleme ve alt-örnekleme yalnızca `TRAIN` içinde fit edilir; `VAL`/`TEST`/`SPATIAL` gerçek sınıf dağılımını korur | **PASS** |
| Test İzolasyonu | `TEST` ve `SPATIAL_HOLDOUT` hiperparametre, kalibrasyon veya eşik seçiminde kullanılmaz; daha önce incelenmiş oldukları açıkça raporlanır | **PASS** |
