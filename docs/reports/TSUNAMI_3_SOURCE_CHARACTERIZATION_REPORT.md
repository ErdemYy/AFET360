# AFET360 — TSUNAMI-3 Kaynak Karakterizasyonu ve Fiziksel Deformasyon Raporu (`TSUNAMI_3_SOURCE_CHARACTERIZATION_REPORT.md`)

**Tarih:** 28 Aralık 2026 · **Faz:** `TSUNAMI-3` · **Motor:** `ts3.source_engine.v1` · **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`
**Bilimsel Statü:** `MODEL_NOT_TRAINED` · `NOT_MODEL_READY` · `NOT_CALIBRATED` · `official_tsunami_warning=false`

## 1. Gerçek Sismik Kaynak Verileri (USGS ComCat FDSNWS, Public Domain)

- **Bölgesel `M >= 6.0` katalog (1976–2026, `33°N–45°N`, `20°E–43°E`):** **`90`** gerçek deprem kaydı.
- **Öncelikli moment tensörü çözümleri (`2` olay, `4` nodal düzlem senaryosu):**
  1. **2020-10-30 Samos–İzmir (`us7000c7y0`, Mw 7,0):** Hiposantr ve moment tensörü centroid konumu ayrı saklandı; `NP1` ve `NP2` kanıtsız tek düzlem seçilmeden iki ayrı senaryo olarak korundu.
  2. **2017-07-20 Bodrum–Kos (`us20009ynd`, Mw 6,6):** Hiposantr vs centroid ayrı; `NP1` ve `NP2` ayrı korundu.
- **Empirik ölçekleme belirsizliği:** Wells & Coppersmith (1994) + moment bütçesi (`M0 = mu * L * W * D`) ile üretilen üniform slip araştırma yaklaşımıdır (`slip_is_empirical_uniform_not_measured = true`); ölçülmüş sonlu-fay slip dağılımı değildir. Yalnız deprem büyüklüğünden tsunami olasılığı türetilmez (`magnitude_only_tsunami_probability_prohibited = true`).

## 2. Fiziksel Kaynak Motoru ve Analitik Doğrulama (`5/5 PASS`)

- **Okada (1985) sonlu dikdörtgen elastik dislokasyon:** Ters fay (`dip=45°, rake=+90°`) dipolü ve normal fay (`rake=-90°`) tam anti-simetrisi (`< 1e-15 m`) doğrulandı.
- **Tanioka & Satake (1996) eğimli deniz tabanı yatay katkısı:** `%5` batimetrik eğimde ölçülebilir dikey su yer değiştirmesi doğrulandı.
- **Kajiura (1963) 2B su kolonu filtresi (`1 / cosh(kH)`):** Yüksek dalga sayısı sönümlemesi ve tam hacim korunumu (`< 1e-15 m`) doğrulandı.
- **Sismik moment bütçesi korunumu:** Bağıl hata `< 1e-12`.
- **Duyarlılık analizi:** `4` nominal senaryo × `4` pertürbasyon (`slip ±20%`, `depth ±2 km`) = **`16`** duyarlılık koşusu tamamlandı.

## 3. Denizaltı Heyelanı, Volkanik ve Meteotsunami Veri Eksikliği Matrisi

Marmara (Çınarcık/Orta/Tekirdağ), Ege (Santorini/Kolumbo), Karadeniz kıta yamacı, Doğu Akdeniz ve Türkiye meteotsunami mekanizmaları ayrı mekanizma sınıfları olarak modellendi (`5` kayıt). Açık jeoteknik/çok-hüzmeli parametreler bulunmadığından hiçbir heyelan veya volkanik kaynak büyüklüğü uydurulmadı (`physical_source_magnitude_fabricated = false`).

## 4. Altyapı, Bütçe ve Kalite

- **Transfer:** **`0,2273 MiB <= 50 MiB`** · **Peak OS RSS:** **`50,03 MiB`** · **Master SHA-256:** `c1e725cb8e359c5656f6c0ac60b8450c6b3f0b28d4ff6fd71cd1492b31f40539`
- **Migration:** `ts_0005_ts3_source_characterization` (`35` tsunami tablosu, `0 BYTEA`, `afet360_app` SELECT-only)
- **API:** **`38`** salt okunur GET endpoint (`+6` yeni, `0` write route) · **Frontend (`apps/web/`):** `0` değişiklik.
