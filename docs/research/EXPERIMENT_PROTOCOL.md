# Bilimsel deney protokolü

Ortak tanımlar her satır için geçerli. Aday snapshot `D0` Muğla VIIRS coverage/küme ve aynı an NWP. `D0R` aynı evrenin reanalysis şeridi. `D1` izinli dış bölge, `D2` prospective ledger, `D3` post-fire havza/yağış olay arşivi. Sürümler placeholder'dır. Gerçek URI/digest kabulde kilitlenir. Varsayılan hedef `Y24/Y48/Y72` kümülatif gözlenebilir yeni küme. Ortak split S, rolling-origin training, bağımsız calibration, kilitli ileri zaman ve ayrı spatial holdout. Olay/issue grubu ve purge 72 saat veya daha fazla. Plot ve metrik kapsamı [burada](EVALUATION_METRICS.md).

Seed adayları 41/43/47, önce ilk seed'i sabitle, stokastik modellerde üç tekrarlı özet. Parametre taraması yalnız training fold, başlangıç 12 deneme/model, bütçeyi rakipler arasında eşitle. Threshold/calibrator yalnız calibration. Bootstrapping ortak bağımsız bloklar ve çiftli tahminler üzerinde. Aşağıdaki kapılar adaydır. Config, split, feature/label/source/model SHA-256, süre, RSS ve çıktılar her deney için [manifestte](REPRODUCIBILITY_STANDARD.md).

| ID ve hipotez | Set, feature ve split | Baseline → aday, arama | Metrik ve istatistik | Kaynak ve aday kabul |
| --- | --- | --- | --- | --- |
| EXP-001 H2 | D0, seasonal ve FWI, S | Prevalans → climatology ve FWI, smoothing eğitimde | AP/Brier, blok CI | CPU 4 GiB, ortak destek ve state doğrulaması |
| EXP-002 H2 | D0 NWP, S | Logistic → RF, C/max depth/min leaf | AP/Brier paired | CPU 6 GiB, aday fark ve kalibrasyon |
| EXP-003 H2 | D0 + coğrafya, S | RF → XGBoost/LightGBM, 12 deneme eşit | AP/BSS ve peak RSS | CPU 6 GiB, artı değer ve bütçe |
| EXP-004 H1 | D0, NWP-only / +terrain/vegetation, S | En güçlü sınıf, eş bütçeli ablation | ΔAP/ΔBS paired CI | CPU 6 GiB, artı AP ve Brier korunur |
| EXP-005 H1/H2 | D0, mekânsal blok ve tampon | Aynı estimator, optimizasyon iç fold | Spatial gap ve bağımsız blok aralığı | CPU 6 GiB, blok ayrımı sıfır ihlal |
| EXP-006 H2 | D0, kilitli ileri zaman | Seasonal → seçili aday, tuning yok | Sezon AP/Brier/lead-time CI | CPU 6 GiB, zaman sızıntısı sıfır |
| EXP-007 H5 | D0/D0R ortak destek, ayrı fitted pipeline | Aynı model ailesi ve eş bütçe | İki taraflı paired ΔAP/Brier | CPU 6 GiB, gerçek arşiv kanıtı |
| EXP-008 H2/H3 | D0, bağımsız calibration | Ham → Platt/Isotonic, seçim calibr. | Brier/log loss/ECE, reliability | CPU 4 GiB, calibration dayanıklılığı |
| EXP-009 H3 | D0, observed ve sentetik feature mask, S | No-missing control → dropout ve imputation | AP/Brier ve alt grup coverage | CPU 4 GiB, sentetik stres ayrı etiketli |
| EXP-010 H3 | D0, OOD/uncertainty, S | No abstain ve matched random → selective | FAR/FPR ve risk–coverage, paired CI | CPU 6 GiB, coverage tabanı ve kaçırma toleransı |
| EXP-011 H2 | D0, aynı issue; 24/48/72 | Seasonal her ufuk → seçili model | AP/Brier/coverage ve horizon farkı | CPU 6 GiB, overlap işleme ve monotonluk |
| EXP-012 H5 | D0, as-of replay | Reanalysis kip → as-of kip, tuning yok | Lead, alarms, misses, lineage audit | CPU 4 GiB, sıfır geleceğe bakış |
| EXP-013 H4 | D1, dış blok/season, H4 split | Zero-shot, pooled, local, adaptation | Spatial gap ve noninferiority CI | CPU 6 GiB, dış etiket ve yeterli blok |
| EXP-014 H2 | D0 yeterli, zamansal patch, S | Klasik → TCN/GRU ve koşullu ConvLSTM | AP/Brier/latency ve seed aralığı | GPU yalnız yeterli veri ve lokal bütçe |
| EXP-015 H2/H3/H5 | D2, ileri dönem, kilitli run/feature | Donmuş baseline → donmuş model | Sezon metriği, time/cov audit | CPU 4 GiB inference, ledger bütünlüğü |
| EXP-016 H6 | D3, havza/yağış ve burn severity | Yağış/terrain → post-fire ablation | Grup CI, olay türü AP/Brier veya RMSE | CPU 6 GiB, gözlem ve transfer yeterli |

Başarı eşikleri model sonuçlarından önce onaylanır. H1–H6, label coverage ve veri gate'i karşılanmazsa çalışma iptal veya INSUFFICIENT_DATA, sentetik koşu yalnız pipeline doğrulaması. [Hipotezler](RESEARCH_HYPOTHESES.md)
