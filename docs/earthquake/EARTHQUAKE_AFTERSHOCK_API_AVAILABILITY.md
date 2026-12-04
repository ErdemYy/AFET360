# Artçı deprem API kullanılabilirliği

İzole API `127.0.0.1:18087` üzerinde mevcut donmuş uçları kullanır. Aşağıdaki yollar `/api/v1/earthquakes` öneki altındadır.

| GET yolu | Kayıt kapsamı |
| --- | --- |
| `aftershocks/sequences`, `aftershocks/sequences/{sequence_id}` | Dört kohort ve üç ayrı fiziksel ana şok. Bodrum–Kos M ≥ 2 ve M ≥ 3, Midilli M ≥ 3,5, Denizli M ≥ 3,5. Kalıcı dizi ayrıntısı, sağlayıcı, aday/uygun örneklem, analiz penceresi ve arama yarıçapı. |
| `canonical-events/{canonical_event_id}`, `aois` | Kimliği doğrulanan kanonik ana şok öznitelikleri ve katalog AOI sınır kutuları. |
| `faults/datasets`, `faults/geojson` | İsteğe bağlı ve kırpılmış GEM yüzey izleri. Kaynak atfı, DOI ve lisans API’den gelir. |
| `aftershocks/omori`, `research-models/etas`, `research-models/poisson`, `aftershocks/bath-law` | Dört kohortun her biri için arşivden doğrulanarak yeniden yüklenen birer kayıt. Omori arşivdeki tam pencere uyumudur. Poisson için eğitim modeli gösterilir. |
| `research-models/evaluations` | Yerel API’de 0. EQ-6 arşiv özeti güncel yarı-açık pencere ve ETAS semantik alanlarını içermiyor. `ARCHIVE_SUMMARY_ONLY`. |
| `aftershocks/declustering` | Ege veri kesiti ve AOI’si için iki kayıt. Muğla arşiv özetlerinden çalışma zamanı sonucu üretilmedi. |
| `capabilities` | Zorunlu TR/EN metinleri ve mekân-zaman ETAS ile Reasenberg fizibilite statüsü. |

Sisam arşivindeki 184 uygun kayıt, EQ-7R kanıtındaki 186 ile uyuşmadığı için kohort yüklenmedi. Omori/ETAS modeli yeniden eğitilmedi veya uydurulmadı. Dizi üyeliği, olay geometrisi, zaman damgaları ve gözlenen histogram mevcut endpoint’lerde yer almıyor. Model eğrisi zaman serisi yerine geçmez. Önceki değerlendirme özetleri aktif çalışma kapsamına yükseltilmez. [Donmuş OpenAPI](contracts/earthquake_openapi_eq7.json) · [Backend devri](EARTHQUAKE_BACKEND_ENHANCEMENT_BACKLOG.md)
