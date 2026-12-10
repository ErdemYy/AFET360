# AFET360 — Yerel Üretim Veri Edinimi Operasyon Kılavuzu (`pkg-01`, `pkg-02`, `pkg-03`)

**Tarih:** 6 Aralık 2026  
**Kapsam:** Yalnızca izinli yerel kurtarma paketleri (`pkg-01`, `pkg-02`, `pkg-03`). **VIIRS (`pkg-04..pkg-31`) Google Colab üzerinde kullanıcı yönetimindedir ve yerel runner üzerinden asla otomatik başlatılmaz.**

---

## 1. Gerçek Doğrulanmış Windows PowerShell Komutları (`AFET360` kök dizininden)

### 1.1 Canlı Durum, Aktif PID ve Paket İlerlemesini Görme
```powershell
.\.venv\Scripts\python.exe scripts/wildfire_packages.py status
```
*Çıktıda `Aktif Paket`, `PID`, `Aktif PID Canlı mı?: True/False`, `Stop İstendi mi?` ve her paketin tamamlanan/hedef kayıt sayısı görünür. Yeni indirme başlatmadan önce daima `Aktif PID Canlı mı?` değerini kontrol edin.*

### 1.2 Canlı Log İzleme
```powershell
Get-Content .local\research\wildfire\runner\logs\wf4a_recovery.log -Wait -Tail 40
```

### 1.3 Güvenli Durdurma (Graceful Stop — Veri Kaybı Yok)
```powershell
.\.venv\Scripts\python.exe scripts/wildfire_packages.py stop
```
*`.local/research/wildfire/runner/STOP_REQUESTED` dosyasını oluşturur. Çalışan `pkg-01`/`pkg-02` görevleri aktif atomik ay/gün kaydını tamamlayıp checkpoint'i diske yazdıktan sonra temiz kapanır.*

### 1.4 Bilgisayar Yeniden Başlatıldıktan Sonra Kaldığı Yerden Devam Etme (Resume)
```powershell
# 1) Önce aktif süreç olmadığını doğrulayın
.\.venv\Scripts\python.exe scripts/wildfire_packages.py status

# 2) Kaldığı yerden arka planda devam ettirin (Antigravity kapalıyken de çalışır; 12 saat oturum sınırı)
.\.venv\Scripts\python.exe scripts/wildfire_packages.py start-recovery-detached --packages pkg-01,pkg-02 --cds-workers 3 --gfs-workers 6 --max-wall-seconds 43200
```
*Ön planda (kendi PowerShell pencerenizde canlı takip ederek) çalıştırmak isterseniz `start-recovery-detached` yerine `run-recovery` kullanabilirsiniz:*
```powershell
.\.venv\Scripts\python.exe scripts/wildfire_packages.py run-recovery --packages pkg-01,pkg-02 --cds-workers 3 --gfs-workers 6 --max-wall-seconds 43200
```

### 1.5 Kuru Çalıştırma (İndirme Yapmadan Kapsam & Bütçe Kontrolü)
```powershell
.\.venv\Scripts\python.exe scripts/wildfire_packages.py run-recovery --packages pkg-01,pkg-02 --dry-run
```

---

## 2. Güvenlik ve Kaynak Koruma Sınırları
- **Oturum Üst Sınırı:** `12 saat` (`43.200 s`); süre dolunca checkpoint kaydedilip durur.
- **RAM Koruması:** Boş sistem RAM'i `< 0,75 GiB` altına düşerse yeni ay/gün kabulü otomatik durdurulur.
- **Disk Koruması:** Boş disk `< 10 GiB` ise yeni oturum başlatılmaz.
- **VIIRS Koruması:** `--packages` parametresine `pkg-04..pkg-31` verilmesi kod düzeyinde `ValueError` ile engellenir.
