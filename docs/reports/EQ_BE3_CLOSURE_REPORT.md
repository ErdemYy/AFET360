# AFET360 — EQ-BE3 Nihai Kapanış Raporu (Live Runtime Acceptance & Final Closure)

- **Faz:** EQ-BE3 (ESHM20 Numerical Seismic Hazard Acquisition, Validation & Persistence)
- **Nihai Durum:** **`ACCEPTED / CLOSED — DOCUMENTED_PRODUCT_LIMITATION`**
- **Kapanış Referans HEAD (Önceki CI):** `a083e3b83a888a06ee140c16608524b0adddb0cc` ([Draft PR #7](https://github.com/ErdemYy/AFET360/pull/7))
- **Review CI (`pull_request`):** [`47298867189`](https://github.com/ErdemYy/AFET360/actions/runs/47298867189) — **`SUCCESS`** (**19/19 PASS**)
- **Push CI (`push`):** [`47298855869`](https://github.com/ErdemYy/AFET360/actions/runs/47298855869) — **`SUCCESS`** (**19/19 PASS**)
- **Belgelenen Ürün Sınırı:** `SA[1.00s]` ızgara haritaları (`475`/`2475` yıl) ETH Zürich `/v1/maps/area` sunucu zaman aşımı/5xx nedeniyle EQ-BE3 kapanışında `BLOCKED` kalır (`SA[1.00s]` sayısal eğrileri 12/12 konum / 84 eğri olarak `VERIFIED_AVAILABLE`); kurtarma girişimi EQ-BE4 kapsamındadır.

---

## 1. Canlı Yerel Runtime Kabul Kanıtları (4 Aralık 2026)

| Kalem | Doğrulanmış Canlı Kanıt |
| --- | --- |
| Docker Desktop & Kalıcı Volume | Docker Engine `29.9.3`, `/afet360-eq-runtime-postgis`, `AutoRemove=false`, `volume:afet360_eq_runtime_pgdata`, PostgreSQL `17.11` / PostGIS `3.6.4` |
| Ön Migrasyon Yedeği (`pg_dump -Fc`) | `.local/eq-be3/pre_eq_be3_afet360_eq_runtime.dump` (`42.501.053` bayt, SHA-256 `89cfb8726055d65606f9467497b028a2b45b8b6080e7d2a8199bec107e7e8ef5`) |
| Alembic Migrasyonu (Canlı Volume) | `eq_be2_advanced_backend` → **`eq_be3_eshm20_numerical_hazard`** (`33` deprem tablosu, `57` science tablosu, `141` tetikleyici) |
| Atomik & İdempotent İçe Aktarım | 1. aktarım: **`252`** sayısal eğri + **`8`** doğrulanmış COG eklendi; 2. aktarım: `0` eklenen, `252` eğri + `8` raster atlandı (%100 idempotent) |
| Kontrollü Restart Kalıcılığı | Restart öncesi/sonrası **`33/33` tablo satır sayısı** ve **`16/16` SHA-256 içerik özeti** %100 eşleşti (`numerical_hazard_curves`: `db78606a87a7c75b...`, `numerical_hazard_rasters`: `e6d232781076874e...`) |
| Canlı EQ-BE3 API (`127.0.0.1:18087`) | `76` salt-okunur GET ucu; `5/5` yeni uç doğrulandı (Muğla PGA 475 yıl canlı örnek `0.317039 g`, kapsam dışı NoData → `null`, `404`/`422`, `/capabilities` 9-anahtarlı `source_gates` geriye dönük uyumu korundu) |
| Canlı Earthquake Edge (`127.0.0.1:3021`) | **`28/28 PASS`** (`msedge`, 1.5 dk, `apps/web/` **`0` dosya değişikliği**) |
| Korunan EQ-BE2 Bilimsel Tabanı | Ege `11.026`, Muğla v1 `43.872`, Muğla v2 `48.934`, Tinti–Mulargia `3`, zamansal $M_c$ `30`, küme üyeliği `26.052`, artçı kohort `5` (`4` ana şok), aday `6.656`, uygun `3.898`, gözlenen seri `15`, holdout `5`, GMM `3` — tamamı birebir korundu |

---

## 2. Kapanış Kararı

- **EQ-BE3:** **`ACCEPTED / CLOSED — DOCUMENTED_PRODUCT_LIMITATION`**.
- Zorunlu yerel kalıcılık, restart bütünlüğü ve canlı 28/28 Edge regresyonu doğrulandığından **EQ-BE4** aşamasına geçiş koşulu sağlanmıştır.
