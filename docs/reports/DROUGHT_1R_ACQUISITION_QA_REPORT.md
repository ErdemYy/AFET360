# DROUGHT-1R — Edinim, Kilit, Bütçe ve Arşiv Güvenliği QA Raporu

- **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`
- **Branch / PR:** `antigravity/drought-dr1-national-data-infrastructure` (PR #32)
- **DROUGHT-1R Yeni Transfer:** `0 B` (mevcut 5 Grup A arşivi yeniden indirilmedi)

## 1. Sertleştirilen `acquisition.py` ve `drought_dr1_acquisition.py` Kontrolleri

1. **Tek Aktif İstek Kilidi (`acquire_single_request_lock` / `release_single_request_lock`):** Eşzamanlı birden fazla CDS isteğinin başlatılmasını dosya tabanlı kilit ile engeller.
2. **İstek Kimliği ve Tekrar Önleme:** `provider_request_id` manifestte kalıcı olarak saklanır; restart sonrası tamamlanmış veya aktif istekler yinelenmez.
3. **Disk Alanı ve Ön Bütçe Koruması:** `check_disk_space_available()` (`DROUGHT1_MIN_FREE_DISK_BYTES = 512 MiB`) ve `pre-flight` bütçe denetimi ile yetersiz disk veya bütçe aşımında işlem başlatılmaz.
4. **Başarısız / Yeniden Deneme Bayt Muhasebesi:** `Drought1TransferLedger` içinde `actual_transferred_bytes` yanında `failed_retry_bytes` ve `retry_count` ayrı izlenir; başarısız transfer silinse dahi harcanan ağ baytı muhasebeleştirilir.
5. **Arşiv Bombası Koruması (`safe_extract_zip`):** Path traversal, symlink, mutlak yol, toplam sıkıştırılmamış bayt sınırı (`DROUGHT1_MAX_ZIP_EXTRACT_BYTES`) ve maksimum dosya sayısı sınırı (`DROUGHT1_MAX_ZIP_FILE_COUNT = 512`) zorunludur.

## 2. Sağlayıcı Stream Limiti Sınırlaması (Şeffaf Teknik Not)

- `cdsapi.Client.retrieve()` arayüzü indirme akışı ortasında bayt sayıp bağlantıyı kesen bir Python streaming callback sunmamaktadır.
- Bu sınırlama gizlenmemiştir: küçük ve ön-boyutu doğrulanmış yıllık blok paketleri, indirme öncesi `remaining_budget_bytes` kapısı, indirme sonrası gerçek bayt doğrulaması ve bütçe aşımında `quarantine_file()` + `FAILED_QC` karantinası ile fail-closed koruma sağlanmaktadır.

## 3. MET-3 ve ERA5-Land Kapsam Korunumu

- **MET-3 Günlük ERA5:** Smoke `3/3 VERIFIED_COMPLETE`; ulusal üretim `0/105` olarak korunmuştur.
- **ERA5-Land Grup B/C/D:** Bu aşamada başlatılmamıştır (DROUGHT-3 ve sonraki fazlara bırakılmıştır).
- **Yeni dış transfer:** DROUGHT-1R yeniden doğrulaması sırasında `0 B` harcanmıştır.
