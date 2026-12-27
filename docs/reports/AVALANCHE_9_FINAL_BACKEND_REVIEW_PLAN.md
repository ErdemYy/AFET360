# AFET360 — AVALANCHE-9 Nihai Backend Denetimi ve Codex Frontend Devir Planı (`PLANNED_NOT_STARTED`)

**Tarih:** 27 Aralık 2026 · **Durum:** `PLANNED_NOT_STARTED` (Kullanıcı açık onayı olmadan başlatılmaz)

## 1. AV-9 Denetim Kapsamı

1. **Tam Şema ve Migration Bütünlüğü:** `av_0001_foundation` → `av_0009_model_verification` (`104` çığ tablosu) kesintisiz upgrade/downgrade/recovery ve `afet360_app` SELECT-only + `0 BYTEA` denetimi.
2. **OpenAPI & Salt Okunur API Paritesi:** Tüm `138` `/api/v1/avalanche/*` GET endpoint'inin sözleşme, sayfalama, hata (`422`/`503`), boş DB ve sentetik ayrım parite denetimi.
3. **Uçtan Uca Bilimsel Bütünlük ve Artifact SHA-256 Zinciri:** AV-1R → AV-8 arası tüm bilimsel payload SHA-256 bağlantıları, değişmez 14 bilimsel statü ve `AVALANCHE_LIMITATIONS_REGISTER` nihai mutabakatı.
4. **Codex `AV-FE-01` Frontend Devir Paketi:** Harita katmanları, zaman/belirsizlik uyarı rozetleri, bilimsel sınır metinleri ve salt okunur endpoint sözleşmelerinin Codex'e eksiksiz devri (`apps/web/` backend fazlarında 0 değişiklik).
5. **Kabul Kuralı:** Kullanıcı açık onayı olmadan AV-9 başlatılmaz; `ACCEPTED`/`CLOSED`/`FROZEN` ilan edilmez.
