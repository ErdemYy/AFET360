# AFET360 — MODEL-03D-ACQ-02R3: GloFAS 2005 Yarıyıllık Edinim Kurtarma ve Kanonik Birleştirme Raporu

**Tarih:** 2027-01-02 · **Dal:** `antigravity/model02-multihazard-kaggle-training` (PR #74) · **Durum:** **`26 / 46 VERIFIED_COMPLETE` (`1980–2005` Kesintisiz Tamamlandı)**

---

## 1. Sıralı Yarıyıllık Edinim Sonuçları (Seçenek A — Kullanıcı Onaylı)

Önceki iki başarısız tam-yıl `2005` isteği (`558df7d5-e612-4ec3-b55e-18933d248d7b` ve `c5c7defa-1197-41f7-bb74-b7bc22c23d4b`) değişmez `resubmit_audit_log` ve `superseded_request_ids` kayıtlarında korunarak, tek aktif istek politikasıyla önce `H1`, tamamlanıp doğrulandıktan sonra `H2` indirildi:

| Alt Paket | Tarih Aralığı (`valid_time`) | Gün | EWDS Request ID | Boyut (B / MiB) | SHA-256 | QA & Durum |
| --- | --- | ---: | --- | ---: | --- | :-: |
| `glofas_v5_tr_dis24_2005_h1` | `2005-01-02 .. 2005-07-01` | `181` | `d0d6e773-8817-4b7f-a1f5-25a2e9a668e8` | `15.794.901` (`15,0632 MiB`) | `471dd6c13d53c1c2de611e891ae013053ff6dda7a750ac2fa3594ec364d63729` | **`VERIFIED_COMPLETE`** |
| `glofas_v5_tr_dis24_2005_h2` | `2005-07-02 .. 2006-01-01` | `184` | `e1d9b434-fecc-4523-9d67-a747aba4d882` | `12.584.713` (`12,0017 MiB`) | `8d01b067e1b47d954fdd3240cfd81c62386e82376bf430220c5e2ce0642a3e82` | **`VERIFIED_COMPLETE`** |

---

## 2. Kanonik `2005` Yıllık Birleştirme ve NetCDF QA Doğrulaması (`0 B` Ek Harici Transfer)

- **Birleştirme Yöntemi:** `merge_glofas_half_year_zips(...)` ile yeniden örnekleme veya interpolasyon yapılmadan, özdeş `(200, 500)` grid ve `avg_dis` (`m**3 s**-1`) birimi doğrulanarak birleştirildi.
- **Zaman Ekseni:** **`365 / 365`** benzersiz ardışık günlük adım (`2005-01-02 .. 2006-01-01`, GloFAS v5 `24h` end-of-window sözleşmesiyle `2004` sonu `2005-01-01` ile sıfır boşluk / sıfır çakışma).
- **Bilimsel QA Özeti:** `qa_passed = True`, `valid_land_fraction = 0,6890`, `negative_count = 0`, `min = 0,0 m³/s`, `p95 = 18,0312 m³/s`, `max = 14.610,3125 m³/s`.
- **Bağımsız SHA-256:**
  - Kanonik ZIP (`glofas_v5_tr_dis24_2005.zip`, `24.200.293 B`): `d9667d667cf5f8cd5d5dbcc90b8ee4fbdfa82d157e5fe6b1bb95f5b016dfd3f0`
  - Kanonik NetCDF (`24.745.669 B`): `8c1488fa618285fef3e1ad4337bbaac7c1fa2e39f03b2bc8ed5c9b3c2db968eb`
- **Çift Sayım Koruması:** Birleştirilmiş yerel dosya boyutu harici transfer sayacına eklenmedi (`external_transfer_bytes_added = 0`).

---

## 3. Güncel Arşiv ve Bütçe Muhasebesi

- **Tamamlanan Yıllık Paketler:** **`26 / 46` `VERIFIED_COMPLETE`** (`1980–2005`) + `smoke_2024_07` (`VERIFIED_COMPLETE`).
- **Kalan Paketler:** **`20 / 46`** (`2006–2025`, tamamı `NOT_SUBMITTED`, `active_requests = []`, `lease_active = false`).
- **Transfer Bütçesi:** `665.985.404 + 15.794.901 + 12.584.713` = **`694.365.018 B` (`662,1981 MiB`)** / `1,20 GiB` (`1.288.490.188 B`).
- **Kalan Bütçe:** **`594.125.170 B` (`566,6019 MiB`)** — kalan `20` yıllık paket için (`~26 MiB/yıl ≈ 520 MiB`) `1,20 GiB` tavanı içinde yeterli marj mevcuttur.
- **Güvenli PowerShell 5.1 Devam Komutu (`2006–2025`):**
  ```powershell
  Set-Location C:\Users\Erdem\Documents\AFET360-Model-02
  uv run --with httpx --with xarray --with h5netcdf --with h5py python scripts/flood_glofas_ewds_acquisition.py resume --max-packets 20 --max-wait-seconds 7200 --min-poll-seconds 30 --max-poll-seconds 300
  ```
