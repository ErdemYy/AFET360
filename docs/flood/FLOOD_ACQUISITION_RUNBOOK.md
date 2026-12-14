# AFET360 — FL-1 Sınırlı Veri Edinim ve Çevrimdışı Replay Kılavuzu

**Tarih:** 14 Aralık 2026  
**Betik:** `scripts/flood_fl1.py` (`apps/api/afet360_api/flood/acquisition.py`)

## Güvenli Komutlar (Varsayılan Davranış İndirme Yapmaz)

```powershell
# 1. Planı ve 2.0 GiB sert limitini görüntüle (ağ çağrısı yok)
& "C:\Users\Erdem\Documents\AFET360\.venv\Scripts\python.exe" scripts/flood_fl1.py plan

# 2. Mevcut checkpoint durumunu kontrol et
& "C:\Users\Erdem\Documents\AFET360\.venv\Scripts\python.exe" scripts/flood_fl1.py status

# 3. Açık onayla sınırlı FL-1 edinimi + işleme (<= 2.0 GiB sert tavan, idempotent devam)
& "C:\Users\Erdem\Documents\AFET360\.venv\Scripts\python.exe" scripts/flood_fl1.py acquire --confirm-bounded-fl1

# 4. Ağ bağlantısı olmadan yerel ham arşivden deterministik yeniden üretim (offline replay)
& "C:\Users\Erdem\Documents\AFET360\.venv\Scripts\python.exe" scripts/flood_fl1.py offline-replay

# 5. Tüm 28 türev rasterın SHA-256 manifest bütünlüğünü doğrula
& "C:\Users\Erdem\Documents\AFET360\.venv\Scripts\python.exe" scripts/flood_fl1.py verify-manifests
```

## Güvenlik ve Bütçe Kapıları (Fail-Closed)
- Yalnızca HTTPS + `ALLOWED_FL1_HOSTS` izin listesi + yönlendirme (redirect) doğrulaması + TLS `verify=True`.
- Sert sınırlar: `max_transfer_bytes = 2,0 GiB`, `max_persistent_bytes = 2,0 GiB`, `max_temp_bytes = 2,0 GiB`, `min_free_disk_bytes = 15,0 GiB`.
- Geçici `.part` dosyaları tam SHA-256 doğrulamasından geçmeden hedefe taşınmaz; yarım indirme asla doğrulanmış varlığın üzerine yazılmaz.
