# AFET360 — MET-6 Konvektif Ortam Araştırma Raporu

**Tarih:** 2026-12-16 | **Motor:** `apps/api/afet360_api/meteorology/convective_environments.py` (`met6.convective_env.v1`)

## 1. 15 Kavramlı Bilimsel Taksonomi
`ConvectiveConcept` enum'u ve `MET6_CONCEPT_REGISTRY` şu 15 kavramı kesin olarak ayırır:
`ATMOSPHERIC_INSTABILITY`, `ATMOSPHERIC_MOISTURE`, `CONVECTIVE_INHIBITION`, `VERTICAL_WIND_SHEAR`, `CONVECTIVE_INITIATION`, `DEEP_CONVECTION`, `SEVERE_CONVECTIVE_ENVIRONMENT`, `OBSERVED_THUNDERSTORM`, `OBSERVED_LIGHTNING`, `OBSERVED_HAIL`, `OBSERVED_TORNADO`, `REPORTED_DAMAGE`, `RESEARCH_ENVIRONMENTAL_FAVORABILITY`, `CALIBRATED_HAZARD_PROBABILITY`, `OFFICIAL_WARNING`.

## 2. CAPE / CIN ve Bileşik Parametre Semantiği
- `normalize_cape_cin_record()` parsel tanımını (`SURFACE_BASED`, `MIXED_LAYER`, `MOST_UNSTABLE`, `PROVIDER_UNSPECIFIED`) ve CIN işaret konvansiyonunu (`NEGATIVE_J_PER_KG` / `POSITIVE_MAGNITUDE_J_PER_KG`) açıkça normalize eder; eksik veri durumunda `NOT_AVAILABLE` döndürür, asla sahte CAPE/CIN üretmez.
- `evaluate_convective_composites()` yalnızca tüm gerçek fiziksel girdiler mevcutsa `CAPE×shear`, `SCP`, `STP`, `EHI` araştırma değerlerini hesaplar; LCL veya SRH eksikse ilgili bileşik `NOT_AVAILABLE` kalır. `calibrated_for_turkiye = False`, `tornado_probability = None`, `hail_size_cm = None`, `official_warning = False` kilitlidir.
- 4 gerçek Türkiye vakası farklı fiziksel rejimleri doğrulamıştır: yüksek-kesme/orta-CAPE konvektif cephe (Edirne `CAPE 1000 J/kg`, `0–6 km shear 38,09 m/s`), yaz iç kesim konvektif hamle (Çankırı `CAPE 1280 J/kg`, `CIN 287 J/kg`), kıyı ılık-yağış (Giresun `CAPE 440 J/kg`, donma seviyesi `4,3–4,5 km AGL`) ve sıfır-CAPE kış/sonbahar baroklinik ekstrem yağış (Kütahya `CAPE 0 J/kg`, donma seviyesi `35–234 m AGL`).
