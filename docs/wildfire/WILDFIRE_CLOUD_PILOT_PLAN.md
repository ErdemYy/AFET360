# AFET360 — Kullanıcı Onaylı Küçük Gerçek Bulut Pilot Planı (`NOT_STARTED`)

> [!IMPORTANT]
> Bu görevde **gerçek bulut pilotu başlatılmamıştır (`NOT_STARTED`)** ve `0 B` gerçek bilimsel toplu indirme yapılmıştır. Aşağıdaki plan yalnızca kullanıcı açıkça onay verdiğinde çalıştırılacak ilk gerçek ölçüm pilotunu tanımlar.

## 1. Aday Pilot Kapsamı ve Sert Bütçeler

- **Hedef paket & shard:** `pkg-04` / `pkg-04-s001` (ilk VIIRS sezonluk diliminden **en fazla 3–5 gerçek eşleşmiş granül çifti**).
- **Transfer üst sınırı:** En fazla **`1 GiB`** gerçek transfer.
- **Süre üst sınırı:** En fazla **`15 dakika`** (`900 s`).
- **Çalışma ortamı:** Tek bir ücretsiz bulut runtime (birincil: Google Colab Free; ikincil: Kaggle Notebooks), **CPU-only** (GPU kapalı).
- **Otomatik devam:** Kapalı (`auto_started_next_shard=False`, `auto_started_next_package=False`).

## 2. Pilot Sırasında Ölçülecek Metrikler

1. Gerçek NASA Earthdata HTTPS indirme hızı (`MiB/s`).
2. `EARTHDATA_TOKEN` kimlik doğrulama ve yönlendirme hazırlığı.
3. Granül çifti başına işleme süresi (`s/çift`, `229` primary / `813` sensitivity grid).
4. Tepe işlem belleği (`Peak RAM MiB`).
5. Tepe geçici disk kullanımı (`Temp Disk MiB`) ve her çift sonrası `0 B` geçici kalıntı doğrulaması.
6. Kalıcı işlenmiş çıktı boyutu (`KiB` / `MiB`) ve sıkıştırma oranı.
7. Atomik checkpoint doğruluğu ve simüle kesinti sonrası resume doğrulaması.
8. Export ZIP bundle boyutu ve 11 güvenlik kapısı doğrulaması.
9. Yerel Windows ortamında `inspect-import` + bilimsel parite karşılaştırması.

## 3. Bilimsel Dürüstlük Notu

Bu gerçek pilot ölçülmeden ne Google Colab/Kaggle için kesin hız artışı ne de `1,4 TiB` VIIRS tam edinimi için kesin bitiş süresi garanti edilmez.
