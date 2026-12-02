# AFET360 — Bulut Üretim Oturum ve İlerleme Protokolü

## 1. Oturum Bütçesi ve Mantıksal Paket Ayrımı

- **Mantıksal paket (`pkg-04..pkg-31`):** Her VIIRS paketi en fazla `50 GiB` kümülatif gerçek transfer sınırına sahiptir. Sınır aşımında kalan çiftler sessizce atlanmaz; paket `OVERFLOW_REQUIRES_APPROVAL` durumuna geçer.
- **Bulut oturumu (`ProductionSessionConfig`):** Kullanıcının tek bir Colab oturumunda açıkça seçtiği kontrollü yürütme dilimidir:
  - `1_GIB_DIAGNOSTIC` (`1 GiB`)
  - `5_GIB_VALIDATION` (`5 GiB`, ilk genişletilmiş doğrulama için önerilen)
  - `10_GIB_PRODUCTION` (`10 GiB`)
  - `25_GIB_PRODUCTION` (`25 GiB`)
- **Süre sınırı:** Her oturum açık bir `session_max_wall_seconds` (`<= 14.400 sn`) taşır. Colab'ın dinamik çalışma süresi limitleri garanti varsayılmaz; kullanım koşullarını aşan keep-alive mekanizması kullanılmaz.

## 2. Otomatik Devam ve Paket İlerlemesi

- **Varsayılan kapsam:** `SINGLE_PACKAGE` (yalnızca seçili paket).
- **Çoklu paket (`SELECTED_PACKAGES`, `SEQUENTIAL_RANGE`):** Yalnızca kullanıcının açıkça listelediği paketler, oturum bütçesi ve küresel `1.500 GiB` VIIRS sınırı içinde çalışır; sınırsız otomatik edinim yoktur.
- **Kontrollü durma koşulları:** `SESSION_TRANSFER_BUDGET_REACHED`, `SESSION_PAIR_LIMIT_REACHED`, `SESSION_TIME_LIMIT_REACHED`, `GLOBAL_BUDGET_REACHED`, `RAM_BUDGET_EXCEEDED`, `TEMP_DISK_BUDGET_EXCEEDED`, `FAILED_AUTH`, `FAILED_FORBIDDEN`, `USER_STOP_REQUESTED`.
- Oturum tamamlanması (`status`) ile paket tamamlanması (`package_statuses`) ayrı ayrı raporlanır.
