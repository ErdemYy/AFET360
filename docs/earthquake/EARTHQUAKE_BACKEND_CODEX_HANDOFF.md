# AFET360 — Deprem Backend → Codex Frontend Devir Belgesi (EQ-BE1)

- **Faz:** EQ-BE1 (Scientific Backend Recovery, Persistence and Completion)
- **Hedef:** EQ-8A–EQ-8F onaylanmış profesyonel frontend tasarımı **değiştirilmeden (`0` dosya değişikliği)** tam kalıcı bilimsel verilere kavuşturulmuştur.
- **Canlı İnceleme Ortamı:** Frontend `http://127.0.0.1:3021/earthquake` · İzole Salt-Okunur API `http://127.0.0.1:18087` · Kalıcı Volume'lu PostGIS `127.0.0.1:55439` (`afet360_eq_runtime_pgdata`, `AutoRemove=false`).

---

## 1. Mevcut Frontend Uyumluluğu ve Değişmeyen API Sözleşmesi

EQ-BE1 kapsamında hiçbir mevcut GET uç noktası kırılmamış, yeni DB migrasyonu gerekmemiş ve `apps/web/` altında **0** dosya değiştirilmiştir. Tüm 28 Deprem Edge tarayıcı testi (önceden engelli 4 EQ-8C testi dahil) mevcut frontend üzerinde **28/28 PASS** vermiştir.

---

## 2. Kurtarılan Canlı Uç Noktalar ve Gerçek Kayıt Envanteri

| Uç Nokta (`/api/v1/earthquakes/...`) | Önceki (EQ-8F) | Güncel (EQ-BE1) | Etkilenen Frontend Yüzeyi | Hak / Kısıt |
| --- | ---: | ---: | --- | --- |
| `analytics/runs`, `analytics/magnitude-frequency`, `analytics/completeness`, `analytics/gutenberg-richter`, `analytics/spatial-completeness` | `0` | **`3` analiz çalışması** (`eq2-aegean-v1`, `mugla-v1`, `mugla-v2`), `12` $M_c$, `3` GR, `15` mekânsal hücre | `/earthquake/seismicity` | `LOCAL_RESEARCH_ONLY` / `PUBLIC_SERVING_FAIL_CLOSED_REQUIRED` |
| `clustering/runs`, `clustering/clusters`, `clustering/clusters/{id}/members`, `clustering/stability`, `clustering/density`, `clustering/spatial-autocorrelation`, `clustering/fault-association` | `0` | **`3` kümelendirme çalışması** (`ST-DBSCAN` `107` küme / `6.834` gürültü / max `928`, `DBSCAN`, `Exact Prim HDBSCAN N=2000`), `162` küme, `15.026` üyelik, `1` kararlılık, `1` KDE, `1` Moran's I, `1` fay-küme | `/earthquake/clustering` | `LOCAL_RESEARCH_ONLY` / `PUBLIC_SERVING_FAIL_CLOSED_REQUIRED` |
| `aftershocks/sequences` | `4` (Sisam eksik) | **`5` kohort / `4` fiziksel ana şok** (yeni çakışmasız `2020_Samos_Izmir_M3.5_R70km_v2`, `186` uygun artçı) | `/earthquake/aftershocks` | `LOCAL_RESEARCH_ONLY` |
| `research-models/evaluations` | `0` | **`5` retrospektif holdout** (`[0.1, 30]` / `(30, 90]`, `CONDITIONAL_SEQUENTIAL_ONE_STEP_LIKELIHOOD`, `fixed_origin_multistep_forecast=false`, `as_of_eligible=false`) | `/earthquake/aftershocks` (`#aftershock-evaluation`) | `LOCAL_RESEARCH_ONLY` |
| `hazard/ground-motion-scenarios` | `0` | **`3` ASB14 GMM senaryosu** (`2017_bodrum_kos_asb14_illustrative_rock`, `2020_samos_izmir_asb14_illustrative_rock`, `unverified_rupture_fail_closed`) | `/earthquake/ground-motion` (`#ground-scenarios`) | `LOCAL_RESEARCH_ONLY` (referans kaya `Vs30=800 m/s`) |
| `hazard/datasets`, `hazard/curves` | Fallback (`0` DB satırı) | Kalıcı DB'de **`1` ESHM20 dataset** + **`2` PGA aşılma tanımı** (`475` / `2475` yıl) | `/earthquake/ground-motion` | `METADATA_VERIFIED_CC_BY_4_0`; EFEHR `BLOCKED_TLS_CHAIN` |
| `faults/proximity` | `0` | **`11.026` Ege 2B WGS84 fay yakınlığı** | `/earthquake/atlas` & `/earthquake/clustering` | GEM `CC-BY-SA-4.0` + ISC yerel |

---

## 3. Codex İçin İsteğe Bağlı Sonraki Frontend Güncelleme Notları (EQ-BE1 Kapsamı Dışı)

Mevcut frontend zaten tüm kurtarılan verileri hatasız göstermektedir. İleride kullanıcı onaylı bir Codex güncellemesi yapıldığında yalnızca şu kozmetik/metinsel güncellemeler değerlendirilebilir:

1. **`apps/web/app/earthquake/sources/catalogue.ts`:** Kaynak Merkezi'ndeki statik kullanılabilirlik tablosunda `EQ-4/EQ-5`, `holdout` ve `GMM senaryoları` satırları hâlâ EQ-8F dönemindeki `FIXTURE_ONLY` / `ARCHIVE_SUMMARY_ONLY` statik etiketini taşıyabilir; yeni canlı DB kayıtlarıyla uyumlu etiket güncellemesi Codex tarafından yapılabilir (`earthquake-research.spec.ts` satır 40 ile birlikte).
2. **`apps/web/app/earthquake/aftershocks/workspace.tsx`:** Yeni çözülmüş Sisam kohortu (`2020_Samos_Izmir_M3.5_R70km_v2`) ve 5 kalıcı holdout değerlendirmesi canlı olarak seçici ve karşılaştırma tablosunda görünmektedir; istenirse eski `60 km` (`184`) vs `70 km` (`186`) duyarlılık notu arayüz açıklamasına eklenebilir.
3. **BFF & Güvenlik Sınırları Korunur:** Same-origin, loopback, GET allowlist, açık etkinleştirme kapısı ve `private, no-store` başlıkları değişmemiştir.
