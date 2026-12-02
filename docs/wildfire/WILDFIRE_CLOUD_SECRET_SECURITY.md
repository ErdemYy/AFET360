# AFET360 — Bulut Ortamında Gizli Bilgi (Secret) Güvenliği

## 1. Desteklenen Güvenli Enjeksiyon Kanalları (`resolve_cloud_secrets`)

`apps/api/afet360_api/wildfire/cloud_security.py` aşağıdaki sırayla güvenli secret okuma sağlar:

1. **Ortam Değişkenleri (`ENV_VAR`):** `EARTHDATA_TOKEN`, `CDSAPI_KEY`, `FIRMS_MAP_KEY`.
2. **Kullanıcı Yerel Gizli Dosyası (`USER_SECRET_FILE`):** Yalnızca çalışma anında okunan harici JSON veya `KEY=VALUE` dosyası (`.env` kopyalanmaz).
3. **Google Colab Secrets (`COLAB_SECRETS`):** `google.colab.userdata.get(...)`.
4. **Kaggle Secrets (`KAGGLE_SECRETS`):** `kaggle_secrets.UserSecretsClient().get_secret(...)`.

## 2. Kesin Yasaklar ve Korumalar

- Token değerleri **asla** notebook hücresine düz metin olarak yazılmaz, `print()` edilmez, çalışma günlüğüne basılmaz veya GitHub'a gönderilmez.
- Ana çalışma ağacındaki `.env` dosyası buluta veya yeni worktree'ye kopyalanmaz.
- Private GitHub deposuna erişim için notebook içine GitHub PAT **hardcode edilmez**; tercih edilen yöntem gizli anahtar içermeyen sürüm-kilitli kaynak kod arşivi (source bundle) veya salt-okunur fine-grained token'ın yalnızca Colab/Kaggle Secrets üzerinden enjekte edilmesidir.
- `redact_secrets()` fonksiyonu Bearer token, GitHub PAT, AWS anahtarı, PEM blokları ve bellekteki tüm bilinen secret değerlerini `[REDACTED_SECRET]` / `[REDACTED_CREDENTIAL]` ile maskeler.
- `audit_notebook_for_secret_leakage()` testi her iki notebook'un da `0` hücre çıktısı, `0` secret sızıntısı ve `ENABLE_REAL_CLOUD_ACQUISITION = False` koruma bayrağı taşıdığını doğrular.
