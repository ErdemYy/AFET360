# AFET360 — Heyelan Modülü Uzun Vadeli Yol Haritası (LS-0..LS-FE)

**Ana Faz İlişkisi:** AFET360 ana yol haritasındaki **Phase 8 — Landslide & Weather Intelligence** altına yerleşir. Mevcut **Phase 0–14** numaralandırması değiştirilmez. Her alt faz, önceki fazın kabulü ve kullanıcı açık başlangıç onayıyla ilerler.

| Faz | Ön Koşullar | Gerçek Veri Gereksinimleri | Teknik Teslimatlar | Testler & Bilimsel Kabul Kapıları | Veri / Disk Maliyeti | Açık Engeller | Kullanıcı Onay Noktası |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **LS-0** Scientific Foundation *(Bu teslim)* | `main` (Phase 0–3) | Yalnız sınırlı metadata probları (≤ 50 MiB; gerçekleşen `186,65 KiB`) | `landslide/` backend temeli, 6 salt okunur endpoint, taksonomi, kaynak sicili, 12 belge | 16/16 birim & API testi, Ruff, Mypy, fail-closed lisans & `MODEL_NOT_TRAINED` | `~0,18 MiB` transfer, `0 B` kalıcı ham arşiv | MTA/AFAD/MGM lisans; EGMS TR kapsamı yok | **LS-0 incelemesi, pilot bölge, birim & çözünürlük seçimi** |
| **LS-1** National Geography & Geological Foundation *(Bu stacked teslim — `REVIEW_REQUIRED_WITH_LIMITATIONS`)* | LS-0R 19/19 CI PASS & pilot planı onayı | 81 il referans sınırları (`geoBoundaries` SHA-256 read-only reuse), HydroBASINS L6, SoilGrids 2.0 fizibilitesi | `ls_0001_landslide_foundation` migration, `provinces_ref.py`, `crs_analysis.py`, 8 yeni coğrafi API endpoint'i | 81 il, `pyproj` geodezik alan, API limitleri, izole PostGIS migration & rol testi | `0 B` yeni indirme (`16,4 KiB` Zenodo metadata probu) | MTA Jeoloji Veri Tabanı lisansı; Alembic merge sırası | Pilot sınır & LS-2 edinim onayı |
| **LS-2** Historical Landslide Inventory | LS-1 kabulü | Lisanslı MTA / AFAD veya açık akademik olay envanterleri (Doğu Karadeniz 2025, Kahramanmaraş 2023) + COOLR | Ingestion, deduplication, kaynak-vs-kanonik ayrımı, tarihsiz poligon koruması | Tarih uydurmama, mükerrer ilişki, kapsama & karantina testleri | `~50–300 MiB` | MTA/AFAD lisans anlaşması; akademik depo lisans teyidi | Envanter kalite & karantina kabulü |
| **LS-3** Terrain & Conditioning Factors | LS-1 + pilot onayı | Copernicus DEM GLO-30 (pilot ~150–400 MiB; ulusal ~3–4,5 GiB), ESA WorldCover 2021, yol/drenaj | 12 arazi türevi COG, yamaç birimleri (`r.slopeunits`), DSM uyarılı özetler | Bit-birebir yeniden üretim, NoData & parent-child tutarlılık testleri | Pilot `~1–3 GiB` / Ulusal `~25–45 GiB` | DSM vs DTM sınırı; CPU bütçesi yönetimi | Arazi türevleri & yamaç birimi kabulü |
| **LS-4** Spatiotemporal & Bias Analysis | LS-2 + LS-3 | Tarihli olaylar + kapsama/yol/yerleşim yanlılığı katmanları | Örnekleme yanlılığı denetimi, gözlem kapsamı metrikleri, çapraz afet ön-kayıt | Steger et al. (2021) yanlılık testleri, `negative_label=0` | `~0,1–0,5 GiB` | Eksik kapsama ve medya yanlılığı | LS-5 modellemeye geçiş onayı |
| **LS-5** Susceptibility Modeling | LS-4 + preregistered split onayı | Onaylı pilot + bağımsız coğrafi holdout özellikleri | LR, GAM, FR baseline + LightGBM/RF; PU-farkında eğitim; kalibrasyon | Spatial block CV, geographic holdout, PR-AUC, Brier, ECE; rastgele split yasak | `~0,5–2 GiB` | Envanter eksikliği; OOD çekinme eşikleri | Duyarlılık model kartı & eşik kabulü |
| **LS-6** Rainfall & Earthquake Trigger Research | LS-2 + LS-5 + meteoroloji/deprem girdisi | ERA5-Land, GPM IMERG (auth), USGS/ShakeMap PGA, varsa MGM | Yağış I-D / öncül yağış eşikleri, eş-sismik tetikleyici analizi | Olay-grubu & ileriye dönük zamansal holdout; `causal_claim=False` | Pilot `~0,5–3 GiB` | MGM lisansı; 9–10 km yağış çözünürlüğü | Tetikleyici araştırma bulguları onayı |
| **LS-7** Validation & Uncertainty | LS-5 + LS-6 | Bağımsız holdout & çoklu model artefaktları | Bootstrap belirsizlik bantları, OOD/abstention, model kartları | Bağımsız yeniden üretim, abstention negatif testleri | `~0,5–1 GiB` | Ulusal genelleme kanıtı | Bilimsel doğrulama raporu onayı |
| **LS-FE** Frontend Research Workspace *(Codex)* | LS-1..LS-5 API hazır | Yalnız izinli salt okunur `/api/v1/landslide/*` API | `/landslide/*` 7 ekran (Codex tasarım sahipliğinde) | Vitest, Playwright TR/EN, WCAG AA, görsel QA | Minimal (tile cache) | Codex görsel tasarım & kullanıcı görsel kabulü | Görsel & erişilebilirlik kabulü |


