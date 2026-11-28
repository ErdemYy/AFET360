# AFET360 — WF-4D-PREP Mekânsal-Zamansal Blok Bootstrap ve Eşleştirilmiş Model Karşılaştırması

## 1. Neden Bağımsız (IID) Bootstrap Kullanılmaz?

Orman yangını gözlemleri ve meteorolojik rejimler hem mekânda (komşu 1 km hücreler, aynı 10 km üst hücre / havza) hem de zamanda (ardışık günler, çok günlük sıcak hava dalgaları ve yangın kümeleri) güçlü otokorelasyona sahiptir. Hücre-gün örneklerini bağımsız kabul eden standart IID bootstrap güven aralıklarını yapay biçimde daraltır ve sahte istatistiksel anlamlılık üretir.

Bu nedenle `apps/api/afet360_api/wildfire_ml/uncertainty.py` modülü **mekânsal-zamansal blok yeniden örneklemesi** uygular.

## 2. Blok Tanımı ve Modlar

- **`SPATIOTEMPORAL_BLOCK` (varsayılan):** `(spatial_block, temporal_block)` ikilileri blok birimidir. Aynı mekânsal blok ve zaman bloğundaki tüm örnekler birlikte çekilir veya dışarıda bırakılır.
- **`TEMPORAL_BLOCK`:** Zaman dilimleri (ör. takvim günü / episode penceresi) blok birimidir.
- **`SPATIAL_BLOCK`:** Mekânsal bloklar (ör. 10 km alt bölgeler) blok birimidir.

## 3. Tek-Model Güven Aralığı (`block_bootstrap_metric`)

- **Minimum blok kapısı:** `EvaluationProtocol.min_bootstrap_blocks = 5`. Blok sayısı 5'ten azsa güven aralığı uydurulmaz; `status = "INSUFFICIENT_BLOCKS"`, `ci_lower = None`, `ci_upper = None` döndürülür.
- **Tek-sınıf yeniden örneklem yönetimi:** Nadir olaylarda bazı bootstrap tekrarları hiç pozitif içermeyebilir. Bu tekrarlar `0.0` ile doldurulmaz, geçersiz sayılarak ayrı sayılır (`valid_replicates`). Geçerli tekrar sayısı yetersizse `status = "INSUFFICIENT_VALID_REPLICATES"` raporlanır.
- **Güven düzeyi:** %95 yüzdelik (percentile) aralığı (`q = 0.025` ve `q = 0.975`), sabit `seed` ile tam deterministiktir.

## 4. Eşleştirilmiş Model Karşılaştırması (`paired_block_bootstrap_comparison`)

İki modelin (ör. `XGBOOST_CPU` vs `CLIMATOLOGY_BASELINE` veya `CALIBRATED` vs `RAW`) karşılaştırılmasında:

1. **Ortak payda kapısı:** Her iki modelin değerlendirme kümesi **birebir aynı `sample_id` kümesine** sahip olmalıdır; aksi hâlde `ValueError` fırlatılır.
2. **Eşleştirilmiş blok çekimi:** Her bootstrap tekrarında ($b = 1, \dots, B$) aynı blok kümesi hem Model A hem Model B için seçilir ve fark $\Delta^{(b)} = M_A^{(b)} - M_B^{(b)}$ hesaplanır.
3. **Zorunlu istatistiksel yorumlama korumaları:** Her `PairedModelComparison` kaydı şu iki uyarıyı kalıcı olarak taşır:
   - `zero_in_ci_not_equivalence_note`: Güven aralığının `0` içermesi iki modelin kesin eşdeğerliğini **kanıtlamaz**.
   - `multiple_testing_note`: Çoklu ikili karşılaştırmalar doğrulayıcı tez iddiası öncesi aile-bazlı (FWER/Holm) veya FDR düzeltmesi gerektirir.
