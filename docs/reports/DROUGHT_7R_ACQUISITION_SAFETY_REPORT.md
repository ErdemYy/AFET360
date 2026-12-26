# AFET360 — DROUGHT-7R CDS Günlük Edinim Güvenliği Raporu

- **Atomik Kilit:** `O_CREAT | O_EXCL` uygulanmıştır; mevcut aktif kilit dosyası koşulsuz silinmez (`ActiveCDSLockError`).
- **Disk ve Bütçe Ön Kontrolü:** En az `3 GiB` boş disk ve `<= 20 MiB` DR7R bütçe kapısı zorunludur.
- **Sağlayıcı Kuyruk Durumu:** `PENDING_PROVIDER_QUEUE` (`measured_wire_bytes_total = 0 B`). Yerel işlem iptali sağlayıcı tarafı iptalini kanıtlamaz (`local_cancel_does_not_prove_provider_cancel=true`).
- **NetCDF ve Kök Bölgesi Sırası:** Decoded UTC tarih monotonluğu, lat/lon parity, CF scale/offset/fill, SHA-256 ve hücre içi derinlik ağırlıklı kök bölgesi (`0.07*s1 + 0.21*s2 + 0.72*s3`) mekânsal ortalamadan önce uygulanır.
