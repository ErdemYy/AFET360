# AFET360 Kuraklık Modülü — DROUGHT-1 Kontrollü Veri Edinim Planı (Öneri)

**Durum:** Kullanıcı açık onayı bekler (`NOT_STARTED`; DROUGHT-0'da yeni dış veri indirmesi = `0 B`).

## 1. Öncelikli ve Düşük Bütçeli DROUGHT-1 Kapsamı

1. **Türkiye Hidrografik Havza Geometrileri (~15–30 MiB):**
   - `HydroSHEDS HydroBASINS` (Seviye 4–6, Avrupa/Asya parçaları, Türkiye 25 havza filtresi, akademik/araştırma lisansı doğrulamalı).
2. **Arazi Örtüsü & Sulanan/Yağışa Bağlı Tarım Maskesi (~40–80 MiB):**
   - `Copernicus CLMS CORINE Land Cover 2018` (Türkiye altkümesi: sınıf `211` yağışa bağlı vs `212` sulanan tarım, orman, mera, sulak alan).
3. **ERA5-Land Aylık Ortalama Klimatoloji (1991–2025, `0,10°` Türkiye BBOX, ~120–250 MiB):**
   - Tek eşzamanlı CDS isteğiyle (`MAX_CONCURRENT_CDS_REQUESTS = 1`) aylık `tp`, `t2m`, `d2m`, `sp`, `u10`, `v10`, `ssrd`, `str`, `e`, `pev`, `swvl1..4`, `sro`, `ssro`, `sd` (SWE).
   - **Not:** Aylık ortalama ERA5-Land Türkiye altkümesi, günlük/saatlik indirmeye kıyasla ~%95 daha düşük transfer maliyetiyle SPI/SPEI/SSMI/SRI/SWE ulusal baseline temeli sağlar.
4. **MET-3 ERA5 Günlük Smoke 3/3 Kapanışı:**
   - Mevcut kuyruktaki `smoke_prcp_2024_07` (`8ce6edb5-0f06-4af1-8164-ba44f1913df4`) dosyasının resume edilmesi (`~28 KiB`).

## 2. Önerilen DROUGHT-1 Transfer ve Donanım Bütçesi

- **Önerilen Toplam Yeni Transfer Üst Sınırı:** `500 MiB` (ilk smoke kapısı `50 MiB`, atomik SHA-256 transfer defteri).
- **Donanım:** CPU-only, `<= 2` thread, Peak RSS `<= 2 GiB`.
- **Kapsam Dışı:** MODIS/SMAP/GRACE toplu indirme (DROUGHT-4/5/6'ya erteli), MGM/DSİ izinsiz çekim (yasak), model eğitimi (yasak).
