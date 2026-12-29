# AFET360 — MODEL-00 Kabul Matrisi (Acceptance Matrix)

**Tarih:** 29 Aralık 2026  
**Dal / Worktree:** `antigravity/model00-national-data-readiness` · `AFET360-Model-00`  
**Nihai Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** (Proje sahibi açık onayı olmadan `ACCEPTED` veya `CLOSED` ilan edilmez; `MODEL-01` başlatılmaz)

---

| Kapı / Gereksinim | Gerçek Kanıt | Sonuç |
| --- | --- | :---: |
| **1. PR #71 LIVE-2 Görsel Kabul Kaydı** | `antigravity/live2-unified-live-integration` üzerinde docs-only commit `363b66d21acc6d563eb42d75534d9df73d58abb4` ile `USER_VISUAL_ACCEPTED` + `REVIEW_REQUIRED_WITH_LIMITATIONS` kaydedildi (`f12f621` Full CI `52511986791` 19/19 PASS; kabul commit'i Full CI `52535409880` **SUCCESS**); 0 frontend/backend değişikliği | **PASS** |
| **2. İzole MODEL-00 Branch & Worktree** | `antigravity/model00-national-data-readiness` · `C:/Users/Erdem/Documents/AFET360-Model-00` (`363b66d` tabanlı); `main` merge yapılmadı; tüm önceki worktree'ler ve Kaggle/Drive/DB korundu | **PASS** |
| **3. Salt Okunur & Sıfır Kaynak Değişikliği Sınırı** | Frontend (`apps/web/`): `0`, Backend bilimsel motor (`apps/api/`): `0`, Migration: `0`, Yeni ham transfer: `0 B`, Model eğitimi: `NOT_STARTED` | **PASS** |
| **4. Sekiz Afet × 34 Ayrık Bilimsel Ürün Denetimi** | Deprem (6), Sel (4), Heyelan (4), Meteoroloji (5), Kuraklık (4), Çığ (4), Tsunami (4), Orman Yangını (3) = `34` ürün, tüm 11 resmi readiness statüsüyle ayrıştırıldı | **PASS** |
| **5. Bağımsız Disk & SHA-256 Artifact Doğrulaması** | `39` kayıtlı artifact streaming SHA-256 ile denetlendi (`7` VERIFIED, `27` DISCOVERED_UNVERIFIED, `2` SUPERSEDED, `1` LICENSE_BLOCKED, `2` NOT_FOUND); `drought_spi_national_v2_params_npz` yol tutarsızlığı diskte gerçek NPZ dosyasıyla yakalandı; sentetik ve V1 dosyalar dışlandı | **PASS** |
| **6. 81 İl × 8 Afet × 7 Kapsam Boyutu Matrisi** | `648` satırlık [`model_00_81_province_coverage.csv`](model_00_81_province_coverage.csv) üretildi; `28` kıyı / `53` iç il ayrıldı; pilotlar ulusal sunulmadı; `0` il `ZERO_RISK` işaretlendi | **PASS** |
| **7. Wildfire WF-DATASET-R2 İzolasyonu** | Kaggle `8.189` çift (`8.184` PASS, `0` bozuk/eksik/mükerrer) bağımsız olay sayılmadı; `WF-P1` `PENDING_WILDFIRE_DATASET` bırakıldı; PR #69 / Kaggle / Drive'a `0` temas | **PASS** |
| **8. 14 Zorunlu Rapor + Makine Okunabilir Matris** | 14/14 `MODEL_00_*.md` & `MODEL_01_IMPLEMENTATION_HANDOFF.md` + `model_00_readiness_matrix.{json,csv}` + `model_00_81_province_coverage.csv` teslim edildi | **PASS** |
| **9. Hedefli Denetim Testleri & Kod Kalitesi** | `pytest tests/integration/test_model00_readiness_audit.py` (`5/5 PASS`), `ruff check` (`0` hata), `mypy` (`0` hata) | **PASS** |
| **10. Kapsam Dışı & Açık Sınırlamalar** | Graphify `NOT_RUN` (tek-graf politikası); `27` yerel artifact'ta bağımsız manifest SHA-256 henüz sabitlenmedi; `MODEL-01` ve yeni veri edinimi kullanıcı onayı bekler | **LIMITATION** |
