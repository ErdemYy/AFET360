# AFET360 — MODEL-02 Veri Seti Manifesti (Güncel Veri Gerçekliği)

**Tarih:** 30 Aralık 2026  
**Değişmez Kural:** `0 B` yeni büyük veri edinimi, `0 B` ham VIIRS yeniden indirme, `9,39 GiB` ortak arazi rasterı topluca Kaggle'a yüklenmez; her ürün yalnız gerektirdiği kompakt bilimsel özellikleri kullanır.

## 1. Doğrulanmış Ulusal Veri Gerçekliği

| Veri Varlığı | Güncel Doğrulanmış Durum | Yerel Çalışma Klasörü (`.local/` — Git Dışı) | Gerçek Boyut | Güvenlik / Lisans | Hedef Drive Klasörü (`model_training/v1/`) |
| --- | --- | --- | --- | --- | --- |
| **Copernicus DEM GLO-30** | **`114 / 118`** pafta (`76/81` tam, `5/81` kısmi, `0/81` paftasız; `4` upstream `404`: `N39E044`, `N40E043`, `N40E044`, `N41E043`) | `AFET360-Model-01/.local/research/shared_dem/derived_terrain/` | `9,39 GiB` (topluca yüklenmez; ürün bazlı kompakt özet) | Açık kamu DSM (`EGM2008`, `DSM != DTM`) | `shared_data/terrain_compact/` |
| **Ulusal Günlük ERA5** | **`2 / 105`** tamamlandı (`era5_tr_tmax_1991`, `era5_tr_tmin_1991`); CDS `27df0cb6-2b05-4001-bacf-3d27020e20d7` kuyrukta (yeniden gönderilmez) | `AFET360-Meteorology-MET3/.local/research/meteorology/met3/` | `3,06 MB` (`2` paket) + `82 KB` (`3` smoke) | Copernicus CDS lisansı | `shared_data/meteorology/` *(105/105 sonrası)* |
| **Kuraklık SPI/SPEI/SSMI/SRI** | `81` il, `115` havza, `8.258` hücre, `444` ay (`1989–2025`) | `AFET360-Drought-DR2/.local/` .. `DR6/.local/` | `~15–40 MiB` kompakt NPZ | Açık araştırma reanalizi | `shared_data/drought/` |
| **Wildfire `WF-DATASET-R3`** | **`36/36`** partisyon, **`227.168`** örnek (`595` pos / `156.835` neg / `69.738` hariç), `439` olay grubu, `0` sızıntı; ham VIIRS `8.189` çift (`0 B` tekrar) | Google Drive (`AFET360_Cloud_Outputs/ml_dataset/v1/` — **salt okunur**) | Mevcut Drive arşivi | Drive bağımsız SHA-256 ön koşulu | Salt-okunur okunur (çoğaltılmaz) |
| **Deprem Katalog & Artçı** | `103.832` kanonik olay + `15` artçı dizisi (`6.656` üye) | `AFET360-Earthquake/.local/` | `< 20 MiB` | USGS / AFAD açık araştırma | `shared_data/earthquake/` |
| **Heyelan Rize Envanteri** | `1.211` Zenodo poligonu + `2.332,77 km²` yamaç birimleri | `AFET360-Landslide-LS2/.local/` & `LS3/.local/` | `< 50 MiB` | Zenodo CC-BY / GLO-30 | `shared_data/landslide/` |
| **Tsunami & Çığ Pilotları** | `90` USGS + 2017/2020 MT + GEBCO/EMODnet + `131` IOC; `6` çığ pilotu (`643` PRA) | `AFET360-Tsunami-TS*` & `AFET360-Avalanche-AV*` | `< 100 MiB` | Açık bilimsel kaynaklar | `shared_data/tsunami/`, `shared_data/avalanche/` |
