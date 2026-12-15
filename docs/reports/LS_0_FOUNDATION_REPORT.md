# AFET360 — LS-0 Heyelan Bilimsel ve Teknik Foundation Raporu

**Tarih:** 15 Aralık 2026 · **Ajan:** Google Antigravity · **Dal:** `antigravity/landslide-ls0-foundation` · **Taban:** `main` (`01c7b99b243de47cac9e4471cf4b19e30781a492`)  
**Nihai Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** *(Kullanıcı onayı olmadan `ACCEPTED` veya `CLOSED` ilan edilmez.)*

## 1. Yönetici Özeti

LS-0 kapsamında AFET360 platformuna Türkiye'nin 81 ilini hedefleyen Heyelan Araştırma Modülünün bilimsel araştırması, veri kaynağı sicili, 4 boyutlu uluslararası taksonomisi, veritabanı/migration tasarımı, ön-kayıtlı doğrulama protokolü, model fizibilite analizi, salt okunur FastAPI backend foundation'ı (`apps/api/afet360_api/landslide/`), 6 adet `/api/v1/landslide/*` endpoint'i ve 16 deterministik test kazandırılmıştır.

- **Frontend freeze:** `apps/web/` altında **0 dosya** değiştirildi.
- **Mevcut PR koruması:** PR #6–#13, Wildfire Colab/Drive edinimi, `main` geçmişi ve Docker volume'larına dokunulmadı.
- **Dış transfer bütçesi:** Sınırlı metadata problarında toplam **`191.131 B` (`186,65 KiB`)** transfer yapıldı (`50 MiB` tavanının `%0,36`'sı); kalıcı ham veri arşivine **`0 B`** yazıldı.
- **Migration çakışma önlemi:** Flood PR #10–#12'nin `0011`..`0014` revizyonlarıyla çakışmamak için LS-0'da yeni Alembic migration açılmadı (`0010_terrain_raster_foundation` korundu); `landslide` şeması (11 tablo) LS-1/LS-2 için belgelendi.

## 2. Kritik Bilimsel ve Veri Bulguları

1. **Copernicus EGMS Türkiye'yi kapsamaz (`NO_TURKEY_COVERAGE`):** Portal erişilebilir (HTTP 200) olsa da Türkiye operasyonel pan-Avrupa EGMS harita katmanlarına dahil değildir; ulusal veri kaynağı olarak reddedildi. Bağımsız Sentinel-1 InSAR (PSI/SBAS) gelecek araştırma adayıdır.
2. **MTA, AFAD ve MGM lisans engelleri (`PURCHASE_REQUIRED` / `LICENSE_REVIEW_REQUIRED`):** İzinsiz WMS/WFS extraction veya scraping yapılmadı; tüm kısıtlı kaynaklar fail-closed olarak `production_ingestion_eligible=false` işaretlendi.
3. **Açık akademik envanter fırsatları:** Doğu Karadeniz yağış-tetiklemeli açık olay envanteri (Çömert et al., 2025, `10.1016/j.enggeo.2025.108258`) ve 2023 Kahramanmaraş eş-sismik envanteri (Görüm et al., 2023/2026, `10.1038/s41597-026-08188-x`) pilot bölgeler için güçlü adaylardır; ancak ulusal 81 il MTA envanterinin yerine geçmezler.
4. **Muğla 5/10 km grid ve `EPSG:32635` sınırı:** Ulusal heyelan modellemesinde kullanılamaz; bölgeye özgü UTM/TUREF zonları ve yamaç birimleri (`slope units`, Alvioli et al., 2016) önerilir.

## 3. Bilimsel Doğrulama vs. Yazılım Testleri Ayrımı

- **Yazılım testleri:** `tests/landslide/test_ls0_foundation.py` (`16/16 PASS`), `ruff check`, `ruff format --check`, `mypy`, `gitleaks` ve mevcut API regresyon testleri.
- **Bilimsel doğrulama:** **`NOT_RUN / MODEL_NOT_TRAINED`** — LS-0'da gerçek envanter indirimi, veri seti inşası veya model eğitimi yapılmamıştır.
- **Çalıştırılmayan kontroller:** Yerel Docker Desktop daemon kapalı olduğundan (otomatik başlatma yasak) yerel canlı PostGIS/recovery testleri bu makinede çalıştırılmadı; CI PostgreSQL entegrasyon kapısında doğrulanacaktır.

## 4. Kullanıcı Onayı Gerektiren Kararlar

1. LS-0 bilimsel temeli, 4 boyutlu taksonomi ve fail-closed kaynak sicilinin kabulü.
2. LS-1/LS-2 için pilot bölge seçimi (öneri: **Doğu Karadeniz** birincil yağış pilotu + **Batı Karadeniz** bağımsız coğrafi holdout; eş-sismik kol için **DAFZ/Kahramanmaraş**).
3. Modelleme birimi (`slope units` + 30 m pilot / 90 m ulusal tarama) ve ön-kayıtlı doğrulama eşiklerinin onayı.
4. MTA/AFAD/MGM kurumsal veri temin/lisans yolunun belirlenmesi.
