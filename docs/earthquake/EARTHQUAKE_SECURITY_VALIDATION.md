# AFET360 — Deprem Güvenlik, Yetkilendirme ve Yedekleme/Geri Yükleme Doğrulama Raporu (EQ-7)

- **Canlı güvenlik test sonucu:** `security_all_passed = true` (`100% PASS`)
- **Salt-okunur DB rolü engelleme testi:** `readonly_role_write_blocked = true` (`PASS`)
- **İzole `pg_dump`/`pg_restore` bütünlüğü:** `backup_restore_counts_match = true` (`18/18` tablo birebir eşit)

## 1. En Az Yetki (Least-Privilege) Veritabanı Rol Doğrulaması

- API süreci yalnızca `afet360_app` rolü ile bağlanır (`NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS NOINHERIT`).
- `0003_operational.sql` geçişi ayrıca `afet360_ops_worker` rolünün yetkisiz (`NOINHERIT`) olduğunu DDL düzeyinde zorunlu kılar.
- Canlı doğrulamada `afet360_app` bağlantısı ile `DELETE FROM science.earthquake_sequences` çalıştırılmış ve PostgreSQL yetki denetimi tarafından reddedilmiştir (`readonly_role_write_blocked = true`).

## 2. Girdi Doğrulama, SQL Enjeksiyon ve Hata Sızıntısı Testleri

| Test Senaryosu | Beklenen HTTP | Gerçek Sonuç | Sızıntı Kontrolü (`Traceback`, şifre, `postgresql://`) |
| --- | --- | --- | --- |
| Geçersiz UUID (`/clustering/clusters/not-a-uuid/members`) | `422` | `422` | Sızıntı yok (`PASS`) |
| Aşırı sayfalama (`limit=99999`) | `422` | `422` | Sızıntı yok (`PASS`) |
| Negatif ofset (`offset=-5`) | `422` | `422` | Sızıntı yok (`PASS`) |
| Aşırı GeoJSON limiti (`/faults/geojson?limit=9999`) | `422` | `422` | Sızıntı yok (`PASS`) |
| SQL enjeksiyon parametresi (`snapshot_label=' OR 1=1 --`) | `200`/`404`/`422` (asla `500`) | Güvenli parametreli yanıt | Sızıntı yok (`PASS`) |
| Bilinmeyen uç nokta (`/api/v1/earthquakes/does-not-exist-eq7`) | `404` | `404` | Sızıntı yok (`PASS`) |
| `GET` isteğinde beklenmeyen gövde | `413` | Middleware korumalı (`413`) | Sızıntı yok (`PASS`) |
| Güvenilmeyen `Host` başlığı | `400` | `TrustedHostMiddleware` (`400`) | Sızıntı yok (`PASS`) |

## 3. İzole Yedekleme ve Geri Yükleme (`pg_dump` / `pg_restore`)

- `afet360_eq7` veritabanı özel format (`pg_dump -Fc`) ile konteyner içinde geçici olarak yedeklenmiş, yeni `afet360_eq7_restored` veritabanında PostGIS etkinleştirilerek `pg_restore` ile geri yüklenmiştir.
- Geri yüklenen veritabanında `afet360_app` ile tüm 18 deprem tablosu sayılmış ve kaynak veritabanıyla **18/18 birebir eşleşme** doğrulanmıştır.
- Doğrulama bitiminde geçici konteyner (`afet360-eq7-postgis`) ve yedek dosyası tamamen temizlenmiştir; Git'e herhangi bir dump veya sır alınmamıştır.
