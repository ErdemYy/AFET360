# AFET360 — Bulut Çıktılarının Yerel Bilimsel Arşive Güvenli İçe Aktarımı (Local Import)

## 1. Güvenli İçe Aktarım Akışı (`import_bundle_to_archive`)

Bulutta üretilip indirilen ZIP paketi yerel Windows AFET360 arşivine doğrudan kopyalanmaz; aşağıdaki 10 adımlı doğrulama akışından geçer:

1. **Dry-Run İnceleme (`inspect-import` / `dry_run=True` varsayılan):** Diskte hiçbir değişiklik yapmadan tüm güvenlik, şema ve çakışma kontrollerini çalıştırır (`DRY_RUN_VALID`).
2. **11 Tehditlik ZIP Güvenlik Taraması:** Path traversal, symlink, zip bomb, yasak uzantı, tekrarlı üye, SHA-256 uyuşmazlığı, secret sızıntısı (`SECURITY_REJECTED`).
3. **Şema ve Paket Kimliği Doğrulaması:** `CloudBundleManifest`, `pkg-01..pkg-31` ve `source_revisions`.
4. **Mevcut Yerel Checkpoint Karşılaştırması:** Halihazırda `COMPLETED` olan yerel öğeler asla üzerine yazılmaz.
5. **Mükerrer Koruma & Idempotency:** Aynı paket ikinci kez içe aktarılırsa hiçbir dosya değiştirilmeden `IDEMPOTENT_NOOP` döner.
6. **Kaynak Revizyon Çakışma Tespiti (`CONFLICT_BLOCKED`):** Aynı granül için farklı `source_revision` veya farklı `output_checksum` gelirse sistem sessizce yeni değeri seçmez; içe aktarımı bloke eder ve çakışan öğeleri raporlar.
7. **Atomik Yazım (`atomic_write_bytes`):** Her işlenmiş dosya, kaynak manifesti ve checkpoint güncellemesi geçici dosya + `fsync` + `os.replace` ile yazılır.
8. **İçe Aktarım Makbuzu (`import_receipts/`):** `bundle_id`, `manifest_sha256`, aktarılan/atlanan sayılar kaydedilir.
9. **Gerçek Arşiv Koruması:** `WF-4A-CLOUD-PREP` aşamasında gerçek `.local/research/wildfire` dizinine yazma varsayılan olarak `allow_real_archive=False` ile engellenir (`PermissionError`).
10. **Bilimsel Sınır:** İçe aktarılan coverage özetleri negatif eğitim etiketi üretmez (`negative_label_generation_blocked=True`).
