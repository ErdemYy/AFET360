# AFET360 — MODEL-03D-ACQ-02: Ulusal GloFAS v5 (`1980–2025`) Edinim Raporu

- **Tarih:** 1 Ocak 2027
- **Dal / PR / Checkpoint:** `antigravity/model02-multihazard-kaggle-training` · PR #74 · `583b7c5072035e3bb43039b68a6ba792932bfc30`
- **Kullanıcı Onayı:** Seçenek A (`1,20 GiB` = `1.288.490.188 B`, `46` tam yıl `1980–2025`, `16.802` gün, `[44°N, 23°W, 34°S, 48°E]`, `0,05°`, `version_5_0`, `average_river_discharge_in_the_last_24_hours`, `timespan=time_mean`, NetCDF)
- **Arşiv Durumu:** **`INCOMPLETE`** *(46/46 yıllık paket doğrulanmadan `COMPLETE` ilan edilmez; `FL-P1..P4` `OPERATIONAL_BLOCKED`, `NOT_CALIBRATED`, `forecast_active=false`, `official_warning=false`, `validated_inundation_prediction=false`)*

---

## 1. Gerçek İlerleme, Aktif İstek ve Bütçe Geçişi

| Gösterge | Gerçek Değer |
| --- | --- |
| Önceki Smoke (`smoke_2024_07`) | **`VERIFIED_COMPLETE`** (Request `271d2f49-61b8-4454-b586-8f751b76ed5f`, `2.123.014 B`, yeniden indirilmedi) |
| İlk Ulusal Yıllık Paket (`glofas_v5_tr_dis24_1980`) | **`RUNNING`** · EWDS Request ID **`ca2c674c-1bab-4d03-9ca0-75cc2c41f90d`** (checkpoint'e güvenle kaydedildi) |
| Kalan Ulusal Yıllık Paketler (`1981–2025`) | **`45`** (`NOT_SUBMITTED`) |
| Bütçe Geçişi (Audit Kayıtlı) | `314.572.800 B` (`300 MiB`) → **`1.288.490.188 B` (`1,20 GiB`)** (`budget_audit_entries=1`; sayaç sıfırlanmadı) |
| Tüketilen Kümülatif Transfer | **`2.123.014 B`** (`2,0247 MiB` / `1,20 GiB`) |
| Kalan Transfer Bütçesi | **`1.286.367.174 B`** (`1.226,7753 MiB`) |
| İşçi Kilidi (`ewds_worker.lease.json`) | `false` (kullanıcının PowerShell `resume`/`run-loop` oturumu için serbest bırakıldı) |

---

## 2. Ulusal Arşiv Tamamlandıktan Sonraki Bilimsel Hazırlık Planı (Henüz Eğitim Başlatılmadı)

46/46 paket (`16.802` gün) `verify` komutuyla `COMPLETE` doğrulandıktan sonra:
1. Tekil grid (`(200, 500)`, `0,05°`) ve eksiksiz `1980–2025` (`16.802` gün) zaman sürekliliği denetimi.
2. `81` il + `239` HydroBASINS L6 + `2.416` L8 (sıfır çift sayım) ulusal kapsam matrisi.
3. **GloFAS v5 Akarsu Ağına Yeniden Eşleme:** `MODEL-03D-ACQ-01`'de kanıtlanan v4/v5 akarsu hücresi kayması nedeniyle v4 koordinatları asla doğrudan v5'te kullanılmayacak; tüm havza çıkışları v5 drenaj haritası üzerinde yeniden eşlenecektir.
4. `4` FL-1 pilot havzasında v4 vs v5 dönemsel karşılaştırması.
5. Kronolojik sızıntısız (`t_feature <= t_cutoff < t_target`) ulusal hidrolojik araştırma veri seti hazırlığı (`DSİ AGİ` gelmeden operasyonel `FL-P3` açılmaz).
