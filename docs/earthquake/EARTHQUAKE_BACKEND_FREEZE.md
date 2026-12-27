# AFET360 — Deprem Backend Nihai Dondurma Belgesi (Earthquake Backend Freeze)

- **Durum:** `EQ-0..EQ-7` `ACCEPTED / CLOSED` · **`EQ-7R` `ACCEPTED / CLOSED`**
- **Ertelenen / Başlatılmayan Fazlar:** `EQ-8` = **`NOT_STARTED — DEFERRED_UNTIL_USER_CODEX_APPROVAL`** · `EQ-9` = **`NOT_STARTED`**
- **Wildfire İzolasyonu:** Ana wildfire çalışma ağacı (`C:\Users\Erdem\Documents\AFET360`, `antigravity/phase-4a-wildfire-historical-data`, PR `#6`) ve çalışan veri edinim süreçleri üzerinde **0 müdahale**.
- **Frontend Dondurma:** `apps/web/` üzerinde **0 dosya değişikliği**.
- **Otomatik Veri Toplama / Scheduler:** `DISABLED` (`automatic_collection_enabled = false`).

## 1. Dondurulmuş Referans Kimlikleri ve Doğrulama Kanıtları

| Kalem | Doğrulanmış Değer |
| --- | --- |
| Çalışma Ağacı | `C:\Users\Erdem\Documents\AFET360-Earthquake` |
| Dal & Draft PR | `antigravity/earthquake-eq0-foundation` · Draft PR `#7` (`main` merge yapılmadı) |
| Kabul Edilmiş EQ-7R Review Head | `bed0b22cd22b1f1bc7136b14c8514f0176c9cec7` |
| Review CI Kanıtı | GitHub Actions `46161331685` (`AFET360 quality` — **19/19 PASS / SUCCESS**) |
| Test Sonuçları | `261/261` Pytest · `12/12` Vitest · `3/3` Playwright · `19/19` Review CI |
| Canlı Salt-Okunur API Kapsamı | **`63/63`** GET uç noktası (`61` HTTP `200 OK` + `2` beklenen boş Phase 2D HTTP `404`, `0` hata) |
| İzinli Sağlayıcı Revizyonları | **`40.710`** benzersiz EMSC+USGS revizyonu (`source_revisions`, `provenance_records`, `observations`, `earthquake_provider_records`) |
| Snapshot-Bazlı Kanonik Üyelik | **`103.832`** (`11.026 + 43.872 + 48.934`; **bağımsız benzersiz fiziksel deprem sayısı DEĞİLDİR**, aynı fiziksel olay birden fazla snapshot içinde yer alabilir) |
| Aktif Faylar & Yakınlık | **`215`** GEM GAF-DB segmenti (`CC-BY-SA-4.0`) + **`11.026/11.026`** Ege 2B WGS84 yakınlık sonucu |
| İdempotency & Backup/Restore | **`28/28`** tablo satır sayısı + **`10/10`** SHA-256 içerik özeti birebir eşit (Run 1 = Run 2 = `pg_restore`) |
| İzole DB & Performans | `212,88 MiB` PostGIS (`127.0.0.1:55439`), `p50 = 8,5–18,9 ms`, `p95 = 563,7–686,6 ms <= 1000 ms`, tepe OS RAM `1.203,47 MiB` |

## 2. Bilimsel Snapshot Kimlikleri

| Snapshot Etiketi | Kapsam | Kanonik Üyelik | İzinli Sağlayıcı Kaydı | Hariç Tutulan ISC Ham | Varsayılan Rol |
| --- | --- | ---: | ---: | ---: | --- |
| `eq2-aegean-v1` | Bölgesel Ege (1970–2026, `M >= 3.5`) | `11.026` | `11.629` | `7.953` | Bölgesel Ege & `11.026` ön-hesaplı fay yakınlığı |
| `eq4-mugla-offshore-lowmag-v1` | Muğla Açıkları (`M >= 2.0`, v2 ebeveyni) | `43.872` | `9.170` (`8.283` yeni) | `41.916` | Bilimsel yeniden üretilebilirlik geçmiş sürümü |
| `eq4-mugla-offshore-lowmag-v2` | Muğla Açıkları (`M >= 2.0`, EMSC 17/17 tam) | `48.934` | `30.813` (`20.798` yeni) | `41.916` | **Varsayılan Codex EQ-8 Muğla snapshot'ı** |

