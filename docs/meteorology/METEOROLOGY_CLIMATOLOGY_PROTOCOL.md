# AFET360 — Klimatoloji, ETCCDI Ekstrem İndeksleri ve Aşırı Değer Protokolü (MET-0)

**Aday İklim Normali Dönemi:** `1991–2020` (WMO-No. 1203; kullanıcı kabulü olmadan **DONDURULMAMIŞTIR** — `baseline_frozen=false`, `thresholds_frozen=false`).  
**Kod Karşılığı:** `apps/api/afet360_api/meteorology/capabilities.py` (`CLIMATOLOGY_INDICES`, `GET /api/v1/meteorology/climatology/definitions`).

---

## 1. 1991–2020 Aday Referans Döneminin Değerlendirmesi

- **WMO Standardı:** WMO-No. 1203, güncel 30 yıllık küresel iklim normali olarak `1991–2020` dönemini tanımlar.
- **Kaynak Kapsamı:** ECMWF ERA5 (`1940+`) ve ERA5-Land (`1950+`) `1991–2020` dönemini `%100` kesintisiz kapsar. Açık NOAA GHCN-Daily Türkiye istasyonları bu dönemin önemli bölümünü kapsasa da istasyon bazlı eksiklik kontrolü zorunludur.
- **Durağan Olmama (Non-stationarity):** Türkiye'de son 30 yıldaki ısınma eğilimi nedeniyle `1991–2020` referansına göre hesaplanan anomaliler ile `1961–1990` referansına göre hesaplanan anomaliler sistematik olarak farklılaşır; bu nedenle seçili referans dönemi her çıktı metadata'sında zorunlu taşınır.

---

## 2. 16 Aday ETCCDI ve Rüzgâr Ekstrem Göstergesi

| Kod | Ad | Tip | Matematiksel Tanım | Yüzdelik / Eşik Yöntemi | Eksiklik Toleransı | Birim |
| --- | --- | --- | --- | --- | --- | --- |
| `TXx` | En Yüksek Günlük Tmax | `BLOCK_EXTREME` | `max(TX_ij)` | Blok maksimum (GEV girdisi) | `<=3` gün/ay veya `<=15` gün/yıl | `°C` |
| `TNn` | En Düşük Günlük Tmin | `BLOCK_EXTREME` | `min(TN_ij)` | Blok minimum (GEV girdisi) | `<=3` gün/ay veya `<=15` gün/yıl | `°C` |
| `TX90p` | Sıcak Günler Yüzdesi | `LOCAL_PERCENTILE` | `TX > P90(1991–2020)` gün yüzdesi | Zhang et al. (2005) 5 günlük merkezli bootstrap | Tabanda `>=%80` yıl; hedefte `<=%10` eksik | `%` |
| `TN10p` | Soğuk Geceler Yüzdesi | `LOCAL_PERCENTILE` | `TN < P10(1991–2020)` gün yüzdesi | 5 günlük merkezli bootstrap | Tabanda `>=%80` yıl; hedefte `<=%10` eksik | `%` |
| `WSDI` | Sıcak Dönem Süre İndeksi | `LOCAL_PERCENTILE` | `TX > P90` koşulunun `>=6` ardışık gün sayısı | 5 günlük bootstrap P90 | `<=15` eksik gün/yıl | gün |
| `CSDI` | Soğuk Dönem Süre İndeksi | `LOCAL_PERCENTILE` | `TN < P10` koşulunun `>=6` ardışık gün sayısı | 5 günlük bootstrap P10 | `<=15` eksik gün/yıl | gün |
| `Rx1day` | Maks. 1 Günlük Yağış | `BLOCK_EXTREME` | `max(RR_ij)` | Blok maksimum (GEV girdisi) | `<=3` gün/ay veya `<=15` gün/yıl | `mm` |
| `Rx5day` | Maks. 5 Günlük Yağış | `BLOCK_EXTREME` | 5 günlük kayan toplam maksimumu | Çok günlük birikim bloğu | Pencere içi eksik gün pencereyi geçersiz kılar | `mm` |
| `R95p` | Çok Yağışlı Günler Toplamı | `LOCAL_PERCENTILE` | `RR >= 1 mm` ve `RR > P95` toplamı | 1991–2020 yağışlı gün P95 | `<=15` eksik gün/yıl | `mm` |
| `R99p` | Aşırı Yağışlı Günler Toplamı | `LOCAL_PERCENTILE` | `RR >= 1 mm` ve `RR > P99` toplamı | 1991–2020 yağışlı gün P99 | `<=15` eksik gün/yıl | `mm` |
| `CDD` | Ardışık Kurak Günler | `DURATION_COUNT` | `RR < 1,0 mm` en uzun ardışık gün | Sabit `1,0 mm` ıslak gün eşiği | `<=15` eksik gün/yıl | gün |
| `CWD` | Ardışık Yağışlı Günler | `DURATION_COUNT` | `RR >= 1,0 mm` en uzun ardışık gün | Sabit `1,0 mm` ıslak gün eşiği | `<=15` eksik gün/yıl | gün |
| `FD` | Donlu Günler | `FIXED_THRESHOLD` | `TN < 0 °C` gün sayısı | Sabit fiziksel donma eşiği (`0 °C`) | `<=15` eksik gün/yıl | gün |
| `ID` | Buzlu Günler | `FIXED_THRESHOLD` | `TX < 0 °C` gün sayısı | Sabit fiziksel eşik (`0 °C`) | `<=15` eksik gün/yıl | gün |
| `TR` | Tropikal Geceler | `FIXED_THRESHOLD` | `TN > 20 °C` gün sayısı | Sabit eşik (`20 °C`); `TN90p` ile ayrı | `<=15` eksik gün/yıl | gün |
| `WIND_GUST_EXCEEDANCE` | Rüzgâr Hamlesi Aşımı | `LOCAL_PERCENTILE` | Günlük maks. hamle eşik aşım günü | Sabit (`17,2`/`25 m/s`) ve yerel P98 ayrı | `<=15` eksik gün/yıl | gün |

---

## 3. Aşırı Değer Analizi (Extreme Value Theory — EVT) Protokolü

- **Block Maxima / GEV:** Yıllık maksimumlar (`Rx1day`, `TXx`, `TNn`, yıllık maks. hamle) için Generalized Extreme Value dağılımı (minimum en az 30 yıllık bağımsız blok; güven aralıkları profile-likelihood veya bootstrap ile zorunludur).
- **Peaks Over Threshold (POT) / GPD:** Yüksek eşik üstü olaylar için Generalized Pareto dağılımı; aynı sinoptik fırtınadan doğan ardışık günlerin bağımsızlık ihlalini önlemek için **declustering** (ör. minimum `r=3` gün ayırma) zorunludur.
- **Dönüş Periyodu Yorumu:** `T=100` yıllık dönüş seviyesi, olayın "yalnız 100 yılda bir olacağı" anlamına **gelmez**; her yıl aşılma olasılığının durağan varsayım altında `1/100` (`%1`) olduğunu ifade eder.
- **Durağan Olmama (Nonstationary EVT):** Sıcaklık ve aşırı yağış trendleri nedeniyle zaman-bağımlı konum/ölçek parametreli (`mu(t)`) modeller MET-5/MET-9 aşamalarında durağan modellerle kıyaslanacaktır.
- **MET-0 Sınırı:** MET-0 kapsamında **hiçbir ulusal GEV/GPD model fit'i yapılmamıştır** (`extreme_value_models_fitted=false`). Veri yetersizliğinde sahte dönüş seviyesi haritası üretilmez.
