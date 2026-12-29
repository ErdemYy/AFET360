# AFET360 — LIVE-1 Güvenlik ve Yetkilendirme Raporu

**Tarih:** 29 Aralık 2026  
**Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`**

---

## 1. HTTP İstemci Güvenliği (LIVE-0R)

- **Zorunlu TLS:** `verify_tls=True` sabit ve devre dışı bırakılamaz (`ValueError`).
- **HTTPS ve SSRF Koruması:** `http://`, gömülü kimlik bilgisi (`user:pass@host`), `localhost`, `.local`, `.internal`, loopback (`127.0.0.1`), özel IP (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`) ve link-local/metadata (`169.254.169.254`) adresleri fail-closed reddedilir (`EndpointSecurityError`).
- **Redirect Sonrası Hedef Doğrulaması:** `follow_redirects=False` ile her yönlendirme adımı (`max_redirects=5`) takip edilmeden önce `allowed_hosts` ve SSRF doğrulamasından geçer.
- **Boyut ve Sıkıştırma Bombası Koruması:** `Content-Length` ön kontrolü, parça bazlı akış bütçe kontrolü, `max_response_bytes`, `max_decompressed_bytes` ve `max_decompression_ratio` koruması (`DecompressionBombError`).

## 2. Veritabanı En Az Yetki (Least-Privilege RBAC)

- **`afet360_app`:** `live.*` üzerinde yalnız `SELECT` (`INSERT/UPDATE/DELETE/TRUNCATE = 0`). Negatif `INSERT` denemesi PostgreSQL tarafından reddedildi (**PASS**).
- **`afet360_live_ingestor` (`afet360_live_worker`):** `NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION`; tüm `live.*` tablolarında `DELETE = 0`, `TRUNCATE = 0`; append-only tablolarda (`observation_revisions`, `acquisition_manifests`, `acquisition_runs`, `quarantine`, `source_registry_revisions`) `UPDATE = 0`. Negatif `DELETE` ve immutability tetikleyici `UPDATE` testleri reddedildi (**PASS**).
- **DB İzolasyon Kilidi:** Pilot ve provisioning komutları adı `afet360_test_` ile başlamayan hiçbir veritabanına bağlanmayı kabul etmez; kullanıcıya ait kalıcı DB'lere sıfır temas.

## 3. Fail-Closed Kaynak ve Gizli Bilgi Yönetimi

- Kimlik bilgisi veya kurumsal izin gerektiren tüm kaynaklar (AFAD, KOERI, MGM, DSİ, GloFAS, GPM IMERG, C3S CDS, NASA SMAP, NASA FIRMS) `ingestion_permitted=False` olarak fail-closed korunur.
- NASA FIRMS `MAP_KEY` ayrı kullanıcı onayı gerektirir; Wildfire Kaggle/Drive arşivine sıfır müdahale.
- Git çalışma ağacına ve belgelere hiçbir sır, anahtar, ham sağlayıcı arşivi veya kişisel veri alınmamıştır.
