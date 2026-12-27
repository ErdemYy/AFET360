# AFET360 — Deprem Çalışma Zamanı Kalıcılık ve Kurtarma Protokolü (EQ-BE1)

## 1. Kalıcılık Kaybı Kök Neden Analizi (EQ-8C → EQ-8D/8E/8F)

EQ-8C tesliminde izole PostGIS veritabanında mevcut olan EQ-4 sismisite ve EQ-5 kümelendirme kayıtlarının sonraki EQ-8D/8E/8F çalışma zamanlarında kaybolmasının **iki birleşik teknik kök nedeni** kanıtla doğrulanmıştır:

1. **Geçici Docker Konteyneri (`--rm` + Anonim Volume):**
   - `scripts/earthquake_runtime.py` önceki sürümünde `afet360-eq-runtime-postgis` konteynerini `docker run -d --rm ...` bayrağıyla ve adlandırılmış kalıcı volume olmadan başlatıyordu (`AutoRemove=true`, anonim volume `0c5c1f7a...`).
   - Konteynerin durdurulması (`stop`), yeniden başlatılması veya Docker Desktop yeniden açılışı veritabanını tamamen siliyordu.
2. **Özet Arşivler vs. Tam Geri Yüklenebilir Bilimsel Payload Ayrımı:**
   - `.local/research/earthquake/` altındaki `eq4_*.json`, `eq5_*.json` ve `eq6_*.json` dosyaları tam MFD/derinlik/küme üyeliği (`15.026` satır) payload'larını değil, yalnızca özet istatistikleri saklıyordu.
   - EQ-7R backend dondurma kuralı nedeniyle Codex yeniden hesaplama yapamadığından, konteyner yeniden açıldığında yalnızca doğrudan JSON/NDJSON'dan yüklenebilen temel katalog, fay ve 4 artçı kohortu geri yüklenebildi; EQ-3 yakınlık, EQ-4, EQ-5, holdout ve GMM tabloları boş (`0`) kaldı.

---

## 2. EQ-BE1 Kalıcılık Mimarisi ve İyileştirmeler

### 2.1 Adlandırılmış Kalıcı Docker Volume (`scripts/earthquake_runtime.py`)
- Konteyner artık `--rm` olmadan ve **`afet360_eq_runtime_pgdata:/var/lib/postgresql/data`** adlandırılmış kalıcı volume ile başlatılır (`AutoRemove=false`).
- `stop` komutu yalnızca `docker stop` çalıştırır; konteyner ve veritabanı volume'u korunur (`STOPPED_VOLUME_PRESERVED`).
- `start` komutu durdurulmuş konteyneri yeniden yaratmadan `docker start` ile açar.
- Yeni operasyonel komutlar: `restart` (kontrollü yeniden başlatma + `pg_isready`), `backup` (`pg_dump -Fc` + SHA-256) ve `verify-persistence` (28 tablo satır sayısı + 11 SHA-256 içerik özeti).

### 2.2 Tam Geri Yüklenebilir Bilimsel Arşiv Paketi (`apps/api/afet360_api/earthquake/recovery.py`)
- Şema sürümü: **`eq_be1.scientific_archive_bundle.v1`**.
- Her artefakt zarfı (`RestorableArtifactEnvelope`) şunları zorunlu kılar:
  - `artifact_id`, `artifact_type`, `run_id`, `method_version`, `snapshot_label`, `aoi_code`
  - `exact_input_identities`, `parameters`, `output_checksum`, `payload_sha256`
  - `source_rights` (`LOCAL_RESEARCH_ONLY`), `public_serving_policy` (`PUBLIC_SERVING_FAIL_CLOSED_REQUIRED`), `isc_derived`
  - `schema_version`, `recovery_mode` (`EXACT_ARTIFACT_RECOVERY` vs. `REPRODUCIBLE_LOCAL_RECOMPUTATION`), `provenance`
  - `is_summary_only = false` zorunluluğu (özet dosyalar geri yükleme girdisi olarak fail-closed reddedilir).

### 2.3 Atomik, İdempotent ve Kesintiye Dayanıklı İçe Aktarım
- **Bağımlılık Sırası (`DEPENDENCY_STAGE_ORDER`):** `ANALYSIS_RUN` → `CLUSTERING_RUN` → `CLUSTER_STABILITY` → `DENSITY_RUN` → `SPATIAL_STUDY` → `SEQUENCE` → `DECLUSTERING_RUN` → `AFTERSHOCK_MODEL` → `MODEL_EVALUATION` → `HAZARD_RECORD`.
- **Fail-Closed Kimlik Çakışması Koruması:** Veritabanında aynı `id` mevcutsa mevcut checksum ile gelen checksum karşılaştırılır; eşleşiyorsa idempotent atlanır (`replayed=true`), farklıysa **`IdentityConflictError`** fırlatılır ve mevcut bilimsel kayıt **asla sessizce üzerine yazılmaz**.
- **Savepoint & Checkpoint Kurtarma:** Her artefakt `conn.begin_nested()` savepoint'i içinde yazılır ve opsiyonel checkpoint dosyasına kaydedilir; yarıda kesilen içe aktarım güvenli biçimde kaldığı yerden devam eder.

---

## 3. Canlı Yeniden Başlatma Doğrulaması (Restart Verification)

- **Ön Yedek (EQ-8F tabanı):** `.local/eq-be1/backups/pre_recovery_afet360_eq_runtime.dump` (`40.166.692` bayt, SHA-256 `B20A175E34F0D22C...`)
- **Kurtarma Sonrası Yedek:** `.local/eq-be1/backups/post_recovery_afet360_eq_runtime.dump` (`41.566.920` bayt, SHA-256 `24701611b8e695a5...`)
- **Kontrollü `scripts/earthquake_runtime.py restart` Sonucu:**
  - `28/28` deprem tablosu satır sayısı: **%100 EŞİT (`restart_counts_match = true`)**
  - `11/11` SHA-256 içerik özeti: **%100 EŞİT (`restart_checksums_match = true`)**
  - Muğla 3B arazi `raster_assets` (`4` kayıt) ve `/api/v1/terrain/display/manifest` (`DISPLAY_READY`): **KORUNDU**
  - `/health/ready`: **`200 AVAILABLE`** (`postgres: AVAILABLE`, `postgis: AVAILABLE`)
