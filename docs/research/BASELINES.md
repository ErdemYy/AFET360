# Baseline modelleri

| Baseline | Girdi ve çıktı | Karşılaştırma kuralı |
| --- | --- | --- |
| Eğitim prevalansı | Eğitimde bölge/mevsim frekansı, küçük örnekte genel frekansa dönüş | Test prevalansı girdiye girmez |
| Canadian FWI | Yerel öğlen sıcaklık, nem, rüzgâr ve önceki 24 saat yağış, başlangıç durumları | Sürümlü hesap ve durum ısınması. FWI endeksi, olasılık metrikleri için validasyonda ayrı eşleme |
| EFFIS FWI | Düzenli yayınlanan dış karşılaştırma katmanı | As-of arşiv, NWP sürümü ve çözünürlük örtüşmesi şart |
| Logistic Regression | Ağırlıklı, düzenlileştirilmiş meteoroloji ve opsiyonel coğrafya | Ölçekleme ve kalibrasyon eğitim/validasyon sınırları içinde |

Rüzgâr, nem ve yağış birimleri ile yerel öğlen hesabı önceden sabitlenir. Durum başlatılamazsa ilgili gün FWI karşılaştırması dışında kalır. [EFFIS FWI](https://forest-fire.emergency.copernicus.eu/about-effis/technical-background/fire-danger-forecast)
