# AFET360 — MODEL-03B Gerçek Kaynak Kullanım Raporu (`DR-P2`)

- **Tarih:** 1 Ocak 2027 · **Run ID:** `dr-p2-national-20270101T131420Z-4c277c3f`
- **Yürütme Ortamı:** **İzole Yerel CPU** (Kaggle oturumu başlatılmadı; yerel kaynaklar rahatlıkla yeterli oldu)

| Metrik | Gerçek Ölçüm | Tavan / Sınır | Durum |
| --- | ---: | ---: | :---: |
| **CPU Thread Sınırı** | `2` thread (`OMP/OPENBLAS/MKL=2`) | `<= 2` thread | **PASS** |
| **Gerçek OS Peak RSS** | **`392,855 MiB`** | `<= 2.048 MiB` (`2 GiB`) | **PASS** (`%19,2`) |
| **Toplam Duvar Süresi** | **`144,125 s`** (`2 dk 24 sn`) | Sınırlı yerel yürütme | **PASS** |
| **Yeni Harici Veri İndirmesi** | **`0 B`** | `0 B` | **PASS** |
| **Üretilen Veri Paketi SHA-256** | `31a6bfe65036ff99904c0522051cc8d2dbe144ee8345bad19858b4e5f5cc1a52` | Doğrulandı | **PASS** |
| **Üretilen Model NPZ SHA-256** | `bbaf477fa8b21e69061e92cd3e3fa2531793f9c5d8fc106ff80ffa60f846b940` | Doğrulandı (`allow_pickle=false`) | **PASS** |
| **Round-Trip Reload Paritesi** | **`0.0`** | `<= 1e-6` | **PASS** |
| **Aktif ERA5 `run-loop` Müdahalesi** | **`0`** | `0` müdahale | **PASS** |