## 3. Bilimsel Lisans ve Veri Bütünlüğü Denetimi (ISC Fail-Closed Kapısı)

EQ-7R kapanış denetiminde, yerel bilimsel arşivdeki ISC ham kayıtlarının (`product_id = isc-bulletin-text-v1`, `rights_status = ACADEMIC_CITATION_REQUIRED`) `may_persist_isc("isc-bulletin-text-v1") = False` kapısıyla `earthquake_provider_records` tablosundan hariç tutulmasına karşın (`91.785` ham ISC satırı dışlandı), yerel uzlaştırma motorunun (`reconcile_catalog`) ürettiği ISC katkılı kanonik olayların ve eşleştirme kanıtlarının izole yerel araştırma veritabanına aktarıldığı bağımsız olarak doğrulanmıştır. Aşağıdaki 6 hak boyutu ayrı ayrı kayda alınmıştır:

| Hak / Yükümlülük Boyutu | Doğrulanmış Durum | Politika ve Zorunlu Sınır |
| --- | --- | --- |
| 1. Yerel bilimsel analiz hakkı | `ALLOWED_LOCAL_ACADEMIC_RESEARCH` | ISC On-line Bulletin yerel akademik analiz için kullanılabilir; mevcut yerel arşivler silinmez. |
| 2. Ham kayıt kalıcı saklama hakkı | `FAIL_CLOSED_EXCLUDED` | `may_persist_isc("isc-bulletin-text-v1") = False`; `91.785` ISC ham satırı DB'ye yazılmaz. |
| 3. Türetilmiş katalog saklama hakkı | `LOCAL_ISOLATED_RESEARCH_ONLY` | ISC katkılı kanonik olaylar ve türetilmiş EQ-4/5/6 çıktıları yalnızca yerel izole araştırma DB'sinde tutulur; kamusal yeniden dağıtım varsayılmaz. |
| 4. API üzerinden kamusal sunum hakkı | `PUBLIC_SERVING_FAIL_CLOSED_REQUIRED` | Mevcut `127.0.0.1:18087` yalnızca yerel izole araştırma sunumudur. Kamusal/harici API açılmadan önce ISC katkılı kanonik/türetilmiş kayıtlar için açık yeniden dağıtım hakkı onayı veya ISC-hariç kamusal projeksiyon filtresi zorunludur. |
| 5. Eşleştirme kanıtı sunum hakkı | `LOCAL_RESEARCH_ONLY` | `44.718` eşleştirme kanıtı ve `660` belirsiz çift ISC kimlik referansı içerir; kamusal sunumda fail-closed filtre zorunludur. |
| 6. Zorunlu atıf yükümlülükleri | `MANDATORY_ATTRIBUTION` | **ISC** (`doi:10.31905/D808B830`, `2023–2026` bülten gecikme uyarısı), **EMSC** (`CC-BY-4.0`), **USGS NEIC** (`Public Domain`, `net=us`), **GEM GAF-DB** (`CC-BY-SA-4.0` share-alike, `doi:10.1177/8755293020944182`), **ESHM20** (`CC-BY-4.0`, `doi:10.12686/eshm20-main-datasets`). |

## 4. Arşiv Envanteri vs. DB İçe Aktarım Kapsamı ve Kalan Bilimsel Sınırlamalar

1. **EQ-4 Analitik Kohortları (`14` kohort vs. `3` DB çalıştırması):**
   - İzole PostGIS'te 3 birincil snapshot çalıştırması (`eq2-aegean-v1`, `eq4-mugla-offshore-lowmag-v1`, `eq4-mugla-offshore-lowmag-v2`) ve `15` mekânsal tamlık hücresi kalıcıdır.
   - Yerel EQ-4 özet raporlarında yer alan ek alt-kohort duyarlılık analizleri (`MB_FAMILY`, `MW_FAMILY` kırılımları ve alt-dönem kesitleri) DB'de tam çalıştırma olarak yeniden üretilmemiştir; durumları **`NOT_PERSISTED_IN_DB (ARCHIVE_SUMMARY_ONLY)`** olarak işaretlenmiştir.
