# AFET360 — AVALANCHE-6R Koridor Geometrisi ve Tam V2 Artifact Raporu

**Tarih:** 27 Aralık 2026 · **Revizyon:** `av6r.v2` · **V1 Korunumu:** `prior_v1_artifacts_preserved = true`

## 1. Tarafsız Senaryo Kimlikleri ve Koridor Şeffaflığı

| Tarafsız AV-6R Kimliği | Geriye Uyumlu AV-6 Kodu | Açı ($\alpha$) | Gizli Tolerans | Fiziksel Çığ Genişliği? |
| --- | --- | ---: | ---: | --- |
| `ANGLE_28_RESEARCH` | `S1_ALPHA28` | `28°` | `0,0°` (kaldırıldı) | `false` |
| `ANGLE_24_RESEARCH` | `S2_ALPHA24` | `24°` | `0,0°` (kaldırıldı) | `false` |
| `ANGLE_20_RESEARCH` | `S3_ALPHA20` | `20°` | `0,0°` (kaldırıldı) | `false` |
| `ANGLE_18_RESEARCH` | `S4_ALPHA18` | `18°` | `0,0°` (kaldırıldı) | `false` |

- **Monotonluk Denetimi (`28° <= 24° <= 20° <= 18°`):** `643 / 643` PRA'da **`0` ihlal**.
- **8-Bağlantılılık Denetimi:** `2.572 / 2.572` zarfta **`0` kopuk hücre** (`connected_components_count = 1`).
- **Raster Adım Taşması (Overshoot, `n = 2.026` eşik aşan zarf):** Medyan **`0,30°`** (`14,86 m`), P95 **`1,85°`** (`33,62 m`), Maksimum **`5,58°`** (`39,13 m`).

## 2. Koridor Genişliği Duyarlılığı (`0`, `1`, `2` Komşu Piksel — Tüm 643 PRA Birleşimi)

| Senaryo | `radius = 0 px` (Yalnız Eksen, `km²`) | `radius = 1 px` (Birincil, `km²`) | `radius = 2 px` (Geniş, `km²`) |
| --- | ---: | ---: | ---: |
| `ANGLE_28_RESEARCH` | `4,7593` | **`12,5294`** | `17,3689` |
| `ANGLE_24_RESEARCH` | `8,0447` | **`25,4764`** | `38,0122` |
| `ANGLE_20_RESEARCH` | `11,4041` | **`39,2412`** | `62,4661` |
| `ANGLE_18_RESEARCH` | `12,9749` | **`45,8189`** | `74,3574` |

## 3. Tam V2 Artifact Envanteri ve Determinizm Kanıtı

Önceki AV-6 V1 dosyaları (`.local/research/avalanche/av6/artifacts/*` ve `av6_runout_modeling_summary.json`) silinmeden korunmuştur. Yeni V2 revizyonu `.local/research/avalanche/av6/v2/` altında toplam **`40` artifact + `1` özet manifest (`78,3874 MiB`)** olarak yayımlanmıştır:

- `6` pilot güzergâh GeoJSON (`*_tracks_v2.geojson`, toplam `643` feature)
- `6` pilot tam topoğrafik profil JSON (`*_terrain_profiles_v2.json`, toplam `643` tam adım profili)
- `24` pilot × 4 senaryo tam zarf GeoJSON (`*_envelopes_angle_*_research_v2.geojson`, toplam `2.572` zarf — V1'deki yalnız S2 eksikliği tamamen giderildi)
- `4` ulusal birleşim GeoJSON (`national_union_angle_*_research_v2.geojson`)
- **Özet Manifest (`av6r_v2_runout_modeling_summary.json`):**
  - `scientific_payload_sha256` (zaman damgası/süre/RSS hariç): `8d870b623875b977b3071380798b8b5428852a26d903af4c2410f4d343b3ef13`
  - `summary_file_sha256`: `13030e76a11dc89b0ab4346d7e44847c21bda027ee32e333831b7a808e102b13`
  - **Determinizm Round-Trip:** Aynı girdilerle iki bağımsız çalıştırmada `deterministic_core_sha256 = 32d47079d9b40211b2da3e4766f23cf7e412c2caa16ef38e0a8da6c10cf84623` bit-birebir eşleşti (**PASS**).
