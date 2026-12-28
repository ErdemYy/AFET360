# AFET360 — Artçı Deprem Ortak Parametre ve Eğri Belirsizliği Protokolü (EQ-BE4)

- **Yöntem Sürümü:** `eq_be4.omori_joint_nhpp_bootstrap.v1`
- **Uç Nokta:** `GET /api/v1/earthquakes/aftershocks/sequences/{sequence_id}/uncertainty`
- **Yeniden Örnekleme Yöntemi:** Deterministik **Parametric Non-Homogeneous Poisson Process (NHPP) Inverse-CDF Bootstrap** (`seed = 20261204`, `replicates = 60`, `c in [1e-4, 10.0]`, `p in [0.3, 2.5]`).

## 1. Ortak Parametre Bağımlılığı ve ETAS Koruması

- Her bootstrap tekrarında $(K_b, c_b, p_b)$ **birlikte** kestirilir ve 25 log-aralıklı zaman noktasında (`0.1..90.0` gün) $\lambda_b(t) = K_b / (t + c_b)^{p_b}$ eğrisi hesaplanarak noktasal `p05, p16, p50, p84, p95` bantları çıkarılır (marjinal güven aralıkları asla doğrudan eğri bandına takılmaz).
- `uncertainty_semantics = PARAMETER_UNCERTAINTY_BAND_NOT_FUTURE_PREDICTION_INTERVAL` — gelecek olay tahmin aralığı değildir.
- **ETAS Koruması:** Sisam ve Midilli `REJECTED_SUPERCRITICAL` durumları ile Denizli `INSUFFICIENT_SAMPLE` durumu birebir korunmuştur; geçersiz ETAS modelleri için sahte belirsizlik bandı üretilmez.

## 2. Kalıcı Sonuç Özeti (`5` Kohort)

| Kohort | Durum | Geçerli Tekrar | Başarısız Tekrar |
| --- | --- | ---: | ---: |
| `2017_Bodrum_Kos_M2.0` | **`VALID_JOINT_UNCERTAINTY`** | `60 / 60` | `0` |
| `2017_Bodrum_Kos_M3.0` | **`VALID_JOINT_UNCERTAINTY`** | `60 / 60` | `0` |
| `2017_Lesvos_Midilli_M3.5` | **`VALID_JOINT_UNCERTAINTY`** | `60 / 60` | `0` |
| `2020_Samos_Izmir_M3.5_R70km_v2` | **`VALID_JOINT_UNCERTAINTY`** | `60 / 60` | `0` |
| `2019_Denizli_Bozkurt_M3.5` | **`INSUFFICIENT_SAMPLE`** | `0 / 60` | `0` (hesaplanmadı) |
