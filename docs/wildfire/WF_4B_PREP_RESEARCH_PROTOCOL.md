# AFET360 — WF-4B-PREP Araştırma Protokolü (Feature Engineering & Dataset Foundation)

- **Tez Başlığı:** *Muğla Bölgesinde Mekânsal-Zamansal Makine Öğrenmesi ve Belirsizlik Farkındalığı ile Orman Yangınına İlişkin Uydu Sıcak Nokta Kümelerinin Öngörülmesi: AFET360*
- **Faz Durumu:** `WF-4B-PREP` = **`ACCEPTED / CLOSED`** (CI `46164369242`) · `WF-4C-PREP` = **`REVIEW_REQUIRED`** · `WF-4D-PREP` = **`NOT_STARTED`** · Gerçek `Phase 4A` = `IN_PROGRESS / REVIEW_REQUIRED` · Gerçek `Phase 4B` = **`NOT_STARTED`**
- **Çalışma Alanı İzolasyonu:** Ayrı Git worktree `C:\Users\Erdem\Documents\AFET360-WildfireML`, dal `antigravity/wf-4b-prep-dataset-foundation` (baz: `806e8286e38c9b893eff4cf7ecbcef39458d754d`). Ana wildfire worktree ve çalışan 31 paketlik veri edinimine sıfır müdahale.

## 1. Korunan Bilimsel Kimlik ve Hipotezler

| Öğe | Onaylanmış Sözleşme |
| --- | --- |
| Pilot Bölge | Muğla AOI v1 (`EPSG:32635`, `mugla-reference.geojson` SHA-256 korundu) |
| Mekânsal Izgara | `229` ana `10 km` hücre + `813` duyarlılık `5 km` hücre (deterministik UUIDv5) |
| Tahmin Araştırma Ufukları | `24`, `48`, `72` saat (`ForecastHorizon`) |
| Hedef Semantiği | Uydu tarafından gözlenebilir yeni VIIRS termal sıcak nokta kümeleri (`VIIRS_THERMAL_HOTSPOT_CLUSTER`); doğrudan fiziksel tutuşma veya kesin yangın olasılığı DEĞİLDİR |
| Donanım Önceliği | CPU öncelikli (`<= 2` worker, GPU yok, `< 1 GiB` RAM) |
| Birincil Hipotezler | `H1` (multi-source ek değer), `H2` (ML vs mevsimsel/FWI), `H3` (belirsizlik/kaçınma ile FAR azaltımı), `H5` (reanaliz vs arşiv koşu farkı) |
| Koşullu Hipotezler | `H4` (dış bölge genellemesi), `H6` (post-fire havza duyarlılığı) — veri yeterliliğine bağlı |

## 2. Deney Sınıfları

1. **`RETROSPECTIVE_EXPLANATORY`:** Geçmiş yeniden analiz ürünleri (Open-Meteo ERA5, CDS ERA5-Land) açık retrospektif etiketiyle açıklayıcı araştırma şeridinde kullanılabilir; gerçek geçmiş canlı tahmin performansı olarak sunulamaz.
2. **`STRICT_AS_OF_FORECAST_RESEARCH`:** Yalnızca `forecast_issue_time` öncesinde erişilebilir olduğu doğrulanmış (`VERIFIED_PUBLICATION_PROOF`) girdiler kabul edilir. Reanalysis, S3 `Last-Modified` tekil kanıtlı GFS veya yayın tarihinden önceki statik WorldCover 2021 fail-closed reddedilir.

## 3. WF-4B-PREP Yasaklı Sınırlar

- Gerçek wildfire eğitim veri seti üretimi: **YASAK / FAIL-CLOSED (`RealDatasetBlockedError`)**
- Gerçek negatif eğitim etiketi: **`0`**
- Gerçek model eğitimi & araştırma tahmini: **`0` (`NOT_STARTED`)**
- Yeni dış bilimsel veri indirme: **`0 B` (YASAK)**
- Frontend (`apps/web/`) değişikliği: **`0` dosya**
