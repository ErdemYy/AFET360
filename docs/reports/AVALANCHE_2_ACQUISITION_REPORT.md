# AFET360 — AVALANCHE-2 Kontrollü Veri Edinimi Raporu (`AVALANCHE_2_ACQUISITION_REPORT`)

**Tarih:** 26 Aralık 2026 · **Faz:** `AVALANCHE-2` · **Transfer Defteri:** `.local/research/avalanche/av2/av2_acquisition_ledger.json` (Git ve Graphify dışında)

---

## 1. Kaynak ve Donanım Bütçesi Özeti

| Metrik | AV-2 Bütçe Sınırı | Gerçekleşen Değer | Durum |
| --- | --- | --- | --- |
| Smoke gate transferi | `<= 10 MiB` (`10.485.760 B`) | `57.124 B` (`0,054 MiB`) | `PASS` |
| Toplam yeni dış transfer | `<= 50 MiB` (`52.428.800 B`) | **`9.989.824 B`** (`9,527 MiB`) | `PASS` |
| Retry ve başarısız transfer | Bütçeye dahil | `143 B` (ReliefWeb v1 HTTP 410) | `PASS` |
| Peak OS RSS | `<= 1 GiB` (`1.024 MiB`) | **`80,74 MiB`** | `PASS` |
| Yeni yerel disk (`av2/`) | `<= 512 MiB` | **`9,67 MiB`** | `PASS` |
| CPU-only thread sınırı | `<= 2 thread` | `2` | `PASS` |
| İşlem süresi (pipeline) | — | `1,05 s` | `RECORDED` |
| TLS doğrulaması | Zorunlu | `True` (hiç kapatılmadı) | `PASS` |

## 2. Edinilen Dosya ve SHA-256 Bütünlüğü

- **Tam metin PDF (`aydin_2014_nhess_fulltext.pdf`):** `9.917.454 B` (`CC-BY-3.0`, `https://nhess.copernicus.org/articles/14/1145/2014/nhess-14-1145-2014.pdf`), tam metin 10 sayfa incelendi, SHA-256 `av2_acquisition_ledger.json` içinde sabitlendi.
- **Crossref Metadata JSON (`7` dosya):** `72.227 B`, her biri SHA-256 ile kaydedildi.
- **Engellenen kaynaklar (`3`):** AFAD TABB (`0 B`), MGM (`0 B`), ReliefWeb API v1 (`143 B`, HTTP 410).
- **1,8 GiB genişletilmiş ulusal DEM edinimi:** Başlatılmadı (`0 B`).
