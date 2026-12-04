# AFET360 Deprem Modülü — Aktif Fay Veri Kaynakları Lisans ve Erişim Manifestosu (EQ-3)

**Faz:** EQ-3 · **Tarih:** 2026-11-27 · **Otomatik Toplama:** `DISABLED` (`automatic_collection_enabled = false`)

---

## 1. Onaylı ve Doğrulanmış Açık Kaynak: GEM Global Active Faults Database (GEM GAF-DB)

| Alan | Doğrulanmış Değer |
| --- | --- |
| **Kaynak Kodu** | `gem_gaf_db` (`gem-gaf-db-harmonized-v1`) |
| **Resmî Depo** | `https://github.com/GEMScienceTools/gem-global-active-faults` |
| **Sabitlenmiş Commit (Pinned SHA)** | `56816508ad92fd6846dad1163b1c8c01376a2cd1` (`2021-06-24T16:52:24Z`) |
| **Bilimsel Yayın & DOI** | Styron, R., & Pagani, M. (2020). *The GEM Global Active Faults Database*. Earthquake Spectra, 36(1_suppl), 160–180. `doi:10.1177/8755293020944182` |
| **Veri Lisansı (SPDX)** | **`CC-BY-SA-4.0`** (Creative Commons Attribution-ShareAlike 4.0 International) |
| **Lisans Kapsamı Doğrulaması** | `README.md` (satır 12–13) ve `LICENSE.txt` doğrudan incelenerek `CC-BY-SA-4.0` lisansının yalnızca depo kodunu değil, doğrudan **`geojson/gem_active_faults_harmonized.geojson` GIS veri dosyasını** kapsadığı doğrulanmıştır. |
| **Atıf (Attribution) Yükümlülüğü** | Tüm API yanıtlarında, GeoJSON `metadata` bloğunda ve bilimsel raporlarda Styron & Pagani (2020) DOI atfı ve `CC-BY-SA-4.0` ibaresi zorunlu olarak taşınır. |
| **Share-Alike (SA) Yükümlülüğü** | GEM GAF-DB geometrilerinden türetilen kırpılmış/uyarlanmış fay katmanları (`derived_clipped_geometry`, `/faults/geojson`) dağıtıldığında `share_alike_required = true` ve `CC-BY-SA-4.0` altında paylaşım koşulu korunur. |
| **İndirilen Dosya / Boyut / SHA-256** | `gem_active_faults_harmonized.geojson` — **10.622.730 bayt (10,13 MiB)** — `37babb516edfac22b5ae91744495d8546b3ae4676b4d4f68cc77da8222df20e1` |
| **Lisans & Belge Dosyaları** | `LICENSE.txt` (`20.139` bayt, SHA-256 `2baa3b75...`), `README.md` (`14.372` bayt, SHA-256 `ab91b3a8...`) |
| **Toplam Dış Ağ Transferi / Bütçe** | **10,16 MiB** / 50 MiB üst sınır (bütçenin `%20,3`'ü) |
| **Yerel Saklama Konumu (Gitignored)** | `.local/research/earthquake/faults/gem-gaf-v1/` (Git'e ve Graphify girdilerine alınmaz) |

---

## 2. Korunan Lisans ve Erişim Engelleri (Fail-Closed)

EQ-3 kapsamında hiçbir kısıtlı kaynak için lisans veya erişim kapısı kaldırılmamıştır:

| Kaynak | Durum | Lisans / Neden | EQ-3 Erişimi |
| --- | --- | --- | --- |
| **GEM GAF-DB** | `READY_OPEN_LICENSE` | `CC-BY-SA-4.0` (veri dosyası doğrulandı) | **İZİNLİ (İndirildi)** |
| **MTA Diri Fay Haritası** | `BLOCKED_REDISTRIBUTION_RESTRICTED` | Yeniden dağıtım ve otomatik edinim kısıtlı; yazılı MTA izni gerekir | **ENGELLİ (Fail-Closed)** |
| **AFAD TDTH / Fay Servisleri** | `BLOCKED_RIGHTS_UNKNOWN` | Makine-okunur açık yeniden dağıtım lisansı doğrulanmadı | **ENGELLİ (Fail-Closed)** |
| **KOERI (Kandilli)** | `BLOCKED_NO_HTTPS` | Doğrulanmış HTTPS + açık lisanslı API yok | **ENGELLİ (Fail-Closed)** |
| **EFEHR / ESHM20** | `BLOCKED_TLS_CHAIN` | Üst akış TLS sertifika zinciri doğrulaması başarısız | **ENGELLİ (Fail-Closed)** |

Kod düzeyinde `verify_fault_license_gate()` fonksiyonu yalnızca açık onaylı SPDX lisanslarını (`CC-BY-SA-4.0`, `CC-BY-4.0`, `CC0-1.0`, `PUBLIC-DOMAIN`) kabul eder; aksi durumda edinimi reddeder.
