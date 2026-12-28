# AFET360 — TSUNAMI-2 Tarihsel Tsunami Envanteri ve Deniz Seviyesi Gözlem Edinim Planı (`TSUNAMI_2_HISTORICAL_INVENTORY_ACQUISITION_PLAN.md`)

**Durum:** **`PLANNED_NOT_STARTED`** (Kullanıcı açık onayı olmadan TSUNAMI-2 başlatılmaz.)

## 1. Kapsam

1. **NOAA/NCEI Global Historical Tsunami Database (REST API v1, Public Domain):** Doğu Akdeniz, Ege, Marmara ve Karadeniz olay ve run-up kayıtlarının TSUNAMI-0R `ts0r.contracts.v2` (`CanonicalHistoricalTsunamiEvent`) sözleşmesine aktarımı.
2. **Lisans Denetimli Açık Akademik Saha Araştırmaları:** Yalnızca açık lisanslı (`CC-BY-3.0/4.0`, örn. NHESS 2017 Bodrum-Kos & 2020 Samos-İzmir saha run-up makaleleri) makalelerin ayrı kaynak kayıtları olarak belgelenmesi (`auto_merged = false`).
3. **Deniz Seviyesi Gözlem Arşivi (IOC SLSMF, PSMSL, UHSLC):** Tarihsel istasyon metadata ve olay pencereleri; negatif dalga çekilmeleri ve anomali kayıtları silinmeden korunacaktır. Kurumsal kısıtlı kaynaklar (HGM TUDES, KOERI, AFAD TABB) yazılı izin olmadan **fail-closed** kalır.
4. **Kalan 17 Karadeniz Copernicus DEM GLO-30 Paftası (Opsiyonel Tamamlama):** Kullanıcı onayıyla ayrı bir alt bütçe (~380 MiB) tanımlanarak tamamlanabilir.

## 2. Önerilen TSUNAMI-2 Veri ve Donanım Bütçesi

- **Toplam Transfer Tavanı:** `<= 150 MiB` (tarihsel kataloglar + açık akademik ekler + PSMSL/IOC/UHSLC deniz seviyesi kayıtları)
- **Disk Tavanı:** `<= 500 MiB` · **Peak OS RSS:** `<= 1 GiB` · **CPU-only `<= 2` thread** · **Frontend (`apps/web/`) değişikliği:** `0`.
