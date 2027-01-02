# AFET360 — MODEL-03D: Ulusal Sel/Taşkın Veri Edinim Planı (Ayrı Kullanıcı Onayı Gerektirir)

- **Tarih:** 1 Ocak 2027
- **Durum:** **`PLAN_ONLY_APPROVAL_REQUIRED`** *(Bu plandaki büyük ulusal indirmelerin hiçbiri kullanıcı onayı olmadan başlatılmamıştır.)*

---

## 1. Öncelikli Ulusal Veri Edinim Paketleri

| Paket ID | Hedef Ürün | Kaynak & Lisans | Ön Koşul / Yetki | Tahmini Transfer / Disk | Bilimsel Gerekçe |
| --- | --- | --- | --- | ---: | --- |
| **`M03D-NAT-01`** | `FL-P3` Araştırma | **Copernicus EWDS `cems-glofas-historical` (`version_5_0`, `1979–2025`, Türkiye bbox)** · `CEMS Floods Licence` | Kullanıcının EWDS Terms of Use rev. 11'i (`https://ewds.climate.copernicus.eu/licences/terms-of-use-cems`) onaylaması + ayrı kullanıcı bütçe onayı | `140–240 MiB` (yıllık parçalı NetCDF, tek worker) | `239` HydroBASINS L6 için `1979–2025` tam `version_5_0` nehir debisi + runoff + toprak nemi |
| **`M03D-NAT-02`** | `FL-P1 / FL-P2` | **Copernicus Global Flood Monitoring (GFM) / Sentinel-1 SAR + UNOSAT** Türkiye tarihsel taşkın sahneleri · Açık | Ayrı kullanıcı bütçe onayı | `80–200 MiB` | `EMSR868` dışındaki Türkiye içi olaylarda (2021 Bozkurt, 2023 Şanlıurfa/Adıyaman, 2023 İğneada) yüksek çözünürlüklü uydu ayak izi + gözlem kapsamı |
| **`M03D-NAT-03`** | `FL-P2` | **Copernicus CDS Günlük ERA5 (`105/105` paket)** · `CC-BY-4.0` | Mevcut kullanıcı PowerShell `run-loop` tamamlanması | Mevcut `1 GiB` ERA5 bütçesi içinde (`0 B` ek) | Olay zamanına hizalı günlük yağış ve antecedent precipitation index (API) |
| **`M03D-NAT-04`** *(Kısıtlı)* | `FL-P3` Doğrulama | **DSİ Akım Gözlem İstasyonları (AGİ)** · Kurumsal İzin Zorunlu | Resmî kurum protokolü + kullanıcı onayı | `< 50 MiB` | GloFAS reanalizinin bağımsız yer ölçümüyle kalibrasyonu ve `FL-P3` kapısının açılması |
| **`M03D-NAT-05`** *(Kısıtlı)* | `FL-P1 / FL-P2` | **AFAD + DSİ Resmî Taşkın Envanteri** · Kurumsal İzin Zorunlu | Resmî kurum protokolü + kullanıcı onayı | `< 30 MiB` | `FL3-ADEQ-01` (`>= 300` kanonik olay) ve `FL3-ADEQ-04` (`>= %25` çapraz doğrulama) eşiklerinin sağlanması |
| **`M03D-NAT-06`** *(Kısıtlı)* | `FL-P4` | **HGM / Yerel LiDAR Çıplak Zemin DTM + Nehir Kesitleri** · Kurumsal İzin Zorunlu | Resmî kurum protokolü + kullanıcı onayı | Pilot başına `100–500 MiB` | `30 m` DSM engelini aşarak 2B hidrolik su basması simülasyonu (`FL-P4`) |
