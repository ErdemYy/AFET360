# AFET360 — MODEL-03D-ACQ-02R: EWDS HTTP 403 Asset Download Recovery Raporu

**Tarih:** 2027-01-02 · **Dal:** `antigravity/model02-multihazard-kaggle-training` (PR #74) · **Başlangıç Checkpoint:** `5430b81a17088446cbfdfda98033a6796351f5ba`

---

## 1. Kanıtlanmış Kök Neden Analizi (Sıfır Tahmin)

Mevcut `.local/research/flood/glofas_v5/ewds_checkpoint.json` ve `ewds_run_loop.log` kayıtları ile salt okunur EWDS API doğrulaması (API anahtarı, auth başlıkları ve imzalı URL'ler asla yazdırılmadan) aşağıdaki kesin tabloyu kanıtlamıştır:

| Denetim Adımı | Gerçek Sonuç | Yorum |
| --- | --- | --- |
| **EWDS Kimlik Doğrulaması (`~/.ewdsapirc`)** | `HTTP 200` (`/retrieve/v1/jobs/{id}` & `/results`) | Kimlik doğrulama ve lisans geçerlidir (401/403 API hatası yoktur). |
| **Mevcut `2005` İsteği (`558df7d5-e612-4ec3-b55e-18933d248d7b`)** | `status = successful` (`created: 11:37:45Z`, `finished: 11:40:24Z`) | Günlükte `RUNNING → ACCEPTED` (ECMWF tarafında yeniden kuyruklama) → `SUCCESSFUL` geçişi doğrulanmıştır. |
| **`/results` Uç Noktası** | `HTTP 200`, host `object-store.os-api.cci2.ecmwf.int:443`, `file:size = 27.234.861 B` (`application/zip`) | EWDS üst veri API'si nesne depolama bağlantısını döndürmektedir. |
| **Asset İndirme (`HEAD` & `Range GET`, tokensız)** | **`HTTP 403 Forbidden`** (`Server: Ceph Object Gateway (squid)`, XML `<Code>AccessDenied</Code>`, `<BucketName>cci2-prod-cache-1</BucketName>`) | **Kesin Kök Neden:** ECMWF `cci2-prod-cache-1` Ceph nesne önbelleğindeki bu işe ait nesne erişilemez/kalıcı `AccessDenied` durumundadır. Hata ilk `11:41:52Z` anından itibaren (`11:44:37Z`, `12:16Z`, `12:19Z`) kesintisiz tekrarladığından geçici bağlantı süre aşımı değil, **kalıcı önbellek nesnesi erişim reddi (`PERSISTENT_ASSET_403`)** olarak kanıtlanmıştır. |

---

## 2. Uygulanan Sınırlı Kurtarma Mekanizması (`ewds_glofas_acquisition.py`)

- **`_download_asset_with_recovery(...)` & `EwdsAssetDownloadError`:**
  - Mevcut `job_id` korunur; her denemede `/results` üzerinden taze asset bağlantısı çözümlenir.
  - Üçüncü taraf/nesne depolama sunucusuna asla `PRIVATE-TOKEN` veya API anahtarı gönderilmez (`headers={}`).
  - Loglara ve hata mesajlarına asla API anahtarı, auth başlığı veya imzalı URL yazılmaz (yalnızca host adı, HTTP kodu ve deneme sayısı kaydedilir).
  - Geçici `403`, `429` (`Retry-After` destekli) ve `5xx` durumları için sınırlı üstel geri çekilme (`max_asset_attempts = 3`) uygulanır; `404`/`410` durumlarında anında fail-closed durulur.
  - Kalıcı `403` durumunda sonsuz döngüye girilmez; checkpoint'te `last_error_code = "PERSISTENT_ASSET_403"` ve `requires_new_request_approval = True` kaydedilir, mevcut `request_id` silinmez.
  - Kısmi/kesilmiş aktarımlarda `.zip.part` silinir, aktarılan gerçek byte sayısı `failed_transfer_bytes` ve `total_transfer_bytes` sayaçlarına eklenir; eksik dosya asla doğrulanmış olarak işaretlenmez.
- **`scripts/flood_glofas_ewds_acquisition.py`:** `EwdsAssetDownloadError` yakalanarak gizli bilgi içermeyen `[EWDS RECOVERY HALT]` çıktısı ile çıkış kodu `2` döndürülür.

---

## 3. Gerçek `2005` Paketi Kontrollü Doğrulaması

Hotfix sonrası `resume --max-packets 1 --max-wait-seconds 120` gerçek `2005` isteği üzerinde çalıştırılmıştır:

```text
[EWDS PREFLIGHT] {"preflight_passed": true, "free_disk_gib": 25.291, "current_peak_rss_mib": 38.426}
[EWDS] (1/1) Starting glofas_v5_tr_dis24_2005 | verified=25/46 | used=635.1332 MiB / 1.2 GiB
[EWDS RECOVERY HALT] glofas_v5_tr_dis24_2005: http=403 reason=PERSISTENT_ASSET_403 attempts=3 failed_bytes=0 requires_new_request_approval=True
EXIT_CODE=2
```

- **Korunan Arşiv:** `1980–2004` arası **`25 / 46`** yıllık paket + `smoke_2024_07` (`VERIFIED_COMPLETE`, `0 B` tekrar indirme), kümülatif transfer **`635,1332 MiB`** (`665.985.404 B` / `1,20 GiB`), kalan bütçe **`593,6668 MiB`** (`622.504.784 B`), `lease_active = false`.
- **Kalan Paketler:** `glofas_v5_tr_dis24_2005` (`1` adet kalıcı `403` — yeni istek onayı bekliyor) + `2006–2025` (`20` adet `NOT_SUBMITTED`) = toplam **`21 / 46` kalan yıllık paket**.

---

## 4. Güvenli Sonraki Adım (Kullanıcı Onayı Gerekir)

`558df7d5-e612-4ec3-b55e-18933d248d7b` işine ait ECMWF `cci2-prod-cache-1` nesnesi kalıcı `HTTP 403 AccessDenied` verdiğinden kurtarılamaz durumdadır. Yeni EWDS isteği kullanıcı onayı olmadan gönderilmemiştir. Onay vermeniz durumunda `glofas_v5_tr_dis24_2005` için mevcut `request_id` sıfırlanıp (`audit` kaydıyla) taze `2005` isteği gönderilerek `2005–2025` edinimine güvenle devam edilebilir.
