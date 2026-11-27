# AFET360 Deprem Modülü — Aday Veri Sözleşmeleri ve Çok Kaynaklı Uzlaştırma Tasarımı (EQ-0)

Bu belge, mevcut AFET360 bilimsel çekirdek mimarisi (`science.source_revisions`, `science.provenance_records`, `science.observations`, `science.hazard_events`) üzerine kurulan **EQ-1 uygulanan deprem veri sözleşmelerini** (`apps/api/afet360_api/earthquake/contracts.py`) ve EQ-2 için tasarlanan **çok kaynaklı olay uzlaştırma (multi-source event reconciliation)** stratejisini tanımlar. EQ-1'de `EarthquakeResearchAOI`, `EarthquakeProviderRecord` ve `CanonicalEarthquakeEvent` Pydantic sözleşmeleri uygulanmış, ancak çok kaynaklı kayıtlar topluca birleştirilmemiştir (`canonical_event_id=None`).

---

## 1. Aday Deprem Veri Sözleşmesi (`EarthquakeProviderRecord` ve `CanonicalEarthquakeEvent`)

Orijinal sağlayıcı kayıtları (`EarthquakeProviderRecord`) ile çok kaynaklı uzlaştırma sonucu üretilen birleşik bilimsel olay (`CanonicalEarthquakeEvent`) **kesinlikle ayrı varlıklardır**. Orijinal sağlayıcı kayıtları değiştirilmez ve silinmez (append-only).

### 1.1 Sağlayıcı Olay Kaydı Alanları (`EarthquakeProviderRecord`)

| Alan | Tip / Birim | Zorunluluk | Bilimsel ve Teknik Semantik |
| --- | --- | --- | --- |
| `provider_record_id` | UUIDv5 | Zorunlu | `uuid5(dataset_id, provider_event_id + ":" + content_checksum)` |
| `provider_event_id` | `str` (`<=100`) | Zorunlu | Sağlayıcının özgün olay kimliği (ör. USGS `us20009ynd`, EMSC `20170720_0000091`, ISC `610790782`). |
| `canonical_event_id` | `UUID \| null` | Opsiyonel | Yalnızca doğrulanmış uzlaştırma eşleşmesi (`MATCHED`) sonrası bağlanır; belirsiz eşleşmede otomatik atanmaz. |
| `source_agency` | `str` | Zorunlu | Çözümü üreten otorite/ağ kodu (ör. `us`, `AFAD`, `KOERI`, `EMSC`, `ISC`, `GCMT`). |
| `origin_time` | `timestamptz` (UTC) | Zorunlu | Depremin oluş zamanı (ISO 8601 UTC offsetli). |
| `origin_time_uncertainty_s` | `float \| null` (sn) | Opsiyonel | Oluş zamanı standart hatası (yalnız sağlayıcı bildiriyorsa; uydurulmaz). |
| `latitude` | `float` (`[-90, 90]`) | Zorunlu | WGS84 (`EPSG:4326`) enlem. |
| `longitude` | `float` (`[-180, 180]`) | Zorunlu | WGS84 (`EPSG:4326`) boylam (GeoJSON sırası `[lon, lat]`). |
| `depth_km` | `float \| null` (km) | Opsiyonel | Hiposantr derinliği. **Eksik derinlik `0` ile doldurulmaz (`null` kalır).** |
| `depth_fixed` | `bool \| null` | Opsiyonel | Sağlayıcının sabit varsayılan derinlik (ör. 10 km / 7 km) atadığı biliniyorsa `true`; gerçek derinlik ölçümü gibi sunulmaz. |
| `magnitude` | `float \| null` | Opsiyonel | Sağlayıcının raporladığı ham büyüklük değeri. |
| `magnitude_type` | `str \| null` | Opsiyonel | Ham ölçek kodu (`mww`, `mw`, `ML`, `mb`, `Ms`, `Md` vb.). **Ölçekler birbirine eşitlenmez.** |
| `magnitude_uncertainty` | `float \| null` | Opsiyonel | Büyüklük standart hatası (`magError`), yalnız kaynak veriyorsa. |
| `horizontal_uncertainty_km` | `float \| null` (km) | Opsiyonel | Yatay konum belirsizliği (`horizontalError` veya hata elipsi yarı-ekseni). |
| `vertical_uncertainty_km` | `float \| null` (km) | Opsiyonel | Düşey/derinlik belirsizliği (`depthError`). |
| `event_type` | `str` | Zorunlu | Olay sınıfı (`earthquake`, `quarry blast`, `explosion`, `induced`, `unknown`). Doğal tektonik analizlerde insan kaynaklı olaylar ayrıştırılır. |
| `review_status` | `enum` | Zorunlu | `AUTOMATIC`, `REVIEWED`, `PRELIMINARY`, `FINAL`, `DELETED`, `UNKNOWN`. |
| `station_count` | `int \| null` | Opsiyonel | Lokasyonda kullanılan istasyon sayısı (`nst`). |
| `azimuthal_gap_deg` | `float \| null` (`[0, 360]`) | Opsiyonel | En büyük istasyon azimutal boşluğu (`gap`); açık deniz olaylarında yüksek olur. |
| `rms_residual_s` | `float \| null` (sn) | Opsiyonel | Varış zamanı karekök ortalama kalıntısı (`rms`). |
| `retrieved_at` | `timestamptz` (UTC) | Zorunlu | AFET360'ın sağlayıcıdan HTTP yanıtını aldığı zaman. |
| `published_at` | `timestamptz \| null` (UTC) | Opsiyonel | Sağlayıcının ilgili revizyonu ilk yayımladığı **kanıtlı** zaman; kanıt yoksa `null` ve `as_of_eligible=false`. |
| `updated_at` | `timestamptz \| null` (UTC) | Opsiyonel | Sağlayıcının revizyon güncelleme zamanı (USGS `updated`, EMSC `lastupdate`). |
| `source_revision_id` | `UUID` | Zorunlu | Mevcut `science.source_revisions.id` FK'sı (değişmez içerik sürümü). |
| `provenance_id` | `UUID` | Zorunlu | Mevcut `science.provenance_records.id` FK'sı (normalizasyon ve ham yanıt SHA-256 izi). |

