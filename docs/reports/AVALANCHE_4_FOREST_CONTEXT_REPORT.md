# AFET360 — AVALANCHE-4 ESA WorldCover 2021 10 m Orman ve Arazi Örtüsü Bağlam Raporu

**Tarih:** 27 Aralık 2026 · **Kaynak:** 4 yerel native 10 m ESA WorldCover 2021 GeoTIFF (`N36E027`, `N36E042`, `N39E039`, `N39E042`; `0 B` ek transfer)

## 1. Bilimsel Korumalar

- ESA WorldCover `tree-cover` (sınıf 10) sınıfı gerçek gölgeleme yoğunluğu (`canopy density`) veya çığ koruma kapasitesi değildir (Bebi et al., 2009).
- Orman örtüsü bulunan alanlar kesin çığ oluşamaz olarak maskelenmez; kalibre edilmemiş araştırma sönümlemesi `f_forest = 1 - alpha * tree_frac` (`alpha = 0.60`, duyarlılık `0.0 / 0.40 / 0.80`) uygulanır.
- Yerel 10 m WorldCover kapsamı dışındaki `N37E035` (Aladağlar) ve `N38E041` (Bitlis/Muş) paftalarında sessiz varsayılan değer veya ağırlık yeniden dağıtımı uygulanmamış, Senaryo C ve Senaryo E'de `UNASSESSED` korunmuştur.

| DEM Paftası | WorldCover Destekli Alan (km²) | Ağaç Oranı | Çayır Oranı | Çıplak/Seyrek Oranı | Kar/Buz Sınıf Oranı |
| --- | --- | --- | --- | --- | --- |
| `N36E027` | `1718.93` | `0.4542` | `0.2696` | `0.014` | `0.0` |
| `N36E028` | `2914.34` | `0.7147` | `0.0903` | `0.0087` | `0.0` |
| `N36E029` | `7201.49` | `0.5315` | `0.2762` | `0.0318` | `0.0` |
| `N37E027` | `6876.51` | `0.5458` | `0.1704` | `0.0104` | `0.0` |
| `N37E028` | `9673.31` | `0.6506` | `0.1725` | `0.0137` | `0.0` |
| `N37E029` | `9563.08` | `0.3778` | `0.3145` | `0.0343` | `0.0` |
| `N37E035` | `0.00` | `None` | `None` | `None` | `None` |
| `N37E043` | `9792.77` | `0.1119` | `0.7937` | `0.063` | `0.0` |
| `N37E044` | `9786.76` | `0.0615` | `0.7625` | `0.058` | `0.0` |
| `N38E041` | `0.00` | `None` | `None` | `None` | `None` |
| `N38E042` | `7715.70` | `0.0874` | `0.6982` | `0.0589` | `0.0` |
| `N38E043` | `7838.89` | `0.0067` | `0.6729` | `0.1421` | `0.0` |
| `N39E040` | `9496.37` | `0.0842` | `0.7649` | `0.0449` | `0.0` |
| `N39E041` | `9446.76` | `0.013` | `0.7546` | `0.0357` | `0.0` |
| `N39E042` | `9491.62` | `0.0041` | `0.6337` | `0.0164` | `0.0` |
| `N40E040` | `9191.54` | `0.2769` | `0.6396` | `0.0318` | `0.0001` |
| `N40E041` | `9379.34` | `0.1702` | `0.7188` | `0.0615` | `0.0002` |
| `N41E040` | `573.16` | `0.952` | `0.0092` | `0.004` | `0.0` |
| `N41E041` | `5202.09` | `0.7979` | `0.1593` | `0.0157` | `0.0001` |
