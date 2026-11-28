# AFET360 — Sentetik Model Eğitim Doğrulaması (`WILDFIRE_SYNTHETIC_TRAINING_VALIDATION`)

- **Sentetik Fixture v2:** `wf-4c-prep.synthetic.v2` ([`synthetic_v2.py`](../../apps/api/afet360_api/wildfire_ml/synthetic_v2.py)) — v1 (`288` aday) bozulmadan korundu.
- **Kapsam:** `24` sentetik hücre (`5` mekânsal blok, `1` coğrafi tampon bloğu, `3` düşük pikselli kıyı hücresi), `30` ihraç tarihi (`2022–2024` kronolojik train/val/test), `24/48/72` saat ufuk (`720` aday/ufuk, toplam `2.160` sentetik aday), `15` özellik, kontrollü doğrusal-olmayan ilişki + indirgenemez gürültü + sınıf dengesizliği + kontrollü eksiklik + `UNKNOWN/INSUFFICIENT` kapsam dışlaması.
- **Uyarı:** Sentetik veriler gerçek Muğla yangın mekanizmasını veya gerçek tez performansını temsil ETMEZ.

## 1. 15 Sentetik Çalıştırma Sonucu (`train-synthetic-all --seed 1042 --cpu-threads 2`)

- **Toplam Çalıştırma:** `15` (`15` başarılı `SYNTHETIC_SMOKE_TEST`, `0` başarısız) · **Toplam Duvar Saati:** `4,0872 s` (`<< 15 dk`)
- **OS Process RAM (`GetProcessMemoryInfo`):** Çalışma kümesi `195,812 MiB` · Tepe RSS **`211,812 MiB`** (`<< 1 GiB` tercih edilen / `<< 2 GiB` sert sınır; tüm adaptörler `n_jobs <= 2` iş parçacığı havuzunda tek süreç içinde çalışır, çocuk süreç açılmaz)
- **Disk:** İzole `.venv` `439,61 MiB` (`<< 2 GiB`) · Sentetik artifact dizini `1,35 MiB` (`15/15` doğrulandı, `0` hata)

| Model Ailesi | 24s Süre / Boyut | 48s Süre / Boyut | 72s Süre / Boyut | Format | Yakınsama |
| --- | --- | --- | --- | --- | --- |
| `CLIMATOLOGY_BASELINE` | `0,0012 s` / `2.121 B` | `0,0012 s` / `2.178 B` | `0,0014 s` / `2.227 B` | `JSON_NATIVE` | `NOT_APPLICABLE` |
| `LOGISTIC_REGRESSION` | `0,2405 s` / `3.365 B` | `0,0283 s` / `3.359 B` | `0,0283 s` / `3.362 B` | `JSON_NATIVE` | `CONVERGED` |
| `RANDOM_FOREST` | `0,5408 s` / `58.476 B` | `0,4185 s` / `80.874 B` | `0,4336 s` / `87.544 B` | `JSON_NATIVE` | `NOT_APPLICABLE` |
| `XGBOOST_CPU` | `0,0692 s` / `91.177 B` | `0,0836 s` / `109.127 B` | `0,0807 s` / `107.541 B` | `XGBOOST_JSON` | `CONVERGED` |
| `LIGHTGBM_CPU` | `0,0282 s` / `78.346 B` | `0,0304 s` / `97.507 B` | `0,0320 s` / `100.799 B` | `LIGHTGBM_TXT` | `CONVERGED` |

## 2. Ufuk Bazlı Eğitim Sınıf Dağılımı ve `UNKNOWN` Dışlama

| Ufuk | Uygun `TRAIN` | Pozitif | Gözlenen Negatif | Yaygınlık | Dışlanan `UNKNOWN/INSUFFICIENT` | `VAL` | Sentetik `TEST` Tahmin |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `24s` | 347 | 15 | 332 | `%4,32` | `85` (negatif yapılmadı) | 112 | 117 |
| `48s` | 351 | 33 | 318 | `%9,40` | `81` (negatif yapılmadı) | 112 | 119 |
| `72s` | 353 | 43 | 310 | `%12,18` | `79` (negatif yapılmadı) | 113 | 120 |
