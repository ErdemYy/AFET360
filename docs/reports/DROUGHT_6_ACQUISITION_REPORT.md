# AFET360 — DROUGHT-6 Kontrollü Gerçek Veri Edinimi Raporu

- **Smoke Gate:** `VERIFIED_COMPLETE` — `314,073 B` (`0.2995 MiB <= 30.0 MiB`).
- **Toplam Gerçek Ölçülen Wire Transfer:** `65,505,147 B` (`62.471 MiB <= 250.0 MiB` sert üst sınır).
- **ERA5-Land Grup D (1989–2025, 444 ay, 10 paket):** `ro`, `sro`, `ssro`, `sf`, `smlt` (2022-09..2024-02 `00:00` UTC onarımlı) + `sd` (SWE), `sde` (fiziksel kar derinliği), `rsn` (kar yoğunluğu).
- **JRC Global Surface Water 30m COG:** `5` Türkiye göl/baraj ROI (`Tuz Gölü`, `Beyşehir`, `Eğirdir`, `Burdur`, `Atatürk Barajı`).
- **Tek Aktif CDS İsteği & TLS:** `STRICT_ENABLED`, atomik JSONL journal (`drought6_transfer_journal.jsonl`), önceki faz defterlerine dokunulmadı.
