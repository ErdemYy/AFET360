# AFET360 — LIVE-2 Frontend Entegrasyon Raporu

**Tarih:** 29 Aralık 2026  
**Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`**

---

## 1. Eklenen ve Güncellenen Frontend Dosyaları

### Yeni Dosyalar (Canlı Veri BFF, İstemci ve `/live` Kontrol Merkezi)
- `apps/web/app/api/live/[...path]/route.ts`: Yalnız 14 salt okunur `/api/v1/live/*` GET yolunu kabul eden same-origin Next.js BFF proxy'si; sorgu parametresi izin listesi (`422`), bilinmeyen rota (`404`), özel alan temizliği (`raw_payload`, `file_path`, `token`, `secret` vb.), `2,25 MB` boyut sınırı, `9 sn` zaman aşımı ve gerçek `503` iletimi.
- `apps/web/lib/live.ts`: 14 endpoint için TypeScript sözleşmeleri, in-flight tekilleştirme, TTL önbellekleme, `AbortController` iptali, min/max korumalı `downsampleMinMax` zaman serisi örneklemesi ve TR/EN bilimsel/teknik durum etiketleyicileri.
- `apps/web/lib/live.test.ts`: İstemci yardımcıları, min/max koruma ve BFF allowlist/redaction Vitest birim testleri (`5/5 PASS`).
- `apps/web/app/live/{page.tsx,live-workspace.tsx,live-map.tsx,live-charts.tsx,hazard-live-strip.tsx,live.css}`: `/live` Canlı İzleme Merkezi (6 sekme), Türkiye merkezli MapLibre haritası, boşluk-duyarlı ve tablo karşılıklı SVG zaman serisi grafikleri, görünürlük-duyarlı kontrollü polling (`document.visibilityState === "visible"`) ve 7 afet modülü için gömülü bileşenler.
- `apps/web/e2e/live.spec.ts`: `/live` Playwright E2E doğrulaması (6 sekme, TR/EN, açık/koyu tema, `320/390/768/1024/1440 px` taşma kontrolü, `404`/`422`/`503` sözleşmeleri).

### Minimal Mevcut Modül Entegrasyonları (68 Onaylı Ekranın Tasarımı Korundu)
- `apps/web/app/workspace/workspace.tsx`: Üst eylem çubuğuna kompakt `/live` erişim düğmesi eklendi (ana navigasyondaki 7 öğe ve Afetler diyaloğundaki 7 bağlantı birebir korundu).
- `apps/web/app/earthquake/{research-nav.tsx,workspace.tsx}`: Global üst çubuğa `/live` bağlantısı ve ana görünüm altına `EarthquakeLiveSection` eklendi.
- `apps/web/app/meteorology/workspace.tsx`: Global üst çubuğa `/live` bağlantısı ve `overview`/`forecasts` ekranlarına `MeteorologyLiveForecastSection` eklendi.
- `apps/web/app/tsunami/workspace.tsx`: Global üst çubuğa `/live` bağlantısı ve `overview`/`sea-level` ekranlarına `TsunamiLiveSeaLevelSection` eklendi.
- `apps/web/app/{flood/ui.tsx,flood/overview.tsx,landslide/ui.tsx,landslide/overview.tsx,drought/workspace.tsx,avalanche/workspace.tsx}`: Global üst çubuğa `/live` bağlantısı ve genel bakış ekranlarına `HazardLiveReadinessBanner` eklendi.

## 2. Performans ve İstemci Güvenlik Kontrolleri
- Frontend hiçbir dış veri sağlayıcısına doğrudan bağlanmaz; tüm canlı çağrılar same-origin `/api/live/*` üzerinden gider.
- Frontend istekleri arka planda veri edinim işi tetiklemez (tümü `GET` salt okunur).
- Otomatik yenileme varsayılan kapalıdır; açıldığında yalnızca sekme görünürken (`60 sn` aralıkla) çalışır.
- Büyük zaman serilerinde (örn. `714` IOC ölçümü) `downsampleMinMax` ile gerçek minimum ve maksimum değerler korunur; her grafikte erişilebilir tablo karşılığı sunulur.
