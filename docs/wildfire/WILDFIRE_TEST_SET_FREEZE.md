# AFET360 — WF-4D-PREP Held-Out Test Set Freeze Protokolü

## 1. Amaç: Sessiz Yeniden Ayarlama (Test-Set Peeking) Koruması

Nihai `HELD_OUT_TEST` bölümü üzerinde hiperparametre, kalibratör veya karar eşiği seçimi yapılması bilimsel geçerliliği bozar. `TestFreezeManifest` (`evaluation_contracts.py`) ve `TestFreezeRegistry` (`uncertainty.py`) bu ihlali teknik olarak engelleyen değiştirilemez (immutable) parmak izi mekanizmasıdır.

## 2. Dondurulan Parametre Parmak İzi (`fingerprint()`)

Her `TestFreezeManifest` kaydı şu 10 bileşenin SHA-256 özetini dondurur:

1. `dataset_checksum`
2. `model_artifact_checksum`
3. `preprocessor_checksum`
4. `calibrator_checksum`
5. `threshold_policy_checksum`
6. `evaluation_protocol_version`
7. `sample_identity_checksum`
8. `experiment_class`
9. `horizon` (`24h`, `48h`, `72h`)
10. `data_origin` (`SYNTHETIC` / gerçek fazda `OBSERVED` vb.)

## 3. Zorunlu Korumalar

- **Sessiz mutasyon engeli:** Aynı `(experiment_revision, horizon, model_key)` altında `HELD_OUT_TEST` erişildikten sonra kalibratör, eşik, model veya veri özeti değiştirilerek yeniden kayıt yapılmaya çalışıldığında `TestFreezeViolationError` fırlatılır.
- **Açık sürüm artışı (sentetik):** Sentetik hazırlık deneylerinde yeni bir deney revizyonu (`experiment_revision + 1`) açıkça kaydedilerek önceki erişim izi (`prior_access_audit`) silinmeden yeni koşu yapılabilir.
- **Tek kullanımlık gerçek test kilidi:** `data_origin != DataOrigin.SYNTHETIC` olan gerçek test seti manifestinde ikinci `record_test_access` çağrısı **`TestFreezeViolationError` ile kesin olarak engellenir**.

## 3.1 Kalıcı Atomik Defter (`ledger_path`), Süreç Yeniden Başlatma ve Eşzamanlılık Koruması

WF-4D-PREP final kapanış denetiminde `TestFreezeRegistry` yalnızca bellek içi (in-memory) olmaktan çıkarılarak kalıcı atomik JSON defter (`ledger_path`) desteğiyle sertleştirilmiştir:

- **Süreç yeniden başlatma / CLI tekrar çalıştırma koruması:** Her kayıt, `begin_test_evaluation` ve `record_test_access` çağrısı geçici dosya + `fsync` + `os.replace` atomik yazımıyla diske kaydedilir; yeni bir Python süreci aynı defteri yükler.
- **Snapshot tabanlı kilit (`dataset_checksum:sample_identity_checksum:horizon`):** Gerçek (`data_origin != SYNTHETIC`) bir test snapshot'ı bir kez tüketildiğinde `consumed_real_snapshots` tablosuna işlenir. Yeni bir süreçte `experiment_id`, `experiment_revision` veya `model_key` değiştirilse bile aynı gerçek test snapshot'ının yeniden değerlendirilmesi `TestFreezeViolationError` ile engellenir.
- **Eşzamanlı değerlendirme kilidi:** Atomik `O_CREAT | O_EXCL` kilit dosyası (`*.lock`) aynı deftere eşzamanlı erişimi reddeder.
- **Kesintili değerlendirme (interrupted evaluation) tespiti:** `begin_test_evaluation` sonrası `record_test_access` tamamlanmadan kesilen koşu `in_progress` kaydında kalır ve sonraki başlatmada açık denetim yapılmadan yeniden çalıştırılmaz.

## 4. Sentetik Doğrulama Kanıtı

- 15/15 sentetik değerlendirme paketinde benzersiz `test_freeze_fingerprint` üretilmiş ve SHA-256 doğrulaması geçmiştir.
- `test_test_set_freeze_blocks_silent_mutation_and_real_reuse` ve `test_persistent_test_freeze_ledger_survives_restart_changed_experiment_concurrency_and_interruption` testleri bellek içi, gerçek alt-süreç yeniden başlatma, değişen `experiment_id`/`revision`, eşzamanlı kilit ve kesintili koşu senaryolarının tamamını yalnızca geçici dizin (`tmp_path`) üzerinde doğrulamıştır.
