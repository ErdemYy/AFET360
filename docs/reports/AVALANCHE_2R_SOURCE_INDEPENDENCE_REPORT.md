# AFET360 — AVALANCHE-2R Kaynak Bağımsızlığı Denetim Raporu

**Tarih:** 27 Aralık 2026 · **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS` · **Sözleşme:** `SourceIndependenceSummaryContract` (`av2r.historical_inventory.v2`)

---

## 1. Temel Bulgu

AV-2 envanterindeki `13` `SOURCE_RECORD` kaydının tamamı **tek bir bağımsız edinilmiş tam metin CC-BY-3.0 PDF belgesinden** (Aydın vd. 2014, NHESS, DOI: `10.5194/nhess-14-1145-2014`) çıkarılmıştır.

AV-2 ilk teslimatında, Üzengili 18 Ocak 1993 ana olayı (`tr69_uzengili_1993_01_18_main`) aynı PDF içinde iki farklı üst atfa (Gürer & Naaim 1993 ve GDDA kroki/mülakatları) dayanması nedeniyle `CORROBORATED_MULTI_SOURCE` olarak etiketlenmişti.

**AV-2R Düzeltmesi:**
- Aynı makale içerisindeki farklı atıflar **bağımsız edinilmiş çoklu kaynak belgesi** değildir.
- `validate_corroborated_multi_source()` fonksiyonu eklendi: `CORROBORATED_MULTI_SOURCE` statüsü artık en az **2 farklı edinilmiş belge SHA-256 özeti** (`len(distinct_source_sha256) >= 2`) gerektirir.
- `tr69_uzengili_1993_01_18_main` ve `sr_uz_1993_gdda` statüleri `VERIFIED_PEER_REVIEWED` olarak düşürüldü; ikinci kanıt bağlantısının rolü `CORROBORATING_SUPPORT` yerine `SECONDARY_CITATION_SAME_DOCUMENT` olarak yeniden etiketlendi.

## 2. Ayrıştırılmış AV-2R Kaynak Bağımsızlığı Sayıları

| Metrik | AV-2 (Önce) | AV-2R (Sonra) | Açıklama |
| --- | ---: | ---: | --- |
| `independently_acquired_document_count` | Ayrı raporlanmadı | **1** | Yalnızca `aydin_2014_nhess` CC-BY-3.0 PDF |
| `cited_upstream_source_count` | Ayrı raporlanmadı | **4** | Gürer & Naaim (1993), GDDA arşivi, Gürer vd. (1995), Köse vd. (2010) |
| `source_record_count` | 13 | **13** | Tam metinden çıkarılan ham kayıtlar |
| `evidence_link_count` | 12 | **12** | 11 `PRIMARY_SUPPORT` + 1 `SECONDARY_CITATION_SAME_DOCUMENT` |
| `canonical_event_count` | 11 | **11** | Tekrar sayım olmadan kanonik olaylar |
| `verified_independent_event_count` | 1 (hatalı) | **0** | `>= 2` bağımsız belgeyle doğrulanan olay sayısı |
| `verified_single_document_event_count` | 9 | **10** | Tek hakemli CC-BY belgeden doğrulanan olaylar |
| `unverified_event_count` | 1 | **1** | Üzengili ~1890 sözlü aktarım (`UNVERIFIED_REPORT`) |
| `unresolved_candidate_count` | 1 | **1** | Kastamonu Kayaarkası Aralık 1992 (`AMBIGUOUS_MANUAL_REVIEW_REQUIRED`) |
