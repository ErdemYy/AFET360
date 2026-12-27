# AFET360 — AVALANCHE-6 Dinamik Model (AvaFrame / `com1DFA`) Fizibilite Raporu

**Tarih:** 27 Aralık 2026 · **Nihai Durum:** **`DYNAMIC_SOLVER_NOT_RUN`** · **Production Dependency Değişikliği:** `0`

## 1. Gerçek PyPI ve Ortam Denetimi (`avaframe==2.2.1`)

`https://pypi.org/pypi/avaframe/json` metadata sorgusu (`957.834 B` = `0,91 MiB`, TLS doğrulaması açık) üzerinden gerçekleştirilen denetim sonuçları:

| Kriter | Bulgu | Değerlendirme |
| --- | --- | --- |
| Paket & Sürüm | `avaframe==2.2.1` (`http://avaframe.org`) | Doğrulandı |
| Lisans | GNU GPL v3.0 (copyleft) | Ayrı proje/lisans incelemesi gerektirir |
| Python Uyumluluğu | `requires_python: <3.14, >=3.9` | Python 3.12 uyumlu |
| NumPy Bağımlılığı | **`numpy<2.0`** sabitli | AFET360 kilitli NumPy 2.x ortamıyla **çakışıyor** |
| Derleme Gereksinimi | **`cython>=3.0.10`** (`com1DFA` C-uzantısı) | Windows yerel C/C++ derleme zinciri gerektirir |
| Bağımlılık Boyutu | `geopandas`, `fiona`, `scikit-learn`, `matplotlib`, `seaborn`, `contextily`, `salib`, `pandas` | `<= 30 MiB` yazılım bütçesini **aşıyor** |
| Girdi Gereksinimleri | Metrik projeksiyonlu ESRI ASCII DEM (`.asc`, 5–10 m tercih edilir), release `.shp` + kırılma derinliği $d_0$, sürtünme $\mu, \xi$, kar yoğunluğu $\rho$ | 30 m GLO-30 yalnızca kaba tarama; gerçek $d_0$ ve saha enkaz verisi yok |

## 2. Dürüst Raporlama ve Sıfır Sahte Fiziksel Çıktı

- Production bağımlılık dosyaları (`pyproject.toml`, `uv.lock`) değiştirilmemiştir.
- Gerçek fizik tabanlı çözücü çalıştırılamadığından durum **`DYNAMIC_SOLVER_NOT_RUN`** olarak raporlanmıştır.
- Hiçbir sahte akış hızı (`velocity_ms=None`), akış derinliği (`flow_depth_m=None`), darbe basıncı (`impact_pressure_kpa=None`) veya dinamik durma mesafesi üretilmemiştir.
- Gelecekte izole Linux/Docker veya ayrı `numpy<2.0` Python sanal ortamında açık kullanıcı onayı ve GPL-3.0 lisans kararı ile `com1DFA` pilotu çalıştırılabilir.
