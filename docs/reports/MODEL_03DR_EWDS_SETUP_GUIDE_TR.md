# AFET360 — MODEL-03D-R: Copernicus EWDS (`cems-glofas-historical`) Kurulum ve Yetkilendirme Kılavuzu (Türkçe)

- **Tarih:** 1 Ocak 2027
- **Hedef Veri Seti:** `cems-glofas-historical` (`DOI: 10.24381/cds.a4fdd6b9`)
- **Mevcut Engel:** `HTTP 403 POLICY_ACCEPTANCE_REQUIRED`
- **Güvenlik Kuralı:** Mevcut CDS/ERA5 kimlik doğrulama dosyası (`~/.cdsapirc`) ve aktif PowerShell ERA5 `run-loop` süreci **kesinlikle değiştirilmez**.

---

## 1. Doğrulanmış Ürün Özellikleri ve Lisans

- **Sağlayıcı:** Copernicus Emergency Management Service (CEMS) — Early Warning Data Store (EWDS).
- **Sürümler:** `version_5_0` (**Operational**, güncel) ve `version_4_0` (Legacy).
- **Hidrolojik Model ve Çözünürlük:** LISFLOOD (`0,05°`, ~`5 km` grid; günlük).
- **Zamansal Kapsam:** `1979-01-01` – `2026-12-30` (yaklaşık 48 yıl).
- **Değişkenler:** `average_river_discharge_in_the_last_24_hours` (`m³/s`), `runoff_water_equivalent`, `snow_depth_water_equivalent`, `soil_wetness_index`.
- **Lisans:** `CEMS Floods Licence` (açık araştırma ve yeniden kullanım izinli; EWDS Kullanım Koşulları rev. 11 ve veri seti lisansının hesap üzerinden onaylanması zorunludur).

---

## 2. Kullanıcının Yapması Gereken Adımlar (Otomatikleştirilmez)

1. Tarayıcınızda **ECMWF / Copernicus EWDS** hesabınızla oturum açın: `https://ewds.climate.copernicus.eu/`
2. **EWDS Kullanım Koşulları (rev. 11)** sayfasını açın ve onaylayın:
   `https://ewds.climate.copernicus.eu/licences/terms-of-use-cems`
3. **`cems-glofas-historical`** veri seti sayfasını açın (`https://ewds.climate.copernicus.eu/datasets/cems-glofas-historical`), **Download** sekmesinin altındaki **Terms of use** (`CEMS Floods Licence`) kutusunu işaretleyip **Accept** butonuna tıklayın.
4. Mevcut CDS ERA5 `run-loop` dosyasını (`~/.cdsapirc`) bozmamak için EWDS'ye özel **ayrı** bir yapılandırma dosyası (`~/.ewdsapirc`) oluşturun *(mevcut ECMWF API anahtarınızı kullanabilirsiniz)*:
   ```text
   url: https://ewds.climate.copernicus.eu/api
   key: <ECMWF_PERSONAL_ACCESS_TOKEN>
   ```
   *(Not: `~/.ewdsapirc` asla Git'e veya Graphify'a eklenmez.)*
5. Onay sonrası yalnızca salt okunur yetki kontrolü yapın (`0 B` indirme) ve ulusal çekim (`M03D-NAT-01`, tahmini `140–240 MiB`) için ayrı kullanıcı onayı verin.
