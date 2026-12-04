# AFET360 · Deprem modülü kullanım kılavuzu

## Yerel başlatma

[Deprem çalışma alanı](http://127.0.0.1:3021/earthquake) açık ve [API sağlık kontrolü](http://127.0.0.1:18087/health/ready) AVAILABLE ise mevcut oturumu kullanın. Aşağıdaki komutları Earthquake çalışma ağacında çalıştırın. `$py` değişkenini bağımlılıkları kilitli Python 3.12 ortamına yönlendirin. Mevcut Docker/PostGIS çalışma zamanı `127.0.0.1:55439` ve `afet360_eq_runtime_pgdata` kullanır.

```powershell
$py = ".\.venv\Scripts\python.exe"
& $py -B scripts/earthquake_runtime.py status
# Yalnız mevcut konteyner durduysa ve kimliği doğrulandıysa
docker start afet360-eq-runtime-postgis
& $py -B scripts/earthquake_runtime.py serve
```

Frontend için ayrı bir terminalde kurulu kilitli bağımlılıklar ile üretim çıktısını başlatın. İlk kurulumda Earthquake dizininde desteklenen Node 24, pnpm 11.25.0, `uv sync --locked` ve `pnpm install --frozen-lockfile` kullanılır. Kayıtlı üretim çıktısı aynı checkout’a aitse build adımı tekrarlanmayabilir.

```powershell
$env:AFET360_EARTHQUAKE_API_URL = "http://127.0.0.1:18087"
$env:AFET360_WEB_API_BASE_URL = "http://127.0.0.1:18087"
$env:AFET360_EARTHQUAKE_LOCAL_RESEARCH = "1"
pnpm --filter @afet360/web build
pnpm --filter @afet360/web exec next start --hostname 127.0.0.1 --port 3021
```

## Araştırma ekranlarını kullanma

1. **Genel Bakış.** Katalog kesitini seçin. Kaynak kapsamını, bilimsel kısıtları, AOI ve kullanılabilir analizleri okuyun. Bilimsel Yetenekler, yöntem ve servis kapsamını gösterir.
2. **Atlas.** Tarih, büyüklük, derinlik, sağlayıcı veya görüş alanı filtresi uygulayın. Tam toplam ile yüklü/çizilen sayıyı ayrı okuyun. Olay veya fay denetçisini açın. Tam histogram ve yüklü kayıt oynatması farklı kapsamdadır. Yoğunluk veya yerel MVT katmanını seçin. Muğla sınırında doğrulanmış 3B DSM’yi açabilirsiniz.
3. **Sismisite.** Katalog çalışmasını, büyüklük ölçeğini, Mc yöntemini ve eş kapsamlı b kestirimlerini karşılaştırın. Uygunsa grafiğin klavye kaydırıcısını veya veri tablosunu kullanın.
4. **Kümelendirme.** Bir bilimsel çalışma seçin. Tam ve yaklaşık HDBSCAN etiketiyle üye/gürültü kapsamını okuyun. Fay yakınlığı null modelleri ayrı yorumlanır.
5. **Artçı Deprem.** Kohort seçip üyelik geometrisini, gözlenen seri ve kayıtlı eğitim uyumunu karşılaştırın. Holdout’u retrospektif bölümden, STAI ve ortak NHPP bandını kendi açıklamalarıyla okuyun.
6. **Yer Hareketi.** ESHM20 ürün matrisinde PGA, SA[0.20s] veya SA[1.00s] seçin. Eğri konumu, doğal düğüm ve kantili kontrol edin. Varsa rasterı açıp tıklayarak veya enlem/boylam girerek örnek alın. NoData hücresi şeffaf ve değer `null` olarak gelir. GMM senaryoları ayrı bölümdedir.
7. **Bilimsel Kaynak Merkezi.** Atıf, lisans, kaynak kapısı, sağlayıcı ve doğrulanmış ürün kökenini okuyun. Kısıtlı ISC kaydını dışarı aktarmayın.

Başlıkta açık/koyu tema ve TR/EN değiştirilebilir. Tercihler Ana Harita ile ortaktır. Dar ekranlarda araştırma menüsü açılır. Klavye ve tablo erişimi doğrulanan yüzeyleri kullanın. Harita erişimi kısmi kalır.

## Yedek ve tutarlılık

```powershell
& $py -B scripts/earthquake_runtime.py verify-persistence
& $py -B scripts/earthquake_runtime.py backup --output .local/eq-runtime-backup.dump
```

Yedek ve içeriğin SHA-256 kaydı `.local` altında kalır. Restore gerektiğinde mevcut üretim volume’u yerine kullanıcı tarafından yetkilendirilmiş ayrı veritabanı kullanın. Kurtarma koşullarını ve artefakt kimliğini [kalıcılık protokolünden](EARTHQUAKE_RUNTIME_PERSISTENCE_PROTOCOL.md) doğrulayın. Modül tarihsel yerel araştırma içindir. [Nihai kısıtlar](EARTHQUAKE_FINAL_LIMITATIONS_REGISTER.md)
