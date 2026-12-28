# AFET360 — Çapraz Afet Salt Okunur Handoff Sözleşmeleri (`TSUNAMI_CROSS_HAZARD_HANDOFF.md`)

Diğer afet modüllerinin çalışma zamanı davranışında **0 değişiklik** yapılmıştır:

1. **Earthquake → Tsunami (Salt Okunur):** USGS ComCat M>=6 kataloğu ve moment tensörü şemaları paylaşılır; deprem büyüklüğü tek başına tsunami kanıtı değildir (`magnitude_only_tsunami_probability_prohibited=true`).
2. **Landslide → Tsunami (Salt Okunur):** Denizaltı heyelanı kaynak sınıfı ve açık jeoteknik veri eksikliği (`tsunami_nonseismic_source_gaps`) paylaşılır.
3. **Flood → Tsunami (Salt Okunur):** 81 il `geoBoundaries ADM1 TUR` sınırı salt okunur yeniden kullanılmıştır; statik kıyı taşkını ile geçici hidrodinamik tsunami kesin ayrılır.
4. **Meteorology → Tsunami (Salt Okunur):** Meteotsunami atmosferik basınç/rüzgâr zorlama sınıfı sismik tsunamiden kesin ayrılır.
5. **Avalanche → Tsunami (Salt Okunur):** Ulusal `WorldPop 2020 UN-adjusted Constrained` rasterı (`0 B`) ve yerel Copernicus DEM GLO-30 paftaları (`0 B`) SHA-256 doğrulamasıyla salt okunur yeniden kullanılmıştır.
