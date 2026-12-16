# AFET360 — MET-6 Şiddetli Konvektif Fırtına, Hortum, Dolu ve Yıldırım Araştırma Planı

**Durum:** Hazırlık planı (kullanıcı açık onayı olmadan MET-6 uygulamasına geçilmez).

## 1. Aday Atmosferik Ortam Göstergeleri
- **Termodinamik:** `CAPE` (Convective Available Potential Energy), `CIN` (Convective Inhibition), donma seviyesi yüksekliği (`0 °C` izoterm yüksekliği / freezing-level height).
- **Dinamik / Rüzgâr Kırılması:** Derin katman rüzgâr kırılması (`0–6 km` veya `500–1000 hPa` shear), alt katman rüzgâr kırılması (`0–1 km` shear), fırtına-göreli helisite (`SRH`, basınç seviyesi verisi mevcutsa) ve konvektif yağış (`cp`).
- **Gözlem Kanıtı:** Yıldırım tespiti (açık/izinli uydu veya küresel ağ erişimi araştırılacak), radar yansıtabilirliği (MGM erişim engeli korunur) ve uydu konveksiyon bulut tepe sıcaklığı (EUMETSAT/MSG izinli kapsamı araştırılacak).

## 2. Korunacak Bilimsel ve Lisans Sınırları
- **ESWD, MGM radar/yıldırım ve akademik katalog erişim engelleri bypass edilmeyecektir.**
- **Yüksek `CAPE` ve `shear` değeri doğrulanmış hortum, dolu veya fırtına olayı değildir**; yalnızca konvektif ortam uygunluğunu (environmental favorability) gösterir.
- MET-2'deki tarihsel olay envanteri kısıtları (`negative_label_count=0`, `MODEL_NOT_TRAINED`) aynen korunacaktır.

## 3. Küçük İzinli Pilot & Bütçe Önerisi
- Yalnızca seçili `2023–2024` yüksek etkili konvektif günler (3–5 vaka günü) için ERA5 tek-seviye (`cape`, `cin`, `cp`) + seçili basınç seviyeleri (`500/850/1000 hPa` `u`, `v`, `t`, `z`) küçük pilotu: tahmini **`<= 50 MiB`** ayrı bütçe teklifi (kullanıcı onayı bekler).
