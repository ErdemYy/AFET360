# AFET360 — EQ-BE3 Fizibilite ve Kapsam Önerisi

- **Durum:** **`NOT_STARTED`** (Kullanıcı açık başlangıç onayı olmadan başlatılmaz)
- **Ön Koşul:** EQ-BE2 kabulü (`REVIEW_REQUIRED` → kullanıcı incelemesi)

## 1. Önerilen EQ-BE3 Kapsamı (Sayısal ESHM20 Sismik Tehlike Edinimi)

1. **EFEHR TLS Zinciri ve Lisans Kapısı Çözümü:** `hazard.efehr.org` üzerindeki TLS sertifika zinciri engelinin güvenli biçimde (TLS doğrulamasını kapatmadan!) çözülmesi veya resmi EFEHR GitLab / Zenodo / DataCite (`10.12686/eshm20-main-datasets`, `CC-BY-4.0`) erişiminden doğrulanmış sayısal ESHM20 ürünlerinin edinimi.
2. **Sayısal Tehlike Eğrileri ve Referans Kaya Rasterları:** `PGA`, `SA(0.2s)`, `SA(1.0s)` için `475` ve `2475` yıl dönüş periyotları, `Vs30 = 800 m/s` referans kaya koşulu, Ege/Muğla AOI kırpımı ve SHA-256 doğrulamalı kalıcılık.
3. **Bilimsel Sınırlar:** Mahalle/bina riski üretilmez; `official_warning=false`, `as_of_eligible=false` korunur.
