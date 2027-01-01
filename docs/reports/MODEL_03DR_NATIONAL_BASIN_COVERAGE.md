# AFET360 — MODEL-03D-R: Türkiye Geneli 81 İl ve Ulusal Havza Kapsam Analizi

- **Tarih:** 1 Ocak 2027
- **Uygulama Modülü:** [flood_readiness_expansion.py](file:///C:/Users/Erdem/Documents/AFET360-Model-02/scripts/afet360_training/flood_readiness_expansion.py) (`compute_national_hydrological_coverage`)
- **Çift Sayım Koruması:** **`l6_and_l8_areas_never_summed = true`** *(HydroBASINS L8 `2.416` alt havzasının tamamı `2.416/2.416` 6-haneli Pfafstetter önekiyle L6 `239` havzalarının içinde yuvalıdır; alanlar kesinlikle seviye bazında ayrı muhasebeleştirilir.)*

---

## 1. Ulusal Havza Hiyerarşisi ve GloFAS `0,05°` (~`25 km²`) Temsil Yeterliliği

| Seviye | Havza Sayısı | Bu Seviyedeki Toplam Alan (`km²`) | GloFAS Temsil Yeterli (`>= 500 km²`) | Marjinal (`100–500 km²`) | Sub-Grid Uygunsuz (`< 100 km²`) | Temsil Oranı |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **HydroBASINS L6** *(sınır aşan bağlam dahil)* | `239` | `2.106.716,60` | **`235`** | `3` | `1` | **`%98,33`** |
| **HydroBASINS L8** *(L6 içi alt bölünüm)* | `2.416` | `1.752.478,40` | **`1.789`** | `583` | `44` | **`%74,05`** |

*(Not: L6 ve L8 alanları asla toplanmaz; Türkiye siyasi sınır alanı `geoBoundaries` üzerinde `780.043,46 km²`'dir. `HydroRIVERS`: `49.900` kol, `12.425` Strahler `>= 3`, toplam `226.429,07 km`.)*

---

## 2. 81 İl Bazında Veri Kapsamı ve Gözlem / Reanaliz Ayrımı

| Veri / Hazırlık Boyutu | Kapsanan İl | Veri Sınıfı | Durum ve Sınır |
| --- | :---: | --- | --- |
| Non-sliver HydroBASINS L6 bağlantısı | `81 / 81` | Hidrografik Altyapı | Hazır (`433` non-sliver crosswalk bağı) |
| `>= 500 km²` GloFAS temsil yeterliliğine sahip L6 | `81 / 81` | Grid Uygunluğu | Coğrafi olarak uygun (`%100` il); küçük kıyı ani sel dereleri hariç |
| Mevcut edinilmiş GloFAS v4 pilot serisi (`1997–2025`) | `10 / 81` | **Model Reanalizi** | Yalnız `4` FL-1 pilotu (`Adana, Antalya, Bartın, Edirne, Kastamonu, Kırklareli, Mersin, Muğla, Sinop, Tekirdağ`) |
| Doğrudan EWDS GloFAS `version_5_0` (`1979–2026`) | `0 / 81` | **Model Reanalizi** | `HTTP 403 POLICY_ACCEPTANCE_REQUIRED` bekliyor |
| Aylık ERA5-Land yağış & toprak nemi (`DR-2R..7R`) | `81 / 81` | **Model Reanalizi** | Mevcut (aylık; ani sel için günlük/saatlik çözünürlük yetersiz) |
| Ulusal günlük ERA5 (`105/105` paket) | `0 / 81` *(tam)* | **Model Reanalizi** | Aktif PowerShell `run-loop` devam ediyor (müdahale edilmedi) |
| Copernicus DEM GLO-30 | `114/118` pafta | `30 m` **DSM** | Kentsel çıplak zemin DTM değildir (`FL-P4` engelli) |
| Doğrulanmış yüksek çözünürlüklü taşkın ayak izi | `1 / 81` | **Uydu Gözlemi** | Yalnız Edirne / Meriç sınır aşan koridoru (`EMSR868`) |
| DSİ Akım Gözlem İstasyonları (AGİ) | `0 / 81` | **Yer Gözlemi** | Kurumsal izin gerekli |
| **81 İl Ulusal Taşkın Modeli Yeterliliği** | **`0 / 81`** | **Karar Kapısı** | **`national_81_province_model_readiness = False`** |
