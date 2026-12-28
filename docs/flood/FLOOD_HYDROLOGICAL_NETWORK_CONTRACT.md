# AFET360 — Hidrolojik Ağ Sözleşmesi ve Topoloji Doğrulaması (HydroBASINS & HydroRIVERS)

**Tarih:** 14 Aralık 2026  
**Kaynaklar:** `HydroBASINS v1c` (L6 & L8) ve `HydroRIVERS v10` (WWF HydroSHEDS, 15 yay-saniye ~500 m, akademik/araştırma lisansı).

## 1. HydroBASINS Yönlendirilmiş Drenaj Topolojisi Doğrulaması (Gerçek Veri)

| Metrik | HydroBASINS Seviye 6 | HydroBASINS Seviye 8 | Sonuç |
| --- | --- | --- | --- |
| Toplam Düğüm (`HYBAS_ID`) | **239** | **2.416** | Benzersiz (`100%`) |
| Öz-referanslı Kenar (`HYBAS_ID == NEXT_DOWN`) | **0** | **0** | PASS |
| Yönlendirilmiş Döngü (DFS 3-renk) | **0** | **0** | PASS |
| Geçersiz Eksik Mansap Referansı | **0** | **0** | PASS |
| Kıyı Çıkışı (`NEXT_DOWN == 0, ENDO == 0`) | **58** | **309** | PASS |
| Kapalı Havza Çıkışı (`ENDO > 0`) | **15** | **27** | PASS |
| Sınır Aşan Harici Mansap Çıkışı | **22** | **74** | PASS |
| Bağlı Bileşen Sayısı | **95** | **410** | Doğrulandı |

## 2. HydroRIVERS v10 Ulusal Akarsu Ağı Özeti (Türkiye Kutusu)
- **Toplam Akarsu Segmenti:** **`49.900`** segment (`226.429,07 km` toplam akarsu uzunluğu)
- **API İndeksli Ana Akarsu Kolları (`Strahler >= 3`):** **`12.425`** segment
- **Strahler Sıra Dağılımı:** `S1: 25.745`, `S2: 11.730`, `S3: 5.924`, `S4: 3.365`, `S5: 2.016`, `S6: 873`, `S7: 247`
- **Güvenlik Sınırı:** Tüm 49.900 segment tek bir sınırsız GeoJSON yanıtında döndürülmez; API sayfalı ve `min_strahler`/`bbox` sınırlıdır, tam görsel sunum MVT karoları için sözleşmelendirilmiştir.
