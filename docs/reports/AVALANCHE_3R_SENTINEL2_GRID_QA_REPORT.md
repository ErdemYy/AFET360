# AFET360 — AVALANCHE-3R Sentinel-2 Grid ve Reflectance QA Raporu

**Tarih:** 27 Aralık 2026 · **Denetlenen Sentinel-2 L2A Sahnesi:** `12 / 12`

## 1. Grid Hizalama ve Nodata-Aware Yeniden Örnekleme

- Her sahne için `B03 (10 m)`, `B11 (20 m)` ve `SCL (20 m)` bantlarının CRS, Affine dönüşüm matrisi, piksel orijini, mekânsal sınırlar, çözünürlük, nodata değeri, geçerli destek ve SHA-256 özeti `BandGridSpec` + `verify_sentinel2_band_alignment()` ile doğrulanmıştır.
- `B03` 10 m → 20 m ortalama yeniden örneklemesinde `nodata=0` açıkça `NaN` olarak maskelenmiştir (`src_nodata=nan`, `dst_nodata=nan`).
- `SCL` hizalaması yalnız `shape` eşitliğine değil CRS + Affine matris eşitliğine bağlıdır; herhangi bir kaymada `Resampling.nearest` zorunludur.

## 2. Reflectance Offset ve Çifte-Offset Koruması

- Microsoft Planetary Computer `sentinel-2-l2a` 2024 sahnelerinin (PB `05.10` / `05.11`) STAC metaverisi ve gerçek yerel DN dağılımları (`B11` kar üzeri min DN `1036–1048`) ürünün **ham ESA PB >= 04.00 DN** (`BOA_ADD_OFFSET = -1000`, harmonized DEĞİL) olduğunu kanıtlamıştır.
- Bu nedenle `reflectance = DN * 1e-4 - 0.1` tek kez uygulanmış, `is_harmonized_product=True` ile sıfırdan farklı offset verilmesi `ValueError` ile engellenmiştir.

| Pilot | Tarih | CRS | PB | Offset | B03–B11 Orijin Farkı (m) | SCL Affine Eşleşmesi | B11 Min DN (>0) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `bayburt_uzengili` | `2024-08-29` | `EPSG:32637` | `05.11` | `-0.1` | `[0.0, -10.0]` | `True` | `1065` |
| `bayburt_uzengili` | `2024-02-11` | `EPSG:32637` | `05.10` | `-0.1` | `[0.0, -10.0]` | `True` | `1048` |
| `erzurum_palandoken` | `2024-08-29` | `EPSG:32637` | `05.11` | `-0.1` | `[0.0, 0.0]` | `True` | `1447` |
| `erzurum_palandoken` | `2024-02-11` | `EPSG:32637` | `05.10` | `-0.1` | `[0.0, 0.0]` | `True` | `1036` |
| `hakkari_cilo` | `2024-08-23` | `EPSG:32638` | `05.11` | `-0.1` | `[10.0, -10.0]` | `True` | `1139` |
| `hakkari_cilo` | `2024-03-11` | `EPSG:32638` | `05.10` | `-0.1` | `[10.0, -10.0]` | `True` | `1067` |
| `rize_kackar` | `2024-08-21` | `EPSG:32637` | `05.11` | `-0.1` | `[10.0, 0.0]` | `True` | `1012` |
| `rize_kackar` | `2024-02-26` | `EPSG:32637` | `05.10` | `-0.1` | `[10.0, 0.0]` | `True` | `914` |
| `toroslar_aladaglar` | `2024-08-17` | `EPSG:32636` | `05.11` | `-0.1` | `[10.0, 0.0]` | `True` | `1178` |
| `toroslar_aladaglar` | `2024-02-24` | `EPSG:32636` | `05.10` | `-0.1` | `[10.0, 0.0]` | `True` | `1038` |
| `van_bahcesaray` | `2024-08-23` | `EPSG:32638` | `05.11` | `-0.1` | `[10.0, -10.0]` | `True` | `1930` |
| `van_bahcesaray` | `2024-02-20` | `EPSG:32638` | `05.10` | `-0.1` | `[10.0, -10.0]` | `True` | `1069` |
