# AFET360 — MODEL-03B Ulusal Kuraklık Veri Seti Raporu (81 İl & 115 Havza)

- **Tarih:** 1 Ocak 2027
- **Run ID:** `dr-p2-national-20270101T131420Z-4c277c3f`
- **Yeni Harici Veri İndirmesi:** **`0 B`** (yalnızca mevcut aktif V2/V3 DR-1..DR-7R arşivleri salt okunur kullanıldı; superseded V1 arşivleri hariç tutuldu)
- **Üretilen Ulusal Veri Paketi:** `.local/model02_work/packages/drought_national/dr_p2_national_81prov_115basin_v1.npz`
  - **SHA-256:** `31a6bfe65036ff99904c0522051cc8d2dbe144ee8345bad19858b4e5f5cc1a52`

---

## 1. Salt Okunur Aktif V2/V3 Kaynak Denetimi

- **Ham Aylık ERA5-Land (`DR-1` Group A `tp`, `t2m` ve `DR-4` Group C `swvl1..swvl3`):** `444` ay (`1989-01..2025-12`), doğal `0,10°` grid (`71 × 196`), `8.613` Türkiye kesişen hücre (`8.258` kara hücresi), lisans `ERA5-Land CC-BY-4.0`.
- **Aktif V2/V3 İndeks Arşivleri:**
  - `DR-2R` V2 onarılmış SPI (`era5_land_turkiye_spi_v2_repaired_1989_2025.npz`) — yalnızca sızıntı denetim karşılaştırması için kullanıldı; eğitimde ham `tp`'den `1991–2015` train-only refit üretildi.
  - `DR-3R` V2 SPEI (`era5_land_turkiye_spei_fao56_approx_v2_1989_2025.npz`, FAO-56 Penman–Monteith approx).
  - `DR-4R` V2 SSMI (`raw_group_c/*.nc` kök bölgesi `0,07·swvl1 + 0,21·swvl2 + 0,72·swvl3` üzerinden `1991–2015` train-only refit).
  - `DR-7R` V3 SRI (`drought7r_sri_full_spatial_v3_1989_2025.npz`, ERA5-Land yüzey akışı).
- **Superseded V1 Hariç Tutma:** `superseded_v1_excluded = true`.

---

## 2. Alan Ağırlıklı Mekânsal Toplulaştırma (81 İl + 115 Havza)

- **Projeksiyon:** Eşit alanlı `EPSG:3035` (ETRS89-LAEA) üzerinde `8.613` kanonik `0,10°` hücre poligonu ile `geoBoundaries-TUR-ADM1.geojson` (`81` il, `TR-01..TR-81`) ve `hybas_eu_lev06_v1c.zip` (`115` HydroBASINS L6 araştırma havzası) gerçek kesişim alanları (`km²`) hesaplandı.
- **Kapsama Sonucu:** **`81 / 81` il** ve **`115 / 115` havza** (`196 / 196` coğrafi birim) pozitif kesişim alanıyla ve `444` aylık tam zamansal diziyle temsil edildi (`0` eksik birim).
- **Fiziksel Ürün Ayrımı:** Meteorolojik yağış (`SPI-1/3/6/12`), tarımsal toprak nemi (`SSMI-3`), iklimsel su dengesi (`SPEI-3`) ve hidrolojik akış (`SRI-3`) ayrı fiziksel ürünler olarak tutuldu; aynı ürün varsayılmadı.
