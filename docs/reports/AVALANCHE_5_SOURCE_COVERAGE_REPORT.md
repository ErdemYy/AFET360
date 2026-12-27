# AFET360 — AVALANCHE-5 Kaynak Kapsamı, MET-7 Yeniden Kullanımı ve 81 İl Yeterlilik Raporu

**Tarih:** 27 Aralık 2026 · **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

## 1. Yeniden Kullanılan MET-7 İstasyon Arşivleri (`0 B` Ek Transfer)

| Kaynak | Kapsam | Gözlem Satırı | Yükseklik Dağılımı | Bilimsel Sınırlama |
| --- | --- | ---: | --- | --- |
| NOAA GHCN-Daily (MET-1 + MET-3) | `59` Türkiye istasyonu (`SNWD`: `58` dosya başlığı / `43` temiz seri; `SNOW`: `2` ham sütun, MET-7 temiz seri `0/59`) | `1.381.899` | Min `2,0 m` · Medyan `686,1 m` · Maks **`1.795,0 m`** · **`>= 2.000 m`: `0` istasyon** | Vadi/havalimanı istasyonu yüksek irtifa kar paketi ölçümü değildir |
| NOAA ISD Global Hourly (MET-1) | `14` istasyon-yıl arşivi (`7` benzersiz istasyon) | `55.167` | Havalimanı / sinoptik vadi istasyonları | Dağ yamacı yerel rüzgârı veya kar yüklemesi değildir |
| MGM Yüksek İrtifa İstasyonları | `0` istasyon | `0` | — | `BLOCKED_PERMISSION_REQUIRED` |

## 2. 6 Öncelikli Dağlık Pilot Kapsamı (Saatlik ERA5-Land `0,1°`)

6/6 öncelikli pilotun tamamı (`van_bahcesaray`, `bayburt_uzengili`, `rize_kackar`, `erzurum_palandoken`, `hakkari_cilo`, `toroslar_aladaglar`) 3 kış epizodunda (`2020-02-01..10`, `2022-03-15..24`, `2024-02-01..10`) toplam **`4.320` saatlik gözlem** (`18` pilot-epizot × `240` saat) ile kapsanmıştır.

## 3. 81 İl Veri Yeterliliği Özeti

- **Aylık kar klimatolojisi (AV-3R / DROUGHT-6R):** `81 / 81` il (makro bağlam).
- **DEM kapsamlı iller (AV-4R):** `32 / 81` il (`25 / 81` tam fiziksel PRA destekli).
- **Saatlik ERA5-Land pilot penceresi (T2m, SF_WE, Rüzgâr, RoS):** **`6 / 81` il** (`TR-25` Erzurum, `TR-30` Hakkâri, `TR-51` Niğde/Aladağlar, `TR-53` Rize, `TR-65` Van, `TR-69` Bayburt) — statü: `PILOT_WINDOW_HOURLY_REANALYSIS_ONLY_NOT_NATIONAL`.
- **Kalan `75 / 81` il:** `NO_HOURLY_REANALYSIS_ACQUIRED_UNASSESSED`.
- **Doğrudan yüksek irtifa gözlemi ve kar paketi stratigrafisi:** **`0 / 81` il** (`false`).
- 6 pilotluk saatlik yeniden analiz kesinlikle Türkiye'nin tamamını kapsayan operasyonel veri olarak sunulmamaktadır.
