# AFET360 — AVALANCHE-7 Kontrollü Veri Edinimi ve Provenance Raporu

**Tarih:** 27 Aralık 2026 · **Protokol:** Tek aktif HTTP isteği, TLS açık, HTTP 429 fail-closed, `0 B` yeni DEM.

## 1. Bütçe ve Transfer Muhasebesi

- **İlk Smoke Edinimi (`hakkari_cilo`):** `183.902 B` (**`0,1754 MiB <= 20 MiB`**, **PASS**)
- **Toplam Yeni Dış Transfer:** `28.416.899 B` (**`27,10 MiB <= 150 MiB`**, **PASS**)
- **Başarısız / Retry Transfer:** **`0 B`**
- **Yeni DEM Transferi:** **`0 B`**
- **Yeni Yerel Disk:** `28.988.209 B` (**`27,6453 MiB <= 2 GiB`**, **PASS**)
- **Peak OS RSS:** **`491,93 MiB <= 2.048 MiB`** · **Süre:** `75,28 s` (CPU-only, `<= 2` thread)

## 2. Edinilen Gerçek Veri Paketleri Envanteri

| Kaynak Kimliği | Lisans | Veri Zaman Damgası (UTC) | Transfer (`B`) | SHA-256 (ilk 16) | Durum |
| --- | --- | --- | ---: | --- | --- |
| `osm_overpass_hakkari_cilo` (smoke) | ODbL-1.0 | `2026-12-27T14:11:03Z` | `183.902` | `070582c6633a6187` | `VERIFIED_COMPLETE` (`32` öğe) |
| `osm_overpass_van_bahcesaray` | ODbL-1.0 | `2026-12-27T14:11:03Z` | `396.524` | `f345623cbc2f6d2e` | `VERIFIED_COMPLETE` (`259` öğe) |
| `osm_overpass_bayburt_uzengili` | ODbL-1.0 | `2026-12-27T14:11:03Z` | `1.261.479` | `6d7dde99d249557e` | `VERIFIED_COMPLETE` (`905` öğe) |
| `osm_overpass_rize_kackar` | ODbL-1.0 | `2026-12-27T14:11:03Z` | `366.254` | `cbab0ea06b90622a` | `VERIFIED_COMPLETE` (`345` öğe) |
| `osm_overpass_erzurum_palandoken` | ODbL-1.0 | `2026-12-27T14:11:03Z` | `5.336.950` | `09f5487212f2e6ff` | `VERIFIED_COMPLETE` (`7.450` öğe) |
| `osm_overpass_toroslar_aladaglar` | ODbL-1.0 | `2026-12-27T14:11:03Z` | `358.692` | `17be49b062851ec2` | `VERIFIED_COMPLETE` (`159` öğe) |
| `worldpop_tur_2020_constrained_100m` | CC-BY-4.0 | `2020-01-01T00:00:00Z` | `20.513.098` | `97b3703d5727bbbd` | `VERIFIED_COMPLETE` (`100 m` GeoTIFF) |
