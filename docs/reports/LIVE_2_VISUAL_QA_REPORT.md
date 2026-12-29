# AFET360 — LIVE-2 Görsel ve Responsive QA Raporu

**Tarih:** 29 Aralık 2026  
**Önizleme Ortamı:** `http://127.0.0.1:3184` (FastAPI `http://127.0.0.1:18084` + `afet360_research_postgis`)  
**Nihai Görsel Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** (Proje sahibi görsel incelemesi ve onayı beklenir)

---

## 1. Gerçek Uygulama Doğrulama Sonuçları

- **Ana Harita ve 7 Afet Modülü HTTP & Render:** `/`, `/earthquake`, `/meteorology`, `/tsunami/sea-level`, `/flood`, `/landslide`, `/drought`, `/avalanche` ve `/live` rotalarının tamamı **HTTP 200**, **0** `pageerror`.
- **Gerçek Canlı Veriler:**
  - USGS Depremler: `6` gerçek olay harita ve listede, olay ayrıntısı ve revizyon geçmişi açılır.
  - Open-Meteo 5 Pilot Nokta: `48` saatlik sıcaklık (`5,2–10,3 °C` İstanbul), yağış, nem, rüzgâr hızı ve yönü grafikleri + erişilebilir tablo karşılığı.
  - UNESCO IOC Deniz Seviyesi: `60` katalog istasyonu ile `1.425` gerçek ölçüm (`BODR: 711`, `SINO: 714`) ayrı rozetlerde; boşluk-duyarlı grafik.
  - Kaynak Sağlığı: `30/30` kaynak satırı dinamik UTC tazelik hesaplamasıyla görüntülendi.
- **Tema ve Dil:** Açık/koyu tema ve TR/EN dil geçişi paylaşılan `afet360-workspace-preferences-v1` anahtarıyla doğrulandı.
- **Görsel İnceleme ile Giderilen Kusurlar:**
  1. `translator` fonksiyonunun her render'da yenilenmesine bağlı etki döngüsü `useMemo` ile giderildi.
  2. `.live-center` kök kapsayıcısına `.eq` sınıfı eklenerek masaüstünde gizli olması gereken `.eq-skip` ve `.eq-rail-toggle` kuralları hizalandı.

## 2. Responsive Taşma Kontrolü (`scrollWidth - clientWidth`)

| Ekran Genişliği | Yatay Taşma (px) | Sonuç |
| :---: | :---: | :---: |
| `320 px` | `0 px` | **PASS** |
| `390 px` | `0 px` | **PASS** |
| `768 px` | `0 px` | **PASS** |
| `1024 px` | `0 px` | **PASS** |
| `1440 px` | `0 px` | **PASS** |

## 3. Alınan Gerçek Ekran Görüntüleri
- `live-overview-dark-1440.png` (Canlı İzleme Merkezi · Koyu · TR · 1440px)
- `live-earthquake-detail.png` (USGS Deprem Ayrıntı & Revizyon)
- `live-meteorology-48h.png` (Open-Meteo 5 Pilot Nokta 48 Saat Grafikleri)
- `live-sea-level-ioc.png` (UNESCO IOC Katalog vs Gerçek Ölçüm Grafiği)
- `live-source-health-30.png` (30 Kaynak Sağlığı & Tazelik Matrisi)
- `live-scheduler-runtime.png` (Zamanlayıcı Çalışma Zamanı & Edinim Geçmişi)
- `live-overview-light-en.png` (Açık Tema · EN)
- `live-mobile-390.png` (Mobil 390px)
- `main-map.png`, `earthquake.png`, `meteorology.png`, `tsunami-sea-level.png`