### 1.2 Zorunlu Veri Bütünlüğü Kuralları
1. **Magnitüd Dönüşüm Ayrımı:** `magnitude` ve `magnitude_type` daima ham olarak saklanır. İleride (`EQ-4`) bilimsel analiz için homojenleştirilmiş $M_w^{\text{eq}}$ türetilirse, bu değer ayrı bir türetilmiş tabloda (`derived_mw`, `conversion_model_ref`, `conversion_sigma`) tutulur; ham kayıt asla ezilmez.
2. **Derinlik Koruma Kuralı:** `depth_km is None` → `null` (asla `0.0`). Sağlayıcı `depth=10.0` ve `depth_error=null` (veya sabit derinlik bayrağı) döndürdüğünde bu durum kalite bayrağı (`FIXED_OR_DEFAULT_DEPTH_SUSPECTED`) ile işaretlenir.
3. **Revizyon Değişmezliği:** Bir sağlayıcı aynı `provider_event_id` için farklı büyüklük/konum/durum döndürdüğünde eski satır güncellenmez; yeni `SourceRevision` ve yeni `EarthquakeProviderRecord` eklenir. Sınırlı bir sorgu sonucundan bir olayın kaybolması silme kanıtı sayılmaz.

---

## 2. Çok Kaynaklı Olay Uzlaştırma (Multi-Source Event Reconciliation) Stratejisi

Aynı fiziksel deprem farklı ajanslar tarafından farklı değerlerle raporlanır. EQ-0 canlı pilotunun **20 Temmuz 2017 Bodrum–Kos** depremi için ürettiği gerçek kanıt bunu açıkça göstermektedir:

| Sağlayıcı | Provider Event ID | Origin Time (UTC) | Konum (Lat, Lon) | Derinlik (km) | Magnitüd | Mag Type |
| --- | --- | --- | --- | --- | --- | --- |
| **USGS NEIC** | `us20009ynd` | `2017-07-20T22:31:11Z` | Gökova açıkları | ~7–10 | `6.6` | `mww` |
| **EMSC** | `20170720_0000091` | `2017-07-20T22:31:11Z` | Gökova açıkları | ~10 | `6.6` | `mw` |
| **ISC (GCMT)** | `610790782` | `2017-07-20T22:31:11.642Z` | `36.9674, 27.4232` | `10.2` | `6.64` | `MW` |

### 2.1 Aday Eşleştirme Algoritması (`ReconciliationProtocol v1`)

