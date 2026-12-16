# AFET360 — MET-1 Kontrollü NOAA GHCN-Daily Edinim ve Klimatoloji Hazırlık Raporu

**Tarih:** 2026-12-16 · **Kaynak:** `https://noaa-ghcn-pds.s3.amazonaws.com/csv/by_station/{STATION_ID}.csv` (`CC0 1.0`, TLS doğrulamalı bounded streaming).  
**Transfer:** **`25.353.887 B` (`24,18 MiB`)** (`<= 35 MiB` alt bütçesi içinde).

## 1. Seçilen 14 Pilot İstasyon (7 Coğrafi Bölge × 2 İstasyon, 2 m – 1.795 m Yükseklik Çeşitliliği)
| İstasyon ID | Ad | İl | Bölge | WMO ID | Yükseklik (m) |
| --- | --- | --- | --- | --- | ---: |
| `TUM00017190` | AFYON | Afyonkarahisar | Aegean | 17190 | 1.008,9 |
| `TUM00017220` | IZMIR/GUZELYALI | İzmir | Aegean | 17220 | 29,0 |
| `TUM00017088` | GUMUSHANE | Gümüşhane | Black Sea | 17088 | 1.219,0 |
| `TUM00017030` | SAMSUN | Samsun | Black Sea | 17030 | 4,0 |
| `TUM00017140` | YOZGAT | Yozgat | Central Anatolia | 17140 | 1.298,0 |
| `TUM00017080` | CANKIRI | Çankırı | Central Anatolia | 17080 | 751,0 |
| `TUM00017098` | KARS | Kars | Eastern Anatolia | 17098 | 1.795,0 |
| `TUM00017202` | ELAZIG | Elazığ | Eastern Anatolia | 17202 | 892,1 |
| `TUM00017150` | BALIKESIR | Balıkesir | Marmara | 17150 | 103,6 |
| `TUM00017056` | TEKIRDAG | Tekirdağ | Marmara | 17056 | 3,0 |
| `TU000017240` | ISPARTA | Isparta | Mediterranean | 17240 | 997,0 |
| `TU000017375` | FINIKE | Antalya | Mediterranean | 17375 | 2,0 |
| `TUM00017210` | SIIRT | Siirt | Southeastern Anatolia | 17210 | 896,0 |
| `TUM00017270` | SANLIURFA | Şanlıurfa | Southeastern Anatolia | 17270 | 452,0 |

## 2. Normalizasyon ve Kalite Özeti (`1991–2025` penceresi)
- Toplam normalize gözlem: **`319.547`** (`319.306` `VALID`, `241` `REJECTED` [sağlayıcı `Q_FLAG` karantinası, silinmeden saklandı], `0` `SUSPECT`, `0` `TMAX < TMIN` çelişkisi).
- `TMAX`/`TMIN` onda bir `°C` → `°C`, `PRCP` onda bir `mm` → `mm`, `SNOW`/`SNWD` → `mm`, `M_FLAG`/`Q_FLAG`/`S_FLAG` ayrı saklanır; homojenizasyon uygulanmamıştır (`homogenization_applied=false`).

## 3. 1991–2020 Klimatoloji Baseline Hazırlığı (Önemli Ampirik Bulgu)
- Değerlendirilen **`42` seri** (`14` istasyon × `daily_tmax`, `daily_tmin`, `precipitation`) içinde WMO-No. 1203 / ETCCDI sıkı tamlık şartını (`>= 24/30` tam yıl, yılda `>= 350` geçerli gün) karşılayan seri sayısı: **`0 / 42`**.
- **Bilimsel Sonuç:** Açık NOAA GHCN-Daily Türkiye sinoptik serilerinde 1991–2020 dönemi içinde çok yıllık veri boşlukları mevcuttur. Bu bulgu ulusal klimatoloji baseline'ının uydurulmadan dondurulmadığını (`baseline_frozen=false`) ve MET-3 için CDS ERA5 + (izin alındığında) MGM MEVBİS gereksinimini ampirik olarak kanıtlar.
