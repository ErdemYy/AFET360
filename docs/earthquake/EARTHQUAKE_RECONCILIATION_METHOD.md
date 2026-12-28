# AFET360 Deprem Modülü — Çok Kaynaklı Uzlaştırma Yöntemi (EQ-2)

**Algoritma Sürümü:** `eq2.reconcile.v1`  
**Kaynak Öncelik Politikası:** `eq2.pref.v1`  
**Uygulama:** `apps/api/afet360_api/earthquake/reconciliation.py`

---

## 1. Aday Üretimi (Sweep-Line — $O(N \log N)$)

Tüm kayıtlar birbirleriyle $O(N^2)$ karşılaştırılmaz. Sağlayıcı kayıtları `origin_time` UTC sırasına dizilir ve kayan zaman penceresi ($|\Delta t| \le 20.0\text{ sn}$) + hızlı enlem ön filtresi ($|\Delta \phi| \le 1.0^\circ$) + **WGS84 elipsoidal jeodezik uzaklık (`pyproj.Geod`)** ile aday çiftler üretilir.

## 2. Önceden Belirlenmiş Eşik Politikası (Sonuçlara Bakılarak Ayarlanmaz)

| Karar Sınıfı | Zaman ($|\Delta t|$) | Jeodezik Mesafe | Magnitüd Farkı ($|\Delta M|$) | Otomatik Canonical Birleştirme |
| --- | --- | --- | --- | --- |
| `SAME_PROVIDER_REVISION` | Aynı `(provider, provider_event_id)` | — | — | Hayır (sağlayıcı revizyonu olarak izlenir) |
| `CONFIRMED_MATCH` | $\le 6.0\text{ sn}$ (eksik $M$: $\le 3.0\text{ sn}$) | $\le 25.0\text{ km}$ (eksik $M$: $\le 15.0\text{ km}$) | $\le 0.7$ (eksik $M$ ayrı sıkı eşik) | **Yalnızca bire-bir ve klik-tutarlıysa Evet** |
| `PROBABLE_MATCH` | $\le 12.0\text{ sn}$ | $\le 40.0\text{ km}$ | $\le 1.0$ | **Hayır (Fail-Closed)** |
| `AMBIGUOUS_REVIEW_REQUIRED` | Sınır bölgesi, rakip aday (doublet) veya geçişli çelişki | — | — | **Hayır (Ayrı inceleme kuyruğuna alınır)** |
| `INSUFFICIENT_EVIDENCE` | Kritik karşılaştırma alanı eksik | — | — | **Hayır** |
| `DISTINCT_EVENT` | Aynı sağlayıcı farklı ID veya eşik dışı | $> 60.0\text{ km}$ | $> 1.2$ | **Hayır** |

- `compatibility_score` değeri $[0, 1]$ aralığında açıklayıcı bir yakınlık ölçütüdür; **kalibre edilmiş olasılık değildir** (`compatibility_score_is_probability = false`).
- Farklı magnitüd ölçeklerinden (`MW` vs `mb` vs `ml`) gelen farklar `CROSS_SCALE` olarak etiketlenir ve homojen ölçüm hatası gibi yorumlanmaz. Eksik belirsizlik değeri `0` kabul edilmez.

## 3. Doublet ve Geçişli Birleştirme (Transitive Merge) Koruması

1. **Aynı Sağlayıcı Koruması:** Aynı sağlayıcıya ait farklı `provider_event_id`'ler asla birleştirilmez (`DISTINCT_EVENT`).
2. **Rakip Aday Koruması (Doublet Guard):** Bir kaydın aynı diğer sağlayıcıdan $\ge 2$ `CONFIRMED`/`PROBABLE` adayı varsa tüm rakip çiftler `AMBIGUOUS_REVIEW_REQUIRED` olarak düşürülür.
3. **Klik Tutarlılığı (Transitive Guard):** Basit bağlı bileşen (connected-component) zincirlemesi yapılmaz. $A \sim B$ ve $B \sim C$ iken $A \not\sim C$ ise üçlü birleştirme reddedilir ve çelişen kenar inceleme kuyruğuna yönlendirilir.

## 4. Canonical Event Politikası

- Sağlayıcılar arasında koordinat, derinlik veya magnitüd **ortalaması alınmaz**.
- Sürümlü tercih sıralaması (`eq2.pref.v1`): `review_status` (`FINAL > REVIEWED > PRELIMINARY > AUTOMATIC > UNKNOWN`) → otorite (`ISC > USGS > EMSC`) → belirsizlik alanı doluluğu → magnitüd ölçeği (`MW > MS/MB > ML/MD`).
- Tüm üye sağlayıcı kimlikleri (`member_identities`), ölçekler (`magnitude_types_present`) ve sapma metrikleri (`max_time_diff_s`, `max_distance_km`, `max_mag_diff`, `depth_range_km`) birlikte saklanır.
