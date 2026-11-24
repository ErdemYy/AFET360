# Tahmin zamanı bütünlüğü

Her girdi sürümü için UTC, zamanın hassasiyeti ve zaman kanıtı kaydedilir. Belirsiz gerçek erişim zamanı ayrı sınıftadır. Dosya konteynerinin indirilme zamanı daha önceki bir izdüşüm için yayın kanıtı olarak kullanılmaz.

| Alan | Anlam ve kontrol |
| --- | --- |
| observation_time | Sensör edinimi veya olayın ölçüm zamanı |
| publication_time | Sağlayıcının ilan ettiği ilk yayın veya revizyon zamanı |
| availability_time | Karar sisteminin girdiyi kullanabilir olduğu kanıtlanmış zaman. Sağlayıcı/snapshot kanıtı ve kanıt türü tutulur. |
| ingestion_time | AFET360'ın bu kopyayı aldığı zaman |
| forecast_initialization_time | NWP koşusunun başlangıcı |
| forecast_issue_time | AFET360 araştırma tahmini için kilitli kesim |
| forecast_valid_time | NWP değerinin geçerlilik zamanı veya aralığı |
| model_inference_time | AFET360 modelinin gerçekten çalıştırıldığı zaman |

## As-of özellik üretimi

1. `entity_id, source_id, product_id, variable, valid_time` ile aday satırları seç. Modele göre fiziksel anlamı ve gerekli lead-time aralığını kontrol et.
2. Her revizyonda `availability_time <= forecast_issue_time` zorunlu. Canlı/ileriye dönük koşuda `ingestion_time <= forecast_issue_time` da zorunlu. Tarihsel arşivden daha sonra edinilen eşdeğer koşu ancak sürüm içeriği ve geçmiş yayın kanıtıyla as-of kullanılabilir.
3. Gözlemsel dinamik girdide ölçüm/edinim kesimden sonraya geçmez. Gelecekteki NWP geçerlilik zamanı, ilgili koşu kesimde zaten yayımlandıysa kullanılır.
4. Uygun en yeni koşu ve revizyonu seç. Eşitlikte sağlayıcı revizyon sırası ve checksum ile deterministik bağ kır. Hiç aday yoksa eksiklik bayrağı ve gerekçe üret. Varsayımsal yayın gecikmesi yalnız duyarlılık analizine girer.
5. `join_audit` her grid/issue/ufuk için girdi kimlikleri, seçilen sürüm/zaman ve reddedilen satır sayısını taşır. `KNOWN / DERIVED_BOUND / UNKNOWN` kanıt sınıfı, kaynak ve lineage saklanır.

Sonraki veri sözleşmelerine bitemporal kayıt, immutable input snapshot, aynı valid time için çoklu run ve coverage mask gereksinimi gider. Phase 1B kodu bu çalışma kapsamında açılmaz. [Sözleşme gereksinimleri](../DATA_CONTRACTS.md) · [Point-in-time joins](https://docs.feast.dev/getting-started/concepts/point-in-time-joins)

## Negatif kontroller

Aynı gözlemin daha geç revizyonu, geç yayımlanan NWP koşusu, sonradan oluşturulan uçtan uca mosaic ve test dönemi olay yoğunluğu özellikleri fixture'da reddedilmelidir. Ayrı bir H5 ablation'da retrospektif reanaliz kullanılır. Bu ablation as-of metriğine karıştırılmaz. [Replay](HISTORICAL_REPLAY_PROTOCOL.md)
