# EQ-8A teknik kapanış denetimi

1 Aralık 2026 · **ACCEPTED / CLOSED**. Kullanıcı Genel Bakış, araştırma navigasyonu ve bilimsel sınırlar panelini görsel olarak kabul etti. Birleşik Full koşusu ve Draft PR #7 Review CI geçti.

## Geçmiş sır taraması

Git nesneleri yerel olarak, eşleşme değeri çıktı vermeden incelendi. Üç commit satırı başlangıç deprem dalının atası değildir. Depo genelindeki tarama yerel ref geçmişini de kapsadığı için eşleşmeler daha önce raporlandı.

| Kural | Commit | Dosya ve satır | Sınıf ve işlem |
| --- | --- | --- | --- |
| `generic-api-key` | `f8c81f1305c4d5b2dc50f2546fdcdb3089395b70` | `tests/wildfire/test_wf_4a_cloud_real_pilot.py:1077` | Yanlış pozitif. ZIP fixture'ının modül import engelleme listesi. |
| `generic-api-key` | `41f7f6f6c79edce2c2f696aa2adf5f1d0bc2da64` | `scripts/pilot_plans/pkg-04-pilot-s001.json:52` | Yanlış pozitif. Platform ve edinim zamanından üretilen plan çifti kimliği. |
| `generic-api-key` | `41f7f6f6c79edce2c2f696aa2adf5f1d0bc2da64` | `scripts/pilot_plans/pkg-04-pilot-s001.json:92` | Yanlış pozitif. Platform ve edinim zamanından üretilen plan çifti kimliği. |

Her doğrulama kuralı tam Git fingerprint'i ile commit, yol, kural ve satır eşleşmesine ek olarak immutable satırın SHA-256 özetini denetler. Çalışma ağacı taraması için uygulanmaz. Bu üç eşleşmenin credential rotasyonu gerektirmediği belirlendi. Diğer ref'lere, dosyalara ve Git geçmişine müdahale edilmedi. Güncel JS ve Python kilit denetimlerinde açık sayısı sıfır.

## Birleşik kalite koşusu

- Windows PostGIS Pytest alt sürecinde Selector event loop politikası seçilir. Linux ve DB dışı Pytest çağrısı mevcut giriş noktasını kullanır.
- Git bilimsel üretilmiş iki dosyayı LF olarak checkout eder. Freeze commit'inin bilimsel JSON ve TypeScript Git blob'ları korunur.
- Recovery, test DB'siyle aynı izole `COMPOSE_PROJECT_NAME` altında çalıştırılır. Sabit güvenlik araçlarının yerel paketleri yalnızca yayımlanmış, sabit SHA-256 eşleşirse kullanılır.
- Yerel izole arşiv ve salt okunur API çalışır. Freeze `0ad7dd10d52866acf09bddf8c080e9d808497d3d`. Başlangıçta Draft PR #7'nin başı freeze commit'i ve çalışma ağacı temizdi.

Windows'ta birleşik Full **19/19 PASS**. Aynı koşuda 262 Pytest, 16 Vitest ve 3 platform Playwright testi geçti. Fixture backup/restore geçti. Genel tarihsel recovery arşivi yerelde bulunmadığından bu alt kontrol `NOT_RUN`. Gerçek EQ-7R arşivine bağlı dört EQ-8A Playwright testi ayrıca geçti. Full Gitleaks temiz, pnpm ve uv audit açık sayısı sıfır, Actionlint PASS.

Draft PR #7, açık kullanıcı izniyle fast-forward gönderildi. Review CI `46af47eeb78982d4167f0dd9ee8df7dcc9116c42` üzerinde başarılı. Main merge yapılmadı. [Review CI](https://github.com/ErdemYy/AFET360/actions/runs/46742065120) · [Önceki EQ-8A teslimi](EQ_8A_REPORT.md) · [Kabul matrisi](EQ_8A_ACCEPTANCE_MATRIX.md) · [Draft PR #7](https://github.com/ErdemYy/AFET360/pull/7)
