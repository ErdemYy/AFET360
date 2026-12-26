# AFET360 — DROUGHT-9 Mevsimsel Tahmin Kaynak Kayıt Raporu

- **SEAS5 (`system=5`) vs SEAS5.1 (`system=51`) Ayrımı:** Birleştirme yasaktır (`merge_with_sys5_allowed=false`).
- **MET-9 Kısa Vadeli GFS/GEFS:** Mevsimsel kuraklık doğrulaması yerine ikame edilmez.

| Kaynak ID | Sağlayıcı | Model & Sistem | Doğal Çözünürlük | Lisans |
|---|---|---|---|---|
| `C3S_ECMWF_SEAS51_SYS51` | `Copernicus C3S / ECMWF` | `ECMWF SEAS5.1` (`sys=51`) | `1.0°` | `C3S_COPERNICUS_LICENCE` |
| `C3S_ECMWF_SEAS5_SYS5` | `Copernicus C3S / ECMWF` | `ECMWF SEAS5 (Legacy)` (`sys=5`) | `1.0°` | `C3S_COPERNICUS_LICENCE` |
| `NOAA_CFSV2_SEASONAL` | `NOAA / NCEP` | `NCEP CFSv2` (`sys=2`) | `1.0°` | `US_PUBLIC_DOMAIN` |
| `MET9_GFS_GEFS_SHORT_RANGE` | `AFET360 MET-8R/MET-9 Reuse Registry` | `NOAA GFS / GEFS (Short-Range)` (`sys=GEFSv12`) | `0.25°` | `NOAA_PUBLIC_DOMAIN` |
