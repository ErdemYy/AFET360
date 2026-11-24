# ADR 0006 — Phase 1A yerel çalıştırma modeli

**Durum** Phase 1A kullanıcı incelemesinde.

Docker Compose yalnız PostgreSQL/PostGIS çalıştırır. FastAPI ve Next.js, 15,25 GiB RAM'li Windows makinede mevcut uv/Python ve Node/pnpm araçlarıyla host üzerinde loopback dinler. Ayrı Docker build zincirleri gerektirmeden gerçek entegrasyon ve kesinti doğrulamasına izin verir. Container ağı AFET360'a özel bridge ve veritabanının yayınlanan tek portu 127.0.0.1 üzerindedir. Windows Docker Desktop iç ağ denemesinde host bağlantısı zaman aşımına uğradığından özel bridge kullanıldı.

PostGIS 17-3.6, Linux amd64 manifest digest'i ile sabitlendi. Geliştirme rolüyle DB sahibi ayrı. Compose salt okunur secret dosyası kullanır ve app rolü public şemada nesne oluşturamaz. Yerel yapılandırma localhost ve geliştirme/test ile sınırlı. Production ortamı reddedilir. PostGIS bir uygulama tablosu şeması gerektirmeden başlatılır.

Readiness zaman sınırlı PostgreSQL ve uzantı çağrısını ayırır. Next.js tarayıcıya yalnız aynı-origin durum yolunu sunar. Server route, backend'e özel sunucu ortam değişkeni, doğrulanmış payload ve kapalı redirect ile gider. CORS doğrudan istemciler için açık loopback origin listesiyle sınırlıdır. API ve tarayıcı katmanlarında hata mesajları iç bağlantı ayrıntılarını taşımaz.

MapLibre, sağlayıcılar, afet veri sözleşmeleri, migration ve worker kapsamı ilgili sonraki fazlarda. [PostGIS image](https://github.com/postgis/docker-postgis) · [Compose secret](https://docs.docker.com/compose/how-tos/use-secrets/) · [FastAPI mimarisi](../SYSTEM_ARCHITECTURE.md)
