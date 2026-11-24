# Provider adapter sözleşmesi

Adapter kayıt kimliği, sağlayıcı türü, adapter sürümü, veri kategorileri, şemalar, yapılandırma doğrulaması, timeout, rate-limit politikası, Retry-After ve sağlık kontrolü sözleşmesini tanımlar. Sırların varlığı gerektiğinde boolean metadata olarak değerlendirilebilir. Kimlik bilgileri provider satırı, iş payload'ı ve loglara girmez.

Metadata kaynak kimliği, adapter ve şema sürümü, gözlem ile yayın zamanı, geçerlilik penceresi, veri kökeni, kalite, lisans ve belirsizlik taşır. Bu operasyonel sözleşme ileride kaynak adapter'ıyla bilimsel sınır arasındaki geçişi sağlar. Bilimsel gözlem veya dataset'e yazım ilgili Pydantic sözleşmelerinden ve repository'den geçmeye devam eder. [Bilimsel sözleşmeler](DATA_CONTRACTS.md) · [Zaman semantiği](TEMPORAL_SEMANTICS.md)

NASA FIRMS, Open-Meteo, AFAD, USGS, Copernicus EFFIS ve Copernicus GloFAS kayıtları NOT_IMPLEMENTED. Canlı sağlayıcı isteği ve zamanlaması kapalı. Sentetik adapter yalnız geliştirme/test ortamında açık opt-in ile çalışır. Başarı, geçici ve kalıcı hata, timeout, rate-limit ve bekleme senaryolarını üretir. İptal, tekrar ve recovery kuyruğun kendi yaşam döngüsüyle sınanır. Çıktı SYNTHETIC olarak sadece operasyonel sonuçta tutulur. [Çalıştırma](OPERATIONAL_RUNBOOK.md)

## Phase 2A probe profilleri

Dört sabit prob hedefi ortak HTTPS transport ve doğrulayıcılarla çalışır. Yedi önceki operasyonel registry satırı ve sentetik akış korunur. Gerçek adapter çalıştırma, scheduled collection, bilimsel normalizasyon ve raw arşivi ayrı fazda başlar. [Readiness ve CLI](PROVIDER_READINESS.md)
