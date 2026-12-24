# AFET360 — DROUGHT-4 Sağlayıcı Bilinen Hata Değerlendirme Raporu

**Faz:** DROUGHT-4  
**Tarih:** 2026-12-24  
**Durum:** `VERIFIED_NOT_AFFECTED_STATE_VARIABLES`

---

## 1. ECMWF 2022-09..2024-02 Birikimli Akı Hatasının Grup C Kapsam Değerlendirmesi

ECMWF ERA5-Land resmî dokümantasyonu ve Forum #2370 duyurusu uyarınca `DR2_ERA5L_ACCUMULATION_202209_202402` hatası yalnızca **birikimli akı (accumulated flux)** değişkenlerini (`tp`, `ssrd`, `ssr`, `str`, `e`, `pev`, `ro`) etkiler.

| Grup C Değişkeni | Değişken Doğası | 2022-09..2024-02 Hatasından Etkilenme | Bilinen Fiziksel Sınırlamalar |
|---|---|---|---|
| `swvl1`, `swvl2`, `swvl3`, `swvl4` | Anlık durum değişkeninin aylık ortalaması (`state`) | **Etkilenmez** (`monthly_averaged_reanalysis` geçerli) | Toplam su (sıvı + buz); doğrudan toprak nemi asimilasyonu yok; seyrek küçük negatif sayısal uç değerler QC ile maskelenir. |
| `stl1` | Toprak sıcaklığı seviye 1 (`state`, K) | **Etkilenmez** | Donmuş toprak bağlamı (`stl1 <= 273,15 K`) için kullanılır. |
| `snowc` | Kar örtüsü (`state`) | **Etkilenmez** | Kar örtüsü bağlamı için kullanılır. |
