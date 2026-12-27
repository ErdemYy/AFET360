# AFET360 — AVALANCHE-8 Model Doğrulama ve Hazırlık Araştırma Planı (`PLANNED_NOT_STARTED`)

**Tarih:** 27 Aralık 2026 · **Durum:** `PLANNED_NOT_STARTED` (Kullanıcı açık başlangıç onayı olmadan başlatılmaz)

## 1. Ön Koşullar ve Bilimsel Kapılar

AV-8, aşağıdaki veri yeterlilik kapıları bağımsız olarak denetlenmeden hiçbir makine öğrenmesi eğitimi, operasyonel tahmin veya kalibrasyon iddiası başlatmayacaktır:

1. **Doğrulanmış Tarihsel Olay ve Ayak İzi Envanteri:** Mevcut AV-2R envanterinde `11` kanonik olay (`0` doğrulanmış `RELEASE_POLYGON` / `OBSERVED_AVALANCHE_FOOTPRINT`) vardır; AV-8'de kurum izinli AFAD TABB veya hakemli vaka poligonları sağlanmadıkça `MODEL_NOT_TRAINED` ve `NOT_MODEL_READY` korunur.
2. **Yüksek İrtifa Meteoroloji ve Kar Paketi Gözlemi:** MGM yüksek irtifa istasyonları ve kar profili gözlemleri (`BLOCKED_PERMISSION_REQUIRED`) olmaksızın gerçek zamanlı stabilite doğrulaması yapılamaz.
3. **Sızıntısız Kronolojik ve Mekânsal Holdout:** Yeterli etiket sağlandığında, kış sezonu bazlı kronolojik split + dağlık kütle bazlı mekânsal leave-region-out doğrulaması ve strict as-of kesim zamanı uygulanacaktır.
4. **İstatistiksel Referans Baseline ve Belirsizlik:** Basit topografik/klimatolojik referans baseline'lar (lojistik/Poisson/rank metrikleri, Brier/skill skorları, bootstrap güven aralıkları) ile dinamik çözücü (`AvaFrame com1DFA`, ayrı lisans/ortam onayıyla) karşılaştırma protokolü tanımlanacaktır.
5. **Değişmez Sınırlar:** Resmî çığ uyarısı (`official_avalanche_warning=false`), resmî tahliye alanı (`official_evacuation_zone=false`) ve doğrulanmamış can kaybı/hasar tahmini AV-8'de de kesinlikle kapalı kalacaktır.
