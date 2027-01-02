# AFET360 — MODEL-03D-ACQ-02: Ulusal GloFAS v5 Arşiv Kalite Kontrolü (QA) Sözleşmesi

- **Tarih:** 1 Ocak 2027
- **Uygulama Modülü:** [ewds_glofas_acquisition.py](file:///C:/Users/Erdem/Documents/AFET360-Model-02/scripts/afet360_training/ewds_glofas_acquisition.py) (`inspect_glofas_netcdf_qa`, `verify_archive`)

---

## 1. Yıllık Paket Bazlı Zorunlu 9 QA Kapısı

Her yıllık paket (`glofas_v5_tr_dis24_1980..2025`) diske atomik olarak (`.zip.part` → `.zip`) indirilip şu 9 kapıdan geçmeden `VERIFIED_COMPLETE` olmaz:
1. **Ürün Sürümü:** `version_5_0` (`consolidated`, `lisflood`, `timespan=time_mean`).
2. **Eksiksiz Zaman Ekseni:** Artık yıl duyarlı (`calendar.isleap(year)`) tam `365` veya `366` gün; `46` yılda toplam **`16.802`** gün.
3. **Kanonik Grid Fingerprint:** `(200, 500)`, `lat [34,025, 43,975]`, `lon [23,025, 47,975]`, adım `0,05°`.
4. **Değişken & Birim:** `avg_dis`, birim `m**3 s**-1`.
5. **Negatif & Geçersiz Değer:** `negative_count == 0`, sonlu pozitif kara akışı `> 0`.
6. **Kara Maskesi Dürüstlüğü:** Kara dışı deniz/okyanus hücrelerindeki `NaN` değerleri asla yapay debiyle doldurulmaz (`valid_land_fraction ≈ 0,6890`).
7. **Bağımsız Çift SHA-256:** Hem `.zip` hem açılmış `.nc` SHA-256 özeti kaydedilir.
8. **Transfer & Bütçe Muhasebesi:** `total_transfer_bytes <= 1.288.490.188 B` (`1,20 GiB`); akış sırasında aşım anında `.part` silinir ve fail-closed durur.
9. **Request ID & Provenance:** Her paketin EWDS `request_id`, gönderim/tamamlanma UTC zaman damgası ve QA özeti `ewds_checkpoint.json` içinde saklanır.

---

## 2. Mevcut `verify` Çıktısı (1 Ocak 2027)

- `archive_status`: **`INCOMPLETE`**
- `smoke_verified_on_disk`: **`true`** (`smoke_2024_07.zip` SHA-256 `69e1d4d0...`, NC SHA-256 `fc17af2f...`)
- `yearly_packets_verified_on_disk`: **`0 / 46`** (`1980` şu an EWDS'de `RUNNING`, `1981–2025` `NOT_SUBMITTED`)
- `issues`: `[]`
