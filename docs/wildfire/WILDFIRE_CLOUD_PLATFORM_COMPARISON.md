# AFET360 — Bulut Platformu Karşılaştırması ve Seçim Kararı

> [!NOTE]
> Resmî dokümantasyonda sabit sayısal garanti verilmeyen platform sınırları dürüstçe **`UNKNOWN`** veya "dinamik / garantisiz" olarak raporlanmıştır. Ücretsiz platformların sınırsız transfer veya kesintisiz çalışma sunduğu iddia edilmez; kullanım koşullarını aşan otomatik oturum canlı tutma mekanizması **asla** geliştirilmez.

## 1. Platform Karşılaştırma Matrisi (Güncel Resmî Dokümantasyon Bazlı)

| Kriter | A. Google Colab Free | B. Kaggle Notebooks | C. NASA Veri-Yakın (`us-west-2` / 2i2c / Openscapes / CryoCloud) | D. Üniversite HPC / Araştırma Sunucusu | E. Ücretli Cloud VM (AWS EC2 `us-west-2` — Bilgi Amaçlı) |
| --- | --- | --- | --- | --- | --- |
| **CPU** | Dinamik (genelde 2 vCPU; sabit garanti `UNKNOWN`) | 4 CPU çekirdeği | Ortama bağlı (`UNKNOWN`) | Kuruma bağlı (`UNKNOWN`) | Seçilebilir (ör. `t3.medium` 2 vCPU) |
| **RAM** | ~12–13 GB (dinamik, garanti yok) | ~29–30 GB | Ortama bağlı (`UNKNOWN`) | Kuruma bağlı (`UNKNOWN`) | Seçilebilir (4–16 GB+) |
| **Geçici Disk** | ~68–107 GB (oturum sonunda silinir) | `/kaggle/working` dışı scratch (oturum sonunda silinir) | Ortama bağlı (`UNKNOWN`) | Yüksek kapasite (kuruma bağlı) | EBS (seçilebilir) |
| **Kalıcı Depolama** | Google Drive bağlama (kullanıcı kotasına bağlı, genelde 15 GB ücretsiz) | `/kaggle/working` **20 GB** otomatik kayıt (Save Version) | Paylaşımlı hub/S3 | Kurumsal NFS/Lustre | EBS / S3 |
| **Oturum Süresi** | En fazla **12 saat** (dinamik erken kesinti olabilir); tarayıcı kapanınca durur | CPU/GPU en fazla **12 saat** (`Save & Run All` arka planda çalışır); etkileşimli boşta kalma **20 dk** | Hub politikasına bağlı (`UNKNOWN`) | SLURM duvar süresi (`UNKNOWN`) | Kesintisiz (bütçe sınırına kadar) |
| **Ağ / Internet Egress** | Resmî tavan `UNKNOWN` (dinamik kota) | Internet anahtarı (telefon doğrulaması gerekir); tavan `UNKNOWN` | `us-west-2` içinde S3 ücretsiz/yüksek hız | Kurumsal ağ (genelde hızlı) | `us-west-2` S3 içi ücretsiz; dışa egress ücretli |
| **NASA Earthdata Erişimi** | HTTPS (`EARTHDATA_TOKEN`) — çalışır | HTTPS (`EARTHDATA_TOKEN`) — çalışır | **Doğrudan `s3://` + HTTPS** (1 saatlik STS) | HTTPS (`EARTHDATA_TOKEN`) | **Doğrudan `s3://` (`us-west-2`) + HTTPS** |
| **Bölgesel S3 Kısıtı** | `us-west-2` dışı -> S3 direct **çalışmaz** | `us-west-2` dışı -> S3 direct **çalışmaz** | **`us-west-2` uyumlu** | `us-west-2` dışı -> S3 direct **çalışmaz** | **`us-west-2` seçilirse uyumlu** |
| **Kimlik Güvenliği** | Colab Secrets (`userdata`) | Kaggle Secrets (`UserSecretsClient`) | Env / `.netrc` (izole hub) | Env / korumalı dosya | IAM / Secrets Manager |
| **Yeniden Başlatma & Checkpoint** | Runtime sıfırlanır -> Drive checkpoint zorunlu | Versiyon kaydı + `/kaggle/working` -> ZIP/Dataset | Kalıcı ev dizini | Kalıcı disk | Kalıcı EBS |
| **Maliyet** | Ücretsiz | Ücretsiz | Akademik erişim/hibe (uygunluk gerekir) | Kurumsal ücretsiz (hesap gerekir) | Ücretli (bu fazda kullanılmaz) |

## 2. Platform Seçim Kararı

- **Birincil Ücretsiz Platform Adayı (Primary Free Candidate):** **Google Colab Free**
  - *Gerekçe:* Google Drive ile anlık kalıcı checkpoint senkronizasyonu, Colab Secrets desteği, kurulum kolaylığı ve etkileşimli shard izleme.
- **İkincil Ücretsiz Platform Adayı (Secondary Free Candidate):** **Kaggle Notebooks**
  - *Gerekçe:* 4 CPU + ~30 GB RAM + `20 GB` `/kaggle/working` + **`Save & Run All` arka plan çalıştırması** (tarayıcı açık kalma zorunluluğu olmadan 12 saate kadar tek shard yürütme). Telefon doğrulaması ve Internet anahtarı gerekir.
- **Veri-Yakın (Data-Proximate) Platform Adayı:** **AWS `us-west-2` üzerindeki akademik NASA Earthdata Cloud ortamları** (veya üniversite HPC). `1,4 TiB` VIIRS tam edinimi için uzun vadede en verimli seçenek olup kullanıcı erişim/hesap uygunluğuna bağlıdır.
- **Engeller & Pilot Gereksinimleri:** Ücretsiz ortamlarda dinamik bant genişliği ve kesinti sıklığı `UNKNOWN` olduğundan, önce 3–5 gerçek çiftlik pilotla (`<= 1 GiB`, `<= 15 dk`) gerçek hız ölçülmelidir.
