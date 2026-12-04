# AFET360 — ESHM20 Kaynak Erişimi ve TLS Güvenlik Denetimi (EQ-BE3)

- **Tarih:** 4 Aralık 2026 · **Faz:** EQ-BE3
- **Güvenlik İlkesi:** `verify=False`, `curl -k`, HTTP fallback ve doğrulanmamış ayna kesinlikle yasaktır.

## 1. `hazard.efehr.org` `BLOCKED_TLS_CHAIN` Kök Neden Kanıtı

Canlı kriptografik inceleme (`OpenSSL 3.5.9`, `certifi`, Windows Schannel `X509Chain` ve `curl.exe -vI` — sıfır TLS gevşetmesi):

| Katman | Sonuç | Kanıt |
| --- | --- | --- |
| Yaprak Sertifika | Geçerli | `CN=efehr.org`, `Issuer=CN=YE2, O=Let's Encrypt, C=US`, `NotBefore=2026-11-09`, `NotAfter=2027-02-07`, Thumbprint `D2D9077FF8F08C8C9EA77C8CD35812F868F22DE6` |
| Sunucu TLS Zinciri (`129.132.116.17`, OpenCms/17.0) | **EKSİK ARA SERTİFİKA** | Sunucu ara sertifika `CN=YE2` (`AIA=http://ye2.i.lencr.org/`) göndermemektedir. |
| Python OpenSSL / `certifi` | **`BLOCKED_TLS_CHAIN`** | `SSLCertVerificationError: unable to get local issuer certificate` (OpenSSL AIA chasing yapmaz). |
| Windows Schannel (`X509Chain.Build`) | `True` (4 öğeli zincir) | `CN=efehr.org -> CN=YE2 -> CN=Root YE -> ISRG Root X2 (2040-09-17)` AIA üzerinden doğrulanır. |

**Karar:** `hazard.efehr.org` Python strict TLS altında `BLOCKED_TLS_CHAIN` olarak raporlanmaya devam eder; güvenlik gevşetilmez.

## 2. Resmî Alternatif Kanal: Birleşik ETH Zürich / EFEHR REST Servisi

- **Resmî Uç Nokta:** `https://efehr-services.ethz.ch/hazard/api/v1` (OpenAPI: `/hazard/api/openapi.json`, sürüm `1.0.0`)
- **Strict TLS Durumu:** **`VERIFIED_STRICT_TLS`** — `TLSv1.3`, `CN=efehr-services.ethz.ch`, `Issuer=CN=YE1, O=Let's Encrypt, C=US`, `NotAfter=2027-02-24`; tam sertifika zinciri gönderdiği için hem sistem OpenSSL hem `certifi` ile sıfır gevşetme olmadan geçer.
- **Diğer Doğrulanmış Resmî Kaynaklar (Strict TLS PASS):**
  - DataCite API (`https://api.datacite.org/dois/10.12686/eshm20-main-datasets` ve `10.12686/eshm20-output`)
  - ETH Zürich GitLab (`https://gitlab.seismo.ethz.ch/efehr/eshm20`, `TLSv1.3`, `CN=YE2` tam zincir)

## 3. Uygulanan Erişim ve Aktarım Korumaları (`eshm20.py`)

- Host allowlist (`efehr-services.ethz.ch`, `api.datacite.org`, `gitlab.seismo.ethz.ch`), yalnızca `HTTPS:443`.
- Resmî allowlist dışı yönlendirmeler, eksik lisans metadata'sı, `Content-Length` uyuşmazlığı (kısmi aktarım), SHA-256 uyuşmazlığı ve `1 GiB` toplam aktarım tavanı fail-closed reddedilir.
- Gerçekleşen aktarım: **`1.625.824` bayt (~1,55 MiB)** / `1.073.741.824` bayt (`1 GiB`), `40` başarılı istek, `11` başarısız (ETH Zürich `SA[1.00s]` `/v1/maps/area` sunucu zaman aşımı/HTTP 500), `0` kısmi aktarım baytı.
