# AFET360 — ERA5 Ulusal Rüzgâr & Hamle Edinim Planı (Teklif — Henüz Başlatılmadı)

**Durum:** Planlama ve bütçe teklifi (**bu görevde yeni ERA5 rüzgâr verisi indirilmemiştir; mevcut MET-3 çekirdek manifesti genişletilmemiştir**).

## 1. Mevcut Çekirdek Manifest Ayrımı
- Mevcut 105 paketlik MET-3 çekirdek manifesti yalnızca `2m_temperature` (`daily_maximum`, `daily_minimum`) ve `total_precipitation` (`daily_sum`) içerir.
- **Kritik Bilimsel Kural:** Günlük ortalama `10m_u_component_of_wind` ve `10m_v_component_of_wind` bileşenlerinden günlük maksimum rüzgâr hızı **ASLA türetilmez** (vektör ortalaması şiddetli kısa süreli fırtınaları sönümler).

## 2. Aday ERA5 Rüzgâr Ürünleri ve Kaynak Teklifi
- **Veri Seti:** `derived-era5-single-levels-daily-statistics` (`daily_maximum` için `10m_wind_gust_since_previous_post_processing` / `10m_u/v` saatlik destek kontrolü) veya seçili fırtına günleri için `reanalysis-era5-single-levels` (saatlik `10m_u_component_of_wind`, `10m_v_component_of_wind`, `10m_wind_gust_since_previous_post_processing`).
- **Mekânsal Kapsam:** Türkiye `0,25°` bbox `(42.25, 25.5, 35.75, 45.0)` (`27×79 = 2.133` hücre / `1.467` kesişen hücre).
- **Zamansal Kapsam:** Öncelikli Faz 1: `2021–2025` (5 yıl, değerlendirme dönemi) -> `5` yıllık paket × `1` günlük maks hamle değişkeni = `5` istek (`~12–20 MiB`). Tam 35 yıl (`1991–2025`) günlük maks hamle = `35` yıllık paket (`~90–140 MiB`).
- **Önerilen Ayrı Bütçe:** `250 MiB` (günlük maks hamle 35 yıl) veya `500 MiB` (seçili saatlik fırtına vaka çalışmaları dahil) — kullanıcıdan ayrı açık onay alınmadan başlatılmayacaktır.
- **Kuyruk Politikası:** Mevcut tek eşzamanlı CDS isteği + 3/3 MET-3 smoke kapısı sonrası yürütülür.
