# AFET360 — MET-8 Kontrollü NWP Veri Edinimi İşletim Kılavuzu (Runbook)

**Tarih:** 2026-12-16 | **Üst Sınır:** `50 MiB` (`MET8_MAX_TRANSFER_BYTES`, MET-3 ERA5 defterinden tamamen ayrı)

1. **TLS ve Byte-Range Güvenliği:** Tüm istekler `httpx.Client(verify=True)` ile yapılır; TLS doğrulaması asla kapatılmaz. `.idx` dosyasından mesaj başlangıç/bitiş baytları çıkarılır, `Range: bytes=start-end` gönderilir ve `HTTP 206 Partial Content` + `Content-Range` zorunlu doğrulanır (sunucu `200` dönerse indirme derhâl iptal edilir).
2. **Akan Hash ve Devam Edilebilirlik (Resume):** İndirme sırasında akan SHA-256 hesaplanır, dosya `.tmp` üzerinden atomik olarak kaydedilir; beklenen boyutta mevcut dosya yeniden indirilmez.
3. **Decode ve Yerel Saklama:** GRIB2 mesajları GDAL `3.12.2` / `rasterio 1.5.2` ile Türkiye BBOX (`25.6–44.8E, 35.8–42.1N`) üzerinde kırpılır (byte-range küresel mesaj seçer, sunucu taraflı coğrafi alt-küme değildir!). Ham dosyalar yalnızca `.local/research/meteorology/met8/` (Git dışı) altında tutulur.
4. **Sınırlar:** Sürekli arka plan scheduler/worker edinimi başlatılmaz; ücretli veri satın alınmaz; yeni kimlik bilgisi oluşturulmaz.
