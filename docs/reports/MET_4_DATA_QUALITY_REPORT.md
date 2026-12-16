# AFET360 — MET-4 Veri Kalitesi ve Kapsam Raporu

**Tarih:** 2026-12-16  
**Veri Kaynağı:** 59 Türkiye NOAA GHCN-Daily istasyonu (`14` dar + `45` geniş CSV, `normalize_ghcn_auto_csv_with_accounting` ile tek tip QC).

## 1. Kalite ve Kapsam Özeti
- **İstasyon Uygunluğu:** `59` istasyonun tamamı tüm göstergelerde yeterli değildir (`TX90p`: `20/59`, `TN10p`: `24/59`, bileşik: `19/59`, WMO-ilhamlı sıcaklık normalleri: `9/177` seri, AFET360 konservatif: `0/177`).
- **Eksik Gün Yönetimi:** Eksik günlük kayıtlar hiçbir sıcak/soğuk epizodu devam ettirmez; epizot sınırına bitişik eksik gün varsa `continuity_unverified_by_missing_neighbor=true` olarak işaretlenir.
- **Gözlem Günü Belirsizliği:** GHCN-Daily kayıtlarında doğrulanmış UTC zaman damgası bulunmaz (`DAILY_LOCAL_NO_TIMESTAMP`); bileşik gündüz/gece eşleştirmesinde aynı takvim günü zorunlu tutulur ve `unmatched_tx_only_days` / `unmatched_tn_only_days` ayrı raporlanır.
- **ERA5 Edinim Ayrımı:** Ulusal 35 yıllık ERA5 edinimi `PARTIAL / PENDING_CDS_QUEUE` durumundadır; bu nedenle 10 km araştırma grid'ine sahte sıcaklık/don değeri atanmamıştır.
- **Offline vs Live DB Ayrımı:** Kalıcı yerel veritabanına yazma yapılmamıştır; `/api/v1/meteorology/temperature/*` uç noktaları boş DB'de dürüstçe `CONNECTED_EMPTY` ve `0` kayıt döndürür.
