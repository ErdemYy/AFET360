# AFET360 Deprem Modülü — Veri Sağlayıcıları Araştırması ve Karşılaştırma Matrisi (EQ-0)

Bu belge, deprem modülü için aday veri sağlayıcılarının bilimsel ürün ayrımlarını, erişim/lisans koşullarını, **27 Kasım 2026** tarihinde katı TLS doğrulaması (`ssl.create_default_context()`) altında gerçekleştirilen küçük erişim pilotlarının gerçek sonuçlarını ve 14 kriterli karşılaştırma matrisini içerir.

> **Bütçe ve Güvenlik Özeti:** EQ-0 canlı probları toplam **33.668 bayt (~32,9 KiB)**, EQ-1 çok kaynaklı canlı pilotu (2017-07-20 Bodrum–Kos 95 dk penceresi: USGS 3.341 B / 4 olay, EMSC 2.847 B / 5 olay, ISC QuakeML XML 472.203 B / 11 olay) toplam **478.391 bayt (~467 KiB)** dış veri transferiyle (50 MiB bütçesinin <%1'i) katı TLS doğrulaması altında tamamlanmıştır. ISC için kısa metin yerine QuakeML XML (`format=xml`) seçilerek çoklu orijin (20 alternatif orijin), çoklu magnitüd (29 ajans magnitüdü) ve kalite metadata'sı kayıpsız korunmuştur. Otomatik zamanlayıcı `DISABLED` kalır.

---

## 1. Sağlayıcı Bazlı Teknik ve Bilimsel Değerlendirme

### 1.1 USGS (U.S. Geological Survey — Earthquake Hazards Program)
- **Bilimsel Ürün Ayrımı (Kritik):** USGS tek bir ürün değil, farklı bilimsel ürünler sunar ve AFET360 bunları asla birbirine karıştırmaz:
  - **ANSS ComCat & FDSN Event Query (`/fdsnws/event/1/query`):** Çoklu ağlardan derlenen sismik olay kataloğu (`catalog=us`, `net=us` olanlar USGS NEIC üretimi; diğer ağlar katkıcı haklarına tabidir).
  - **GeoJSON Summary Feeds (`/earthquakes/feed/v1.0/summary/*.geojson`):** Yakın gerçek zamanlı özet akışlar (dakika/saat/gün/hafta/ay).
  - **ShakeMap:** İstasyon verisi + GMM + $V_{S30}$ ile üretilen yer hareketi (PGA/PGV/MMI) enterpolasyonu; katalog kaydı değildir.
  - **PAGER:** ShakeMap + nüfus/kırılganlık tabanlı hızlı etki/kayıp uyarısı; risk modelidir, ham tehlike değildir.
  - **DYFI (Did You Feel It?):** Kitle kaynaklı makrosismik şiddet (CDI) ürünüdür.
- **Magnitüd ve Revizyonlar:** `mww`, `mb`, `ml`, `ms`, `md` gibi `magType` değerleri ve `updated` (UTC epoch ms), `status` (`automatic` / `reviewed`), `nst`, `gap`, `dmin`, `rms`, `horizontalError`, `depthError`, `magError` alanlarını destekler.
- **Canlı Pilot Sonucu:** `fdsnws/event/1/version` → HTTP 200 (`2.8.4`, 485 ms). 2017-07-20 Bodrum–Kos sorgusu → HTTP 200, TLS OK, 1.159 bayt, 562 ms, 1 olay (`us20009ynd`, `mag=6.6`, `magType=mww`, 26 özellik alanı).
- **Lisans:** USGS tarafından üretilen (`net=us`) veriler kamu malı / açık kullanım (atıf: *U.S. Geological Survey*); ComCat içindeki üçüncü taraf katkıcı kayıtları ayrı hak kontrolü gerektirir.

### 1.2 AFAD (Afet ve Acil Durum Yönetimi Başkanlığı — Deprem Dairesi)
- **Resmî Erişim:** Belgelenen resmî servis kapısı `https://servisnet.afad.gov.tr/apigateway/deprem/apiv2/event/filter` (`https://deprem.afad.gov.tr/event-service` üzerinde dokümante edilmiştir). Resmî olmayan üçüncü taraf proxy/scraper endpoint'leri **kesinlikle kullanılmaz ve resmî API olarak tanıtılmaz**.
- **TLS Erişim Durumu:** Önceki Phase 0B'de gözlenen TLS hatası `servisnet.afad.gov.tr` ve `deprem.afad.gov.tr` üzerinde **yeniden üretilmemiştir**; 27 Kasım 2026 canlı probunda standart Python güven deposu ile katı TLS doğrulaması altında `servisnet.afad.gov.tr` **HTTP 200 (187 ms)** ve `deprem.afad.gov.tr/event-service` **HTTP 200 (188 ms)** dönmüştür. Ancak `tdth.afad.gov.tr` HEAD isteğinde bağlantıyı kapatmıştır (`RemoteDisconnected`, 359 ms — TDTH etkileşimli web/e-Devlet portalıdır, açık anonim REST API sunmaz).
- **Tarihsel Sorgu Gözlemi:** `start=2017-07-20T22:25:00&end=2017-07-20T22:40:00&minmag=5&limit=5&format=json` isteği HTTP 200 ve boş dizi `[]` (2 bayt) döndürmüştür (AFAD v2 tarih biçimi/saat dilimi veya pencere filtreleme davranışı EQ-1'de belgelenen parametrelerle ayrıca doğrulanmalıdır).
- **Lisans ve Saklama Engeli (AÇIK RİSK):** AFAD Event Service için açık bir yeniden dağıtım / kalıcı arşivleme lisansı (ör. CC BY) yayımlanmamıştır. Phase 2D'de konulan **kalıcı saklama ve API sunumu kapalı (`BLOCKED_RIGHTS_UNKNOWN`)** kapısı EQ-0'da da korunur; kullanıcı onayı/kurumsal izin olmadan gerçek AFAD kayıtları veritabanına kalıcı yazılmaz.

### 1.3 Kandilli Rasathanesi (B.Ü. KOERI-RETMC)
- **Resmî Erişim ve TLS Engeli:** `http://www.koeri.boun.edu.tr/scripts/lst0.asp` yalnızca düz HTTP üzerinden **HTTP 200 (94 ms)** vermiş; `https://www.koeri.boun.edu.tr/scripts/lst0.asp` ise **45 saniye sonunda zaman aşımına (`timed out`)** uğramıştır. AFET360 [Güvenlik Modeli](../SECURITY_MODEL.md) harici sağlayıcı erişiminde **HTTPS + TLS doğrulamasını zorunlu** kılar. Ayrıca bu sayfa yapılandırılmış FDSN API değil, sabit genişlikli metin tablosudur ve izinsiz yoğun scraping kesinlikle yasaktır.
- **Lisans / Haklar:** Akademik ve kamu yararına atıflı kullanım (*B.U. KOERI-RETMC*); açık bir CC lisansı veya makine-erişimi yeniden dağıtım izni belgelenmemiştir.

### 1.4 EMSC-CSEM (SeismicPortal)
- **Resmî Erişim ve FDSN:** `https://www.seismicportal.eu/fdsnws/event/1/query` standart FDSN v1 uyumlu, JSON/GeoJSON/QuakeML/text destekli.
- **Canlı Pilot Sonucu:** 2017-07-20 Bodrum–Kos sorgusu → **HTTP 200, TLS OK, 624 bayt, 344 ms**, 1 olay (`20170720_0000091`, `mag=6.6`, `magtype=mw`, `lastupdate`, `source_catalog`, `source_id`, `unid`).
- **Lisans ve Politika:** **CC BY 4.0** atıflı kullanım; makul sorgu hızlarıyla araştırmaya açık, veritabanının toplu kopyalanması/aynalama yazılı izin gerektirir.

### 1.5 ISC (International Seismological Centre)
- **Resmî Erişim ve FDSN:** `https://www.isc.ac.uk/fdsnws/event/1/query` standart FDSN uyumlu (`text`, `xml`/QuakeML).
- **Canlı Pilot Sonucu:** 2017-07-20 Bodrum–Kos sorgusu → **HTTP 200, TLS OK, 2.048 bayt, 844 ms**, 20 satır; ana olay `610790782|2017-07-20T22:31:11.642|36.9674|27.4232|10.2|ISC|ISC|ISC|613382275|MW|6.64|GCMT|Dodecanese Islands|earthquake`.
- **Bilimsel Güç ve Sınır:** Gözden geçirilmiş çok ajanslı (ISC, GCMT, NEIC, AFAD, KOERI, NOA katkılı) en güvenilir tarihsel bülten (1964–günümüz, ISC-GEM 1904–günümüz); ancak gözden geçirilmiş bülten ~24 ay gecikmelidir (gerçek zamanlı değil).
- **Lisans:** Açık FDSN/bülten ve ISC-GEM (`CC BY-SA 3.0`, akademik atıf zorunlu); genişletilmiş `ISC-CEL` yalnızca sponsor kuruluşlara kısıtlıdır.

### 1.6 MTA (Türkiye Diri Fay Haritası) ve GEM (Global Active Faults Database)
- **MTA:** `https://www.mta.gov.tr/v3.0/hizmetler/yenilenmis-diri-fay-haritalari` → **HTTP 200, TLS OK (250 ms)**. Türkiye'deki en yüksek jeolojik çözünürlüklü (1:25.000–1:250.000) aktif fay envanteridir. Ancak resmî telif bildirimi **"Her Hakkı Saklıdır / All Rights Reserved"** taşır; görüntülenebilir veya ücretsiz indirilebilir olması açık yeniden dağıtım lisansı olduğu anlamına gelmez. AFET360'ta yalnızca yazılı izinle veya yerelde izinli araştırma referansı olarak kullanılabilir; kamuya/repoya yeniden dağıtılmaz.
- **GEM Global Active Faults Database (`GEMScienceTools/gem-global-active-faults`):** GitHub API canlı metadata probu → **HTTP 200, TLS OK, 19.119 bayt, 625 ms**, doğrulanan SPDX lisansı **`CC-BY-SA-4.0`**, son güncelleme `2021-06-24T16:52:52Z`. Türkiye ve Ege aktif faylarını bölgesel ölçekte kapsar; açık lisanslı birincil fay katmanı olarak `EQ-3` için en uygun başlangıç kaynağıdır.

### 1.7 EFEHR (ESHM20 Avrupa Sismik Tehlike Platformu)
- **Canlı Pilot Sonucu:** `https://hazard.efehr.org/en/home/` → **`SSL: CERTIFICATE_VERIFY_FAILED` (`unable to get local issuer certificate`)**, 422 ms. TLS doğrulaması kapatılmaz; `EQ-6` aşamasında ESHM20 verisi için DOI arşivi (`10.12686/ESHM20-MAIN-DATASETS`) veya doğrulanmış sertifika zinciri ayrıca incelenecektir.

---

## 2. Veri Sağlayıcı Karşılaştırma Matrisi

Doğrudan doğrulanmayan metrikler kesinlikle `UNKNOWN` olarak işaretlenmiştir.

| Kriter | USGS (ComCat / FDSN) | AFAD (Event API v2) | Kandilli (KOERI) | EMSC (SeismicPortal) | ISC (FDSN / Bulletin) | MTA (Diri Fay) | GEM (GAF-DB) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **Resmî Erişim** | Evet (`fdsnws/event/1`) | Evet (`servisnet.../apiv2`) | Web tablosu (`lst0.asp`, yalnız HTTP) | Evet (`fdsnws/event/1`) | Evet (`fdsnws/event/1`) | Web/portal indirme | Evet (GitHub / GeoJSON / SHP) |
| **Veri Formatı** | GeoJSON, QuakeML, CSV | JSON, XML, CSV | Sabit genişlikli metin/HTML | GeoJSON, QuakeML, CSV | QuakeML, FDSN Text | SHP, KMZ (portal) | GeoJSON, GeoPackage, SHP |
| **Kimlik Doğrulama** | Yok (anonim HTTPS) | Yok (anonim HTTPS) | Yok (HTTPS erişimsiz) | Yok (anonim HTTPS) | Yok (anonim HTTPS) | Portal koşullarına tabi | Yok (GitHub anonim 60/saat) |
| **Kota / Rate Limit** | Sorgu başı 20.000 olay limiti; kesin saniye kotası `UNKNOWN` | Son 1.000 olay/sorgu (belgelenen); kesin hız kotası `UNKNOWN` | `UNKNOWN` (yoğun scraping yasak) | Makul kullanım; kesin hız kotası `UNKNOWN` | Makul kullanım; kesin hız kotası `UNKNOWN` | `UNKNOWN` | GitHub API 60 istek/saat (anonim) |
| **Lisans** | Kamu malı (`net=us`); üçüncü taraf katkıcılar kısıtlı | `UNKNOWN` (yeniden dağıtım izni belirsiz) | Kurumsal telif (atıflı akademik; CC yok) | **CC BY 4.0** (toplu ayna yasak) | Akademik atıf / ISC-GEM `CC BY-SA 3.0` | **All Rights Reserved** (yeniden dağıtım kısıtlı) | **CC-BY-SA-4.0** (canlı doğrulandı) |
| **Tarihsel Kapsam** | ~1900–günümüz (küresel $M \ge 4.5$ ~1973+) | ~1900–günümüz (modern dijital ağırlıklı 1990+) | ~1900–günümüz (portalda son olaylar) | ~2004–günümüz (FDSN) | 1900–günümüz (ISC-GEM 1904+, Bülten 1964+, ~24 ay gecikme) | Statik jeolojik sürüm (2012/2026) | Statik derleme (`2021-06-24`) |
| **Coğrafi Kapsam** | Küresel | Türkiye ve yakın çevresi | Türkiye ve yakın çevresi | Avrupa-Akdeniz ve küresel | Küresel | Türkiye (kara ağırlıklı) | Küresel (Türkiye ve Ege dahil) |
| **Minimum Magnitüd** | Küresel ~$M 2.5–4.5$ (Türkiye'de ~$M 2.5–4.0$) | Türkiye'de ~$M 0.5–1.5$ | Türkiye'de ~$M 1.0–1.5$ | Avrupa-Akdeniz ~$M 1.5–2.5$ | Gözden geçirilmiş ~$M 2.0–3.0+$ | Uygulanamaz (fay geometrisi) | Uygulanamaz (fay geometrisi) |
| **Güncellenme Sıklığı** | Dakikalar içinde (otomatik → gözden geçirilmiş) | Dakikalar içinde | Dakikalar içinde | Dakikalar içinde | Aylık / ~24 ay gözden geçirilmiş bülten | Çok yıllık periyodik güncelleme | Sürüm bazlı (son commit 2021) |
| **Event Revision Desteği** | Evet (`updated`, `status`, `ids`) | Kısmi (`UNKNOWN` revizyon geçmişi) | `UNKNOWN` | Evet (`lastupdate`, `unid`) | Evet (çok ajanslı çözümler) | Sürüm/yayın serisi | Git commit / sürüm |
| **Belirsizlik Alanları** | `horizontalError`, `depthError`, `magError`, `gap`, `rms`, `nst`, `dmin` | Kısmi (`rms` vb. uç noktaya bağlı, `UNKNOWN`) | Kısmi (web tablosunda yok) | Sınırlı (FDSN özet JSON'da yok; QuakeML'de kısmi) | Zengin (QuakeML'de hata elipsi, faz/istasyon sayısı, `rms`) | Jeolojik güven sınıfı | `slip_rate`, `dip`, `rake`, `epistemic_quality` |
| **API Güvenilirliği (EQ-0 Pilot)** | **Yüksek** (HTTP 200, TLS OK, 562 ms) | **Orta** (HTTP 200, TLS OK, 187 ms; sorgu filtre davranışı doğrulanacak) | **Düşük** (HTTPS timeout 45s; yapılandırılmış API yok) | **Yüksek** (HTTP 200, TLS OK, 344 ms) | **Yüksek** (HTTP 200, TLS OK, 844 ms) | Portal HTTP 200; API yok | **Yüksek** (GitHub HTTP 200, TLS OK, 625 ms) |
| **Muğla Araştırma Uygunluğu** | Yüksek ($M \ge 3.0–3.5$ + 2017 Bodrum–Kos) | Çok yüksek (lisans kapısı çözülürse) | Yüksek (HTTPS + lisans kapısı çözülürse) | Yüksek (Doğu Ege offshore kapsamı güçlü) | Çok yüksek (tarihsel referans/uzlaştırma) | Çok yüksek (kara fayları; lisans kısıtlı) | Yüksek (açık lisans; offshore sınırlı) |
| **Türkiye Araştırma Uygunluğu** | Yüksek ($M \ge 3.5+$) | En yüksek (lisans kapısı çözülürse) | Çok yüksek (HTTPS + lisans kapısı çözülürse) | Yüksek | En yüksek (1964–günümüz referans) | En yüksek (lisans kısıtlı) | Yüksek (bölgesel ölçek) |
