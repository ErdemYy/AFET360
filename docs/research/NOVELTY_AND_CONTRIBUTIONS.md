# Özgünlük ve katkı adayları

Sınıflar kanıt düzeyidir. ESTABLISHED_METHOD yöntem literatürde mevcut, ENGINEERING_CONTRIBUTION AFET360'a uygulanacak izlenebilir sistem tasarımı, RESEARCH_HYPOTHESIS yanlışlanabilir iddia, POTENTIAL_NOVELTY inceleme kapsamındaki özgün deney bileşimi. VALIDATED_CONTRIBUTION ancak ön kayıtlı deney, tekrarlanabilir sonuç ve ölçülmüş sınırlamalar sonrası. Bu çalışma hiçbir adayı bu son sınıfta göstermiyor.

| Aday | Sınıf ve literatür karşılaştırması | Kanıt ve karar |
| --- | --- | --- |
| Forecast-Time Integrity Engine | ESTABLISHED_METHOD as-of join, ENGINEERING_CONTRIBUTION proof-aware bitemporal veri ve audit zarfı | EXP-007/012'de kaynak revizyonu tekilleştirme ve sıfır sızıntı, reanalysis/forecast farkı. [Protokol](FORECAST_TIME_INTEGRITY.md) |
| Adaptive Risk Intelligence | RESEARCH_HYPOTHESIS, ortak/yerel RF fikri Gelabert'te incelenmiş | H4 optimize edilmemiş dış bölge, tutulmuş test, pooled/local/zero-shot/adaptation kıyası. |
| Uncertainty-Aware Forecasting | ESTABLISHED_METHOD kalibrasyon/kaçınma, POTENTIAL_NOVELTY Muğla VIIRS coverage-etiket ve sabit hedefte risk–coverage | H3 FAR, klas bazında coverage, misses ve coverage tabanı. [Plan](UNCERTAINTY_AND_CALIBRATION.md) |
| Multi-Source Evidence Engine | ENGINEERING_CONTRIBUTION, EO füzyonu ve quality mask yerleşik | H1 ek kanıt, test ROI aynı, kalite skorunu olasılık gibi kullanma. |
| Cascading Hazard Intelligence | RESEARCH_HYPOTHESIS ve koşullu ENGINEERING_CONTRIBUTION | H6 hidroloji ve olay sonrası doğrulama, senaryo sınırları. |
| Historical Replay Studio | ENGINEERING_CONTRIBUTION, replay kipi ve kanıt ID bağlantısı | E012/E015 tarihsel arşiv ile immutable prospective ledger ayrı. [Protokol](HISTORICAL_REPLAY_PROTOCOL.md) |
| Scientific Model Laboratory | ENGINEERING_CONTRIBUTION, model/dataset card ve experiment tracking yerleşik | Manifest ile yeniden üretim, ablation/split/kalibrasyon ekranı ancak ilgili fazda. |

## En güçlü üç fırsat

1. **Kanıtlı forecast-time replay.** Aynı Muğla grid/issue/target setinde doğru koşu arşiviyle retrospektif reanalysis farkını ölç. Revizyon testinde herhangi bir gelecek girdisi gelirse katkı iddiası reddedilir. İlk gerçek tahminleri bağımsız ledger ile değerlendir. ENGINEERING_CONTRIBUTION + H5.
2. **Gözlem fırsatı ve seçici tahmini birlikte ölçmek.** Bulut ve swath kapsamı karşısında unknown, observed negative ve positive ayrımı. Farkı standart kalibrasyon ve eş coverage no-skill kıyasıyla test et. Alarm azalırken tam evren recall gerilerse sonucu birlikte raporla. POTENTIAL_NOVELTY + H3.
3. **Yerel çok kaynaklı ablation ve ileriye dönük test.** 24/48/72 saat için meteoroloji-only, FWI ve önceden erişilebilir terrain/vegetation karşılaştırması. Daha iyi AP tek başına yeterli değil; Brier, belirsizlik ve replay/prospective farkı da gerekir. H1/H2 RESEARCH_HYPOTHESIS, bölgesel genelleme ayrı H4.

[Kanıt boşlukları](RESEARCH_GAPS.md) · [Hipotezler](RESEARCH_HYPOTHESES.md)
