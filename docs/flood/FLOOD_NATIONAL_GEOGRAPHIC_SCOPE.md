# AFET360 — Ulusal Coğrafi Kapsam ve Hidrolojik Mimari (Türkiye — 81 İl / 25 Nehir Havzası)

**Sürüm:** 1.0 (Phase FL-0)  
**Tarih:** 12 Aralık 2026  
**İlgili ADR:** [ADR 0011 — Ulusal Hidrolojik Mimari](../adr/0011-flood-national-hydrological-architecture.md) · [ADR 0012 — CRS ve Çoklu Çözünürlük Stratejisi](../adr/0012-flood-crs-and-multiresolution-strategy.md)

---

## 1. İdari Sınırlara Karşı Hidrolojik Sınırlar

AFET360 Sel ve Taşkın Modülü Türkiye'nin **81 ilini** kapsayacak biçimde tasarlanır; ancak bilimsel taşkın modellemesi **yalnızca idari il sınırlarına dayandırılamaz**. Su akışı il sınırlarını değil topoğrafik su bölümü çizgilerini (watershed divide) izler. Örneğin Kastamonu Bozkurt'taki Ezine Çayı veya Karadeniz/Fırat-Dicle sistemlerindeki taşkınlar, memba (upstream) su toplama alanındaki yağış, kar erimesi ve toprak neminin mansap (downstream) kesitine taşınmasıyla oluşur.

### Zorunlu Mekânsal Hiyerarşi

```text
Türkiye (Ulusal Çerçeve: 35.8°K–42.1°K, 25.6°D–44.8°D)
 └── Nehir Havzası (SYGM Resmî 25 Nehir Havzası ↔ HydroBASINS Pfafstetter Seviye 5–6 eşlemesi)
      └── Alt Havza (Sub-basin — HydroBASINS Seviye 7–8 / SYGM alt havza kodları)
           └── Su Toplama Alanı (Catchment — HydroBASINS Seviye 9–12 / MERIT Hydro bazlı)
                └── Akarsu Kolu (River Reach — HydroRIVERS / MERIT Hydro akış ağı, Strahler sırası)
                     └── Analiz Alanı (Taşkın Ovası / Kentsel Drenaj Bölgesi / Kıyı Kuşağı / Çok Çözünürlüklü Grid)
```

İdari sınırlar (81 il, ilçe, mahalle) yalnızca **filtreleme, kurumsal raporlama, maruziyet toplulaştırma ve harita görselleştirmesi** için çapraz ilişkisel (crosswalk) katman olarak tutulur; hidrolojik akış yönlendirme ve model doğrulama bölünmeleri havza hiyerarşisine bağlanır.

---

## 2. Türkiye'nin Resmî 25 Nehir Havzası ve Uluslararası Veri Setleriyle İlişkisi

Tarım ve Orman Bakanlığı Su Yönetimi Genel Müdürlüğü (SYGM) ve Devlet Su İşleri (DSİ) tarafından kullanılan resmî **25 Nehir Havzası** sınıflandırması (AB Taşkın Direktifi 2007/60/EC ile uyumlu Taşkın Yönetim Planları kapsamı):

| Kod | Havza Adı | Temel Hidrolojik / Taşkın Karakteristiği | Sınır Aşan Bağımlılık |
| --- | --- | --- | --- |
| 01 | Meriç–Ergene | Geniş taşkın ovası, nehir taşkını | **Yüksek** (Bulgaristan/Yunanistan memba-mansap) |
| 02 | Marmara | Kentsel taşkın, ani sel, kıyı etkileşimi | Yok |
| 03 | Susurluk | Fluvial + tarımsal ova taşkını | Yok |
| 04 | Kuzey Ege | Kısa dik akarsular, kıyı taşkını | Yok |
| 05 | Gediz | Geniş alüvyal ova, nehir + kentsel taşkın | Yok |
| 06 | Küçük Menderes | Ova taşkını, kentsel drenaj | Yok |
| 07 | Büyük Menderes | Geniş taşkın ovası, mevsimsel nehir taşkını | Yok |
| 08 | Batı Akdeniz | Karstik + ani sel + kıyı (Muğla/Antalya örtüşmesi) | Yok |
| 09 | Antalya | Yoğun orografik yağış, ani sel + kentsel taşkın | Yok |
| 10 | Burdur | Kapalı havza, lokal yüzeysel birikme | Yok |
| 11 | Akarçay | Kapalı havza | Yok |
| 12 | Sakarya | Büyük nehir sistemi, karma kar erimesi + yağış | Yok |
| 13 | Batı Karadeniz | Çok dik yamaçlar, şiddetli ani sel (Bozkurt 2021) | Yok |
| 14 | Yeşilırmak | Büyük nehir + yan kol ani selleri | Yok |
| 15 | Kızılırmak | Türkiye'nin en uzun iç nehri, baraj regülasyonu | Yok |
| 16 | Konya Kapalı | Kapalı havza, lokal pluvial birikme | Yok |
| 17 | Doğu Akdeniz | Dik kıyı havzaları, ani sel | Yok |
| 18 | Seyhan | Akdeniz yağışları + Toros kar erimesi, ova taşkını | Yok |
| 19 | Asi | Nehir + sınır aşan taşkın | **Yüksek** (Suriye/Lübnan memba) |
| 20 | Ceyhan | Nehir taşkını, baraj regülasyonu | Yok |
| 21 | Fırat–Dicle | Kar erimesi + büyük havza fluvial akış | **Yüksek** (Mansap: Suriye/Irak; memba TR) |
| 22 | Doğu Karadeniz | Aşırı dik topografya, çok yüksek yıllık yağış, ani sel + heyelan | Yok |
| 23 | Çoruh | Çok dik vadi, kar erimesi + ani sel | **Orta** (Mansap Gürcistan) |
| 24 | Aras | Kar erimesi, yüksek plato | **Yüksek** (Ermenistan/Azerbaycan/İran) |
| 25 | Van Gölü | Kapalı havza, kar erimesi + lokal ani sel | Yok |

