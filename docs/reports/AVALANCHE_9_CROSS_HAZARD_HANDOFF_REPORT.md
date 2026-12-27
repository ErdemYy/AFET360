# AFET360 — AVALANCHE-9 Çapraz Afet Devir Sözleşmeleri Raporu (`AVALANCHE_9_CROSS_HAZARD_HANDOFF_REPORT`)

**Tarih:** 27 Aralık 2026 · **Kapsam:** Diğer afet modüllerinde `0` runtime değişikliği; salt okunur sözleşme ve merkezi platform entegrasyon gereksinimleri.

## 1. Altı Çapraz Afet Devir Sözleşmesi Denetimi

| Hedef / Kaynak Modül | Yön | Paylaşılan Bilimsel Bağlam | Runtime Durumu | Yasaklı Kullanım Koruması |
| --- | --- | --- | --- | --- |
| **Meteorology (MET-7 / MET-8)** | `MET → AV` | Kar, sıcaklık, rüzgâr, GHCN/ISD (`59`/`14` istasyon) ve NWP/ensemble (`AvalancheMeteorologicalFeatureHandoff`) | `READ_ONLY_REUSE_AND_CONTRACT` | Vadi istasyonu yüksek irtifa yamacı gibi sunulmaz; ham ensemble oranı kalibre olasılık değildir |
| **Drought (DR-6R)** | `DR → AV` | 444 aylık ulusal ERA5-Land `sd`, `sde`, `rsn`, `sf`, `smlt` (`8.258` geçerli kara hücresi) | `READ_ONLY_REUSE_VERIFIED` | Aylık `~9 km` makro kar depolaması günlük kar paketi stabilitesi değildir |
| **Landslide (LS-1 / LS-3)** | `LS ↔ AV` | Ortak 30 m Copernicus DEM GLO-30 paftaları (Rize/Kaçkar) ve topografya türetimi | `READ_ONLY_REUSE_VERIFIED` | Heyelan statik duyarlılığı çığ PRA'sı yerine kullanılamaz |
| **Flood (FL-1 / FL-3)** | `AV ↔ FL` | Ortak 81 il/havza mekânsal çerçevesi ve kar erimesi / Rain-on-Snow hidrolojik bağlamı | `CONTRACT_ONLY` | Çığ güzergâhı taşkın hidrodinamik modeli değildir |
| **Earthquake (EQ-0)** | `EQ ↔ AV` | Ortak coğrafi çerçeve ve OSM/WorldPop maruziyet varlık şemaları | `CONTRACT_ONLY` | Sismik tetiklemeli çığ veya yapısal hasar tahmini yapılmaz |
| **Wildfire (WF)** | `WF ↔ AV` | Ortak Muğla Copernicus DEM GLO-30 (6 pafta) ve ESA WorldCover 10 m katalogları | `READ_ONLY_REUSE_VERIFIED` | Orman örtüsü tek başına çığ koruyucu orman işlevini kanıtlamaz |

## 2. Gelecek Merkezi Platform Entegrasyon Gereksinimleri

1. **Merkezi Ingestion & Provenance Katmanı:** Tekil transfer defteri, TLS zorunluluğu, streaming SHA-256 ve strict-as-of vintage kaydı.
2. **Merkezi Source Registry:** Tüm modüller için ortak 7-boyutlu fail-closed lisans/izin/kimlik doğrulama kapısı.
3. **Merkezi Geography Registry:** Tekil 81 il (`geoBoundaries-TUR-ADM1`) + ulusal 118-pafta DEM indeksi + havza/dağlık kütle crosswalk katmanı.
4. **Merkezi Exposure Registry:** OSM ODbL-1.0 ve WorldPop 100 m varlık katmanlarının tekil sürümle tüm afet modüllerine salt okunur servisi (sıfır mükerrer indirme).
