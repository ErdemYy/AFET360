# AFET360 — Sayısal Tehlike Eğrisi Doğrulama ve Poisson Semantiği (EQ-BE3)

- **Edinilen Eğri Sayısı:** **`252`** doğrulanmış sayısal ESHM20 tehlike eğrisi (`12` referans konum → `14` yerli ESHM20 düğümü × `3` IMT [`PGA`, `SA[0.20s]`, `SA[1.00s]`] × `6` epistemik agregasyon [`arithmetic:0.5` mean + `ordinal` `0.05/0.16/0.50/0.84/0.95`]).
- **AOI Dağılımı:** `162` eğri `eq-aoi-mugla-offshore-v1`, `90` eğri `eq-aoi-aegean-v1`.
- **Nokta Sayısı:** Her eğride **`25`** ayrık yoğunluk düzeyi (`iml > 0`, birim `g`).

## 1. Matematiksel Doğrulama Kuralları (`eshm20.py`)

Her eğri kalıcılık öncesinde fail-closed kontrol edilir (sessiz onarım yasaktır):
- Sonlu sayılar (`math.isfinite`), kesin pozitif yoğunluk (`iml > 0`), geçerli olasılık (`0 <= poe <= 1`).
- Kesin artan `iml` sırası, yinelenen nokta reddi.
- Monoton azalan `poe` (`poe[i] <= poe[i-1] + 1e-12`); monoton olmayan kaynak eğrileri reddedilir.
- Referans zemin koşulu `rock_vs30_800ms-1` doğrulanır; farklı zemin koşulu zorla `800 m/s` etiketlenmez.

## 2. Olasılık / Hız Ayrımı (Poisson Varsayımı)

Kaynak eğri noktaları (`curve_points`) özgün **`poe_50yr`** (50 yıllık aşılma olasılığı) olarak değiştirilmeden saklanır. Türetilen nicelikler **`derived_poisson_points`** alanında ayrı saklanır:
- $P_1 = 1 - (1 - P_{50})^{1/50}$ (yıllık aşılma olasılığı)
- $\lambda = -\ln(1 - P_{50}) / 50$ (yıllık aşılma hızı, $1/\text{yıl}$)
- $T_R = 1 / \lambda$ (dönüş periyodu, yıl — kesin deprem tekrar zamanı değildir)
- $P_{50} \in \{0, 1\}$ sınır noktalarında türetilmiş alanlar `null` bırakılır.

## 3. Eğri–Harita Çapraz Doğrulaması (48/48)

Edinilen ortalama (`arithmetic:0.5`) tehlike eğrilerinin `P_50 = 0.10` (`475` yıl) ve `P_50 = 0.01980` (`2500` yıl) düzeyindeki log-lineer interpolasyon değerleri, aynı yerli `(lat, lon)` düğümündeki `/v1/maps/area` değerleriyle karşılaştırıldı:
- **Karşılaştırma Sayısı:** **`48`** (`12` konum × `2` IMT [`PGA`, `SA_0_2S`] × `2` dönüş periyodu)
- **Minimum Bağıl Fark:** `%0,43` (`0.004274`)
- **Medyan Bağıl Fark:** **`%1,45`** (`0.014525`)
- **Maksimum Bağıl Fark:** `%5,66` (`0.056603`) — 25 ayrık noktalı log-lineer interpolasyon ile OpenQuake içsel interpolasyonu arasındaki beklenen ayrıklaştırma farkı.
- **Mekânsal Destek:** Her eğri yalnızca ESHM20 yerli düğümü için geçerlidir (`node_offset_km`: `1.592–6.229 km`); ev adresi veya mahalle düzeyi interpolasyon yapılmaz.
