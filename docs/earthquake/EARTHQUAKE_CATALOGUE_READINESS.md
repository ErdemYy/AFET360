# AFET360 Deprem Modülü — Katalog Hazırlık ve Kapsam Özeti (EQ-2)

**Tarih:** 27 Kasım 2026 · **Snapshot:** `eq2-aegean-v1` · **Cutoff:** `2026-11-27T16:00:00Z`

| Boyut | Durum | Açıklama ve Kısıt |
| --- | --- | --- |
| **USGS (`net=us`) Tarihsel Katalog** | `READY_BOUNDED_SNAPSHOT` | 4.299 izinli kayıt (1970–2026); 84 3. taraf ComCat kaydı fail-closed dışlandı. |
| **EMSC (`CC BY 4.0`) Tarihsel Katalog** | `READY_WITH_PRE_2004_GAP` | 7.330 kayıt; 2004 öncesi tarihsel erişim boşluğu mevcut, kalite belirsizlikleri `null`. |
| **ISC (`isc-bulletin-text-v1`) Tarihsel Katalog** | `READY_COMPACT_TEXT` | 7.953 kayıt; kompakt metin formatı alternatif orijin/belirsizlik taşımaz (`null` korunur). Ayrıntılı QuakeML (`isc-bulletin-quakeml-v1`) doğrulama örneklemi ayrıdır; `ISC-CEL` kapalıdır. |
| **Canonical Katalog (`eq2.reconcile.v1`)** | `READY_FOR_EQ3_EQ4_REVIEW` | 11.026 canonical olay (5.881 çok kaynaklı, 5.145 tek kaynaklı), 387 belirsiz çift ayrı kuyrukta. |
| **AFAD / KOERI / MTA / EFEHR** | `BLOCKED` | Mevcut lisans, HTTPS ve TLS kapıları korunur. |
| **Katalog Tamlığı ($M_c$) & GR** | `DEFERRED_EQ4` | EQ-2'de $M_c$ veya $b$-değeri hesaplanmadı; `M >= 3.5` edinim alt kesimi EQ-4'te dikkate alınacaktır. |
| **Aktif Faylar (GEM GAF-DB)** | `DEFERRED_EQ3` | EQ-2'de aktif fay indirimi yapılmadı. |
| **Otomatik Dış Veri Toplama** | `DISABLED` | Tüm zamanlayıcılar kapalı. |
