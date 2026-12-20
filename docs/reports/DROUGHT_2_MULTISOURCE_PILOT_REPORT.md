# DROUGHT-2 — CHIRPS / GPCC Kontrollü Pilot ve Çok Kaynaklı Karşılaştırma Raporu

Durum: **`NOT_ACQUIRED`** (iki kaynak da erişilemedi). Bütçeyi doldurmak için gereksiz veri indirilmedi.

## Ayrı DROUGHT-2 defteri
Üst sınır `157.286.400 B` (150 MiB), smoke kapısı `20 MiB`. Gerçek transfer: **`0 B`**. DROUGHT-1 (500 MiB) ve MET-3 (1,25 GiB) defterleri değişmedi.

| Kaynak | Deneme | Sonuç |
| --- | --- | --- |
| GPCC v2022 (OPeNDAP `.das` metadata) | TLS açık, ≤ 1 MiB | `HTTP 404` → `NOT_ACQUIRED` |
| CHIRPS v2.0 aylık (ERDDAP alt küme) | TLS açık, ≤ 20 MiB | bağlantı zaman aşımı → `NOT_ACQUIRED` |

Kullanılan uç noktalar betikte aday olarak yazılmıştır; bunların güncel ve yetkili adresler olduğu **doğrulanmamıştır**. Resmî ürün sayfaları üzerinden uç nokta/sürüm/lisans doğrulaması DROUGHT-3 öncesi gerekir.

## Karşılaştırma
ERA5-Land ↔ CHIRPS ↔ GPCC ↔ GHCN çok kaynaklı yanlılık/MAE/RMSE/korelasyon sonuçları üretilmedi (`NOT_ACQUIRED`). Metrik fonksiyonu (`compute_comparison_metrics`: bias, MAE, RMSE, Pearson, Spearman, kuru ay uyuşmazlığı, ≥12 ortak ay şartı) hazırdır fakat gerçek veriyle çalıştırılmadı.

## Önemli ilkeler (gelecek çalıştırma için)
- CHIRPS sürümleri tek seriye karıştırılmaz; GPCC v2022'nin 2020 sonrasını kapsadığı varsayılmaz (2021–2025 için ayrı izleme ürünü gerekir).
- CHIRPS, GPCC ve GHCN istasyon girdileri örtüşebilir; hiçbiri tam bağımsız doğru kabul edilmez.
- Her ürünün kendi baseline ve fit parametresi olur; Gamma parametresi ürünler arasında taşınmaz.
- Resmî 25 SYGM havza geometrisi yoktur; pilot bağlamları HydroBASINS EU L6 araştırma alt havzalarıdır.

Sonuç: ERA5-Land SPI sonuçları (özellikle 2023) bağımsız doğrulama yoktur. Bu en önemli açık bilimsel engeldir.
