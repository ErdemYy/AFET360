# Yer hareketi ve tehlike API kullanılabilirliği

| Donmuş GET yolu | İzole API kanıtı |
| --- | --- |
| `hazard/readiness`, `hazard/methodology` | PSHA metadata ve fizibilite. ASB14 Rjb sürümü. EFEHR TLS engeli. |
| `hazard/datasets` | Bir ESHM20 doğrulanmış DOI metadata kaydı. Birimler, referans kaya, PGA ve SA periyotları. Raster indirilmiş değil. |
| `hazard/curves` | İki referans PGA metadata satırı. Kayıtlı dönüş periyotları ve 50 yıllık aşılma olasılıkları. Sayısal eğri noktaları yok. |
| `hazard/ground-motion-scenarios` | Kalıcı çalışma sayısı sıfır. Yerel eski EQ-6 örneklerinin üç kimliği EQ-7R ile farklı. İki örnekte güncel parametrik uzaklık alanı ve uygun statü eksik. |
| `aois`, `capabilities` | Koordinat sınır kutusu ve zorunlu bilimsel sınır metinleri. |
| `status`, `providers/readiness`, `faults/readiness` | Canlı erişim, hak ve lisans kapıları. |

Eski EQ-6 senaryo değerleri kalıcı API sonucu olarak geri yüklenmedi. Doğrulanmış EQ-7R senaryo payload’ları gerektiğinde kesin kimlik, model sürümü, kaynak kesiti, kaynak hakları ve girdi özetiyle idempotent alınabilir. [Donmuş OpenAPI](contracts/earthquake_openapi_eq7.json)
