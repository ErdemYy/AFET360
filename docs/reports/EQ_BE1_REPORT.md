# AFET360 — EQ-BE1 Bilimsel Backend Kurtarma, Kalıcılık ve Tamamlama Raporu

- **Tarih:** 3 Aralık 2026
- **Aktif Ajan:** Google Antigravity
- **Çalışma Ağacı & Dal:** `AFET360-Earthquake` · `antigravity/earthquake-eq0-foundation` · [Draft PR #7](https://github.com/ErdemYy/AFET360/pull/7)
- **Başlangıç Doğrulanmış HEAD:** `298b5717bddf5d7e1b4780ea71ba40c5478e3871`
- **Önceki Backend Freeze Referansı:** `0ad7dd10d52866acf09bddf8c080e9d808497d3d`
- **Nihai Faz Durumu:** **EQ-BE1 `REVIEW_REQUIRED`** · EQ-8F `ACCEPTED / CLOSED — DOCUMENTED_LIMITATIONS` · EQ-BE2/BE3/BE4/EQ-9 `NOT_STARTED` · Main merge `NOT_PERFORMED` · Public deployment `NOT_PERFORMED` · Otomatik harici toplama `DISABLED`

---

## 1. Yönetici Özeti ve Zorunlu Soruların Yanıtları

1. **Önceki bilimsel kayıtlar neden kaybolmuştu?**
   - İki birleşik kök neden kanıtlandı: (a) `scripts/earthquake_runtime.py` izole PostGIS konteynerini `--rm` ve anonim volume ile başlatıyordu (`AutoRemove=true`), bu nedenle her durdurma/yeniden başlatma DB'yi siliyordu; (b) `.local/research/earthquake/` altındaki EQ-4/EQ-5/EQ-6 JSON dosyaları tam geri yüklenebilir payload değil `VERIFIED_ARCHIVE_SUMMARY_ONLY` özetleriydi, dolayısıyla EQ-7R freeze altında yalnızca katalog/fay/4 dizi replay edilebilmişti. [Kalıcılık Protokolü](../earthquake/EARTHQUAKE_RUNTIME_PERSISTENCE_PROTOCOL.md)
2. **Hangi exact artifact'lar bulundu ve hangileri geri yüklendi?**
   - 3 tarihsel katalog `provider_records.ndjson` (`40.710` izinli EMSC+USGS revizyonu, `103.832` snapshot-bazlı kanonik üyelik: `11.026` + `43.872` + `48.934`), `canonical_events.ndjson` (`48.934`), GEM GAF-DB GeoJSON (`215` segment, `430` geometri revizyonu), ESHM20 DataCite DOI metadata + `2` PGA aşılma tanımı ve Codex Muğla 3B arazi COG metadata'sı (`4` `raster_assets`) doğrudan exact doğrulama ile geri yüklendi/korundu. [Artefakt Denetimi](../earthquake/EARTHQUAKE_SCIENTIFIC_ARTIFACT_RECOVERY_AUDIT.md)
3. **Hangileri doğrulanmış yerel girdilerle yeniden hesaplandı?**
   - `11.026` Ege 2B WGS84 fay yakınlığı, `3` EQ-4 sismisite çalışması (`12` $M_c$, `3` GR, `15` mekânsal tamlık hücresi), `3` EQ-5 kümelendirme çalışması (`162` küme, `15.026` üyelik, `1` kararlılık, `1` KDE, `1` Moran's I, `1` fay-küme), çözülmüş Sisam v2 kohortu, `5` retrospektif holdout değerlendirmesi ve `3` EQ-7R ASB14 GMM senaryosu doğrulanmış yerel girdilerle yeniden üretildi. EQ-3 (`b71e6e6e...`), EQ-4 (`bca698c5...`), EQ-5 (`66f3c2d8...`) ve EQ-7R GMM/ESHM20 (`80d51e9c...`) SHA-256 özetleri EQ-7R referansıyla **%100 birebir eşleşti**.
4. **Hangileri hâlâ eksik (kapsam dışı / engelli)?**
   - Sayısal ESHM20 PSHA eğrileri ve rasterları (EFEHR `BLOCKED_TLS_CHAIN` — EQ-BE3), P1 ek alt-kohort/Tinti–Mulargia/zamansal $M_c$/yaklaşık HDBSCAN/üye geometrileri/ikinci fay null modeli/gözlenen artçı zaman serisi/Atlas filtreleri (EQ-BE2), P2 yoğunluk/vector tile ve STAI ayrıştırma (EQ-BE4).
5. **Sisam 184/186 farkı çözüldü mü?**
   - **Evet.** Olay kimliği düzeyinde iki sınır olayı kanıtlandı: `f9d74226-7474-5060-b4da-14b4ce640744` (`emsc/20201102_0000091`, `60.2893 km`) ve `7a52987a-1048-5237-88ad-33aa448ea5cf` (`emsc/20201106_0000192`, `61.1946 km`). Eski `60 km` (`184`) artefaktı korundu; Gardner–Knopoff ölçeklemesine ($R_{\text{GK}}(6.99) = 70.53\text{ km}$) uygun çakışmasız **`2020_Samos_Izmir_M3.5_R70km_v2`** (`186` uygun artçı) kalıcılaştırıldı. Her iki yarıçapta da `eval_n = 14`, `Omori VALID`, `ETAS REJECTED_SUPERCRITICAL`, `best_model_by_ll = OMORI_UTSU`. [Sisam Uzlaştırması](../earthquake/EARTHQUAKE_SAMOS_COHORT_RECONCILIATION.md)
6. **Kaç gerçek holdout evaluation ve GMM scenario mevcut?**
   - **`5` gerçek retrospektif holdout değerlendirmesi** (`[0.1, 30]` / `(30, 90]`, `CONDITIONAL_SEQUENTIAL_ONE_STEP_LIKELIHOOD`, `fixed_origin_multistep_forecast=false`, `as_of_eligible=false`) ve **`3` gerçek EQ-7R ASB14 GMM senaryosu** (`2` örnekleyici referans kaya `Vs30=800 m/s` + `1` fail-closed `unverified_rupture_fail_closed`).
7. **Kaç seismicity ve clustering run geri yüklendi?**
   - **`3` EQ-4 sismisite çalışması** (`eq2-aegean-v1`, `mugla-v1`, `mugla-v2`) + `15` mekânsal tamlık hücresi ve **`3` EQ-5 kümelendirme çalışması** (`ST-DBSCAN`: `11.026` olay, `107` küme, `6.834` gürültü, max `928`; `DBSCAN`: `N=2000`; `Exact Prim HDBSCAN`: `N=2000`; toplam `162` küme, `15.026` üyelik).
8. **Dört açık EQ-8C testi geçti mi?**
   - **Evet: 4/4 PASS** (birleşik Deprem Edge paketi **28/28 PASS**, `1.0m`, sıfır frontend değişikliği).
9. **Runtime restart sonrası sonuçlar korundu mu?**
   - **Evet.** Adlandırılmış kalıcı volume (`afet360_eq_runtime_pgdata`, `AutoRemove=false`) üzerinde kontrollü `scripts/earthquake_runtime.py restart` öncesi ve sonrası **`28/28` tablo satır sayısı** ve **`11/11` SHA-256 içerik özeti** %100 eşleşti.
10. **Frontend değişmeden çalışıyor mu?**
    - **Evet.** `apps/web/` altında **0** dosya değiştirildi; canlı `http://127.0.0.1:3021/earthquake` ve `http://127.0.0.1:18087` sağlıklı çalışıyor.
11. **Bilimsel veri hakları korundu mu?**
    - **Evet.** ISC ham satırları (`91.785`) DB dışı, türevler `LOCAL_RESEARCH_ONLY` + `PUBLIC_SERVING_FAIL_CLOSED_REQUIRED`, GEM `CC-BY-SA-4.0` atıfı ve ESHM20 `CC-BY-4.0` / EFEHR `BLOCKED_TLS_CHAIN` korundu.
12. **Yerel kaynak kullanımı ne oldu?**
    - Başlangıçta `3.0 / 15.25 GB` serbest RAM ve `16` CPU çekirdeği ölçüldü; ağır işlemler sıralı (`--workers=1`) yürütüldü, diğer worktree/servislere dokunulmadı.
13. **Hangi yeni endpoint veya migration gerekli oldu?**
    - **Hiçbiri (`0` yeni endpoint, `0` DB migrasyonu).** Mevcut Alembic head (`eq6_earthquake_aftershock`) ve 63 salt-okunur GET uç noktası tam uyumlu korundu. Canlı API yanıt süreleri: `15.81–32.36 ms`.
14. **Graphify, Final Commit ve CI sonucu nedir?**
    - Graphify artımlı güncellendi: `394` doğrulanmış kaynak (`0` eksik), `3.292` düğüm, `8.913` kenar, `197` topluluk. `scope-manifest.json` SHA-256: `66ee8e212d976cc0d6e55665b4eb828ba794a41e3fb18e4a147c4a51358547bd` · `graph.json` SHA-256: `0e51b8caa26be5fde0599e7e6d4dde4070490677c18c246da1b27c285ebf029c`. Nihai commit ve GitHub Actions CI sonucu PR #7 üzerinde doğrulanır.
15. **Sonraki EQ-BE2 kapsamı nedir?**
    - P1 backend geliştirmeleri (Atlas bbox/filtre/zaman agregası, Tinti–Mulargia, zamansal $M_c$, yaklaşık HDBSCAN, üye geometrileri, ikinci fay null modeli, artçı üyeliği ve gözlenen zaman serisi, kaynak köken zinciri). **Durum: `NOT_STARTED`**. [EQ-BE2 Fizibilitesi](../earthquake/EQ_BE2_FEASIBILITY.md)

---

## 2. Gerçek Test ve Kalite Kapısı Sonuçları

| Kontrol | Sonuç | Kapsam / Not |
| --- | --- | --- |
| Yeni EQ-BE1 Backend Regresyonları (`tests/api/test_earthquake_eq_be1_recovery.py`) | **13/13 PASS** | 20 kabul kapısının tamamı (checksum, run/snapshot/schema/rights/conflict/interrupt/Samos/holdout/ETAS/GMM) |
| Yerel Pytest (`tests/api`, birim/regresyon) | **239/239 PASS** (`37` izole-DB testi yerel Phase 1A 55432 DB dışı olduğu için atlandı; toplam `276` test) | Tam 276/276 izole-DB kapsamı GitHub Actions Linux CI'da doğrulanır |
| Earthquake Edge (tüm 6 spec) | **28/28 PASS** (`1.0m`) | Önceden engelli 4 EQ-8C testi **4/4 PASS** + Atlas 3D Terrarium **PASS** + Aftershocks **5/5 PASS** + Ground Motion/Sources **7/7 PASS** |
| Ruff lint & format | **PASS** | 0 hata |
| Mypy | **PASS** | 0 hata (`recovery.py`, `earthquake_runtime.py`, `import_earthquake_archives.py`, testler dahil) |
| Frontend lint, TypeScript, science-ts, Vitest (`31/31`), production build | **PASS** | `apps/web/` üzerinde 0 değişiklik |
| Security (Gitleaks, `uv-audit`, `pnpm-audit`, `actionlint`) | **4/4 PASS** | 0 sınıflandırılmamış bulgu; Gitleaks istisnası genişletilmedi |
| Canlı PostGIS Restart Kalıcılığı (`afet360_eq_runtime_pgdata`) | **PASS** | `28/28` tablo satır sayısı ve `11/11` SHA-256 özeti birebir eşit |
| Yerel Phase 1A 55432 DB entegrasyon kapıları (`isolated-operations`, `migration-drift`, `backup-restore`, platform `playwright`) | **NOT_RUN_LOCAL_ISOLATION** | Ana worktree `.env`/55432 DB'sine dokunulmadığı için yerelde atlandı; GitHub Actions CI'da 19/19 tam doğrulanır |

---

## 3. Bilimsel Doğrulama Ayrımı

Bu teslimdeki yazılım testleri ve deterministik kurtarma doğrulamaları, bağımsız dış bilimsel hakem doğrulamasının yerine geçmez. Tüm çıktılar `research_only = true`, `official_warning = false`, `official_early_warning = false`, `as_of_eligible = false`, `deterministic_earthquake_prediction = false` sınırlarına tabidir.
