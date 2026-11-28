# AFET360 Deprem Modülü — EQ-4 İnceleme Çözüm ve Kapanış Raporu

**Faz:** `EQ-4` · **Önceki Durum:** `REVIEW_REQUIRED` (`4a6092c8`, CI `46044872382` 19/19 SUCCESS)  
**Nihai Durum:** **`ACCEPTED / CLOSED`** · **Tarih:** 2026-11-28 · **Otomatik Toplama:** `DISABLED`

---

## 1. EQ-4 İnceleme Bulguları ve Kök Neden Çözümleri

| # | İnceleme Bulgusu | Kök Neden | Uygulanan Düzeltme & Kanıt | Durum |
| ---: | --- | --- | --- | --- |
| 1 | **EMSC Eksik Edinim (`8.707` vs `30.386`)** | `emsc.py` içinde `MAX_PAGE_LIMIT=200`, `MAX_PAGES=5` (`1.000` kayıt/paket) tavanı ve `historical.py`'de tavan dolduğunda paketin sessizce `COMPLETED` işaretlenmesi. | `emsc.py` resmî FDSN `/count` + `limit=1000` sayfalama + deterministik adaptif zaman penceresi bölme (`fetch_emsc_window_complete`) ve `CoverageWindowLedger` eklendi. `historical.py` artık `truncated=True` paketleri asla `COMPLETED`/`COVERAGE_COMPLETE` işaretlemez (`TRUNCATED` olarak ayırır). | **RESOLVED** |
| 2 | **Düşük Magnitüd Successor Snapshot (`eq4-mugla-offshore-lowmag-v2`)** | Mevcut `eq4-mugla-offshore-lowmag-v1` korunarak eksik EMSC kapsamının doğrulanabilir kurtarılması gerekti. | `eq4-mugla-offshore-lowmag-v1`, `eq2-aegean-v1` ve `gem-gaf-db-harmonized-v1` değiştirilmeden korundu. `eq4-mugla-offshore-lowmag-v2` oluşturuldu: 17/17 yıllık EMSC penceresi `COVERAGE_COMPLETE` (`expected=30.386`, `returned=30.386`, `unique_emsc=30.350`, 36 fark sayfa içi EMSC yinelenen kimliklerden), `+21.643` yeni EMSC kaydı, `15,82 MiB` ağ (`< 100 MiB`), `124,93 MiB` disk (`< 500 MiB`), `641,2 MiB` tepe RAM. `eq2.reconcile.v1` (değiştirilmemiş eşikler) → `72.729` sağlayıcı kaydı (`ISC: 41.916`, `EMSC: 30.350`, `USGS: 463`) → **`48.934` canonical olay** (`23.393` çok kaynaklı, `25.541` tek kaynaklı, `206` belirsiz kuyruk). | **RESOLVED** |
| 3 | **Gutenberg–Richter Sentetik Senaryo 2 Sapması (`0.6909` vs `0.8`)** | İki birleşik neden: (a) `generate_synthetic_gr_catalogue` içinde `round(raw_m / 0.2) * 0.2` yarım adım `true_mc=2.5` değerini `{2.4, 2.6, ...}` ızgarasına kaydırıp `[2.4, 2.5)` dilimini düşürerek paydayı `+0.1` şişirdi; (b) `compute_mfd` `floor(m_min/dm)*dm` hizalama hatası; (c) kaba binlerde (`ΔM=0.2`) Aki–Utsu'nun teorik $O((\beta \Delta M)^2/12)$ aşağı yanlılığı. | Izgara hizalaması `true_mc + k * ΔM` olarak düzeltildi; kesin ayrık MLE (**Tinti–Mulargia, 1987**) eklendi (`b_value_tinti_mulargia`). Önceden tanımlı 18 hücre × 200 tekrar = **3.600 sentetik katalog** Monte Carlo doğrulaması (`45,7s`, `0` başarısız tekrar): `ΔM=0.2, b=1.2, N=2000` için Aki–Utsu yanlılığı `-0,0310` (%75,5 kapsama) iken Tinti–Mulargia yanlılığı **`-0,0015` (%96,5 kapsama)**; 18/18 hücrede %95 CI kapsaması `[%92,5, %97,5]`. | **RESOLVED** |
| 4 | **$M_c$ Yöntem Ayrışması & Magnitüd Aile Denetimi** | Muğla `ML_FAMILY` üzerinde `MAXC=2.0 (LEFT_CENSORED)` iken `GFT_95=3.2` ve `MBS=3.3`. | `is_conditional_censored_estimate` alanı eklendi; `M>=2.0` (`b_AU=1,0717`, `b_TM=1,0772`, `CENSORED_THRESHOLD_ONLY`) ile `GFT_95=3.2` (`n=1.365`, `b_TM=2,0524`), `MBS=3.3` (`n=882`, `b_TM=2,1492`) ayrı raporlandı. Sağlayıcı duyarlılığı ISC'nin yüksek $M$'de `Mw`/`mb`'ye geçişinden dolayı `ML` sağ-kuyruk dikleşmesini (`ISC ML b_TM=4,08` vs `EMSC ML b_TM=1,80`) ortaya koydu. `MW_FAMILY` (`Mc=3.6, n=611, b_TM=0,8139`) ve `MB_FAMILY` (`Mc=3.52, n=322, b_TM=1,0494`) kararlı kaldı. | **RESOLVED** |
| 5 | **`EQ-H2` Yeniden Değerlendirmesi** | Tam EMSC kapsamıyla Muğla mekânsal/zamansal tamlığı yeniden ölçüldü. | `eq4-mugla-offshore-lowmag-v2` `0.75°` ızgarada (`UNCLASSIFIED_NO_VERIFIED_COASTLINE`) mekânsal $M_c$ aralığı `2.0–3.0` ($\Delta M_c = 1.0$); 2023–2026 ISC bülten gecikmesi ayrıştırıldı. **`EQ-H2 = PARTIALLY_SUPPORTED`** gerçek v2 kanıtıyla teyit edildi. | **RESOLVED** |
| 6 | **Graphify Manifest Hash Tutarsızlığı (`8b96f82559bb8598`)** | `graphify update .` yalnızca `manifest.json` ve `graph.json` dosyalarını güncelliyor, `scope-manifest.json` dosyasını (`EQ-2-REVIEW` döneminden kalma) yenilemiyordu. | `scripts/update_graphify_manifest.py` eklendi; izole `AFET360-Earthquake/graphify-out/scope-manifest.json` tüm kaynak dosyaların gerçek SHA-256 özeti ve tam 64 karakterlik `manifest_sha256` ile yeniden üretildi. | **RESOLVED** |
| 7 | **EQ-4 Kabul Matrisi `PENDING_CI` Güncellemesi** | Madde 35 `PENDING_CI` idi. | Gerçek GitHub Actions Run `46044872382` (`4a6092c8`, 19/19 SUCCESS) ile `PASS` olarak güncellendi. | **RESOLVED** |

---

## 2. EQ-4 Kapanış Kapısı Kararı

10/10 kapanış koşulu (EMSC tam kurtarma + truncation regression testi + `v2` snapshot ve coverage ledger + GR kök neden + Tinti–Mulargia & 3.600 Monte Carlo + $M_c$ ayrışma/sansür koruması + `EQ-H2` v2 yeniden değerlendirmesi + Graphify manifest düzeltmesi + Wildfire izolasyonu + testler) sağlanmıştır.

**Karar:** **EQ-4 -> `ACCEPTED / CLOSED`**. EQ-5 mekânsal-zamansal kümelendirme geliştirmesine geçiş koşulları sağlanmıştır.
