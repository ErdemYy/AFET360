# AFET360 — MODEL-03E-ACQ-01: Bağımsız Olay Tekilleştirme ve Çapraz Kaynak Çakışma Raporu

- **Tarih:** 2 Ocak 2027

---

## 1. Epizot / Olay Tekilleştirme Muhasebesi

Bir heyelan epizoduna ait yüzlerce veya binlerce poligon asla yüzlerce/binlerce bağımsız fiziksel olay olarak sayılmaz:

| Kaynak | Poligon / Kayıt Sayısı | Gerçek Bağımsız Epizot / Olay Yapısı | Tetikleyici | Gözlem Dönemi |
| --- | ---: | --- | --- | --- |
| Rize (`15017591`, mevcut) | `1.204` poligon | **`3` yağış epizodu** (`Kaptanpasa_2015`, `Kaptanpasa_2017`, `Of`) | Aşırı yağış | `2015, 2017` |
| Güneydoğu Türkiye (`20532878`, yeni) | **`9.571` poligon** | **`1` büyük sismik epizot** (6 Şubat 2023 Kahramanmaraş deprem çifti) | Deprem (kosismik) | `2023-02` |
| Türkiye Ulusal Alt-Havza (`25707955`, yeni) | **`8.265` yıllık kayıt** (`1.870` pozitif alt havza) | **`30` yıllık (`1991–2020`) yıllık alt-havza olay serisi** | Çoklu (yağış/kar/sismik — kaynakta karma) | `1991–2020` |

---

## 2. Çapraz Kaynak Mükerrer / Örtüşme Tespiti

1. **Rize `2015/2017` Örtüşmesi (`15017591` ∩ `25707955`):** `15017591` içindeki `2015` ve `2017` Rize yağış olayları, `25707955`'in `1991–2020` ulusal yıllık alt-havza kayıt penceresi ile zamansal ve mekânsal olarak örtüşür. Poligon düzeyi (`15017591`) ile alt-havza düzeyi (`25707955`) asla aynı eğitim tablosunda toplanarak çift sayılmaz.
2. **Sismik vs Yağış Tetikleyici Ayrımı (`20532878` vs `15017591`):** `20532878` (`9.571` poligon) tamamen 2023 depremi kosismik tetikli olduğundan, yağış-tetikli heyelan duyarlılık modelinde (Rize) tek tip popülasyon gibi birleştirilemez; tetikleyici alanı (`trigger_type = seismic` vs `rainfall`) zorunlu olarak ayrılır.
