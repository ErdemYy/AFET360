# AFET360 — Tsunami Frontend Veri Durumu Matrisi (`TSUNAMI_FRONTEND_DATA_STATE_MATRIX.md`)

| API / Bilimsel Durum | HTTP | UI Davranışı | Yasaklı Davranış |
| --- | --- | --- | --- |
| `CONNECTED_POPULATED` | 200 | Gerçek veriyi metadata, birim, datum ve provenance ile göster | Sayı uydurma, birimsiz gösterim |
| `CONNECTED_EMPTY` | 200 | Nötr boş durum kartı (`0 kayıt — henüz aktarılmadı`) | Sahte örnek veri veya sıfır risk etiketi |
| `DB_UNAVAILABLE` | 503 | Nötr servis kesintisi bandı (`Veritabanı erişilemiyor`) | Sessiz fallback veya boş liste gibi gösterme |
| `HTTP 422` | 422 | Geçersiz filtre/bbox/sayfalama uyarısı | Sessiz yutma |
| `INUNDATION_MODEL_BLOCKED_INPUTS` | 200 | Kırmızı/amber bilimsel engel kartı + 4 eksik girdi listesi | Taşkın poligonu veya tahliye bölgesi çizme |
| `CONTRACT_ONLY_NOT_ACTIVE` | 200 | Pasif sözleşme rozeti (`Canlı akış kapalı`) | "Canlı izleme aktif" göstergesi |
| `MODEL_NOT_TRAINED` / `NULL` metrik | 200 | `—` / `NULL` + gerekçe rozeti | `0.0` veya sahte skor gösterme |
| `METADATA_REFERENCE_ONLY` | 200 | Yalnız bibliyografik kaynak kartı | Grafik sayısallaştırma verisi gibi gösterme |
