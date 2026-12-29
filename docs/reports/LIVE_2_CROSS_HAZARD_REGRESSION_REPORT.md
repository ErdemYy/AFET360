# AFET360 — LIVE-2 Çoklu Afet Regresyon Raporu

**Tarih:** 29 Aralık 2026  
**Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`**

---

## 1. Korunan 68 Mevcut Afet Ekranı ve Ana Harita

| Modül | Korunan Ekranlar | LIVE-2 Entegrasyonu | Canlı HTTP / Render |
| --- | --- | --- | :---: |
| Ana Harita (`/`) | Harita, 81 il, Muğla pilotu, 3B arazi, Afetler diyaloğu (7 bağlantı) | Üst eylem çubuğuna kompakt `/live` düğmesi | **200 · 0 hata** |
| Deprem (`/earthquake/*`) | 7 ekran (Genel Bakış, Atlas, Sismisite, Kümeleme, Artçı, Yer Hareketi, Kaynaklar) | Global `/live` bağlantısı + `EarthquakeLiveSection` | **200 · 0 hata** |
| Sel (`/flood/*`) | 6 ekran | Global `/live` bağlantısı + `HazardLiveReadinessBanner("flood")` | **200 · 0 hata** |
| Heyelan (`/landslide/*`) | 7 ekran | Global `/live` bağlantısı + `HazardLiveReadinessBanner("landslide")` | **200 · 0 hata** |
| Meteoroloji (`/meteorology/*`) | 12 ekran | Global `/live` bağlantısı + `MeteorologyLiveForecastSection` (`overview`, `forecasts`) | **200 · 0 hata** |
| Kuraklık (`/drought/*`) | 12 ekran | Global `/live` bağlantısı + `HazardLiveReadinessBanner("drought")` | **200 · 0 hata** |
| Çığ (`/avalanche/*`) | 12 ekran | Global `/live` bağlantısı + `HazardLiveReadinessBanner("avalanche")` | **200 · 0 hata** |
| Tsunami (`/tsunami/*`) | 12 ekran | Global `/live` bağlantısı + `TsunamiLiveSeaLevelSection` (`overview`, `sea-level`) | **200 · 0 hata** |
| Canlı İzleme (`/live`) | Yeni ortak kontrol merkezi (6 görünüm) | 14/14 LIVE API BFF bağlantısı | **200 · 0 hata** |

## 2. Wildfire İzolasyon Kanıtı
- `git status` / `git diff` üzerinde Wildfire PR #69, Kaggle notebook'ları, Google Drive production arşivi, SHA-256 audit checkpoint ve lease kayıtlarına **0** müdahale doğrulanmıştır.
- `/live` üzerinde NASA FIRMS kaynağı `AUTH_REQUIRED` / `firms_map_key_requires_user_approval=true` olarak fail-closed sunulur; canlı yangın haritası veya modeli üretilmez.

## 3. Test Özeti
- **TypeScript (`tsc --noEmit`):** PASS (`0` hata)
- **ESLint (`eslint .`):** PASS (`0` hata, `0` uyarı)
- **Vitest (`pnpm test`):** **17/17 dosya, 75/75 test PASS** (`70` mevcut + `5` yeni `lib/live.test.ts`)
- **Next.js Production Build (`next build`):** PASS (`76/76` statik sayfa + `/live` + `/api/live/[...path]`)
- **Backend LIVE Pytest (`tests/integration/test_live1_continuous_acquisition.py`):** **11/11 PASS**, `ruff = 0`, `mypy = 0`
- **Canlı Uygulama Playwright Görsel & Fonksiyonel QA (`http://127.0.0.1:3184`):** 9/9 rota HTTP 200, `0` pageerror, `320/390/768/1024/1440 px` `0 px` taşma.
- **Standart İzole Kalite Kapısı Playwright (`e2e/*.spec.ts`):** Yerel izole kalite kapısı yerine exact-head GitHub Full CI üzerinde çalıştırılır; çalıştırılmayan testler PASS sayılmaz.
