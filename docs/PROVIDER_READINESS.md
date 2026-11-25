# Sağlayıcı hazır olma denetimi

`GET /api/v1/operations/providers/readiness` 19 belge kaynak kartını, `GET /api/v1/operations/providers/readiness/{source_id}` bir kartı döndürür. Phase 1C `GET /api/v1/operations/providers` yedi satırlık sözleşmesini korur. Belgeler ve ürün koşulları kod içindeki sabit katalog açıklamalarıdır. Mevcut operasyonel registry yalnız yürütülebilir prob hedeflerinin son kanıtını taşır. [API sözleşmesi](API_CONTRACTS.md)

Durumlar ayrı değerlendirilir. Dokümantasyon, lisans, gerçek adapter, credential, API erişimi, toplama ve bilimsel uygunluk birbiri yerine kullanılamaz. Başarılı erişim 30 gün sonra STALE olur. `last_access_at` gerçek denemenin UTC zamanıdır. `last_access_success_at` son başarılı denemenin UTC zamanını ayrı korur. Erişim `ACCESS_VERIFIED` olsa da bilimsel kullanım `NOT_ASSESSED`. Toplama varsayılan olarak `DISABLED`.

```powershell
.\.venv\Scripts\python.exe -B -m scripts.provider_probe open_meteo
.\.venv\Scripts\python.exe -B -m scripts.provider_probe usgs
.\.venv\Scripts\python.exe -B -m scripts.provider_probe afad
.\.venv\Scripts\python.exe -B -m scripts.provider_probe nasa_firms
```

Her komut en fazla bir gerçek istek yapar. `--record` ile mevcut worker erişimi, sadece operasyonel özet metadata’yı yazmakta kullanılır. FIRMS anahtarı yoksa `AUTH_REQUIRED` ve sıfır istek. İstemci HTTP sonucu başarısız olsa da başarılı çalıştırma sonucunun JSON kodu sıfır olabilir. Erişim için JSON `state` alanı okunur. Kurulum ve kayıt hataları nonzero döner. [Erişim politikası](DATA_ACCESS_POLICY.md)

## Kullanıcı işlemleri

1. **FIRMS / Phase 2C.** NASA’nın MAP_KEY sayfasında kendi e-posta adresinle ücretsiz anahtarı iste. Anahtar geldiğinde yerel ve Git dışında kalan `.env` dosyasında `AFET360_NASA_FIRMS_MAP_KEY` değerini doldur. Anahtarı sohbet, issue, commit veya komut satırı argümanına ekleme. Yeni config’in API’de boolean olarak görünmesi için API’yi proje komutuyla yeniden başlat. [NASA MAP_KEY](https://firms.modaps.eosdis.nasa.gov/api/map_key/)
2. **Open-Meteo / Phase 2B.** Akademik pilotun ticari olmayan ücretsiz hizmet koşulunu ve veri atfını teyit et. Kontrollü Forecast pilotu ücretsiz ticari olmayan ürünle tamamlandı. Altı birincil değişken için çalışma sonucu meteoroloji API'sinden okunur. [Koşullar](https://open-meteo.com/en/terms)
3. **CDS, CDSE ve Earthdata.** İlgili ürün Phase 2E veya sonraki bilimsel fazda seçildiğinde hesap ve ürün koşulları değerlendirilecek. Şimdi hesap gerekmiyor.
4. **AFAD ve Muğla sınırı.** Bu ortamda güncel AFAD endpoint’inde güvenli TLS çalıştı. Sistem sertifika değişikliği gerekmedi. Açık veri lisansı/yeniden dağıtım hakkı ve seçilecek il sınırının yazılı kullanım koşulu ilgili fazda ayrı onay gerektiriyor. [Kaynak envanteri](DATA_SOURCES.md)

`open_meteo` operasyonel kaydı adaptör sürümü `2B.1` ve varsayılan `DISABLED` toplama durumu taşır. Önceki erişim probu ile başarılı meteorolojik edinim ayrı kayıtlardır. `GET /api/v1/weather/status` ikisini ayrı alanlarda gösterir. [Entegrasyon](OPEN_METEO_INTEGRATION.md)

`nasa_firms` operasyonel kaydı adaptör sürümü `2C.1`, `IMPLEMENTED` adaptör durumu ve varsayılan `DISABLED` toplama durumu taşır. Canlı Data Availability probu `data_id,min_date,max_date` şemasıyla `ACCESS_VERIFIED` doğrulandı. `GET /api/v1/wildfire/observations/status` erişim probu ile son uydu edinimini ayrı gösterir. [NASA FIRMS entegrasyonu](NASA_FIRMS_INTEGRATION.md)

USGS katalog adaptörü geliştirme ortamında tek seferlik pilot için `IMPLEMENTED` ve otomatik toplama `DISABLED`. AFAD erişim probu ayrı izlenir. Deprem kaynak kartı hukuki sınır ve pilot API durumunu döndürür. [Katalog](EARTHQUAKE_CATALOG_INTEGRATION.md)