### Uluslararası Hidrolojik Veri Setleriyle Eşleme
- **HydroBASINS (Lehner & Grill, 2013):** Pfafstetter kodlamasıyla küresel olarak tutarlı, yönlendirilmiş (directed) memba-mansap bağlantısı sunar. Ancak Pfafstetter poligonları SYGM'nin 25 havzasıyla bire bir çakışmaz (ör. Fırat ve Dicle ayrı veya birleşik seviyelerde ayrılabilir; kıyı havzaları birleştirilebilir). FL-1'de SYGM 25 havza ↔ HydroBASINS Seviye 6–10 **alan-ağırlıklı ve topolojik eşleme tablosu** kurulacaktır.
- **MERIT Hydro (Yamazaki vd., 2019):** 3 yay-saniye (~90 m) çözünürlükte bitki örtüsü ve çizgi hataları arındırılmış MERIT DEM türevi akış yönü, akış birikimi ve nehir genişliği sağlar. Türkiye genelinde akış yönü ve HAND hesabı için HydroSHEDS 3s'ye göre daha yüksek dikey doğruluğa sahiptir.
- **Sınır Aşan Havzalar (Meriç–Ergene, Asi, Çoruh, Aras, Fırat–Dicle):** Memba kısmı Türkiye dışında kalan havzalarda (özellikle **Meriç** — Bulgaristan'daki baraj deşarjları ve yağışları; **Asi** — Suriye membası) yalnızca Türkiye içindeki yağış girdisiyle debi tahmini yapmak bilimsel olarak eksiktir. Bu havzalar veri sözleşmesinde `transboundary_dependency = UPSTREAM_EXTERNAL` bayrağıyla işaretlenir ve sınır dışı memba verisi (GloFAS / ERA5-Land tam havza kesiti) olmadan yerel kalibrasyon iddiası yapılmaz.

---

## 3. Çoklu Mekânsal Çözünürlük Stratejisi

Keyfî bir **10 km ızgara** (Muğla yangın modülündeki birincil ızgara) taşkın analizinde **bilimsel olarak yetersizdir**: bir 10 km hücre, dar bir Karadeniz vadisinin tamamını (ör. Ezine Çayı taşkın yatağı ~100–300 m genişliğindedir) tek pikselle ezerek taşkın yatağı ile dağ sırtını ayırt edemez. Bu nedenle AFET360 Sel Modülü **görev-temelli çoklu çözünürlük mimarisi** kullanır:

| Analiz Katmanı | Önerilen Doğal / Türetilmiş Çözünürlük | Bilimsel Görev | Uygun Olmadığı Görev |
| --- | --- | --- | --- |
| **Ulusal Genel Bakış** | 25 Havza / HydroBASINS L6–L8 (~5–10 km eşdeğeri) + 0,05° (~5 km) GloFAS v4 | Ulusal nehir debisi, havza anomali taraması, mevsimsel değerlendirme | Vadi içi su derinliği, kentsel sokak seli |
| **Bölgesel Tarama** | HydroBASINS L9–L10 / 90 m (MERIT Hydro) / 0,1° (~9 km) ERA5-Land | Bölgesel meteorolojik öncül yağış, toprak nemi, havza bazlı duyarlılık | Lokal kentsel drenaj veya köprü kesiti |
| **Havza Ölçekli Modelleme** | 30 m (Copernicus DEM GLO-30) + 10 m (ESA WorldCover / Sentinel-1/2) | HAND, TWI, eğim, akış birikimi, uydu taşkın yayılımı, duyarlılık ML | Mikro ölçekli bina-arası sokak hidroliği |
| **Yüksek Çözünürlüklü Lokal İnceleme** | <= 10 m (yalnız pilot vadi/taşkın ovası; idealde <= 2–5 m LiDAR/İHA varsa) | Koşullu 2B hidrolik taşkın senaryoları (yalnız veri varsa) | Ulusal ölçekte otomatik çalıştırma (hesap ve DEM sınırı) |

---

## 4. Koordinat Referans Sistemleri (CRS) Değerlendirmesi

Türkiye batı-doğu doğrultusunda yaklaşık **19 boylam derecesi** (`25.6°D–44.8°D`) ve **4 UTM dilimi** (`UTM Zone 35N–38N`, `EPSG:32635`–`EPSG:32638`) boyunca uzanır. Tek bir UTM dilimi (Muğla'da kullanılan `EPSG:32635`) Doğu Anadolu'da kabul edilemez alan ve mesafe bozulması üretir.

| Kullanım Amacı | Seçilen CRS | Gerekçe |
| --- | --- | --- |
| **Veritabanı Depolama & API/GeoJSON Değişimi** | `EPSG:4326` (WGS 84) | PostGIS/GeoJSON/MapLibre standart uyumu; küresel sağlayıcılarla sıfır ön-dönüşüm |
| **Ulusal Eşit-Alan İstatistik ve Havza Alanı Hesabı** | `EPSG:3035` (ETRS89-extended / LAEA Europe) veya Türkiye merkezli özel Albers/LAEA (`+proj=laea +lat_0=39 +lon_0=35`) | 81 il ve 25 havza boyunca alan bozulmasını (<%0,5) minimize eder; eşit-alan ızgara ve yoğunluk hesabı için zorunludur |
| **Havza / Pilot Ölçekli Metrik Drenaj, HAND, Eğim ve Hidrolik Hesap** | İlgili havzanın merkez UTM dilimi (`EPSG:32635`, `32636`, `32637` veya `32638`) | Yerel mesafe, eğim açısı ve akış uzunluğu doğruluğunu korur (ADR 0010 ile uyumlu genişleme) |
| **Web Harita Karo Sunumu (MapLibre)** | `EPSG:3857` (Web Mercator) | Yalnızca görsel karo sunumu; bilimsel alan/mesafe hesabında kesinlikle kullanılmaz |

---

## 5. Bilimsel Pilot Havza Seçimi (FL-1..FL-7 İlk Gerçek Veri Doğrulaması İçin)

Mimari **baştan sona 81 il / 25 havza ulusal ölçeğinde** kurulacaktır. Ancak ilk gerçek veri doğrulaması, etiket kalitesi testi ve model kıyaslaması için yalnızca görsel açıdan ilginç oldukları için değil, Türkiye'nin farklı taşkın rejimlerini ve iklim/topografya eksenlerini temsil ettikleri için **4 tamamlayıcı bilimsel pilot havza/alt havza** önerilir:

| Pilot # | Havza / Alt Havza | İl Örtüşmesi | Temsil Ettiği Taşkın Rejimi | Bilimsel Seçim Gerekçesi |
| --- | --- | --- | --- | --- |
| **P1** | **Batı Karadeniz — Ezine Çayı & Bartın Çayı Alt Havzaları** | Kastamonu (Bozkurt), Bartın, Sinop | **Ani Sel (Flash Flood) + Dik Yamaç Fluvial** | 11 Ağustos 2021 Bozkurt afeti için hakemli literatür (Baycan & Boyraz 2025; Avcı & Ünsal 2023; Halis vd. 2022), Sentinel-1/CEMS gözlemleri ve aşırı orografik yağış senaryosu mevcuttur. |
| **P2** | **Meriç–Ergene Havzası (Edirne / Meriç Taşkın Ovası)** | Edirne, Tekirdağ, Kırklareli | **Geniş Ova Nehir Taşkını (Fluvial) + Sınır Aşan** | Düz ve geniş taşkın ovası sayesinde Sentinel-1 SAR taşkın tespiti ve GloFAS debi öngörüsü için yüksek sinyal-gürültü oranı; sınır aşan memba bağımlılığının stres testi. |
| **P3** | **Antalya / Batı Akdeniz — Aksu & Muğla Kıyı Alt Havzaları** | Antalya, Muğla | **Akdeniz Konvektif Yağışı + Kentsel/Kıyı Etkileşimi + Mevcut AFET360 Veri Örtüşmesi** | Muğla'da hâlihazırda doğrulanmış Copernicus DEM GLO-30, WorldCover ve 2021–2025 ERA5-Land arşivinin yeniden kullanım testi; Akdeniz ani/kentsel sel rejimi. |
| **P4** | **Doğu Karadeniz (Rize/Artvin kıyı alt havzası) veya Seyhan Aşağı Havzası** | Rize / Adana | **Aşırı Yağışlı Dik Vadi vs. Büyük Regüle Nehir Havzası** | Mekânsal genelleme (unseen-basin holdout) ve iklimsel bölge transferi hipotezini (FL-H7) sınamak için bağımsız doğrulama havzası. |

Bu 4 pilot havza; (i) dik vadi ani seli, (ii) geniş ova nehir taşkını, (iii) kentsel/kıyı Akdeniz taşkını ve (iv) bağımsız bölge transferini aynı anda test ederek tüm Türkiye mimarisinin zayıf noktalarını erken fazda ortaya çıkarır.
