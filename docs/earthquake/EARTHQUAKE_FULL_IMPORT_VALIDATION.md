# AFET360 — Deprem Tam Veri İçe Aktarım ve İçerik Doğrulama Raporu (EQ-7R)

- **İçe Aktarıcı:** [`scripts/import_earthquake_archives.py`](../../scripts/import_earthquake_archives.py)
- **İzole Veritabanı:** `afet360_eq7r` (`postgis/postgis:17-3.6`, `127.0.0.1:55439`, disk boyutu: **`212,88 MiB`**)
- **Çalışma Süresi:** Run 1 `173,09 s` · Run 2 (idempotent tekrar) `124,92 s` · Toplam doğrulama `324,80 s`
- **OS-Düzeyi İşlem RAM (`GetProcessMemoryInfo`):** Çalışma kümesi `510,50 MiB`, tepe **`1.203,47 MiB`** (`< 2 GiB` tercih edilen / `<= 4 GiB` sert sınır)

## 1. Alan Bazlı Tamlık Matrisi (Completeness Matrix)

| Bilimsel Alan | Arşiv Beklenen | İzinli (`Eligible`) | İçe Aktarılan (`Imported`) | Lisans Hariç (`Rights-Excluded`) | Paylaşımlı / Tekrar | Eksik | Tamlık Durumu |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Sağlayıcı Kayıtları (`eq2-aegean-v1`) | 19.582 | 11.629 | 11.629 | 7.953 (ISC fail-closed) | 0 | 0 | `COMPLETE_ELIGIBLE` |
| Sağlayıcı Kayıtları (`mugla-v1`) | 51.086 | 9.170 | 8.283 yeni | 41.916 (ISC fail-closed) | 887 paylaşımlı | 0 | `COMPLETE_ELIGIBLE` |
| Sağlayıcı Kayıtları (`mugla-v2`) | 72.729 | 30.813 | 20.798 yeni | 41.916 (ISC fail-closed) | 10.015 paylaşımlı | 0 | `COMPLETE_ELIGIBLE` |
| **Toplam Benzersiz Sağlayıcı Revizyonu** | **143.397** | **51.612** | **40.710** | **91.785** (ISC ham) | **10.902** | **0** | **`COMPLETE_ELIGIBLE`** |
| Kanonik Olaylar (`eq2-aegean-v1`) | 11.026 | 11.026 | 11.026 | 0 | 0 | 0 | `COMPLETE` |
| Kanonik Olaylar (`mugla-v1`) | 43.872 | 43.872 | 43.872 | 0 | 0 | 0 | `COMPLETE` |
| Kanonik Olaylar (`mugla-v2`) | 48.934 | 48.934 | 48.934 | 0 | 0 | 0 | `COMPLETE` |
| Eşleştirme Kanıtı & Belirsiz Kuyruk | 44.718 / 660 | 44.718 / 660 | 44.718 / 660 | 0 | 0 | 0 | `COMPLETE` |
| GEM GAF-DB Aktif Faylar & Revizyonlar | 215 / 430 | 215 / 430 | 215 / 430 | 0 | 0 | 0 | `COMPLETE` |
| Ege Fay Yakınlığı (`eq2-aegean-v1`) | 11.026 | 11.026 | **11.026** | 0 | 0 | 0 | `COMPLETE` |
| Muğla v2 Fay Yakınlığı | Önceden hesaplanmadı | On-demand | `0` (ön-hesaplı) | 0 | 0 | 0 | `COMPUTED_ON_DEMAND` (`200 OK`) |
| EQ-4 Sismisite Analizleri (3 snapshot + ızgara) | 3 run / 15 hücre | 3 / 15 | 3 / 15 | 0 | 0 | 0 | `COMPLETE` |
| EQ-5 Kümelendirme & Mekânsal Çalışmalar | 3 run / 162 küme / 15.026 üyelik | 3 / 162 / 15.026 | 3 / 162 / 15.026 | 0 | 0 | 0 | `COMPLETE` |
| EQ-6 Referans Diziler & Artçı Modelleri | 5 dizi / 20 model / 5 eval | 5 / 20 / 5 | 5 / 20 / 5 | 0 | 0 | 0 | `COMPLETE` (`REJECTED_SUPERCRITICAL` + `INSUFFICIENT_SAMPLE` dahil) |
| EQ-6 GMM Senaryoları & ESHM20 Metadata | 3 GMM + 1 ESHM20 + 4 eğri | 8 kayıt (6 tablo satırı) | 6 (`3 GMM + 1 ESHM20 + 2 benzersiz eğri`) | 0 | 0 | 0 | `COMPLETE` |

> **EQ-6 Dizi & Model Durumları:** `2017_Bodrum_Kos_M2.0` (3.187 artçı — Bodrum–Kos büyüklük duyarlılığı kohortu, ayrı fiziksel deprem değil) ve `2017_Bodrum_Kos_M3.0` (465) → ETAS `VALID_SUBCRITICAL`; `2020_Samos_Izmir_M3.5` (186) ve `2017_Lesvos_Midilli_M3.5` (53) → ETAS **`REJECTED_SUPERCRITICAL`**, Omori `VALID`; `2019_Denizli_Bozkurt_M3.5` (7) → Omori & ETAS **`INSUFFICIENT_SAMPLE`**, Poisson tabanı; `unverified_rupture_fail_closed` → **`INSUFFICIENT_GROUND_MOTION_INPUTS`**.

## 2. İçerik Düzeyinde İdempotency ve Backup/Restore Doğrulaması

- **Run 1 ↔ Run 2:** `28/28` tablo satır sayısı birebir eşit (`counts_match = true`) ve `10/10` alanın SHA-256 içerik özeti birebir eşit (`content_checksums_match = true`).
- **`pg_dump -Fc` → `pg_restore` (`afet360_eq7r_restored`):** `28/28` tablo satır sayısı birebir eşit (`backup_restore_counts_match = true`) ve `10/10` alanın SHA-256 içerik özeti birebir eşit (`backup_restore_content_checksums_match = true`).
- **Salt-okunur rol (`afet360_app`):** `DELETE FROM science.earthquake_sequences` engellendi (`readonly_role_write_blocked = true`).

## 3. Yüksek Çözünürlüklü `perf_counter` Benchmark (Tam `212,88 MiB` DB)

Önceki `p50 = 0.0 ms` ölçümünün Windows `time.monotonic()` 15,6 ms çözünürlük artifaktı olduğu doğrulandı; `time.perf_counter()` ile gerçek alt-milisaniye ölçümler alındı (8 uç nokta × 24 istek, ortalama `32.667 bayt`):

| Eşzamanlılık | İstek | Hata | RPS | p50 (ms) | p95 (ms) | Max (ms) | Hedef (`p95 <= 1000 ms`) |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `1` | 24 | 0 | 12.81 | **8.532** | **563.705** | 653.196 | `PASS` |
| `3` | 24 | 0 | 31.29 | **10.265** | **686.635** | 718.674 | `PASS` |
| `5` | 24 | 0 | 32.41 | **18.901** | **599.939** | 660.811 | `PASS` |
