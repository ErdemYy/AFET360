# AFET360 — WF-4D-PREP Mekânsal-Zamansal Blok Bootstrap ve Eşleştirilmiş Model Karşılaştırması

## 1. Neden Bağımsız (IID) Bootstrap Kullanılmaz?

Orman yangını gözlemleri ve meteorolojik rejimler hem mekânda (komşu `5 km` sensitivity ve `10 km` primary grid hücreleri, ortak havza) hem de zamanda (ardışık günler, çok günlük sıcak hava dalgaları ve yangın kümeleri) güçlü otokorelasyona sahiptir. Hücre-gün örneklerini bağımsız kabul eden standart IID bootstrap güven aralıklarını yapay biçimde daraltır ve sahte istatistiksel anlamlılık üretir.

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

## 5. Bloklar Arası Bağımlılık, Küme Etkisi ve Geçersiz Tekrar Muhasebesi

- **Kalan bloklar-arası bağımlılık (residual inter-block dependence):** Mekânsal-zamansal bloklama otokorelasyonu önemli ölçüde azaltır; ancak sinoptik ölçekli sıcak hava dalgaları, kuvvetli rüzgâr sistemleri ve bitişik mekânsal bloklar arasında kalan korelasyonlar tamamen sıfırlanamaz. Bu nedenle blok bootstrap güven aralıkları konservatif alt sınır olarak yorumlanır ve gerçek fazda blok büyüklüğü duyarlılık analiziyle desteklenir.
- **Aynı `TargetClusterRecord` kümesinin bloklar arası etkisi:** Çok günlük veya bitişik bloklara yayılan bir yangın kümesi birden fazla `(spatial_block, temporal_block)` bloğuna dokunabilir; bu etki küme-tekilleştirilmiş `evaluate_event_level` raporlaması ve `TEMPORAL_BLOCK` / `SPATIAL_BLOCK` duyarlılık modlarıyla birlikte değerlendirilir.
- **Geçersiz bootstrap tekrarlarının muhasebesi:** Tek sınıflı (sıfır pozitif veya sıfır negatif) bootstrap çekimleri `0.0` ile doldurulmaz; `failed_replicates` sayacına yazılır ve `valid_replicates < max(20, 0.5 * replicates_requested)` koşulunda güven aralığı uydurulmadan `status = "INSUFFICIENT_VALID_REPLICATES"` döndürülür.
