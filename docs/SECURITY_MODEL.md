# Güvenlik modeli

## Güven sınırları

Tarayıcı, API, PostgreSQL, işçi, yerel/obje depolama ve dış sağlayıcı arasında ayrı güven sınırları vardır. API girdisi, harici veri ve import dosyası güvenilmez sayılır. Phase 1 yerel loopback ve geliştirme kimliğiyle açılır. Harici veya çok kullanıcılı erişim için OIDC, uygun rol denetimi ve audit gerekir.

| Kontrol | Tasarım |
| --- | --- |
| Kimlik ve erişim | OIDC Authorization Code + PKCE, issuer/audience/exp denetimi, tarayıcı oturumunda HttpOnly, Secure ve uygun SameSite. Viewer, Researcher ve Operator rollerinde varsayılan ret. Kaydedilen bölge/dosya erişiminde nesne sahibi denetimi. |
| Sırlar | Environment veya harici secret store, .env.example boş alanlar. Sağlayıcı anahtarları API/işçi sınırında. Anahtarları URL, hata, log, artifact ve frontend bundle'da maskele. |
| Harici ağ | Sağlayıcı host/port allowlist. Yönlendirmeyi yeniden doğrula. Private/link-local hedef ve istenmeyen port reddi. TLS doğrulaması zorunlu. API kullanıcı URL'sinden indirme başlatmaz. |
| Zaman ve kota | Varsayılan bağlanma 5 sn, yanıt 20 sn, en çok 3 toplam deneme, exponential backoff + jitter. 429 Retry-After ve sağlayıcı kotası, 4xx auth/schema hatası için tekrar yok. Sağlayıcı bazında concurrency ve breaker. |
| Dosya ve veri | İsme ve Content-Length'e güvenme. Stream limit, tür/hash doğrulama, archive genişleme sınırı ve path traversal koruması. Genel metadata 1 MiB, FIRMS pilot 10 MB, raster/provider için iş profili. Şema, geometri, CRS ve birimler doğrulanır. |
| Uygulama | Parametreli SQL, bbox/zaman/geometry sınırı, origin/CORS kısıtı, CSRF koruması, sorgu bütçesi ve kullanıcı bazlı rate limit. İmzalı artifact URL'si süreli ve yetkiye bağlı. |
| Audit | Erişim/rol, kaynak yapılandırma, veri yayını, model onayı, rapor, bildirim ve silme olayı. UTC, aktör kimliği, nesne, eylem, sonuç, request ID. Salt eklemeli, yetkili ve saklama süreli. |
| Bağımlılık | Lockfile, paket kaynağı ve lisans kontrolü, CI'da dependency/secret/image taraması, yüksek risk için giderim ve kullanıcı onaylı istisna. |

İşçiler sağlayıcı başına asgari yetki kullanır. Kullanıcı bilgisi paylaşılmaz. DB servisleri uygulama ağıyla sınırlandırılır. Lokal kayıtlar yapılandırılmış UTC log ve correlation ID taşır. Phase 13, yedekten geri dönüşü ve anomali izlemesini prova eder. OpenTelemetry, API/işçi gözlemi loglarla çözülemediğinde eklenir. [Yönetişim](DATA_GOVERNANCE.md) · [Test](TEST_STRATEGY.md)
