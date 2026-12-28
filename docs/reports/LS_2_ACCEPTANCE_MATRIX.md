# AFET360 — LS-2 Kabul Matrisi

**Aşama:** LS-2 — Historical Landslide Inventory  
**Genel Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS` (Kullanıcı açık onayı olmadan `ACCEPTED` / `CLOSED` ilan edilmez)

| Alan | Gereksinim | Durum | Kanıt |
|---|---|---|---|
| LS-1R Ön Koşulu | PR #14 & PR #15 exact-head CI 19/19 PASS | **`PASS`** | PR #14 CI `49642804472`, PR #15 CI `49643963971` |
| Kontrollü Veri Edinimi | Zenodo `15017591` + SoilGrids 2.0 pilotu (`≤ 50 MiB`) | **`PASS`** | Toplam `6,05 MiB` (`6.340.648 B`); MD5 + SHA-256 + arşiv güvenliği doğrulandı |
| NASA COOLR / GLC | Türkiye kayıtları resmi erişimle edinimi | **`BLOCKED`** | `maps.nccs.nasa.gov` DNS hata, eski Socrata `404`, CKAN timeout (`ACCESS_UNREACHABLE_BLOCKED`) |
| Kahramanmaraş Lisansı | `18532071`, `17662343`, DOI `10.1038/s41597-026-08188-x` read-only denetim | **`REVIEW_REQUIRED`** | Zenodo API `license: null`; ham dosya indirilmedi (`LICENSE_REVIEW_REQUIRED`) |
| PostGIS Şeması (`ls_0003`) | 8 tablo, enum/time/geometry/negative-label CHECK, `afet360_app` read-only | **`PASS`** | `ls_0003_historical_inventory.py` / `.sql` + izole CI PostGIS testi |
| Salt Okunur API (11 yeni) | `/events*`, `/inventory*`, `/coverage`, `/data-quality` | **`PASS`** | `inventory_routes.py`; 503 / `CONNECTED_EMPTY` / `CONNECTED_POPULATED` ayrımı |
| Bilimsel Sınırlar | `MODEL_NOT_TRAINED`, `forecast_active=false`, `official_warning=false`, `negative_label_count=0` | **`PASS`** | Birim + izole PostGIS API testleriyle doğrulandı |
| Frontend Koruma | `apps/web/` değişikliği sıfır | **`PASS`** | `git diff --stat apps/web/` boş (`0` dosya) |
| Kalıcı DB & Wildfire Colab | Müdahale sıfır | **`PASS`** | Yalnız izole test PostGIS kullanıldı; yerel kalıcı DB ve Colab dokunulmadı |
| Kullanıcı Onayı | LS-2 kabulü ve LS-3 geçiş onayı | **`REVIEW_REQUIRED`** | Kullanıcı kararı bekleniyor |
