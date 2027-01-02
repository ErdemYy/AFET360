# AFET360 — MODEL-03E: Ulusal Heyelan Veri Edinim Planı (0 B Yeni İndirme)

- **Tarih:** 2 Ocak 2027
- **Bu Aşamadaki Yeni İndirme:** **`0 B`** *(tüm paketler ayrı kullanıcı onayı ve lisans doğrulaması gerektirir; açık erişim otomatik yeniden dağıtım veya buluta yükleme izni değildir)*

---

## 1. Kaynak Değerlendirme ve Önceliklendirilmiş Edinim Bütçesi

| Paket ID | Kaynak | Coğrafi Kapsam | Lisans / Haklar | Erişim Koşulu | Tahmini Transfer / Disk | Bilimsel Katkı |
| --- | --- | --- | --- | --- | ---: | --- |
| **`M03E-ACQ-01`** | **Zenodo & Açık Akademik Heyelan Envanterleri** *(Doğu/Batı Karadeniz, Marmara, Doğu Anadolu hakemli envanterleri)* | Çok-bölgesel (Karadeniz + Marmara + Doğu Anadolu) | Her kayıt ayrı lisans denetimi (`CC-BY-4.0` vs `LOCAL_RESEARCH_ONLY`) | Kaynak başına lisans & yeniden dağıtım kontrolü | `20–60 MiB` | `5` blok sınırını aşarak çoklu bağımsız olay ve gerçek LOEO / nested CV imkânı |
| **`M03E-ACQ-02`** | **NASA Global Landslide Catalog / COOLR** | Küresel / Türkiye nokta kayıtları | NASA Açık *(konum hassasiyeti değişken)* | Açık API / CSV; yalnızca nokta hassasiyeti doğrulananlar | `5–15 MiB` | Bölgesel olay tarih/tetikleyici çapraz doğrulaması *(kaba noktalar piksel etiketi yapılmaz)* |
| **`M03E-ACQ-03`** | **ISRIC SoilGrids 2.0 (`250 m`)** | Ulusal `81` il (`clay, sand, silt, bdod`) | `CC-BY-4.0` | Açık WCS/COG; mevcut Rize dışı `80` il | `80–160 MiB` | Ulusal yamaç birimi toprak mekaniği kovaryatları |
| **`M03E-ACQ-04`** | **Copernicus Land Monitoring Service & Sentinel-1/2 Türetilmiş Ürünler** | Öncelikli 4–6 bölgesel koridor | Copernicus Açık | Açık; olay öncesi/sonrası koherens/NDVI değişim özetleri | `60–150 MiB` | Olay tabanlı haritalama kapsamı ve doğrulanmış `OBSERVED_NO_LANDSLIDE` adayları |
| **`M03E-ACQ-05`** *(Kısıtlı)* | **MTA Heyelan & 1:100.000 Jeoloji/Litoloji Envanteri** | Ulusal `81` il | **Kısıtlı (Kurumsal İzin Zorunlu)** | Yazılı MTA protokolü + kullanıcı onayı | `< 100 MiB` | `0/81` jeoloji/litoloji eksiğini kapatır; ulusal heyelan yeterliliğinin temel ön koşulu |
| **`M03E-ACQ-06`** *(Kısıtlı)* | **AFAD Tarihsel Afet Kayıtları & MGM MEVBİS** | Ulusal `81` il | **Kısıtlı (Kurumsal İzin Zorunlu)** | Yazılı kurum protokolü + kullanıcı onayı | `< 50 MiB` | Resmî olay tarihleri, tetikleyici yağış eşikleri ve bağımsız doğrulama |
| **`M03E-ACQ-07`** *(Aktif)* | **ERA5 Günlük Yağış Arşivi (`105/105`)** | Ulusal `81` il | `CC-BY-4.0` | Mevcut kullanıcı PowerShell `run-loop` | Mevcut `1 GiB` ERA5 bütçesi (`0 B` ek) | Öncül 24s / 72s / 7g / 30g yağış tetikleyici kovaryatları |

### Öncelikli Bölgesel Hedefler
1. **Doğu & Batı Karadeniz** (Rize/Artvin/Trabzon/Kastamonu/Bartın — aşırı yağış tetikli sığ/derin heyelanlar).
2. **Marmara & Kuzey Anadolu Fay Zonu** (Bursa/Sakarya/Düzce/Kocaeli — tektonik + yağış etkileşimi).
3. **Doğu Anadolu** (Erzurum/Bingöl/Van/Bitlis — kar erimesi + yüksek rölyef).
4. **Akdeniz / Toroslar** (Antalya/Mersin/Muğla — karstik ve konvektif yağış rejimi).
