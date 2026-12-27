# AFET360 — AVALANCHE-8R Tarihsel Olay ve Negatif Etiket Bütünlüğü Raporu (`AVALANCHE_8R_LABEL_INTEGRITY_REPORT`)

**Tarih:** 27 Aralık 2026 · **Yöntem Sürümü:** `av8r.model_verification.v2` · **Kaynak:** AV-2R (`av2_inventory_summary.json`, SHA-256 `4ffa7a3e4b7e51296e5b6a693ce47374d715ea2495a42b89c4b38db6cd5b7ef2`)

## 1. Gerçek 11 Kanonik Olay ve 13 Ham Kaynak Kaydı Yeniden Denetimi

`audit_historical_avalanche_labels()` fonksiyonu AV-8R sözleşmesiyle gerçek AV-2R verisi üzerinde yeniden çalıştırılmıştır:

| Ölçüt | Değer | Bilimsel Not |
| --- | --- | --- |
| Bağımsız Kanonik Olay Sayısı | **11** | Mükerrer kimlik = `0`, eksik kimlik = `0` |
| Ham Kaynak Kaydı Sayısı | **13** | Mükerrer kaynak raporları bağımsız örnek sayılmaz |
| Bağlı Benzersiz Kaynak Kaydı | **12** | Tüm 11 olayda `source_provenance_verified = True` |
| `VERIFIED_AVALANCHE_EVENT` | **10** | `VERIFIED_PEER_REVIEWED` (Aydın et al. 2014 CC-BY-3.0) |
| `UNVERIFIED_CANDIDATE` | **1** | 1890 sözlü tarih bildirimi (`UNVERIFIED_REPORT`) |
| `APPROXIMATE_EVENT_LOCATION` | **11** | `7 SETTLEMENT_CENTROID` + `4 ADMIN_PROVINCE_ONLY` |
| `OBSERVED_RELEASE_POLYGON` | **0** | Metadata boolean tek başına kabul edilmez |
| `OBSERVED_RUNOUT_FOOTPRINT` | **0** | Kaynak + rol + doğrulama statüsü + geometri artifact şartı |
| `DOCUMENTED_IMPACT` | **5** | Yalnız `impact_verified=True` + doğrulanmış olay provenance + yapısal etki alanı |

## 2. Görev Bazlı Uygunluk Yeniden Hesabı (AV-8R)

- **Mekânsal doğrulama (`spatial_validation_eligible`):** **0 / 11** (yerleşim/il merkezi koordinatları kesin başlangıç noktası olarak kullanılmaz).
- **Zamansal doğrulama (`temporal_validation_eligible`):** **6 / 11** (`1 EXACT_MINUTE`, `1 EXACT_HOUR`, `4 EXACT_DAY`; hepsi doğrulanmış olay).
- **Meteorolojik eşleştirme (`meteorological_matching_eligible`):** **2 / 11** (`1993` Üzengili 1. ve 2. olayları — her ikisi de `SETTLEMENT_CENTROID_ONLY_NOT_EXACT_RELEASE_POINT` şerhiyle işaretlidir).
- **Yayılım doğrulama (`runout_validation_eligible`):** **0 / 11**.
- **Etki doğrulama (`impact_validation_eligible`):** **5 / 11** (1993 Üzengili, 1981 Yaylaönü, 1850s Yaylaönü, 2009 Zigana, 2006 Aladağlar).

## 3. Doğrulanmış Negatif Etiket Durumu

- **Gerçek doğrulanmış negatif etiket sayısı:** **0** (`INSUFFICIENT_VERIFIED_NEGATIVE_LABELS`).
- **Yönetişim:** `30` negatif / `50` pozitif / `10` bağımsız grup eşikleri evrensel bilimsel standart değil, **`AFET360_CANDIDATE_RESEARCH_GATE_NOT_UNIVERSAL_STANDARD`** olarak tanımlanmıştır.
- Mükerrer negatif kayıtlarla örneklem büyütme engellenmiştir (`duplicate_record_ids_rejected`).
