# AFET360 araştırma dosyası

Birincil soru, Muğla'da bir ihraç anında erişilebilir meteoroloji ve coğrafi kanıtın, önümüzdeki 24/48/72 saatte **yeni VIIRS sıcak nokta kümesi gözlemini** öngörmeye katkısıdır. Harita hücresi, tahmin hedefi ve gözlem fırsatı birlikte tanımlanır. Model eğitimi Phase 4'e aittir.

**Onaylanan bitirme çalışması başlığı** “Muğla Bölgesinde Mekânsal-Zamansal Makine Öğrenmesi ve Belirsizlik Farkındalığı ile Orman Yangınına İlişkin Uydu Sıcak Nokta Kümelerinin Öngörülmesi: AFET360”.

Phase 1A-R 24 Kasım 2026 tarihinde kabul edilip kapatıldı. Muğla için 10 km ana grid, 5 km duyarlılık ve 24/48/72 saat ufukları kullanılır. H1/H2/H3/H5 birincil, H4/H6 veri yeterliliğine bağlıdır. Çalışma CPU önceliklidir ve hedef yeni gözlenen uydu sıcak nokta kümeleridir. Olay başlangıcı ve tutuşma ayrı kavramlardır. Geniş çoklu afet başlığı platform vizyonu olarak korunur.

| Çalışma alanı | Okuma sırası |
| --- | --- |
| Kanıt | [Arama protokolü](LITERATURE_SEARCH_PROTOCOL.md), [doğrulanan kayıtlar](VERIFIED_SOURCE_REGISTRY.md), [literatür](LITERATURE_REVIEW.md), [BibTeX](REFERENCES.bib) |
| Özgünlük | [Platform karşılaştırması](COMPETITIVE_ANALYSIS.md), [boşluklar](RESEARCH_GAPS.md), [katkılar](NOVELTY_AND_CONTRIBUTIONS.md), [H1–H6](RESEARCH_HYPOTHESES.md) |
| Veri | [Kaynak ve pilot stratejisi](DATASET_STRATEGY.md), [özellikler](FEATURE_REGISTRY.md), [etiketler](LABELING_PROTOCOL.md), [zaman bütünlüğü](FORECAST_TIME_INTEGRITY.md) |
| Deney | [Eğitim planı](MODEL_TRAINING_PLAN.md), [yerel ve Colab](LOCAL_AND_COLAB_STRATEGY.md), [16 deney](EXPERIMENT_PROTOCOL.md), [metrikler](EVALUATION_METRICS.md), [kalibrasyon ve kaçınma](UNCERTAINTY_AND_CALIBRATION.md), [split](SPATIOTEMPORAL_VALIDATION.md) |
| Uygulama araştırması | [Replay](HISTORICAL_REPLAY_PROTOCOL.md), [prospective](PROSPECTIVE_VALIDATION.md), [zincirleme afetler](CASCADING_HAZARDS_RESEARCH.md), [yeniden üretim](REPRODUCIBILITY_STANDARD.md) |

Phase 0 belgeleri [hipotezler](HYPOTHESES.md), [deneyler](EXPERIMENTS.md), [baseline'lar](BASELINES.md) ve [aday kabul ölçütleri](ACCEPTANCE_METRICS.md) tarihsel temeldir. 1A-R hipotez numaraları ve EXP-001–016 kayıtları yeni deney yürütümünde kullanılır. [Bilimsel sınırlar](../SCIENTIFIC_BOUNDARIES.md)
