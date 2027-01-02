# AFET360 — MODEL-03D-R: Ulusal Sel/Taşkın Veri Edinim Planı ve Bütçe Matrisi

- **Tarih:** 1 Ocak 2027
- **Bu Aşamadaki Yeni Harici İndirme:** **`0 B`** *(tüm paketler ayrı kullanıcı onayı bekler)*

---

## 1. Kaynak Bazlı Erişim, Haklar, Hacim ve Bilimsel Katkı Matrisi

| Paket ID | Kaynak | Erişim & Yetki | Lisans / Haklar | Önerilen Transfer Bütçesi | Beklenen Bilimsel Katkı |
| --- | --- | --- | --- | ---: | --- |
| **`M03DR-ACQ-01`** | **Copernicus EWDS GloFAS `version_5_0`** (`1979–2025`, Türkiye bbox) | `~/.ewdsapirc` + kullanıcı EWDS Terms of Use rev. 11 onayı | `CEMS Floods Licence` (Açık) | `140–240 MiB` *(tavan `300 MiB`)* | `235/239` L6 (`%98,33`) ve `1.789/2.416` L8 (`%74,05`) havzasında 47 yıllık günlük debi/runoff/toprak nemi reanalizi |
| **`M03DR-ACQ-02`** | **Copernicus EMS Rapid Mapping** (yeni/güncel açık aktivasyonlar) | Açık REST API (`rapidmapping.emergency.copernicus.eu`) | `Copernicus EMS Open Data` | `20–50 MiB` *(tavan `60 MiB`)* | Doğrulanmış yüksek çözünürlüklü taşkın ayak izleri ve AOI kapsam maskeleri |
| **`M03DR-ACQ-03`** | **Sentinel-1 SAR / Copernicus GFM** Türkiye tarihsel taşkın sahneleri | Açık GFM / CDSE STAC (vektör/maske özetleri) | `Copernicus Open Access` | `80–180 MiB` *(tavan `200 MiB`)* | Bozkurt 2021, Şanlıurfa/Adıyaman 2023, İğneada 2023 gibi Türkiye içi olaylarda bulut-bağımsız SAR ayak izi + doğrulanmış `OBSERVED_NO_FLOOD` negatifleri |
| **`M03DR-ACQ-04`** *(Kısıtlı)* | **DSİ Akım Gözlem İstasyonları (AGİ)** | Resmî kurum protokolü / yazılı izin | **Kısıtlı (Kurumsal İzin)** | `< 50 MiB` | GloFAS reanalizinin yer gözlemiyle bağımsız doğrulaması ve `FL-P3` operasyonel engelinin kaldırılması |
| **`M03DR-ACQ-05`** | **Açık Yüksek Çözünürlüklü Arazi Verileri** (FABDEM bare-earth `30 m` / mevcut `114/118` GLO-30 tamamlayıcı) | Açık akademik (`CC-BY-NC-SA 4.0` FABDEM kontrolü veya HGM kurumsal LiDAR) | Lisans uyumluluk denetimi zorunlu | `150–350 MiB` *(ayrı onay)* | Orman/bina kanopisi temizlenmiş arazi modeli ile HAND/TWI iyileştirmesi *(kentsel `FL-P4` için yine de HGM/yerel LiDAR DTM gerekir)* |

*(Not: Yeni ham VIIRS, yeni GLO-30 DEM tekrarı ve yeni büyük GFS indirmesi `0 B` sınırında korunur.)*
