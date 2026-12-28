# AFET360 — TSUNAMI-0 Bilimsel Literatür Raporu (`TSUNAMI_0_LITERATURE_REPORT.md`)

**Tarih:** 28 Aralık 2026 · **Faz:** `TSUNAMI-0`

## 1. Türkiye ve Çevre Denizlerde Tsunami Bilimsel Bağlamı

Türkiye kıyı şeridi, Doğu Akdeniz–Ege–Marmara–Karadeniz tektonik kuşağının aktif kenarında yer alır ve tarihsel olarak hem yerel hem sınır ötesi tsunamilerden etkilenmiştir:

- **Tarihsel Kataloglar:** Altınok et al. (2011, *NHESS* 11:273–291, `doi:10.5194/nhess-11-273-2011`) Türkiye ve çevresinde 3.500 yılı aşkın döneme yayılan tarihsel tsunami kayıtlarını derlemiştir. Papadopoulos et al. (2014) ve Euro-Mediterranean Tsunami Catalogue (EMTC) Doğu Akdeniz ve Ege'deki büyük olayları (MS 365 Girit, MS 1303 Rodos, 1509 ve 1894 Marmara, 1956 Amorgos) belgelemiştir.
- **Yakın Dönem Aletsel ve Saha Doğrulamalı Olaylar:**
  - **20 Temmuz 2017 Bodrum–Kos (Mw 6,6):** Yalçıner et al. (2017) tarafından belgelenen ~1,9 m'ye varan kıyı tırmanması ve Bodrum/Gümbet marinalarında liman hasarı.
  - **30 Ekim 2020 Samos–İzmir (Mw 7,0):** Doğan et al. (2021) tarafından Sığacık/Seferihisar kıyılarında ~3,8 m'ye ulaşan tırmanma ve yüzlerce metre iç kesime su basması saha ölçümleriyle belgelenmiştir.
- **Marmara ve Karadeniz'de Denizaltı Heyelanı Bileşeni:** Kuzey Anadolu Fayı'nın Marmara içindeki büyük ölçüde doğrultu atımlı karakteri nedeniyle, tek başına koseismik düşey yer değiştirme yanında dik çukur kenarlarında (Çınarcık, Orta, Tekirdağ) tetiklenen denizaltı heyelanları (Özeren et al., 2010; Yalçıner et al., 2002) kritik bir belirsizlik kaynağıdır.

## 2. Fiziksel Modelleme ve Sayısal Yöntem Literatürü

- **Kaynak Deformasyonu:** Okada (1985, 1992, *BSSA*) elastik yarı-uzay dislokasyon denklemleri; Tanioka & Satake (1996, *GRL*) eğimli batimetride yatay hareketin düşey katkısı; Kajiura (1963) ve Glimsdal et al. (2013) su sütunu hidrodinamik süzgeci.
- **Dalga Yayılımı ve Su Basması:** Lineer Sığ Su Denklemleri (LSWE, derin havza) ile Nonlineer Sığ Su Denklemleri (NLSWE, kıyı sığlaşması ve kara akışı; LeVeque et al., 2011, *Acta Numerica*).
- **Sayısal Yöntemler ve Çözücüler:**
  - **GeoClaw (BSD-3-Clause):** Berger et al. (2011, *Adv. Water Resour.*), George (2011) — sonlu hacim Riemann çözücü, uyarlanabilir ağ iyileştirme (AMR) ve pozitiflik koruyan wetting/drying; AFET360 gelecek fazları için açık lisans ve NTHMP doğrulaması nedeniyle öncelikli aday.
  - **COMCOT:** Liu et al. (1998); Wang (2009) — çoklu statik iç içe grid sonlu fark çözücü.
  - **TsunAWI:** Harig et al. (2008) — yapılandırılmamış sonlu eleman ağı (Ege adaları için geometrik avantaj, AWI lisans teyidi şart).
  - **MOST:** Titov & Synolakis (1998) — NOAA/PMEL operasyonel referansı.
  - **Kinematik Seyahat Süresi (TTT):** Wessel (2009) — yalnız kaba ilk varış keşfi; genlik/run-up vermez ve asla erken uyarı yerine geçmez.

## 3. Gözlemsel ve Kurumsal Çerçeve

UNESCO/IOC ICG/NEAMTWS çerçevesinde Boğaziçi Üniversitesi Kandilli Rasathanesi (KOERI-RETMC) bölgesel Tsunami Hizmet Sağlayıcısı (TSP) olarak görev yapar; Türkiye'de ulusal afet uyarısı AFAD yetkisindedir. AFET360 bu kurumların yerine geçmez ve resmî uyarı yayımlamaz.
