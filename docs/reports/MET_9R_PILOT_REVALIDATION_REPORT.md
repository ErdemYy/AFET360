# AFET360 Meteoroloji — MET-9R Gerçek Pilot Yeniden Doğrulama ve ERA5 Smoke Resume Raporu

**Tarih:** 17 Aralık 2026  
**Branch / PR:** `antigravity/meteorology-met9-verification-calibration` (PR #29)  
**Yeni NWP Veri Transferi:** **0 B** (mevcut MET-9 `440` GRIB2 + MET-1 `14` ISD arşivi salt okunur yeniden işlendi)  
**İşlem Süresi / Pik İzlenen Bellek:** `67,21 s` / `23,16 MiB` (CPU-only, `<= 2` thread)  
**ERA5 Kontrollü Resume (MET-3 Defteri):** `smoke_tmin_2024_07.nc` (`5c1d87e1-7f92-4246-9ead-00fc81c45d33`) **`27.559 B`** indirildi ve doğrulandı (`smoke 2/3`); `smoke_prcp_2024_07` (`8ce6edb5-0f06-4af1-8164-ba44f1913df4`) tek eşzamanlılıkla kuyruğa alındı (`0/105` ulusal üretim).  
**Statü:** `REVIEW_REQUIRED_WITH_LIMITATIONS` (`MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `NOT_CALIBRATED`, `baseline_frozen=false`, `strict_as_of_eligible=false`)

## 1. Pilot Kapsamı ve Önceki Hedefle Karşılaştırma

Mevcut MET-9 arşivi:
- **GFS `0,25°`:** `16` başlatma günü (2023–2024 mevsimsel katmanlı), `7` NOAA ISD Türkiye istasyonu, `4` vade (`12/24/48/72h`) = **`448`** planlanan istasyon-gün-vade fırsatı → **`227`** geçerli `T2m` eşleşmesi (%50,7), **`228`** geçerli `Wind 10m` eşleşmesi (%50,9), `0` MET-9R kural ihlali reddi.
- **GEFS `0,50°` (`f024`):** `8` başlatma günü, **`31/31`** tam üye (`gec00`, `gep01..gep30` kimlik kanıtlı `FULL_ROSTER`), `56` planlanan istasyon-gün fırsatı → **`20`** geçerli eşleşme (%35,7).
- **Kapsam Sınırı:** Bu pilot örneklemi önceki geniş çok-mevsimli/çok-yıllı ulusal doğrulama hedefinin (`>= 90–365` gün, geniş istasyon ağı) belirgin biçimde altındadır. Sonuçlardan Türkiye geneli operasyonel model başarısı çıkarılamaz.

## 2. Gözlem Eksikliğine Bağlı Seçilim Etkisi (12Z vs 00Z Farkı)

İstasyon bazlı sinoptik saat analizi, pilot metriklerinde güçlü bir **12Z vs 00Z gözlem eksikliği seçilim etkisi** olduğunu kanıtlamıştır:

| İstasyon | 12Z Planlanan (`f012`) | 12Z `T2m` Eşleşen | 00Z Planlanan (`f024/48/72`) | 00Z `T2m` Eşleşen | 00Z Eşleşme Oranı |
|---|---:|---:|---:|---:|---:|
| `17020099999` Bartın | 16 | 16 | 48 | 8 | %16,7 |
| `17046099999` Ardahan | 16 | 16 | 48 | 8 | %16,7 |
| `17050099999` Edirne | 16 | 16 | 48 | 25 | %52,1 |
| `17080099999` Çankırı | 16 | 15 | 48 | 2 | %4,2 |
| `17098199999` Siirt | 16 | 16 | 48 | **0** | **%0,0** |
| `17155099999` Kütahya | 16 | 16 | 48 | 34 | %70,8 |
| `17238099999` Burdur | 16 | 16 | 48 | 39 | %81,3 |
| **Toplam** | **112** | **111 (%99,1)** | **336** | **116 (%34,5)** | **%34,5** |

- **Bilimsel Sonuç:** `12h` vadesi tüm 7 istasyonu (%99,1, gündüz 12Z) kapsarken; `24/48/72h` vadeleri (gece 00Z) ağırlıklı olarak Burdur, Kütahya ve Edirne'den oluşmaktadır (Siirt `%0`, Çankırı `%4,2`). Bu nedenle `12h` ile `24/48/72h` hatalarının doğrudan karşılaştırılması istasyon/diurnal seçilim yanlılığı taşır.

## 3. Önceki (MET-9) ve Yeni (MET-9R) Sonuçların Karşılaştırılması

| Metrik | MET-9 (`v1`) | MET-9R (`v2` Sertleştirilmiş) | Fark Nedeni ve Bilimsel Yorum |
|---|---:|---:|---|
| GFS `T2m` geçerli çift (`n`) | `227` | `227` (`0` ret) | Aynı eşleşme sayısı; tüm çiftler ±30 dk, UTC, yükseklik ve duplicate kontrolünden geçti. |
| GFS `T2m` Bias / MAE / RMSE (°C) | `-1,007` / `2,386` / `3,003` | `-0,991` / `2,198` / `2,658` | `rasterio.DatasetReader.index()` hücre-merkezi ters afin dönüşümü kullanımı (en yakın hücre sınır yuvarlama hassasiyeti). |
| GFS `Wind 10m` geçerli çift (`n`) | `228` | `228` (`0` ret) | Pozitif rüzgâr yanlılığı (`+1,323 m/s`, RMSE `2,059 m/s`, MAE `1,609 m/s`, r `0,566`) korunur; `0,25°` grid–nokta temsil farkı ve küçük örneklemle sınırlıdır. |
| Persistence `T2m` MSE Skill (`12/24/48/72h`) | Boolean flag (`baseline_cutoff_valid=True`) | `+0,922` (`n=40`) / `+0,454` (`n=39`) / `+0,660` (`n=37`) / `+0,762` (`n=31`) | Her vaka `PersistenceReferenceRecord` (`obs <= init <= cutoff`) ile doğrulandı; `cutoff_accounting_verified=True`, ancak arşiv damgası nedeniyle `strict_as_of_eligible=False` korundu. |
| GEFS `31/31` CRPS / Fair CRPS (°C, `n=20`) | `1,6145` / `1,6067` | `1,6145` / `1,6067` | Birebir aynı; şimdi 31 üyenin (`gec00`, `gep01..gep30`) tam `EnsembleCaseMetadata` roster kimlik kanıtıyla (`FULL_ROSTER`, `roster_identity_verified=True`). |
| GEFS Spread–Skill / Rank Edge (`n=20`) | `0,2069` / `0,600` | `0,2069` / `0,600` | Alt-yayılım (`spread_skill_ratio=0,207`, `RMS spread=0,468 °C` vs `RMSE=2,262 °C`) güçlüdür; ancak yalnız `n=20` / 8 gün / `0,50°` grid–nokta temsil farkıyla sınırlıdır. |
| GEFS Brier Score (`<0 °C`, `>=20 °C`, `n=20`) | `0,0` | `0,0` (`NOT_CALIBRATED`) | **Kusursuz kalibrasyon DEĞİLDİR:** `n=20` küçük örneklemde `<0 °C` için yalnız 1 olay ve 3/5 boş reliability kutusu vardır; `BSS` `baseline_frozen=false` nedeniyle üretilmez. |

## 4. ERA5 CDS Kontrollü Smoke Resume (Orijinal MET-3 Transfer Defteri)

- **`smoke_tmax_2024_07.nc`** (`d6a6c623-2a0c-4a8e-ae31-6137bb367756`): Değiştirilmedi (`27.686 B`, SHA-256 `3beb8b50cbbc808c9d0d4ebf68951eca0c76c0e36cd0687ab81fbb4b428f89eb`, `VERIFIED_COMPLETE`).
- **`smoke_tmin_2024_07.nc`** (`5c1d87e1-7f92-4246-9ead-00fc81c45d33`): Duplicate istek açılmadan `get_remote()` ile indirildi (`27.559 B`, SHA-256 `4ad40ac031d630b4e83e48e6fd1a0cab3098cade7489644f3dd1756ab566daea`, `NETCDF4_HDF5`, `t2m` birimi `K`, şekil `[31, 5, 7]`, native `0,25°` tam hizalı, `31/31` gün, `0` NaN, aralık `283,1039–296,0005 K`, **`VERIFIED_COMPLETE`**).
- **`smoke_prcp_2024_07`**: Tek eşzamanlılık kuralıyla (`active_inflight=0 -> 1`) kuyruğa alındı (`8ce6edb5-0f06-4af1-8164-ba44f1913df4`, `QUEUED`, bekleme döngüsüne girilmedi).
- **Güncel Smoke & Bütçe Durumu:** Smoke **`2/3`** (`smoke_gate_passed=false`), ulusal üretim **`0/105`**, MET-3 defteri toplamı `75.301.325 B` / `1.342.177.280 B` (`1,25 GiB`), `baseline_frozen=false`.