1. **Ön Filtreleme (Blocking):**
   - Zaman farkı: $|\Delta t| \le 15\text{ sn}$ (tarihsel 1900–1970 dönemi için ayrı geniş tolerans protokolü $\le 60\text{ sn}$).
   - Jeodezik yatay mesafe (WGS84 elipsoit): $\Delta d \le 50\text{ km}$ (açık deniz veya yüksek `horizontal_uncertainty_km` durumunda $\max(50\text{ km}, 2 \cdot (\sigma_{h1} + \sigma_{h2}))$).
   - Magnitüd farkı: $|\Delta M| \le 1.0$ (farklı magnitüd ölçekleri arası doğal sapma payı; `magnitude` null ise ağırlıksız bırakılır).
   - Derinlik farkı: Sadece her iki kaynakta da sabitlenmemiş (`depth_fixed != true`) derinlik varsa ikincil skor bileşeni olarak kullanılır (derinlik belirsizliği yatay belirsizlikten çok daha yüksek olduğu için tek başına dışlama kriteri yapılmaz).
2. **Bileşik Benzerlik ve Karar Sınıfları:**
   - **Kimlik Çapraz Referansı (`EXACT_CROSS_REF`):** USGS `ids` veya ISC `ContributorID` içinde diğer sağlayıcının `provider_event_id` değeri geçiyorsa yüksek güvenle eşleştirme adayı.
   - **`MATCHED` (Otomatik Bağlama):** $|\Delta t| \le 5\text{ sn}$, $\Delta d \le 25\text{ km}$, $|\Delta M| \le 0.6$ ve aynı pencerede ikinci bir rakip aday (1-to-1 benzersizlik) **yoksa**.
   - **`AMBIGUOUS_REVIEW_REQUIRED` (Otomatik Birleştirilmez):** Eşik sınırına yakın ($5 < |\Delta t| \le 15\text{ sn}$ veya $25 < \Delta d \le 50\text{ km}$), ya da yoğun artçı fırtınasında bir kaydın birden fazla adaya eşleşmesi (many-to-many çakışma) durumunda **otomatik birleştirme yapılmaz**; kayıt `reconciliation_candidates` tablosunda inceleme kuyruğuna alınır.
   - **`UNMATCHED` (Tek Kaynaklı Canonical):** Yalnızca bir sağlayıcıda bulunan olay kendi canonical kaydını oluşturur (`provider_count=1`).

### 2.2 Tercihli Çözüm (Preferred Origin / Magnitude) Kuralı
`CanonicalEarthquakeEvent` tek bir "sentetik ortalama" koordinat üretmez (iki farklı lokasyonun ortalaması fiziksel olmayan bir noktaya düşebilir). Bunun yerine, sürümlenmiş ve denetlenebilir bir **otorite öncelik politikası** ile `preferred_provider_record_id` işaret edilir ve tüm bağlı sağlayıcı kayıtları (`member_record_ids[]`) birlikte sunulur:
- Tarihsel gözden geçirilmiş dönem (~24 aydan eski): `ISC (REVIEWED)` → `USGS (REVIEWED, mww)` → `EMSC` (ve lisans sağlanırsa yerel yüksek çözünürlüklü `AFAD`).
- Yakın gerçek zamanlı / son 24 ay: `USGS (REVIEWED)` → `EMSC` (lisans sağlanırsa `AFAD` yerel $M < 4.0$ için).

### 2.3 Yanlış Birleştirme (False Merge) ve Mükerrer Olay (Duplicate) Riskleri
- **Yanlış Birleştirme Riski:** Büyük ana şok sonrası ilk dakikalarda saniyeler içinde arka arkaya gelen artçılar (doublet/triplet) tek olay gibi birleştirilebilir. **Azaltım:** Bire-bir eşleştirme kısıtı (Hungarian/greedy ağırlıklı eşleme), artçı penceresinde daha sıkı $\Delta t$ ve çoklu adayda `AMBIGUOUS_REVIEW_REQUIRED` zorunluluğu.
- **Mükerrer Olay Riski:** Farklı ağların açık denizdeki aynı depremi 30–40 km farklı konumlandırması iki ayrı deprem sayılmasına yol açabilir (sismisite hızı ve $a$-değeri şişer). **Azaltım:** Uzlaştırma raporu, `AMBIGUOUS` oranını ve tek kaynaklı vs. uzlaştırılmış katalog duyarlılık analizini (`EQ-4`) birlikte raporlar.
