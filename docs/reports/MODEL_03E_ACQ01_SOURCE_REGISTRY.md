# AFET360 — MODEL-03E-ACQ-01: Açık Akademik Heyelan Veri Kaynağı Sicili

- **Tarih:** 2 Ocak 2027
- **Taranan Depolar:** Zenodo (canlı REST API), Figshare, Harvard Dataverse, USGS ScienceBase, NASA GLC/COOLR
- **Kural:** Var olmayan DOI veya kayıt üretilmemiştir; lisansı belirsiz, kısıtlı veya bütçe üstü kaynaklar fail-closed dışlanmıştır.

---

## 1. Doğrulanan ve Değerlendirilen Kaynaklar

| Kaynak / Depo | Gerçek DOI / URL | Yayın Yılı | Gözlem Dönemi | Coğrafi Kapsam | Geometri Türü | Boyut | Lisans | Karar |
| --- | --- | :-: | --- | --- | --- | ---: | --- | --- |
| **Zenodo `25707955`** *(Görüm vd., 2026)* | `10.5281/zenodo.25707955` | `2026` | `1991–2020` | Türkiye geneli (`6.473` alt havza, `81` il, `7` bölge) | Alt-havza poligonu + yıllık tablo (`ED_1950_LCC`) | `5,69 MiB` | **`CC-BY-4.0`** | **EDİNİLDİ (`Pilot` + `Shapefile`)** |
| **Zenodo `20532878`** | `10.5281/zenodo.20532878` | `2026` | `2023` (6 Şubat depremi) | Güneydoğu / Doğu Akdeniz Türkiye (`10` il, `4` bölge) | Kosismik heyelan poligonu (`9.571`) + litoloji (`EPSG:32637`) | `16,39 MiB` *(seçilen 2 dosya)* | **`CC-BY-4.0`** | **EDİNİLDİ (`Poligon` + `Litoloji`)** |
| **Zenodo `15017591`** *(Çömert vd., 2025)* | `10.5281/zenodo.15017591` | `2022/2025` | `2015, 2017` | Doğu Karadeniz / Rize pilotu | Yağış tetikli heyelan poligonu (`1.204` eşleşen) | `5,41 MiB` | `CC-BY-4.0` | **ZATEN YERELDE MEVCUT (`0 B` tekrar)** |
| **Zenodo `18532071`** *(Yılmaz vd., 2026)* | `10.5281/zenodo.18532071` | `2026` | `2023` | Kahramanmaraş (`80.000 km²`) | Kosismik + presismik poligon | `34,39 MiB` | **`None` (Lisans Eksik)** | **FAIL-CLOSED DIŞLANDI** |
| **Zenodo `25710031`** | `10.5281/zenodo.25710031` | `2026` | — | Van | Yalnız kod + toplulaştırılmış Excel sonuçları | `0,26 MiB` | `CC-BY-4.0` | **DIŞLANDI (Ham envanter yok)** |
| **Zenodo `20683726` / `15530717`** | `10.5281/zenodo.20683726` / `15530717` | `2025–2026` | `2023–2024` | Güneydoğu Türkiye | Büyük paket / ham Sentinel-1 SAR | `257 MiB` / `15,9 GiB` | `CC-BY-4.0` | **DIŞLANDI (`> 60 MiB` / ham SAR yasak)** |
| **NASA GLC / COOLR** | `maps.nccs.nasa.gov` / `data.nasa.gov` | — | `2007–2025` | Küresel / Türkiye | Nokta (kaba konum) | — | Public Domain | **Erişim/DNS hatası (HTTP 404 / DNS)** |
| **MTA / AFAD / MGM** | Kurumsal | — | Ulusal | Türkiye geneli | Resmî envanter | — | **Kısıtlı** | **FAIL-CLOSED (İzin kapısı korundu)** |
