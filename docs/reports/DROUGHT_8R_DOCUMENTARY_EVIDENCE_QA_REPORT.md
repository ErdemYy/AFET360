# AFET360 — DROUGHT-8R Belgesel Kanıt QA Raporu

- **Kural:** Genel kurum web sayfasının `HTTP 200` dönmesi tarihsel olay kanıtı değildir; `exact_source_url + source_document_sha256 + evidence_location + documented_temporal_scope + retrieval_timestamp` zorunludur.
- **Kapsam Düzeltmeleri:** `2007–2008` verisi `2006–2009`'a genişletilmedi; `2024` MGM yağış notu `2023–2025`'e genişletilmedi (DROUGHT-2R'de `2023` ulusal yağışı normalin `+%11,9` üzerindeydi).
- **Sonuç:** V1 `5` olay → V2 **`3`** belgesel-SHA256 kanıtlı ulusal verim-düşüşü kaydı (`2007–2008`, `2014`, `2021`); **`4`** kayıt `UNVERIFIED_CANDIDATE` statüsüne çekildi.
