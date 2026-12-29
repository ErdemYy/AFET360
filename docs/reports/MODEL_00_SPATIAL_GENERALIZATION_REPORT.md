# AFET360 — MODEL-00 Mekânsal Genelleme ve Pilot–Ulusal Ayrım Raporu

**Tarih:** 29 Aralık 2026  
**Temel Kural:** Pilot bölgelerde (Muğla, Rize, 6 dağlık çığ pilotu, 5 meteoroloji noktası, Ege deprem dizileri) eğitilen veya doğrulanan hiçbir model Türkiye geneli (81 il) için doğrulanmış kabul edilemez.

---

## 1. Afet Bazında Mekânsal Otokorelasyon ve Genelleme Riskleri

| Afet | Mevcut Coğrafi Destek | Mekânsal Sızıntı & Aşırı Uyum Riski | Zorunlu Mekânsal Holdout Stratejisi | Ulusal Genelleme Sınırı |
| --- | --- | --- | --- | --- |
| **Deprem** | Ege/Muğla yoğun (`eq2-aegean`, `eq4-mugla`); ulusal açık USGS/EMSC | Aynı fay segmentindeki kümelerin train ve testte paylaşılması; $M_c$'nin batıdan doğuya değişimi | Bölgesel/tektonik zon ayrımı (Ege ekstansiyonel vs Kuzey Anadolu / Doğu Anadolu doğrultu atımlı) | Ege'de kalibre edilen ETAS parametreleri doğrudan KAF/DAF için geçerli varsayılamaz |
| **Sel ve Taşkın** | 81 il HydroBASINS L6 geometrisi; yalnızca 2 CEMS olayı | Aynı nehir havzasının yukarı/aşağı kollarının bölünmesi | **Leave-Basin-Out (havza bazlı holdout)**; komşu alt-havzalara tampon | Karadeniz ani sel rejimi ile İç Anadolu / Güneydoğu taşkın rejimi farklıdır |
| **Heyelan** | Doğu Karadeniz / Rize pilotu (`2.332,77 km²`, `1.211` iz) | **Çok yüksek:** 30m piksellerde random split komşu pikselleri train/test'e böler ve yapay AUC>0,95 üretir | **Yamaç birimi + mekânsal blok CV (5–10 km bloklar / alt-havza holdout)** | Rize'nin aşırı yağışlı/volkanik yamaç modeli İç Anadolu, Toroslar veya Ege'ye genellenemez |
| **Meteoroloji** | 78/81 il istasyon metadata; 7 ISD pilot; 5 Open-Meteo noktası | Kıyı–iç kesim ve yükseklik gradyanı (örn. Burdur `-294 m` farkında `-2,115 °C` ERA5 T2m sapması) | **Leave-Station-Out (istasyon dışı doğrulama)** + iklim bölgesi katmanlaması | 5 pilot nokta (İstanbul, Ankara, İzmir, Muğla, Erzurum) ulusal grid temsili değildir |
| **Kuraklık** | **81/81 il (`8.258` kara hücresi, `%98,94` TR)** | Komşu `0,10°` hücreler güçlü korelasyonludur; hücre bazlı random split yüksek sızıntı yaratır | Kronolojik ayrım + **iklim bölgesi / havza-dışı (leave-basin-out) genelleme testi** | Ulusal kapsam hazırdır; ancak tarımsal etki doğrulaması henüz 3–5 MODIS pilotuyla sınırlıdır |
| **Çığ** | 6 dağlık pilot (`%14,48` TR); `%85,52` `UNASSESSED` | Pilot AOI sınırı ile DEM pafta sınırının karışması (AV-4R'de çözüldü); 108/643 PRA sınır kesikli | Pilot-dışı dağlık bölge holdout (örn. Doğu Karadeniz vs Hakkâri/Van) | %85,52 alan değerlendirilmemiştir; yabancı Alpler/Norveç eşikleri Türkiye'de doğrulanmamıştır |
| **Tsunami** | 28 kıyı ili / 4 deniz sistemi (`8.933,97 km` kıyı) | Boğazlar (İstanbul/Çanakkale) ve yarı-kapalı körfezlerde GEBCO `15s` çözünürlüğü yetersizdir | Deniz havzası ayrımı (Ege vs Doğu Akdeniz vs Marmara vs Karadeniz) | Açık deniz LSWE sonuçları kıyı içi su basmasına doğrudan aktarılamaz |
| **Orman Yangını** | Muğla (`TR-48`) pilotu (`229` 10 km / `813` 5 km hücre) | Akdeniz kızılçam/maki yangın rejiminin Karadeniz veya İç Anadolu'ya aktarılması; komşu hücre sızıntısı | Muğla içi mekânsal blok + kronolojik yıl ayrımı; ulusal genişlemede **leave-province-out** | Muğla modeli **yalnızca Muğla pilotu** için geçerlidir (`SPATIAL_SUPPORT_INSUFFICIENT` ulusal) |
