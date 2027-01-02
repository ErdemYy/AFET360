# AFET360 — MODEL-03D: Transfer Bütçesi ve Kaynak Kullanım Raporu

- **Tarih:** 1 Ocak 2027
- **Çalışma Ortamı:** İzole yerel CPU (`<= 2` thread, `<= 2 GiB` Peak OS RSS)

---

## 1. Transfer Bütçesi Muhasebesi

| Kalem | Limit | Gerçekleşen | Durum |
| --- | ---: | ---: | :-: |
| İlk kaynak smoke testi (`EWDS probe + GloFAS v4 pilot`) | `<= 10,0000 MiB` (`10.485.760 B`) | **`1,7676 MiB`** (`1.853.424 B`) | **PASS** |
| Toplam MODEL-03D yeni veri transferi | `<= 50,0000 MiB` (`52.428.800 B`) | **`24,0952 MiB`** (`25.265.628 B`) | **PASS** |
| Kalan bütçe marjı | — | `25,9048 MiB` (`27.163.172 B`) | — |
| Yeni ham VIIRS indirmesi | `0 B` | **`0 B`** | **PASS** |
| Yeni DEM indirmesi | `0 B` | **`0 B`** | **PASS** |
| Yeni GFS indirmesi | `0 B` | **`0 B`** | **PASS** |
| Toplam kaydedilen HTTP isteği (`TransferBudgetLedger`) | — | `28` | Tam SHA-256 izli |

---

## 2. Hesaplama Kaynakları

| Aşama | Duvar Süresi (`s`) | Gerçek OS Peak RSS (`MiB`) | CPU Thread Sınırı | Durum |
| --- | ---: | ---: | :-: | :-: |
| Tam `MODEL-03D` Edinim + Denetim + Pilot Boru Hattı | `68,937 s` | **`72,500 MiB`** (`<= 2.048 MiB`) | `<= 2` | **PASS** |
| Çevrimdışı GloFAS Pilot Yeniden Çalıştırma (`fl-glofas-pilot-20270101T142303Z-bbe564f4`) | `0,407 s` | **`51,555 MiB`** (`<= 2.048 MiB`) | `<= 2` | **PASS** |

---

## 3. Kalıcı Artifact SHA-256 Özeti (`.local/` — Git ve Graphify Dışı)

- `glofas_v4_pilot_smoke.npz` (`132.586 B`): `194950af531271655c20a39b0359922d27629c2469296abdd2b7459c81620324`
- `EMSR868_AOI01_DEL_PRODUCT_v1.zip` (`9.617.391 B`): `68fb9b9f5da7b64ea1e6f2df9ec10c15da1412278f4fa6cd452315988a69b406`
- `EMSR868_AOI02_DEL_PRODUCT_v2.zip` (`12.996.526 B`): `17d16ed74443501dcfaf25730bcebaf2ee505bb333110858428ddfce92bff321`
- `fl_glofas_pilot_ar_ridge.npz` (`22.989 B`, round-trip `0.0`): `7f15ca7db5e35062ffddc8943616dbf051834c7647506156ed607a20069918ca`
