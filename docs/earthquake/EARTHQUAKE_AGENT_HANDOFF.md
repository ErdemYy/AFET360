# AFET360 Deprem Modülü — Ajanlar Arası Devir Teslim (EQ-0)

**Tarih:** 27 Kasım 2026 · **Aktif Geliştirme Ajanı:** Google Antigravity  
**İzole Branch:** `antigravity/earthquake-eq0-foundation` · **Base Commit (`main`):** `01c7b99b243de47cac9e4471cf4b19e30781a492`

> **Merge Conflict Koruması:** Bu belge deprem modülüne özeldir. Ana çalışma dizinindeki orman yangını Phase 4A (`antigravity/phase-4a-wildfire-historical-data`, PR #6) ile çakışma yaratmamak için ortak `docs/PROJECT_STATUS.md`, `docs/ROADMAP.md` ve `docs/AGENT_HANDOFF.md` dosyalarına EQ-0 kapsamında dokunulmamıştır.

## 1. Güncel Durum Özeti

| Modül / Faz | Durum | Not |
| --- | --- | --- |
| Wildfire Phase 4A | `IN_PROGRESS / REVIEW_REQUIRED` | Ana worktree'de izole ve dokunulmadı (PR #6 korunur). |
| Wildfire Phase 4B | `NOT_STARTED` | Kullanıcı onayı bekler. |
| **Earthquake EQ-0** | **`REVIEW_REQUIRED`** | Araştırma, denetim, canlı erişim pilotları ve mimari belgeler tamamlandı. |
| **Earthquake EQ-1** | **`NOT_STARTED`** | EQ-0 kabul edilmeden ve kullanıcı açıkça onaylamadan başlatılmaz. |
| Otomatik dış veri toplama | `DISABLED` | Tüm sağlayıcılarda kapalı. |

## 2. EQ-0'da Tamamlananlar

1. **İzole Git Worktree:** Kabul edilmiş `main` (`01c7b99`) üzerinden ayrı worktree ve `antigravity/earthquake-eq0-foundation` dalı oluşturuldu. Ana worktree, `.venv`, checkpoint'ler, Docker volume'ları ve ana `graphify-out/` hiç değiştirilmedi.
2. **Mevcut Altyapı Denetimi:** Phase 2D USGS pilotu (`earthquake.py`, `earthquake_storage.py`, `earthquake_routes.py`, `0007_earthquake_catalog.py`), ortak `science/` sözleşmeleri, PostGIS sorguları ve MapLibre `usgs` katmanı denetlendi; yeniden kullanım ve eksikler belgelendi.
3. **Literatür ve DOI Doğrulaması:** 47 hakemli/teknik yayın (44'ü `doi.org/api/handles/` üzerinden programatik `responseCode=1` ile doğrulandı, 3'ü DOI öncesi klasik) ve 9 resmî kurum standardı/portalı (toplam 56 kaynak) belgelendi.
4. **Sınırlı Canlı Erişim ve TLS Pilotları:** Toplam **33.668 bayt (~32,9 KiB)** dış transferle (bütçe: 50 MiB) katı TLS doğrulaması altında USGS (HTTP 200, v2.8.4), AFAD `servisnet` (HTTP 200, TLS OK), EMSC (HTTP 200, `CC BY 4.0`), ISC (HTTP 200, çok ajanslı), GEM GitHub (`CC-BY-SA-4.0`), MTA (HTTP 200, All Rights Reserved), KOERI (HTTPS timeout / yalnız HTTP), AFAD TDTH (`RemoteDisconnected`) ve EFEHR (`SSL: CERTIFICATE_VERIFY_FAILED`) doğrulandı.
5. **Mimari, Sözleşmeler, Yol Haritası ve Sistem İncelemesi:** 10 modüle özel teknik belge (`docs/earthquake/*.md`) ve 2 EQ-0 raporu (`docs/reports/EQ_0_*.md`) oluşturuldu. Frontend freeze korundu (`apps/web/` sıfır değişiklik).

## 3. Kullanıcı Kararı Gereken Konular (EQ-1 Öncesi)

1. **Coğrafi Kapsam (AOI) Onayı:** Birincil kapsam olarak **Seçenek B (Ege Bölgesi ve Doğu Ege Denizi — `25.0–31.5°E, 35.0–40.5°N`)** + iç içe **Muğla + Yakın Açık Deniz** odak alt-bölgesi önerilmektedir.
2. **Tarihsel Dönem Onayı:** Birincil analiz penceresi **2000–günümüz** (yüksek çözünürlüklü alt pencere **2010–günümüz**) + büyük deprem ($M \ge 5.0$) tektonik bağlamı **1970–günümüz** önerilmektedir.
3. **AFAD / MTA Lisans Kapısı:** Açık lisanslı **USGS + EMSC (`CC BY 4.0`) + ISC** ve **GEM GAF-DB (`CC BY-SA 4.0`)** ile EQ-1–EQ-3'e başlanması; AFAD ve MTA için yazılı kurumsal izin / yerel akademik kullanım kararının ayrıca netleştirilmesi önerilmektedir.
4. **Aday Deprem Hipotezleri (`EQ-H1`–`EQ-H5`):** Ana orman yangını tez hipotezlerinden ayrı olarak onaylanması.
5. **EQ-0 Kabulü ve EQ-1 Başlangıç İzni:** EQ-0 `ACCEPTED` olmadan EQ-1 başlatılmaz.
