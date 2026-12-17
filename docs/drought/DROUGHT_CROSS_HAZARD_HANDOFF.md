# AFET360 Kuraklık Modülü — Çapraz Afet (Cross-Hazard) Devir Sözleşmeleri

**Kod Referansı:** `apps/api/afet360_api/drought/taxonomy.py` (`DROUGHT_CROSS_HAZARD_HANDOFFS`)  
**Koruma Kuralı:** Diğer afet modüllerinin (Earthquake PR #7, Flood PR #13, Landslide PR #14–#18/#25, Wildfire Colab/Drive) runtime kaynaklarına dokunulmamıştır. **Kuraklık indeksi asla doğrudan yangın olasılığına veya heyelan olasılığına dönüştürülmez.**

| Devir Yönü | İzinli Girdiler | Yasaklı Doğrudan Dönüşümler | Durum |
|---|---|---|---|
| **Meteorology → Drought** | 59 GHCN (salt okunur), 7 ISD pilotu, MET-4 sıcak hava dalgaları, MET-5 CDD/yağış, MET-7 SNWD (SWE değil!), 81 il | GHCN `0/59` ile SPI ilanı; SNWD→SWE; MET-9 T2m/Wind→yağış doğrulaması | `READONLY_ARCHIVE_REUSE` |
| **Drought → Wildfire** | `P - ET0`, VPD, kök-bölgesi SM anomalisi, NDVI/EVI/VCI/ESI, donmuş SPI/SPEI-3/6 | Kuraklık indeksinden doğrudan yangın tutuşma/yayılım olasılığı üretme | `DESIGN_CONTRACT_ONLY` |
| **Drought → Flood** | Öncül toprak nemi açığı/kabuklaşma, kar depolama-erime geçişi | Kuraklık şiddetinden doğrudan sel olasılığı veya su derinliği üretme | `DESIGN_CONTRACT_ONLY` |
| **Drought → Landslide** | Uzun süreli toprak kuruması/çatlama bağlamı, kuraklık sonrası örtü kaybı | Kuraklık indeksinden doğrudan heyelan duyarlılığı/olasılığı üretme | `DESIGN_CONTRACT_ONLY` |
| **Drought → Agriculture** | SSMI, FAO-56 ET0, VCI/TCI/VHI/ESI (CLC 211 yağışa bağlı vs 212 sulanan ayrı) | Resmî rekolte/hasar beyanı veya destek kararı üretme | `DESIGN_CONTRACT_ONLY` |
| **Drought → Water Resources** | 25 havza bazlı SPI/SPEI-6/12/24, SWE, GloFAS/ERA5-Land akış, GRACE TWS (uyarıyla) | Yüzey alanını hacim sayma; GRACE TWS'yi akifer seviyesi sayma; resmî su tahsis talimatı | `DESIGN_CONTRACT_ONLY` |
