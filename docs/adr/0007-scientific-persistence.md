# ADR 0007 — Bilimsel persistence ve Muğla grid'i

24 Kasım 2026. Phase 1B ile uygulandı, kullanıcı incelemesi bekleniyor.

PostgreSQL/PostGIS ve aynı uygulama sınırında tipli SQLAlchemy/GeoAlchemy2 kullanılır. Alembic yalnız `science` şeması üzerinde denetlenen DDL yürütür. Uygulama filtreleri parametrelidir. Schema runtime oluşturulmaz. Repository caller-owned transaction'da flush yapar ve rollback kararı çağırana aittir.

Sürüm ve değerlendirme zinciri kayıt değişikliği yerine yeni satırla büyür. Küçük lineage manifestleri başlangıç yazımında sabitlenen UUID dizileri ve veritabanı kontrolüyle saklanır. Eklemeli link tablosunda daha sonra yeni girdi eklenebileceği için bu yaklaşım seçildi. Görünüm üyeleri sorgulanabilir kılar. Büyük dosyalar checksum ve lisanslı referansla ilişkilendirilir. Üretim varlığı ancak ayrı doğrulama ile kabul edilebilir.

Muğla nominal kareleri metre tabanlı EPSG:32635'te hesaplanır. 4326 ve GeoJSON ortak kayıt/iletim biçimidir. UTM yerel uzaklık ve boyut hesapları için uygun, gerçek Muğla sınırı ve extent veri entegrasyonunda doğrulanır. Türkiye geneli için ayrı grid ve projeksiyon kararı gerekir. 10 km ve 5 km bağımsız çözünürlük kimlikleridir.

PostgreSQL olay zamanı, availability, veri kökeni ve outcome desteğini korur. Kalibrasyon ve sensör gözlem kapsaması bilimsel protokolle ayrıca doğrulanır. [Şema](../DATABASE_SCHEMA.md) · [Zaman](../TEMPORAL_SEMANTICS.md) · [Coğrafi sözleşmeler](../GEOSPATIAL_CONVENTIONS.md) · [PostgreSQL kilitleri](https://www.postgresql.org/docs/17/explicit-locking.html)
