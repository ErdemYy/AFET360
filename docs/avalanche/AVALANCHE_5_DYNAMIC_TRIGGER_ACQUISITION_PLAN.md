# AFET360 — AVALANCHE-5 Dinamik Meteorolojik Tetikleyiciler Geliştirme ve Edinim Planı

**Tarih:** 27 Aralık 2026 · **Durum:** **`PLANNED_NOT_STARTED`** (Kullanıcı açık onayı olmadan başlatılmaz)

## 1. Bilimsel Kapsam

AV-5, AV-4 statik PRA aday alanları ile MET-7 (`AvalancheMeteorologicalFeatureHandoff`) + hedefli saatlik/günlük ERA5-Land ve (kurumsal izin alınırsa) MGM yüksek irtifa istasyonlarını birleştirerek şu dinamik tetikleyici göstergelerini araştırma düzeyinde hesaplayacaktır:
- **Yeni Kar Yüklemesi:** `HN24`, `HN48`, `HN72` (saatlik/günlük kar yağışı birikimi).
- **Rüzgârla Kar Taşınımı Ortamı:** Saatlik rüzgâr hızı/yönü × AV-4 yönlü Winstral `Sx` etkileşimi.
- **Ani Isınma ve Donma-Erime:** `ΔT24`, lodos/fön ısınma gradyanları ve `0 °C` izotermi geçişleri.
- **Yağmur-Kar (Rain-on-Snow, RoS):** Sıvı yağışın mevcut kar örtüsü (`SWE > 0`) üzerine düşmesi.

## 2. Önerilen AV-5 Transfer ve Kaynak Bütçesi

| Bileşen | Kaynak | Tahmini Transfer | İzin / Kapı |
| --- | --- | --- | --- |
| Hedefli 6 Pilot Saatlik/Günlük ERA5-Land (Kış Vakaları) | ECMWF CDS (resumable, tek eşzamanlı) | `120 – 250 MiB` (smoke `<= 20 MiB`) | Mevcut CDS hesabı + ayrı kullanıcı onayı |
| MET-7 GHCN/ISD Yeniden Kullanımı | Yerel AFET360 arşivi | `0 B` | Mevcut yerel arşiv |
| MGM Yüksek İrtifa Kar/Rüzgâr İstasyonları | MGM | `0 B` (izin alınana kadar engelli) | `BLOCKED_PERMISSION_REQUIRED` |
| **Toplam Önerilen AV-5 Transfer Bütçesi** | — | **`<= 250 MiB` (smoke `<= 20 MiB`)** | **Ayrı kullanıcı onayı zorunludur** |
