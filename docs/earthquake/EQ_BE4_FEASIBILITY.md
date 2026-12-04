# AFET360 — EQ-BE4 Fizibilite ve Kapsam Önerisi

- **Durum:** **`NOT_STARTED`** (Kullanıcı açık başlangıç onayı olmadan başlatılmaz)
- **Ön Koşul:** EQ-BE3 incelemesi ve canlı yerel Docker/PostGIS restart + Edge doğrulamasının tamamlanması.

## 1. Önerilen EQ-BE4 Kapsamı (P2 İleri Ürün & Araştırma Yetenekleri)

1. **`SA[1.00s]` Izgara Harita Tamamlama & Karo Sunumu:** ETH Zürich `/v1/maps/area` zaman aşımı nedeniyle `BLOCKED` kalan `SA[1.00s]` `475`/`2475` yıl haritalarının küçük 1°×1° alt-karolarla veya resmî EFEHR toplu ızgara dosyası üzerinden tamamlanması ve MapLibre için sınırlı salt-okunur PNG/COG karo (`tiles/{raster_id}/{z}/{x}/{y}.png`) sunumu.
2. **Atlas Yoğunluk & Vector Tile Fizibilitesi:** Büyük katalog (`48.934+` olay) yakınlaştırma düzeyine bağlı yoğunluk/kümeleme ve vector tile değerlendirmesi (katalog yoğunluğu fiziksel tehlikeden ayrı tutulur).
3. **STAI, Belirsizlik ve Ayrıştırma Uzantıları:** Artçı diziler için ortak parametre belirsizliği, duyarlılık analizleri ve Ege-dışı kapsam sınırları.
4. **Bilimsel Sınırlar:** `research_only=true`, `official_warning=false`, `as_of_eligible=false` korunur; otomatik harici toplama kapalı (`DISABLED`) kalır.
