# AFET360 — AVALANCHE-3 Gerçek Veri Edinim ve Bütçe Raporu

**Tarih:** 27 Aralık 2026 · **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS` · **Pipeline:** `scripts/avalanche_av3_pipeline.py`

---

## 1. Bağlayıcı Bütçe ve Donanım Muhasebesi

| Metrik | Bağlayıcı Sınır | Gerçekleşen Değer | Durum |
| --- | --- | --- | --- |
| **Smoke Gate Transferi** | `<= 20 MiB` | **`2,6807 MiB`** (`2.810.928 B`) | **PASS** |
| **Toplam Yeni Dış Transfer** | `<= 250 MiB` | **`35,0977 MiB`** (`36.802.562 B`) | **PASS (`%14,0`)** |
| **MODIS Alt Bütçesi (Terra + Aqua)** | `<= 100 MiB` | **`1,5364 MiB`** (`1.611.072 B`) | **PASS** |
| **Sentinel-2 L2A Alt Bütçesi** | `<= 100 MiB` | **`31,6183 MiB`** (`33.154.155 B`) | **PASS** |
| **Sentinel-1 GRD Alt Bütçesi** | `<= 50 MiB` | **`0 B`** (STAC metadata dahil `stac_metadata: 1,943 MiB`) | **PASS** |
| **Retry & Başarısız Transfer** | Muhasebeleştirilir | `0 B` final koşuda (ilk `/token` denemesinde ~1,2 KiB HTTP 403) | **KAYDEDİLDİ** |
| **Peak OS RSS** | `<= 2 GiB` | **`787,26 MiB`** | **PASS** |
| **Yeni Yerel Disk** | `<= 2 GiB` | **`30,64 MiB`** (`96` GeoTIFF + JSON) | **PASS** |
| **CPU-Only Thread** | `<= 2 thread` | `2 thread` (`configure_cpu_thread_limits(2)`) | **PASS** |
| **İşlem Süresi** | — | `116 s` (ilk indirme) / `34,41 s` (yerel önbellekli tam hesaplama) | **PASS** |

## 2. Seçilen 6 Temsil Edici Dağlık Pilot Bölge (`12 km × 12 km` AOI)

1. `van_bahcesaray` (Van/Bahçesaray, `N38E042`, `116,8 km²`) — `2024-02-20` & `2024-08-23`
2. `bayburt_uzengili` (Bayburt/Üzengili, `N40E040`, `112,9 km²`) — `2024-02-11` & `2024-08-29`
3. `rize_kackar` (Rize/Kaçkarlar, `N40E041`, `112,4 km²`) — `2024-02-26` & `2024-08-21`
4. `erzurum_palandoken` (Erzurum/Palandöken, `N39E041`, `114,0 km²`) — `2024-02-11` & `2024-08-29`
5. `hakkari_cilo` (Hakkâri/Cilo, `N37E043`, `117,8 km²`) — `2024-03-11` & `2024-08-23`
6. `toroslar_aladaglar` (Toroslar/Aladağlar, `N37E035`, `117,3 km²`) — `2024-02-24` & `2024-08-17`

Toplam **`36` gerçek uydu sahnesi** (`12` Sentinel-2 L2A + `12` MODIS Terra + `12` MODIS Aqua) + **`6` Sentinel-1 IW GRD eşli fizibilite çifti** edinilmiştir. Pilot gözlemler 2020–2025 tam zaman serisi olarak sunulmaz.
