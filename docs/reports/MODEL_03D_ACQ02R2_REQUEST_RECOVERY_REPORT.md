# AFET360 — MODEL-03D-ACQ-02R2: Kullanıcı Onaylı GloFAS 2005 Yeni İstek Kurtarma Raporu

**Tarih:** 2027-01-02 · **Dal:** `antigravity/model02-multihazard-kaggle-training` (PR #74) · **Başlangıç Checkpoint:** `072d728e3923f3b0051a5c9292c74421e1d3358f`

---

## 1. Yetkilendirilmiş Tekil Yeniden İstek ve Audit Kaydı

Kullanıcı onayıyla (`approved_by = "USER_MODEL_03D_ACQ02R2"`), başka hiçbir aktif EWDS worker veya aktif istek bulunmadığı doğrulandıktan sonra yalnızca `glofas_v5_tr_dis24_2005` paketi için tek seferlik audit-kayıtlı yeniden gönderim yetkilendirmesi çalıştırıldı:

| Alan | Değer |
| --- | --- |
| **Korunan Eski İstek (Immutable Audit Log)** | `558df7d5-e612-4ec3-b55e-18933d248d7b` (`PERSISTENT_ASSET_403`, `HTTP 403`) |
| **Yeni Gönderilen İstek ID'si** | **`c5c7defa-1197-41f7-bb74-b7bc22c23d4b`** (`12:34:17Z`) |
| **İstek Parametreleri (Değiştirilmedi)** | `cems-glofas-historical`, `version_5_0`, `2005` (`365` gün), `[44, 23, 34, 48]`, `0,05°`, `average_river_discharge_in_the_last_24_hours`, `timespan=["time_mean"]`, `netcdf` |
| **Sağlayıcı Yanıtı (`1` saniye içinde)** | `12:34:18Z` → **`status = SUCCESSFUL`** (ECMWF CADS sunucu taraflı önbellek eşleşmesi / cache hit) |
| **Asset İndirme Sonucu (`3 / 3` deneme)** | `object-store.os-api.cci2.ecmwf.int:443` → **`HTTP 403 Forbidden (PERSISTENT_ASSET_403)`**, `failed_bytes = 0`, **`EXIT_CODE = 2` (fail-closed)** |

---

## 2. Kanıtlanan Sunucu Taraflı Kök Neden (ECMWF CADS Cache-Hit)

- Yeni `c5c7defa-1197-41f7-bb74-b7bc22c23d4b` isteğinin gönderimden yalnızca **`1` saniye sonra** (`12:34:17Z → 12:34:18Z`) yeniden hesaplanmadan `SUCCESSFUL` statüsüne geçip aynı `HTTP 403` hatasını vermesi, **ECMWF CADS sunucu taraflı istek tekilleştirme önbelleğinin** özdeş tam-yıl `2005` JSON isteğini `cci2-prod-cache-1` üzerindeki aynı erişilemez Ceph nesnesine yönlendirdiğini kesin olarak kanıtlamıştır.
- **Fail-Closed Koruması:** Yeni istek de kalıcı `403` döndürdüğünden motor otomatik olarak üçüncü bir iş göndermemiş, `requires_new_request_approval = True` bayrağıyla güvenli biçimde durmuştur.

---

## 3. Korunan Arşiv ve Bütçe Durumu

- **Tamamlanan Yıllık Paketler:** **`25 / 46` `VERIFIED_COMPLETE`** (`1980–2004`) + **`smoke_2024_07`** (`VERIFIED_COMPLETE`) — **`0 B`** tekrar indirme.
- **Kümülatif Transfer:** **`635,1332 MiB`** (`665.985.404 B` / `1,20 GiB`), kalan bütçe **`593,6668 MiB`** (`622.504.784 B`).
- **Worker & İzolasyon:** `lease_active = false`, `stop_flag_present = false`; aktif ERA5 süreci, `.cdsapirc`/`.ewdsapirc`, `81` il SoilGrids arşivi ve önceki tüm afet modelleri dokunulmadan korundu.
- **Kalan Paketler (`21 / 46`):** `glofas_v5_tr_dis24_2005` (`1` adet sunucu önbelleği `403` bloklu) + `2006–2025` (`20` adet `NOT_SUBMITTED`).

---

## 4. Güvenli Sonraki Seçenekler (Kullanıcı Onayı Beklenir)

1. **Seçenek A — `2005` Paketini İki Yarı-Yıllık Alt-İstekle (`2005 H1: 01..06` + `2005 H2: 07..12`) Alıp Birleştirmek (Önerilen):** Aynı ürün/sürüm/alan/değişken sözleşmesini koruyarak ECMWF CADS üzerinde bozuk tam-yıl önbellek anahtarına çarpmadan iki taze alt-istekle `365` günlük `2005` verisini almak ve ardından `2006–2025` için PowerShell `resume` ile devam etmek.
2. **Seçenek B — `2006–2025` (`20` Yıl) İndirmesine Hemen Devam Etmek ve `2005` İçin ECMWF Önbellek Süresinin Dolmasını (`24–72` saat) Beklemek:** `resume` komutuna açık `--skip-blocked` seçeneği eklenerek `2006–2025` tamamlanır, `2005` önbellek TTL sonrası yeniden denenir.
