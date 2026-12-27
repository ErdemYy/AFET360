# AFET360 — Codex AV-FE-01 Frontend Kabul Planı (`AVALANCHE_FRONTEND_ACCEPTANCE_PLAN`)

**Tarih:** 27 Aralık 2026 · **Devir Statüsü:** `READY_FOR_FRONTEND_IMPLEMENTATION_WITH_LIMITATIONS`

## 1. Ön Koşullar

- AV-8R (PR #52) ve AV-9 (stacked Draft PR) exact-head Full CI `19/19 PASS` ve kullanıcı incelemesi.
- Kullanıcının Codex `AV-FE-01` için açık başlangıç onayı (Antigravity kendi başına frontend geliştirmesi başlatmaz).

## 2. Codex AV-FE-01 Doğrulama Kapıları

| Kapı | Kontrol | Başarı Kriteri |
| --- | --- | --- |
| **FE-01** | Ortak Tasarım Sistemi Paritesi | Earthquake (#7), Flood (#13), Landslide (#25), Meteorology (#30), Drought (#44) ile tutarlı tema, navigasyon, kart, filtre, mobil responsive ve TR/EN dil desteği. |
| **FE-02** | 12 Rota & Gerçek API Paritesi | Tüm 12 `/avalanche*` rotası yalnız `AVALANCHE_FRONTEND_API_PARITY_MATRIX.md` içindeki gerçek 138 `GET` endpoint'ine bağlanır; sahte endpoint veya hardcoded çalışma verisi = `0`. |
| **FE-03** | 14 Veri Durumu ve Sıfır Uydurma Yasağı | `CONNECTED_EMPTY`, `PARTIAL_DATA`, `MISSING_DATA (NULL)`, `INSUFFICIENT_TERRAIN_SUPPORT`, `NO_MAPPED_ASSETS`, `BOUNDARY_CENSORED`, `DB_UNAVAILABLE (503)` durumlarının tümü eksiksiz işlenir. |
| **FE-04** | Harita & Grafik Bilimsel Bütünlüğü | `UNASSESSED` alanlar nötr gösterilir; 4 runout senaryosu ayrı seçilir; 3 kapsam paydası (`%14,48` / `%0,0886` / `%0,1718`) ayrılır; `6×12` readiness matrisinde bileşik `%` hesaplanmaz. |
| **FE-05** | 14 Değişmez Bilimsel Sınır Gösterimi | Resmî uyarı olmadığı, modelin eğitilmediği ve kalibre edilmediği tüm rotalarda kalıcı ve net biçimde görünür. |
| **FE-06** | Kalite Kapıları | Vitest, Playwright, ESLint (`0` uyarı), Next.js production build ve Full CI `19/19 PASS` + masaüstü/tablet/mobil ekran görüntüsü QA. |
