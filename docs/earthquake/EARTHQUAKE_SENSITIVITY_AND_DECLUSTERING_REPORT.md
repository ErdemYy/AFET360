# AFET360 — Artçı Duyarlılık Analizi ve Ayrıştırma (Declustering) Raporu (EQ-BE4)

- **Yöntem Sürümü:** `eq_be4.aftershock_sensitivity_grid.v1`
- **Önceden Tanımlı Izgara (Cherry-Picking Yok):** `Mc` kaymaları `[-0.2, 0.0, +0.2, +0.5]` × zaman pencereleri `[0.1, 30]`, `[0.1, 60]`, `[0.1, 90]`, `[1.0, 90]` gün (`16` durum / kohort).

## 1. Kalıcı Duyarlılık Sonuçları (`5` Kohort)

| Kohort | Durum | Geçerli Uyum / Toplam Durum | Birincil Kohort Koruması |
| --- | --- | ---: | --- |
| `2017_Bodrum_Kos_M2.0` | **`VALID_SENSITIVITY_GRID`** | `16 / 16` | Korundu |
| `2017_Bodrum_Kos_M3.0` | **`VALID_SENSITIVITY_GRID`** | `16 / 16` | Korundu |
| `2017_Lesvos_Midilli_M3.5` | **`VALID_SENSITIVITY_GRID`** | `12 / 16` (`4` yüksek $M_c$ durumu `INSUFFICIENT_SAMPLE`) | Korundu |
| `2020_Samos_Izmir_M3.5_R70km_v2` | **`VALID_SENSITIVITY_GRID`** | `16 / 16` | Eski `60 km` (`184`) ve `70 km v2` (`186`) birebir korundu |
| `2019_Denizli_Bozkurt_M3.5` | **`INSUFFICIENT_SAMPLE`** | `0 / 16` | Korundu |

## 2. Ayrıştırma (Declustering) ve Hipotez Sınırları

- Mevcut **Gardner–Knopoff** ve **Zaliapin–Ben-Zion** çalışmaları (`2` kalıcı çalışma) korunmuştur; iki algoritma farklı fiziksel gerçeği temsil etmez.
- **Reasenberg (1985):** Yeterli kalibre etkileşim yarıçapı ve doğrulama kanıtı olmadığı için **`FEASIBILITY_ONLY`** bırakıldı.
- **Ege Dışı Genişletme:** Onaylı AOI (`eq-aoi-aegean-v1`, `eq-aoi-mugla-offshore-v1`) dışında yerel doğrulanmış katalog bulunmadığından **`OUT_OF_APPROVED_AOI_SCOPE`** bırakıldı.
- **Hipotezler (`EQ-H1`..`EQ-H5`):** Otomatik yükseltilmedi; bağımsız bilimsel doğrulama yapılmamıştır.
