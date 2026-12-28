# AFET360 — Codex AV-FE-01 Çığ Modülü Frontend Devir Paketi (`AVALANCHE_FRONTEND_HANDOFF`)

**Tarih:** 27 Aralık 2026 · **Hazırlayan:** Google Antigravity (AV-9 Final Backend Denetimi) · **Hedef Ajan:** Codex (`AV-FE-01`)  
**Frontend Devir Statüsü:** `READY_FOR_FRONTEND_IMPLEMENTATION_WITH_LIMITATIONS`  
**Genel Bilimsel / Teknik Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

## 1. Bağlayıcı Ortak Tasarım Sistemi Referansları

Codex `AV-FE-01` geliştirmesinde kullanıcı kabulü tamamlanmış aşağıdaki 5 modülün ortak tasarım dili, navigasyon yapısı, harita sistemi, grafik dili, kartlar, filtreler, koyu/açık tema, mobil davranış ve TR/EN yerelleştirme sözleşmeleri esas alınacaktır:

| Modül | Referans PR | Kabul Durumu | Korunacak Ortak Bileşenler |
| --- | --- | --- | --- |
| **Earthquake** | PR #7 | `FROZEN` / Kullanıcı kabulü | Navigasyon kabuğu, kart hiyerarşisi, zaman/belirsizlik rozetleri |
| **Flood** | PR #13 | `USER_VISUAL_ACCEPTED` | MapLibre katman yöneticisi, senaryo seçici, boş/eksik veri durumları |
| **Landslide** | PR #25 | `USER_VISUAL_ACCEPTED` | Arazi/eğim/maruziyet katman kontrolleri, çoklu pencere inceleme |
| **Meteorology** | PR #30 | `USER_VISUAL_ACCEPTED` | 12 rotalı araştırma çalışma alanı, UTC zaman serisi grafikleri, kaynak sicili |
| **Drought** | PR #44 | `USER_VISUAL_ACCEPTED` | 81 il kapsamı vs değerlendirilmemiş alan gösterimi, bilimsel sınırlama şeritleri |

> **İzolasyon Kuralı:** AV-9 backend görevi sırasında `apps/web/` altında **0** dosya değiştirilmiştir. `AV-FE-01` geliştirmesi kullanıcı açık onayıyla yalnızca Codex tarafından yürütülecektir.

## 2. Backend Sözleşme Özeti

- **Toplam Salt Okunur API:** `138` `/api/v1/avalanche/*` `GET` endpoint'i (`0` yazma metodu, `afet360_app` yalnız `SELECT`, `5.000 ms` timeout).
- **Migration Head:** `av_0009_model_verification` (`9` çığ revizyonu, `104` tablo, `0 BYTEA`, `7` PostGIS GiST indeksi, `47` FK).
- **Aktif Revizyon Politikası:** API varsayılan olarak yalnız aktif (`ACTIVE`) ve gerçek (`is_synthetic=false`, `include_superseded=false`) kayıtları döndürür. Superseded V1 artifact'ları varsayılan olarak gizlidir.
- **14 Değişmez Bilimsel Statü (Arayüzde Değiştirilmeden Gösterilecek):** `REVIEW_REQUIRED_WITH_LIMITATIONS`, `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `NOT_CALIBRATED`, `forecast_active=false`, `official_avalanche_warning=false`, `operational_avalanche_forecast=false`, `official_avalanche_hazard_zone=false`, `validated_runout_prediction=false`, `official_evacuation_zone=false`, `casualty_prediction_active=false`, `building_damage_prediction_active=false`, `economic_loss_prediction_active=false`, `attribution_claim=false`.

## 3. Zorunlu Devir Belgeleri Dizini

1. [AVALANCHE_FRONTEND_ROUTE_MATRIX.md](AVALANCHE_FRONTEND_ROUTE_MATRIX.md) — 12 önerilen rota ve endpoint eşlemesi.
2. [AVALANCHE_FRONTEND_API_PARITY_MATRIX.md](AVALANCHE_FRONTEND_API_PARITY_MATRIX.md) — Çalışan `/openapi.json` tabanlı tam 138-endpoint sözleşmesi.
3. [AVALANCHE_FRONTEND_DATA_STATE_MATRIX.md](AVALANCHE_FRONTEND_DATA_STATE_MATRIX.md) — 14 zorunlu UI veri durumu ve boş/eksik veri kuralları.
4. [AVALANCHE_FRONTEND_MAP_LAYER_CONTRACT.md](AVALANCHE_FRONTEND_MAP_LAYER_CONTRACT.md) — 12 harita katmanı, geometri/metadata ayrımı ve yasaklar.
5. [AVALANCHE_FRONTEND_CHART_CONTRACT.md](AVALANCHE_FRONTEND_CHART_CONTRACT.md) — 11 bilimsel grafik sözleşmesi, birimler ve paydalar.
6. [AVALANCHE_FRONTEND_SCIENTIFIC_DISCLOSURE_GUIDE.md](AVALANCHE_FRONTEND_SCIENTIFIC_DISCLOSURE_GUIDE.md) — TR/EN bilimsel sınır metinleri ve resmî uyarı ayrımı.
7. [AVALANCHE_FRONTEND_ACCEPTANCE_PLAN.md](AVALANCHE_FRONTEND_ACCEPTANCE_PLAN.md) — Codex `AV-FE-01` doğrulama ve kabul planı.


## AV-FE-01 · 27 Aralık 2026

[Çığ araştırma çalışma alanı](../reports/AV_FE_01_FRONTEND_REPORT.md) PR #53 tabanında geliştirildi. Proje sahibi 27 Aralık 2026 tarihinde PR #54 kapsamındaki 12 çığ araştırma ekranını görsel olarak onayladı (`USER_VISUAL_ACCEPTED`). Bilimsel ve teknik durum `REVIEW_REQUIRED_WITH_LIMITATIONS` olarak kaldı.

Kısmi AV-4R aktarımı sonrasında yol parametresi gerektirmeyen 131 GET isteğinde 85 dolu ve 45 boş yanıt kaydedildi. `terrain/coverage` HTTP 503 döndürdü. Yedi detay isteğiyle toplam 138 GET sözleşmesi korundu. Geometri sunmayan katmanlar `METADATA_ONLY` olarak kalır. Bilimsel doğrulama eksikleri sürüyor. `MODEL_NOT_TRAINED`, `NOT_MODEL_READY` ve `NOT_CALIBRATED` durumları korunuyor.

Deprem PR #7, Sel PR #13, Heyelan PR #25, Meteoroloji PR #30, Kuraklık PR #44 ve Çığ PR #54 sonraki frontend geliştirmeleri için bağlayıcı ortak tasarım referanslarıdır. Graphify kapsamı doğrulanamadığı için güncelleme `NOT_RUN`. PR #54 açık ve taslak. Sonraki modül için ayrı kullanıcı onayı gerekiyor.
