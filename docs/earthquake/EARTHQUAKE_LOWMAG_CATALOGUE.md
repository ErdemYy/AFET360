# AFET360 Deprem Modülü — Muğla Offshore Düşük Magnitüd Ek Kataloğu (`eq4-mugla-offshore-lowmag-v1`)

**Snapshot Kimliği:** `eq4-mugla-offshore-lowmag-v1` · **AOI:** `eq-aoi-mugla-offshore-v1` (`26.5–30.2°E, 35.8–38.0°N`)  
**Dönem:** `2010-01-01T00:00:00Z` – `2026-11-27T16:00:00Z` · **Edinim Alt Sınırı:** `M >= 2.0` (sağlayıcı bildirimi)

---

## 1. Edinim Öncesi Resmî Fizibilite ve Envanter

| Sağlayıcı | Resmî Sayım / Prob | Veri Formatı | Lisans & Kapı | Gerçekleşen İndirilen Kayıt |
| --- | --- | --- | --- | ---: |
| **USGS** | `/count` → `463` olay (`200 OK`) | FDSN GeoJSON | Kamu malı (`net=us` politikası) | **463** |
| **EMSC** | `/count` → `30.386` olay (`200 OK`) | FDSN GeoJSON | `CC-BY-4.0` | **8.707** *(2 yıllık paketlerde sayfa üst sınırı kısıtı; bkz. Bölüm 3)* |
| **ISC** | `/count` `404`; 2019 text probu `2.206` olay (`249,7 KiB`) | FDSN `format=text` | ISC Bulletin (`10.31905/D808B830`) | **41.916** |
| **AFAD / KOERI / MTA / EFEHR** | — | — | `BLOCKED` (fail-closed korundu) | **0** |
| **Toplam** | Tahmini ~24 MiB (< 100 MiB) | — | — | **51.086 sağlayıcı kaydı** |

---

## 2. Gerçekleşen Bütçe, Checkpoint ve Uzlaştırma Özeti

- **Paket & Checkpoint:** `21 / 21` deterministik paket tamamlandı (`0` hata), idempotent resume doğrulandı (`already_completed = 21`, `pending_count = 0`).
- **Ağ Transferi:** **`9,44 MiB`** (`9.894.795` bayt) / `100 MiB` sert bütçe (`%9,4`).
- **Kalıcı Yerel Disk (Gitignored):** **`55,29 MiB`** (`57.972.655` bayt) / `500 MiB` sert bütçe (`%11,1`).
- **Tepe Python RAM:** **`424,75 MiB`** / `2 GiB` sert bütçe (`%20,7`).
- **Uzlaştırma (`eq2.reconcile.v1`, eşikler değiştirilmeden):**
  - `run_id`: `c9e1c1a5-a0de-55e3-96d0-9ed2aeda8bfc`
  - `51.086` sağlayıcı kaydı → **`43.872` canonical olay** (`7.084` çok kaynaklı, `36.788` tek kaynaklı, `67` belirsiz inceleme kuyruğu, `94` fail-closed `PROBABLE_MATCH`, `117` `DISTINCT_EVENT`).
  - `eq2-aegean-v1` (`19.582` kayıt, `11.026` canonical) ve `gem-gaf-db-harmonized-v1` değiştirilmeden korundu.

---

## 3. Bilimsel Şeffaflık & Bilinen Sınırlamalar

1. **$M \ge 2.0$ Alt Sınırı Gerçek $M_c$ Değildir:** `M >= 2.0` filtreli edinim gerçek tamlığın 2.0'ın altında olamayacağını kanıtlamaz; yalnızca `M >= 2.0` rejimi incelenebilir.
2. **EMSC Sayfa Sınırı ve ISC Bülten Gecikmesi:** EMSC'nin 2 yıllık paketlerinde yoğun yıllarda sayfa tavanına (`1.000` olay/istek) takılması nedeniyle EMSC `30.386` yerine `8.707` olay sağlamış; buna karşılık ISC `41.916` olayla 2010–2022 derin düşük magnitüd kapsamını doldurmuş, ancak 2023–2026 döneminde ISC gözden geçirilmiş bülten gecikmesi nedeniyle yıllık sayılar düşmüştür (`2023: 1.115`, `2025: 1.081`, `2026_partial: 1.340`). Bu nedenle 2023–2026 hız düşüşü gerçek sismisite azalışı olarak yorumlanamaz.
3. **EQ-2 Performansı Otomatik Genellenmez:** Düşük magnitüd olaylarında yüksek yoğunluk ve konum belirsizliği nedeniyle `eq2.reconcile.v1` yanlış birleştirme oranının `eq2-aegean-v1` ile aynı olduğu varsayılmaz; belirsiz kuyruk hariç tutma duyarlılığı ayrı raporlanır.

---

## 4. EQ-4 İnceleme Çözümü — Successor Snapshot (`eq4-mugla-offshore-lowmag-v2`)

Mevcut `eq4-mugla-offshore-lowmag-v1` değiştirilmeden korunarak EMSC resmî FDSN `/count` + `limit=1000` sayfalama + adaptif zaman bölme + `CoverageWindowLedger` ile tam kurtarma gerçekleştirilmiştir:

- **EMSC Kapsamı:** `17 / 17` yıllık pencere `COVERAGE_COMPLETE` (`expected_sum = 30.386`, `returned = 30.386`, `unique_emsc_ids = 30.350`, `v1`'deki `8.707` kayıt eksiksiz korundu, `+21.643` yeni EMSC kaydı eklendi; 36 kayıt farkı sayfa içi yinelenen EMSC olay kimliklerinden kaynaklanır).
- **Kaynak Yeniden Kullanımı:** `ISC (41.916)` ve `USGS (463)` kayıtları yeniden indirilmeden doğrulanmış içerik referansıyla korundu.
- **Gerçekleşen Bütçe:** **`15,82 MiB`** yeni ağ transferi (`< 100 MiB`), **`124,93 MiB`** kalıcı disk (`< 500 MiB`), **`641,2 MiB`** tepe Python RAM (`< 2 GiB`).
- **Uzlaştırma (`eq2.reconcile.v1`, eşikler değiştirilmeden):** `72.729` sağlayıcı kaydı (`ISC: 41.916`, `EMSC: 30.350`, `USGS: 463`) → **`48.934` canonical olay** (`23.393` çok kaynaklı, `25.541` tek kaynaklı, `206` belirsiz kuyruk, `260` `PROBABLE_MATCH`, `138` `DISTINCT_EVENT`).
- **ISC 2023–2026 Gecikmesi:** Tam EMSC kapsamına rağmen ISC 2023–2026 gözden geçirilmiş bülten gecikmesi sürdüğünden 2023–2026 toplam sayılarındaki düşüş gerçek sismisite azalması olarak yorumlanmaz.
