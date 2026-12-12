# AFET360 — Phase FL-0 Temel Teslim Raporu (Türkiye Ulusal Sel ve Taşkın Modülü)

**Tarih:** 12 Aralık 2026  
**Ajan:** Google Antigravity  
**Faz Durumu:** **`READY_FOR_REVIEW`** *(Kullanıcı kabulü olmadan `ACCEPTED/CLOSED` yapılmaz; FL-1 başlatılmaz)*  
**İzole Worktree:** `C:\Users\Erdem\Documents\AFET360-Flood`  
**Dal:** `antigravity/flood-fl0-foundation`  
**Seçilen Taban (`main`):** `01c7b99b243de47cac9e4471cf4b19e30781a492`

---

## 1. Yönetici Özeti

Phase FL-0, AFET360 platformunun **Modül 03 — Sel ve Taşkın** bileşeni için bilimsel, mimari, veri mühendisliği, güvenlik ve yol haritası temelini izole bir Git çalışma ağacında (`AFET360-Flood`) kurmuştur. Mevcut dört çalışma ağacı (`AFET360`, `AFET360-Earthquake`, `AFET360-WildfireML`, `AFET360-CloudAcquisition`), dört korumalı taslak PR (#6, #7, #8, #9) ve Google Colab VIIRS edinimi hiç değiştirilmeden korunmuştur.

FL-0 sınırlarına tam uyulmuş; ulusal toplu veri indirmesi, gerçek model eğitimi, operasyonel tahmin yayımı, 2B hidrolik simülasyon, tam frontend uygulaması, `main` birleştirmesi veya kamusal dağıtım **yapılmamıştır**.

---

## 2. Doğrulanan Bilimsel ve Teknik Kanıtlar

1. **Bağımsız Doğrulanmış Literatür:** Crossref API üzerinden **51 hakemli/bilimsel DOI** birebir doğrulanmıştır (`FLOOD_VERIFIED_REFERENCES.md`); Türkiye'ye özgü 5 çalışma (Koç & Thieken 2018; Haltas vd. 2020; Halis vd. 2022; Avcı & Ünsal 2023; Baycan & Boyraz 2025) dahildir.
2. **Sınırlı Metadata/API Probları:** 29 aday kaynak üzerinde toplam `124.995 B` (`122,07 KiB`) transferle sınırlı problar çalıştırılmıştır (`FLOOD_DATA_ACCESS_FEASIBILITY.md`):
   - `9` kaynak `VERIFIED_AVAILABLE` (Open-Meteo Archive & Flood, NOAA GFS S3, Planetary Computer STAC, Copernicus DEM GLO-30 S3, ESA WorldCover 2021 S3, ISRIC SoilGrids WCS, Geofabrik OSM Turkey `626,1 MiB`, WorldPop)
   - `7` kaynak `VERIFIED_METADATA_ONLY` (SYGM, HGM, CEMS Rapid, CEMS GFM, JRC GSW, GFD, GHSL)
   - `5` kaynak `AUTH_REQUIRED` (CDS ERA5-Land, EWDS GloFAS, NASA GPM IMERG, EFAS, CDSE STAC)
   - `2` kaynak `LICENSE_REVIEW_REQUIRED` (HydroSHEDS, MERIT Hydro — HTTP-only & CC BY-NC 4.0)
   - `2` kaynak `RESTRICTED` (MGM, DSİ AGİ)
   - `4` kaynak `UNAVAILABLE` (AFAD, ECMWF Open Data, GRDC — TLS sertifika zinciri hatası; CHIRPS eski URL 404). *(Toplam `9+7+5+2+2+4 = 29` kaynak JSON siciliyle birebir doğrulanmıştır.)*
3. **Verimli Edinim ve Bütçe:** Yerel makinede `76,00 GiB` boş disk ve `15,24 GiB` RAM ölçülmüştür. Hibrit Seçenek E ile 4 pilot havza için `~5,3 GiB` transfer / `~3,2 GiB` disk, ulusal Türkiye için `~27–39 GiB` transfer / `~16–17 GiB` disk ve `<= 2 GiB` pik geçici disk öngörülmüştür.
4. **Teslim Edilen Belgeler:** 25 adet `docs/flood/*.md` belgesi, 2 adet JSON sözleşme/şema dosyası (`docs/flood/contracts/`), 3 adet ADR (`0011`–`0013`) ve bu rapor.

---

## 3. Bilinen Açık Engeller ve Önceden Mevcut Bulgular

- **Ulusal İstasyon Verisi:** DSİ AGİ ve MGM istasyon/radar verileri açık API değildir (`RESTRICTED`).
- **TLS / Lisans Engelleri:** AFAD, ECMWF ve GRDC'de TLS doğrulama hatası; MERIT Hydro'da HTTP-only ve CC BY-NC 4.0 kısıtı.
- **Önceden Mevcut `main` Bağımlılık Bulgusu:** `main` (`01c7b99b`) tabanındaki `pnpm-workspace.yaml` dosyası henüz PR #6'daki (`1e1ebc86`) `cross-spawn` / `minimatch` override'larını içermemektedir. FL-0 kapsamı gereği ortak bağımlılık dosyalarına dokunulmamış, bulgu önceden mevcut taban hatası olarak belgelenmiştir.

---

## 4. FL-1 İçin Önerilen Kesin Kapsam

Kullanıcı FL-0'ı `ACCEPTED` olarak onayladıktan sonra **FL-1 (Ulusal Coğrafi ve Hidrolojik Temel)** için önerilen kapsam:
1. Türkiye 81 il ↔ SYGM 25 havza ↔ HydroBASINS/HydroRIVERS topolojik crosswalk tablosu ve PostGIS şeması (`fl_0001_flood_geography`).
2. 4 pilot havza (Batı Karadeniz/Ezine-Bartın, Meriç–Ergene, Batı Akdeniz/Antalya-Muğla, Doğu Karadeniz/Seyhan) için Copernicus DEM GLO-30 (30 m COG) + HAND, TWI, eğim, akış yönü/birikimi türevleri.
3. Deterministik SHA-256 manifest, çevrimdışı replay ve idempotent PostGIS doğrulama testleri (`~1,5–2,0 GiB` transfer).
