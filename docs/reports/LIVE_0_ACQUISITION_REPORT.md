# AFET360 — LIVE-0 İzole Gerçek Canlı Veri Pilot Edinim Raporu

**Tarih:** 29 Aralık 2026  
**Runner:** `scripts/live0_isolated_pilots.py`  
**Çalışma Alanı:** Yalnızca geçici yerel test dizini `.local/live0/pilot_test/` (kalıcı DB teması `0`, Wildfire Kaggle/Drive teması `0`, `live_scheduler_active=false`).  
**Bütçe Sınırları:** Pilot başına `<= 10 MiB`, toplam `<= 30 MiB`.  
**Gerçekleşen Toplam Transfer:** **`3.954.447 B` (`3,77 MiB` — 30 MiB bütçesinin `%12,6`'sı)** · **Süre:** `13,83 s`.

---

## 1. Üç İzole Gerçek Canlı Pilot Sonucu (Pass 1 + Pass 2 Duplicate Koruması)

| Pilot | Kaynak ID | Gerçek HTTP / TLS | Transfer (B) | Pass 1 (Okunan / Kabul) | Pass 2 (Kabul / Duplicate Atlanan / 304) | Sonuç |
| --- | --- | :---: | ---: | :---: | :---: | :---: |
| **1. Deprem Olay Akışı** | `eq_usgs_comcat` | `HTTP 200` → `HTTP 304` (`verify=True`) | `4.587 B` (`4,48 KiB`) | `6 / 6` | `0 / 0` (**`HTTP 304 Not Modified`**, `0 B`) | **PASS** |
| **2. Meteoroloji Tahmin** | `met_open_meteo_forecast` | `HTTP 200` (`verify=True`) | `3.310 B` (`3,23 KiB`) | `48 / 48` | `0 / 48` (`%100` duplicate koruması) | **PASS** |
| **3. Tsunami Deniz Seviyesi** | `ts_ioc_slsmf_stations` | `HTTP 200` (`verify=True`) | `3.946.550 B` (`3,76 MiB`) | `39 / 38` *(1 yukarı akış mükerrer temizlendi)* | `0 / 39` (`%100` duplicate koruması) | **PASS** |

*Not: Aktif yangın gözlemi (`wf_nasa_firms_viirs_nrt`) `MAP_KEY` kimlik doğrulaması gerektirdiği için fail-closed reddedilmiş, bunun yerine açık ve izinsiz erişilebilen 3. kaynak olarak IOC UNESCO SLSMF seçilmiştir.*

## 2. Başarısız / Kısıtlı Kaynak Fail-Closed Doğrulaması

| Kaynak ID | Durum | Beklenen Davranış | Gerçek Sonuç |
| --- | --- | --- | --- |
| `eq_afad_catalog` | `LICENSE_REVIEW_REQUIRED` | `SourcePermissionError` | **BLOCKED_FAIL_CLOSED (PASS)** |
| `wf_nasa_firms_viirs_nrt` | `AUTH_REQUIRED` (`MAP_KEY`) | `SourcePermissionError` | **BLOCKED_FAIL_CLOSED (PASS)** |
| `met_mgm_official` | `RESTRICTED_INSTITUTIONAL` + `official_warning_channel=True` | `SourcePermissionError` | **BLOCKED_FAIL_CLOSED (PASS)** |

## 3. Bilimsel ve Operasyonel Sınırlar

- Sürekli arka plan indirici veya zamanlanmış görev başlatılmamıştır (`live_scheduler_active=false`).
- USGS `observation_time` ve `publication_time` sağlayıcıdan alınmış; Open-Meteo `forecast_reference_time` sağlamadığı için `None` (`as_of_eligible=false`) bırakılmıştır.
