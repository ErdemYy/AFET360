# AFET360 — Codex EQ-8 Deprem Frontend Devir Belgesi (Frontend Handoff)

- **Hedef Faz:** `EQ-8` (`NOT_STARTED — DEFERRED_UNTIL_USER_CODEX_APPROVAL` — yalnızca kullanıcı açıkça Codex'e geçiş onayı verdiğinde başlatılacaktır)
- **Backend Sorumlusu:** Google Antigravity (`EQ-0..EQ-6 ACCEPTED / CLOSED`, `EQ-7 / EQ-7R REVIEW_REQUIRED`, backend handoff **DONDURULDU**)
- **Frontend Sorumlusu:** Codex (UI/UX, tasarım sistemi, harita/3B arazi, etkileşimli grafikler, çoklu dil, tema)
- **Frontend Dondurma Kanıtı:** `apps/web/` üzerinde **0 dosya değişikliği** yapılmıştır.
- **Varsayılan Snapshot Seçimi:**
  - Muğla düşük-büyüklük odaklı varsayılan frontend snapshot'ı: **`eq4-mugla-offshore-lowmag-v2`** (`48.934` kanonik olay, EMSC 17/17 kurtarma tam, ISC 2023–2026 bülten gecikmesi uyarısı ile).
  - Bölgesel Ege görünümü snapshot'ı: **`eq2-aegean-v1`** (`11.026` kanonik olay, `11.026/11.026` ön-hesaplı 2B fay yakınlığı).
  - Yeniden üretilebilirlik geçmiş sürümü: **`eq4-mugla-offshore-lowmag-v1`** (`43.872` kanonik olay, v2 ebeveyni — varsayılan olarak gizli, sürüm karşılaştırma seçicisinde erişilebilir).

## 1. Mevcut Web Yığını ve Tasarım Sistemi Uyumu

Mevcut `@afet360/web` (`apps/web/package.json`) sabitlenmiş yığını:
- **Framework:** `Next.js 16.4.6` (App Router), `React 19.3.1`, `TypeScript 5.9.3`
- **Harita / 3B Arazi:** `maplibre-gl 6.19.0` (mevcut `apps/web/app/workspace/map-view.tsx` ve `terrain.tsx` kalıpları)
- **İkonlar & Şema Doğrulama:** `lucide-react 1.76.0`, `zod ^4.2.0`
- **Testler:** `Vitest 5.1.1` (12 mevcut test), `Playwright 1.65.1` (3 mevcut E2E test)
- **Yerelleştirme & Tema:** TR (birincil) + EN (ikincil) dil desteği (`apps/web/app/workspace/strings.ts` yapısıyla uyumlu); koyu/açık tema token uyumu (`globals.css`, `workspace.css`); erişilebilirlik (WCAG AA kontrast, klavye navigasyonu, duyarlı masaüstü/tablet/mobil düzen).

## 2. Tek Komutlu Backend Çalıştırma (`scripts/earthquake_runtime.py`)

```powershell
$py = "C:\Users\Erdem\Documents\AFET360\.venv\Scripts\python.exe"
$rt = "C:\Users\Erdem\Documents\AFET360-Earthquake\scripts\earthquake_runtime.py"
& $py $rt start   # İzole PostGIS (127.0.0.1:55439) + Alembic upgrade head
& $py $rt import  # 3 snapshot + 40.710 sağlayıcı revizyonu + 11.026 proximity + EQ-4/5/6
& $py $rt serve   # Salt-okunur FastAPI (afet360_app, 127.0.0.1:18087, Windows SelectorEventLoop)
& $py $rt health  # /health/ready + /api/v1/earthquakes/capabilities
& $py $rt stop    # Temiz kapatma
```

- Makine-okunur OpenAPI 3.1 sözleşmesi: [`contracts/earthquake_openapi_eq7.json`](contracts/earthquake_openapi_eq7.json) (`63` salt-okunur `GET` uç noktası; `61` `200 OK` + `2` beklenen boş Faz 2D `404`).
- Yetenek ve uyarı keşfi (uygulama açılışında 1 kez): `GET /api/v1/earthquakes/capabilities`.
- UI Durum Kuralları: Her ekranda `Loading` (skeleton), `Empty` (boş filtre/dönem mesajı), `Scientific Blocker` (AFAD/KOERI/MTA/EFEHR kilit rozeti, `REJECTED_SUPERCRITICAL`, `INSUFFICIENT_SAMPLE`, `INSUFFICIENT_GROUND_MOTION_INPUTS` açık etiketli) ve `Scientific Uncertainty` (b-değeri CI, Mc aralığı, `depth_fixed`, 2B iz sınırı, `as_of_eligible=false`) bileşenleri zorunludur.

## 3. Gerçek Doğrulanmış Örnek Kimlikler (EQ-7R Tam İzole DB)

| Varlık | Gerçek Doğrulanmış ID | Örnek Uç Nokta |
| --- | --- | --- |
| Kanonik Deprem Olayı (`eq2-aegean-v1`) | `883269ac-71db-521d-8d4c-b74a2b630992` | `/api/v1/earthquakes/canonical-events/883269ac-71db-521d-8d4c-b74a2b630992` |
| Kanonik Deprem Olayı (`eq4-mugla-offshore-lowmag-v2`) | `605ae8a0-f4c9-5bdf-a34e-f5e62d5fe6ba` | `/api/v1/earthquakes/canonical-events/605ae8a0-f4c9-5bdf-a34e-f5e62d5fe6ba/fault-proximity` (`COMPUTED_ON_DEMAND`) |
| Sağlayıcı Olayı (`EMSC`) | `emsc` / `20261127_0000194` | `/api/v1/earthquakes/provider-events/emsc/20261127_0000194/revisions` |
| Aktif Fay Segmenti (`GEM GAF-DB`) | `7c9bdab2-e9d8-54ce-8b4a-bebf471b956e` | `/api/v1/earthquakes/faults/segments/7c9bdab2-e9d8-54ce-8b4a-bebf471b956e` |
| EQ-4 Sismisite Analiz Çalıştırması (`Muğla v2`) | `c6b457b7-1a36-53b0-ac0e-7f805e275ca4` | `/api/v1/earthquakes/analytics/gutenberg-richter?run_id=c6b457b7-1a36-53b0-ac0e-7f805e275ca4` |
| EQ-5 Kümelendirme Çalıştırması (`ST-DBSCAN`) | `1fb85c8e-2690-53b4-b091-7ca85571fe3c` | `/api/v1/earthquakes/clustering/geojson?run_id=1fb85c8e-2690-53b4-b091-7ca85571fe3c` |
| EQ-5 Küme (`ST-DBSCAN`) | `c10cbfb3-a409-5987-8d50-4348920c66a4` | `/api/v1/earthquakes/clustering/clusters/c10cbfb3-a409-5987-8d50-4348920c66a4/members` |
| EQ-6 Ana Şok–Artçı Dizisi (`2017 Bodrum–Kos M3.0`) | `d2c575ce-bc92-528c-9218-5d6df49df0d3` | `/api/v1/earthquakes/aftershocks/sequences/d2c575ce-bc92-528c-9218-5d6df49df0d3` |

## 4. EQ-8 17 Ekran / İşlev → API Eşleştirme Haritası

| # | Ekran / Modül | Birincil API Uç Noktaları | Durum / UI Davranışı |
| --- | --- | --- | --- |
| 1 | Deprem Modülü Genel Bakış & Yetenek Kartı | `/capabilities`, `/status`, `/aois` | 23 yeteneği durum rozeti ile göster (`IMPLEMENTED_AND_VALIDATED`, `RESEARCH_ONLY`, `FEASIBILITY_ONLY`, `NOT_IMPLEMENTED`) |
| 2 | Sağlayıcı & Lisans Hazırlık Paneli | `/providers/readiness`, `/faults/readiness`, `/hazard/readiness` | Bloklu kaynakları (AFAD, KOERI, MTA, EFEHR) kilitli/gerekçeli göster |
| 3 | Tarihsel Katalog Snapshot Seçici | `/historical/readiness`, `/historical/snapshots` | `eq2-aegean-v1` ve `eq4-mugla-offshore-lowmag-v2` kesim zamanı + kayıt sayısı |
| 4 | İnteraktif Deprem Haritası (MapLibre) | `/canonical-events`, `/faults/geojson`, `/clustering/geojson` | Büyüklük/derinlik ölçekli noktalar + fay katmanı + küme merkezleri |
| 5 | Kanonik Olay Denetçisi (Inspector) | `/canonical-events/{id}`, `/canonical-events/{id}/providers`, `/canonical-events/{id}/fault-proximity` | Tercih edilen sağlayıcı, belirsizlikler ve 2B yüzey fay mesafesi |
| 6 | Çok Kaynaklı Uzlaştırma & Belirsiz Kuyruk | `/reconciliation/runs`, `/reconciliation/evidence`, `/reconciliation/ambiguous-queue` | 387 belirsiz eşleşme kuyruğu + `EQ-H1=NOT_YET_PROVEN` rozeti |
| 7 | Aktif Fay Katmanı & Segment Detayı | `/faults/datasets`, `/faults/segments`, `/faults/segments/{id}`, `/faults/segments/{id}/provenance` | GEM GAF-DB `CC-BY-SA-4.0` zorunlu atıf şeridi; 2B iz uyarısı |
| 8 | Büyüklük–Frekans (MFD) & Gutenberg–Richter | `/analytics/runs`, `/analytics/magnitude-frequency`, `/analytics/gutenberg-richter` | Aki–Utsu + Tinti–Mulargia ayrık MLE b-değeri ve %95 güven aralığı |
| 9 | Katalog Tamlığı (Mc) Mekânsal & Zamansal | `/analytics/completeness`, `/analytics/completeness/spatial`, `/analytics/completeness/temporal` | MAXC/MBS/GFT karşılaştırması + 0.75° mekânsal ızgara + ISC 2023–2026 gecikme notu |
| 10 | Derinlik, Sismisite Hızı & Olaylar Arası Süre | `/analytics/depth-distribution`, `/analytics/seismicity-rate`, `/analytics/inter-event-time` | Sabit derinlik bayrağı (`depth_fixed`) ayrımı zorunlu |
| 11 | Mekânsal-Zamansal Kümelendirme Gezgini | `/clustering/runs`, `/clustering/runs/{id}`, `/clustering/clusters`, `/clustering/clusters/{id}/members` | `EXACT_PRIM_MST` vs `APPROXIMATE_SPARSE_KNN_MST` rozeti + sayfalı üye tablosu |
| 12 | Küme Kararlılığı & Yoğunluk (KDE / Moran's I) | `/clustering/stability`, `/clustering/density`, `/clustering/spatial-autocorrelation` | ARI/AMI grafiği, `events/km²/year` KDE haritası, Moran's I p-değeri |
| 13 | Fay–Küme Mekânsal Yakınlık Çalışması | `/clustering/fault-association` | `EQ-H3=PARTIALLY_SUPPORTED` + "tektonik nedensellik değildir" etiketi |
| 14 | Ana Şok–Artçı Dizileri & Declustering | `/aftershocks/sequences`, `/aftershocks/sequences/{id}`, `/aftershocks/declustering` | 2017 Bodrum–Kos dizisi, Gardner–Knopoff & Zaliapin–Ben-Zion ayrımı |
| 15 | Modified Omori–Utsu & Båth Yasası | `/aftershocks/omori`, `/aftershocks/bath-law` | Artçı sönüm eğrisi + Båth yalnızca betimsel (`DESCRIPTIVE_ONLY`) notu |
| 16 | Zamansal ETAS & Kronolojik Model Kıyaslaması | `/research-models/poisson`, `/research-models/etas`, `/research-models/evaluations` | `CONDITIONAL_SEQUENTIAL_ONE_STEP_LIKELIHOOD` + `fixed_origin_multistep_forecast=false` vurgusu |
| 17 | GMM Referans Kaya Senaryosu & ESHM20 Metadata | `/hazard/datasets`, `/hazard/curves`, `/hazard/ground-motion-scenarios`, `/hazard/methodology` | `ILLUSTRATIVE_REFERENCE_ROCK_SCENARIO` (`Vs30=800 m/s`), ölçülmüş PGA / bina riski DEĞİLDİR uyarısı |

## 5. Zorunlu TR/EN Bilimsel İletişim Uyarıları ve Kaynak Atıfları

Frontend, `GET /api/v1/earthquakes/capabilities` içindeki `mandatory_disclaimers.tr` ve `mandatory_disclaimers.en` dizilerini doğrudan gösterecek ve her veri görünümünde şu alanları gizlemeyecektir:
- `official_warning = false`, `official_early_warning = false`, `as_of_eligible = false`
- **Zorunlu Kaynak Atıfları:**
  - **GEM GAF-DB (`CC-BY-SA-4.0`, share-alike):** Styron, R., & Pagani, M. (2020), *Earthquake Spectra*, `doi:10.1177/8755293020944182`.
  - **EMSC (`CC-BY-4.0`):** Euro-Mediterranean Seismological Centre FDSN web service.
  - **ISC (Akademik Atıf):** International Seismological Centre On-line Bulletin (`2023–2026` bülten gecikmesi uyarısı ile).
  - **USGS NEIC (`Public Domain`, `net=us`):** U.S. Geological Survey Earthquake Hazards Program.
  - **ESHM20 (`CC-BY-4.0`, metadata):** `doi:10.12686/eshm20-main-datasets`.
