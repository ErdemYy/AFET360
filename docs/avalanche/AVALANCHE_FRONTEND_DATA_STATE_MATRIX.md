# AFET360 — Çığ Modülü Frontend Veri Durumları Matrisi (`AVALANCHE_FRONTEND_DATA_STATE_MATRIX`)

**Tarih:** 27 Aralık 2026 · **Kural:** Eksik, edinilmemiş veya hesaplanmamış verilerde **ASLA `0` değeri uydurulmaz**; `NULL` / `—` ve açık bilimsel durum rozeti gösterilir.

| # | UI Veri Durumu | Tetikleyen API / Veri Koşulu | Zorunlu Gösterim ve Kullanıcı Mesajı (TR / EN) | Yasak Davranış |
| --- | --- | --- | --- | --- |
| 1 | `LOADING` | İstek beklemede | İskelet (skeleton) yükleyici, nötr durum | Eski/sahte veri gösterme |
| 2 | `CONNECTED_EMPTY` | HTTP `200`, `database_status="CONNECTED_EMPTY"` veya `items=[]` | "Veritabanı bağlı, bu tablo için aktarılmış kayıt yok" / "Connected, no persisted records" | Hata ekranı veya sahte `0` metrik |
| 3 | `AVAILABLE` | HTTP `200`, `database_status="CONNECTED_POPULATED"` ve tam destek | Gerçek sayısal değer + birim + payda + revizyon kimliği | Birimsiz/paydasız sayı |
| 4 | `PARTIAL_DATA` | Örn. `%14,48` arazi desteği, `6/26` ERA5 hücresi, WorldPop `PARTIAL_RASTER_SUPPORT` | Açık kapsam yüzdesi ve kapsanan/kapsanmayan payda ayrımı | Ulusal tam kapsam gibi sunma |
| 5 | `MISSING_DATA` | Değer `null` (örn. `hn24_cm=null`, `release_slope=null`, `brier_skill_score=null`) | `Veri Yok (NULL)` / `Missing (NULL)` rozeti | `0` veya `0.0` yazma |
| 6 | `METADATA_ONLY` | Geometri/kayıt yok, yalnız kaynak veya yöntem kataloğu var | "Yalnız Metadata / Kayıt Edinilmedi" | Haritada sahte katman çizme |
| 7 | `NOT_ACQUIRED` | AFAD TABB, MGM yüksek irtifa, kalan 99 DEM paftası (`BLOCKED_PERMISSION_REQUIRED` / `NOT_ACQUIRED`) | Erişim engeli / izin gereksinimi açıklaması | Güvenli veya düşük riskli gösterme |
| 8 | `INSUFFICIENT_TERRAIN_SUPPORT` | `71/81` il (maruziyet) veya `%85,52` ulusal alan (`UNASSESSED`) | "Değerlendirilmemiş — Yetersiz Arazi Desteği" (nötr gri/tarama) | Yeşil "güvenli" renk verme |
| 9 | `NO_MAPPED_ASSETS` | `QUERY_SUCCESS_NO_MAPPED_ASSETS` (örn. Hakkâri Cilo `0` OSM bina) | "OSM'de haritalanmış yapı yok — yapı yokluğunu kanıtlamaz" | "0 bina, risksiz" diye sunma |
| 10 | `BOUNDARY_CENSORED` | `108/643` AOI sınırına temas eden PRA veya sınır sansürlü runout | "Sınır Sansürlü (Hassasiyet Analizi)" rozeti; endpoint hatası `NULL` | Tam iç mekanizma gibi toplama |
| 11 | `DB_UNAVAILABLE` | HTTP `503` (`Operational data unavailable`) | Nötr servis kesintisi uyarısı + yeniden dene butonu | Kısmi/sahte fallback veri |
| 12 | `NOT_VALIDATED` | `NOT_VALIDATED_NO_OBSERVED_RELEASE_POLYGONS` / `NOT_VALIDATED_NO_OBSERVED_FOOTPRINTS` | "Ampirik Doğrulama Mevcut Değil (0 Gözlenmiş Poligon)" | Yazılım testini doğrulama gibi sunma |
| 13 | `MODEL_NOT_TRAINED` | `model_status="MODEL_NOT_TRAINED"`, `readiness_status="NOT_MODEL_READY"` | Sabit üst şerit: "Model Eğitilmedi — Tahmin Aktif Değil" | Risk/olasılık skoru uydurma |
| 14 | `NOT_CALIBRATED` | `calibration_status="NOT_CALIBRATED"` / `FOREIGN_REFERENCE_NOT_CALIBRATED_FOR_TURKIYE` | "Türkiye İçin Kalibre Edilmedi" uyarısı | EAWS / Norveç eşiğini resmî sunma |
