# ADR 0009 — Sağlayıcı erişim probu ve veri sınırı

**Durum** Phase 2A incelemesinde.

Mevcut operasyonel provider registry çekirdeği korunur. `0004_provider_readiness` mevcut tabloya iki alan ekler. Sabit ürün açıklamaları runtime sağlık kaydı çoğaltmadan REST kartlarına katılır. Aynı view üzerinden sürümlü ve sınırlı bir özet gösterilir. Eski API projeksiyonu güvenli sütun listesiyle korunur.

HTTPX asenkron transport, kurulu lockfile sürümündedir. Kod tarafından üretilen dört hedef dışında URL kabul edilmez. DNS’te doğrulanan IP’ye TLS, özgün sağlayıcı hostname ile doğrulama yapar. Düşük boyutlu istekler ayrı yerel CLI’dan yürütülür. Çalışma zamanında otomatik gerçek sağlayıcı çağrısı bulunmaz.

Probe sonucu üretim gözlemiyle aynı şemaya yazılmaz. Erişim denetimi ve bilimsel veri kökeni ayrı tutulur. Yeni bir adapter etkinleştirilmeden önce yayın zamanı, lisans, veri kalitesi, kota ve sonuç sürümleme sözleşmeleri tekrar incelenir. [Erişim politikası](../DATA_ACCESS_POLICY.md) · [Sağlayıcı hazır olma](../PROVIDER_READINESS.md)