2. **EQ-5 Kümelendirme Çalıştırmaları (`7` kohort çalıştırması vs. `3` DB çalıştırması):**
   - İzole PostGIS'te 3 birincil Ege kümelendirme çalıştırması (`ST-DBSCAN`, `DBSCAN`, `Exact Prim HDBSCAN N=2000`), kararlılık, KDE, Moran's I ve fay-küme yakınlığı kalıcıdır.
   - `eq5_scientific_studies_summary.json` içindeki 4 Muğla v2 kümelendirme çalıştırması ve 7 referans dizi kümelendirme özeti **`NOT_PERSISTED_IN_DB (ARCHIVE_SUMMARY_ONLY)`** olarak bırakılmıştır.
3. **2020 Sisam–İzmir `184` vs. `186` Olay Sayısı Farkı:**
   - Fark tutarsızlık değil, açık parametre semantiğidir: `eq6_scientific_studies_summary.json` (EQ-6 çalışması) `spatial_radius_km = 60.0` (ana şok `37.9051°N, 26.7559°E`) ile **`184`** uygun artçı üretirken; `scripts/import_earthquake_archives.py` `spatial_radius_km = 70.0` (`37.90°N, 26.79°E`) ile **`186`** uygun artçı üretmiştir (her ikisi de `eq2-aegean-v1`, `90` gün, `M >= 3.5`; her ikisinde de ETAS `REJECTED_SUPERCRITICAL`, Omori `VALID`).
4. **Korunan Bilimsel ve Kaynak Kapıları:**
   - `official_warning = false`, `official_early_warning = false`, `as_of_eligible = false`, `deterministic_earthquake_prediction = false`.
   - Bloklu kaynaklar: `AFAD` (`BLOCKED_RIGHTS_UNKNOWN`), `KOERI` (`BLOCKED_NO_HTTPS`), `MTA` (`BLOCKED_REDISTRIBUTION_RESTRICTED`), `EFEHR` (`BLOCKED_TLS_CHAIN`).
   - `EQ-H1 = NOT_YET_PROVEN`, `EQ-H2 = PARTIALLY_SUPPORTED`, `EQ-H3 = PARTIALLY_SUPPORTED` (2B yüzey izi, tektonik nedensellik değildir).

## 5. Tekrar Üretilebilir İzole Çalışma Zamanı ve Codex Handoff Konumu

- **İzole Runtime CLI:** [`scripts/earthquake_runtime.py`](../../scripts/earthquake_runtime.py) (`start` / `import` / `serve` / `health` / `status` / `stop`; Windows `asyncio.SelectorEventLoop`, salt-okunur `afet360_app`, port `127.0.0.1:18087`, PostGIS `127.0.0.1:55439`). Freeze anında izole deprem konteynerleri kapalıdır (çalışan dış servis yok).
- **Codex EQ-8 Handoff Belgesi:** [`docs/earthquake/EARTHQUAKE_CODEX_FRONTEND_HANDOFF.md`](EARTHQUAKE_CODEX_FRONTEND_HANDOFF.md)
- **OpenAPI 3.1 Sözleşmesi:** [`docs/earthquake/contracts/earthquake_openapi_eq7.json`](contracts/earthquake_openapi_eq7.json)
- **Yetenek Matrisi:** [`docs/earthquake/EARTHQUAKE_CAPABILITY_MATRIX.md`](EARTHQUAKE_CAPABILITY_MATRIX.md)
- **Tam Arşiv Envanteri & Doğrulama:** [`EARTHQUAKE_FULL_ARCHIVE_INVENTORY.md`](EARTHQUAKE_FULL_ARCHIVE_INVENTORY.md) · [`EARTHQUAKE_FULL_IMPORT_VALIDATION.md`](EARTHQUAKE_FULL_IMPORT_VALIDATION.md)