---

## LS-2 Tamamlama Durumu ve LS-3 Önerisi (2026-12-15)

- **LS-0R / PR #14:** `26a52ca87d14001c722602581e98ebd9c0ada492` — CI `49642804472` (`19/19 PASS`).
- **LS-1 + LS-1R / PR #15:** `43e5848aca3729be6b5441609c6708d1edc93202` — CI `49643963971` (`19/19 PASS`).
- **LS-2 (`antigravity/landslide-ls2-historical-inventory`):** Zenodo `15017591` (`8` epizot / `10.206` poligon) ve SoilGrids 2.0 250 m Rize pilotu (`24` GeoTIFF) edinildi ve doğrulandı; `ls_0003_historical_inventory` (8 tablo) ve 11 yeni salt okunur API uç noktası eklendi. Durum: `REVIEW_REQUIRED_WITH_LIMITATIONS` (NASA COOLR erişim engeli, Kahramanmaraş `LICENSE_REVIEW_REQUIRED`, MTA `PURCHASE_REQUIRED`).
- **Önerilen Sonraki Aşama (LS-3 — Terrain & Conditioning Factors):** Kullanıcı LS-2 kabulü sonrasında, Doğu Karadeniz pilotu için 30 m Copernicus DEM GLO-30 kontrollü pilot edinimi, slope unit üretimi ve terrain türevleri (`slope`, `aspect`, `curvature`, `TWI`, `SPI`, `TRI`, `TPI`) + ulusal 90 m ön tarama mimarisi.


---

## LS-4 Güncellemesi (2026-12-16): Mekânsal-Zamansal Araştırma + Dinamik Tetikleyici Faktörler
- LS-4, önceki yol haritasındaki **mekânsal-zamansal araştırma kapsamını koruyarak** dinamik tetikleyici (yağış/öncül toprak nemi + deprem çapraz afet hazırlığı) ve 13 boyutlu LS-5 model hazırlık kapılarıyla genişletilmiştir.
- **Tamamlanan kapsam:** 8 epizot tarih kanıtı (`5 EXACT_DATE / 3 YEAR`), 5 doğrulanmış epizot için Open-Meteo `ECMWF ERA5 0.25°` saatlik edinimi (`258.741 B`, `%100` tamlık, `as_of_eligible=false`), sızıntısız `24s/72s/7g/30g` öncül özellikler + ayrı `event_period`, pseudo-replication korumalı betimleyici analiz, Earthquake PR #7 uyumlu tetikleyici sözleşmesi, additive `ls_0006_spatiotemporal_triggers` (7 tablo) ve 11 yeni salt okunur uç nokta (toplam 45).
- **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS` (`NOT_MODEL_READY`, `MODEL_NOT_TRAINED`, `negative_label_count = 0`).
