# Veri erişim politikası

Phase 2A sabit hedefli HTTPS probları için HTTPX 0.28.1 kullanır. Bu sürüm zaten kilitli test bağımlılığıydı. API paketi aynı sürümü çalışma zamanı bağımlılığı olarak bildirir. Lockfile paket sürümleri değişmedi.

Yalnız kodda tanımlı sağlayıcı kimliği, HTTPS 443, tam resmi host, belirli path ve sabit sorgu parametreleri kabul edilir. Açık proxy ve HTTP redirect yok. DNS cevaplarının tamamı genel adres olmalıdır. İstemci doğrulanan IP’ye bağlanırken orijinal alan adını HTTP Host ve TLS SNI/sertifika doğrulamasında kullanır. TLS kökü işletim sisteminin güvenilen OpenSSL/Python varsayılanlarıdır. HTTPX ortam proxy’lerini kullanmaz. Localhost, özel ağ, link-local, multicast ve metadata adreslerine çıkış reddedilir. Harici çağrı API üzerinden tetiklenemez.

| Sınır | Davranış |
| --- | --- |
| Süre | Bağlantı 4 sn, okuma 5 sn, genel bütçe kütüphanede 15 sn. Manuel CLI 12 sn ve tek deneme. |
| Retry | En fazla üç deneme, exponential backoff ve jitter, kalan bütçe kontrolü. TLS, 401, 403, yönlendirme ve şema hatasında tekrar yapılmaz. |
| Rate limit | İstemci ömründe sağlayıcı başına seri çağrı ve min. aralık. AFAD için 10 sn. 429 üzerinde geçerli Retry-After veya backoff. Bütçeyi aşan beklemede sonraki deneme yapılmaz. |
| Gövde | Kimlik kodlaması, allowlist Content-Type ve en fazla 16 KiB. Boyut streaming sırasında da denetlenir. |
| Log | Sağlayıcı, correlation ID, deneme sayısı ve sınıflı durum. URL, query, kimlik/header, upstream hata metni, response ve sertifika yolu loglanmaz. |
| İptal | Async iptal dış istek beklemesini sonlandırır. OS DNS çözümleyicisi kendi sistem süresiyle tamamlanabilir. İptal veri erişimi veya bilimsel kayıt olarak yazılmaz. |

429 küresel kota bilgisi vermez. Bu fazda sürekli scheduler görevi yoktur. Birden çok süreçte ortak sağlayıcı kotası, ileride üretim toplamasından önce ayrıca tasarlanır. Bağlantı veya şema hatası veri yokluğu ya da negatif gözlem anlamı taşımaz.

Geçerli probdan sadece sonuç türü, UTC kontrol zamanı, correlation ID, HTTP kodu, bayt sayısı, format, doğrulanmış kayıt sayısı ve SHA-256 özeti saklanabilir. Son hata sonucu sınıflıdır ve ham içeriği yoktur. Kaynak yayın zamanı ve model valid time prob zamanından türetilmez. Bilimsel gözlem, eğitim, grid ve kaynak revizyonu kaydı Phase 2A probundan üretilmez. [Provenance](DATA_GOVERNANCE.md) · [Zaman semantiği](TEMPORAL_SEMANTICS.md)

Credential yönetimi çevre değişkenleriyle yapılır. `.env.example` değerleri boştur. Başlıca değişkenler `AFET360_NASA_FIRMS_MAP_KEY`, `AFET360_NASA_EARTHDATA_TOKEN`, `AFET360_COPERNICUS_CDS_TOKEN`, `AFET360_COPERNICUS_CDSE_CLIENT_ID`, `AFET360_COPERNICUS_CDSE_CLIENT_SECRET` ve `AFET360_OPEN_METEO_API_KEY`. Önceki ön eksiz adlar geçiş dönemi için okunabilir, yeni adlar tercih edilir. Gerçek değerler yerel yok sayılan `.env` veya işlem ortamında kalır. [Provider hazır olma](PROVIDER_READINESS.md)

## Phase 2D ve 2E sınırı

USGS pilotu tek NEIC sorgusu ve 64 KiB ile sınırlıdır. AFAD yalnız TLS metadata probu sağlar. Tarihsel planlar bir çağrı ve kayıtlı ürün/tarih/konum, 16 KiB meteoroloji veya 2 MiB FIRMS gövde sınırı taşır. Arşiv için iki tam Open-Meteo host/path çifti izinlidir. Salt okunur URL'ler dış sağlayıcıya istek yapmaz. [Bütçe](HISTORICAL_DATA_ACQUISITION.md)
