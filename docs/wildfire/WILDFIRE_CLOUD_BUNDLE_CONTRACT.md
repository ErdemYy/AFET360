# AFET360 — Bulut Çıktı Paketi (Export Bundle) Sözleşmesi ve Güvenlik Kapıları

## 1. Standart ZIP Bundle İçeriği (`wf-4a-cloud-bundle.v1`)

Bulut ortamından yerel bilgisayara aktarılacak ZIP paketi deterministik ve sürüm-kilitlidir:

- `bundle_manifest.json` (`CloudBundleManifest`, `negative_label_generation_blocked=True`, `contains_raw_hdf5_or_netcdf=False`)
- `package_identity.json`
- `shard_identity.json`
- `processed_coverage/` (veya `processed_meteorology/`, `processed_vegetation/`)
- `source_manifest/` (girdi/çıktı SHA-256 ve `source_revision` kayıtları)
- `checkpoint_delta.json`
- `checksums.sha256`
- `redacted_run_log.json` (token/gizli bilgi temizlenmiş çalışma günlüğü)

**Yasak içerikler:** Ham VIIRS HDF5 (`.h5`, `.hdf5`), NetCDF (`.nc`, `.nc4`), GRIB2, `.env`, gizli anahtar, `pickle` ve çalıştırılabilir dosyalar varsayılan bundle içeriğine **kesinlikle alınmaz**.

## 2. 11 Güvenlik ve Bütünlük Kontrolü (`validate_and_inspect_bundle_zip`)

Yerel arşive herhangi bir import yapılmadan önce her ZIP paketi şu 11 tehdide karşı fail-closed (`BundleSecurityError`) denetlenir:

1. **ZIP Path Traversal:** `..`, mutlak yol (`/..`), Windows sürücü harfi (`:`) ve ters eğik çizgi (`\`) reddedilir.
2. **Symlink Escape:** POSIX `S_IFLNK` bitine sahip üyeler reddedilir.
3. **Zip Bomb:** Üye sayısı (`> 500`), sıkıştırma oranı (`> 100x`) ve toplam açılmış boyut (`> 100 MiB`) sınırları zorlanır.
4. **Beklenmeyen / Yasak Uzantı:** Yalnızca `.json`, `.sha256`, `.csv`, `.parquet` uzantılarına izin verilir.
5. **Tekrarlı Arşiv Üyesi:** Aynı dosya adının arşivde iki kez geçmesi reddedilir.
6. **Geçersiz / Eksik Manifest:** `bundle_manifest.json` ve `checksums.sha256` zorunludur ve sıkı Pydantic şemasından geçmelidir.
7. **SHA-256 Uyuşmazlığı:** Hem `bundle_manifest.json` hem `checksums.sha256` içindeki tüm özetler birebir doğrulanır.
8. **Aşırı Büyük Paket:** Paket dosyası üst sınırı (`100 MiB`) aşarsa reddedilir.
9. **Bilinmeyen Paket Kimliği:** `package_id` değeri `pkg-01..pkg-31` dışında olamaz.
10. **Eksik / Beklenmeyen `source_revision`:** Boş veya izinli liste dışı revizyon reddedilir.
11. **Gizli Bilgi / Credential Sızıntısı:** Dosya adında `.env`/`secret`/`token` geçen veya içeriğinde Bearer/PAT/Earthdata/CDS desenleri barındıran üyeler reddedilir.
