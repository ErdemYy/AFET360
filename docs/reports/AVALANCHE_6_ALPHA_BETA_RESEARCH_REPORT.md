# AFET360 — AVALANCHE-6 α–β ve Ulaşım Açısı Araştırma Raporu

**Tarih:** 27 Aralık 2026 · **Kalibrasyon Statüsü:** `NOT_CALIBRATED` / `UNCALIBRATED_RESEARCH_SCENARIO`

## 1. Literatürdeki α ve β Tanımları

- **$\beta$-noktası (Lied & Bakkehøi, 1980, DOI `10.3189/S0022143000010704`):** Boyuna topoğrafik profil boyunca yerel arazi eğiminin ilk kez $\le 10^\circ$ değerine düştüğü nokta; $\beta = \arctan(H_\beta / L_\beta)$.
- **$\alpha$ ulaşım açısı (Fahrböschung, Corominas 1996):** Başlangıç noktasından maksimum erişim noktasına olan ortalama eğim açısı; $\alpha = \arctan(H / L)$.
- **Norveç ampirik regresyonu ($\alpha = 0,96\beta - 1,4^\circ$):** Yalnız `FOREIGN_REFERENCE_NOT_CALIBRATED_FOR_TURKIYE` referans sütunu olarak kaydedilir; Türkiye'de geçerli kalibrasyon olarak **kullanılmaz**.

## 2. 643 Güzergâhta β-Noktası Çıkarımı

- Toplam `643` güzergâhın **`616`'sında (`%95,8`)** $\le 10^\circ$ yerel eğim kırılma noktası (β-noktası) tespit edilmiştir.
- Kalan `27` güzergâh yerel çukur, kısa yamaç veya sınır sansürü nedeniyle $10^\circ$ kırılmasına ulaşmadan sonlanmıştır (`beta_point_found=false`).

## 3. Dört Açıklanabilir Sabit Ulaşım Açısı Araştırma Senaryosu

Türkiye için doğrulanmış ampirik katsayı bulunmadığından sabit ulaşım açısı senaryoları ayrı yöntem (`UNCALIBRATED_RESEARCH_SCENARIO`) olarak sunulur; gerçekleşme olasılığı veya kalibre tehlike sınıfı değildir:

| Senaryo Kodu | Senaryo ID | Ulaşım Açısı ($\alpha$) | $H/L$ Oranı | Bilimsel Gerekçe |
| --- | --- | ---: | ---: | --- |
| `S1_ALPHA28` | `GEOMETRIC_TRAVEL_ANGLE_CONSERVATIVE_28DEG` | `28°` | `0,532` | Yüksek sürtünmeli / kısa erişimli muhafazakâr duyarlılık sınırı |
| `S2_ALPHA24` | `GEOMETRIC_TRAVEL_ANGLE_MODERATE_24DEG` | `24°` | `0,445` | Orta ölçekli yoğun akış literatür aralığı (kalibre edilmemiş) |
| `S3_ALPHA20` | `GEOMETRIC_TRAVEL_ANGLE_EXTENDED_20DEG` | `20°` | `0,364` | Uzun erişimli vadi tabanı duyarlılık sınırı |
| `S4_ALPHA18` | `GEOMETRIC_TRAVEL_ANGLE_EXTREME_18DEG` | `18°` | `0,325` | McClung et al. (1989) aşırı erişim üst duyarlılık sınırı |
