# AFET360 — AVALANCHE-2 Tarihsel Çığ Olayı Envanteri Edinim Planı (`AVALANCHE_2_HISTORICAL_EVENT_ACQUISITION_PLAN`)

**Durum:** `PLANNED_NOT_STARTED` (Kullanıcı açık başlangıç onayı olmadan başlatılmaz)

## 1. Kapsam ve Bilimsel Hedef

AV-0R'de sertleştirilen 7 boyutlu eğitim etiketi sözleşmesi (`CanonicalAvalancheEventContract` + `evaluate_event_training_eligibility()`) çerçevesinde Türkiye tarihsel çığ olaylarının lisanslı, doğrulanmış ve mekânsal/zamansal belirsizliği korunmuş envanterini oluşturmak.

## 2. Kaynak ve Lisans Kapısı

- **AFAD TABB (`afad_tabb_avalanche_inventory`):** Kurumsal izin / protokol sağlanana kadar `BLOCKED_PERMISSION_REQUIRED` kalır.
- **Hakemli Açık Erişim Akademik Yayınlar (CC-BY NHESS vb.):** Makale bazlı lisans doğrulamasıyla (ör. Aydın vd. 2014 Uzengili/Bayburt, Varol 2022, Bahçesaray 2020 vakaları) kanonik şemaya aktarılır.
- **Kayıt Yokluğu Kuralı:** Olay kaydı olmayan il/hücre hiçbir zaman negatif eğitim örneği sayılmaz.

## 3. Önerilen AV-2 Kaynak Bütçesi

- Yeni dış transfer: `<= 50 MiB` (açık erişimli akademik metadata / CC-BY ek dosyaları)
- Peak OS RSS: `<= 1 GiB` · CPU-only `<= 2` thread · `apps/web/` değişikliği `0`.
