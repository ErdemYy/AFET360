# Yedekleme ve izole geri yükleme

PostgreSQL custom-format arşivi `pg_dump -Fc` ile al. Geliştirme bağlantısı ve yedek dosyası Git dışında kalır. Yazmadan önce disk alanı ve sürüm uyumu, sonra `PGDMP` imzası, SHA-256 ve `pg_restore --list` denetlenir. Sürüm eşleşmesi bu fazda PostgreSQL/pg_dump/pg_restore 17.11 ve PostGIS 3.6.4 ile sınandı.

```powershell
.\scripts\afet360.ps1 verify -Profile Integration
```

Prova, doğrulanmış UUID test DB ismine `pg_restore --single-transaction --exit-on-error --no-owner` uygular. Phase 1C arşivi mevcutsa önce 0002 halinde doğrulanır, ardından aynı geçici DB’de güncel migration head’ine yükseltilir. Ayrı güncel head fixture’ı bilimsel kaynak ve sentetik iş/deneme/worker kaydıyla yedeklenip ikinci izole DB’ye döndürülür. Katalog, migration, PostGIS, trigger, ACL ve deterministik satır kıyası yapılır. Başlangıç ve bitişte geliştirme DB kimliği, revision ve bilimsel/operasyonel kayıtlar karşılaştırılır. Normal canlı heartbeat değişimleri kıyasa dahil edilmez.

DB dump cluster rolleri ve rol parolalarını kapsamaz. Boş cluster’da Compose init scripti uygulama rolünü açar. Migration worker rolünü kısıtlı izinlerle tanımlar, `operations-setup` yerel login’i kurar. Ağ bağlantısız tmpfs konteyneri rol bootstrap ve izinleri ayrı sınar. Prova yalnız oluşturduğu UUID test DB’lerini ve disposable konteyneri temizler. Zaman ölçümü yerel fixture’a aittir. [Yerel komutlar](OPERATIONAL_RUNBOOK.md)
