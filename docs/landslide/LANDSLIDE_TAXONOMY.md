# AFET360 — Bilimsel Heyelan Taksonomisi (LS-0)

**Sürüm:** `landslide-taxonomy.v1` · **Kod Karşılığı:** `apps/api/afet360_api/landslide/taxonomy.py` (`GET /api/v1/landslide/taxonomy`)

## 1. Standart Dayanaklar

AFET360 heyelan taksonomisi uluslararası kabul görmüş üç temel referansa dayanır:
1. **Varnes (1978)** — *Slope movement types and processes*
2. **Cruden & Varnes (1996)** — *Landslide Types and Processes* (TRB Special Report 247, UNESCO/IGCP WP/WLI)
3. **Hungr, Leroueil & Picarelli (2014)** — *The Varnes classification of landslide types, an update*, *Landslides*, DOI `10.1007/s10346-013-0436-y`

## 2. Dört Bağımsız Boyut ve Kurallar

1. **Bağımsızlık:** Hareket türü (`MovementType`), malzeme sınıfı (`MaterialClass`), aktivite durumu (`ActivityState`) ve tetikleyici (`TriggerType`) ayrı sütun/boyutlar olarak modellenir.
2. **Ham terminoloji korunumu:** Sağlayıcının özgün sınıf adı (`raw_movement_label`, `raw_material_label`, `raw_activity_label`, `raw_trigger_label`) değiştirilmeden saklanır.
3. **Kanıtsız atama yasağı:** Kaynak kaydında doğrulanabilir kanıt yoksa ilgili boyut mutlaka `UNKNOWN` kalır; tahmin veya varsayılan atama yapılmaz.
4. **Alt modül genişletilebilirliği:** `FALL` (kaya/moloz düşmesi) ve `DEBRIS_FLOW` (moloz akması) gelecekte ayrı fiziksel/istatistiksel alt modüller (`rockfall_submodule`, `debris_flow_submodule`) olarak genişletilebilecek şekilde etiketlenmiştir.

## 3. Taksonomi Tabloları

### 3.1 Hareket Türü (`MovementType`)

| Kod | Türkçe | İngilizce | Gelecek Alt Modül |
| --- | --- | --- | --- |
| `FALL` | Düşme (Kaya/Moloz Düşmesi) | Fall | `rockfall_submodule` |
| `TOPPLE` | Devrilme | Topple | — |
| `ROTATIONAL_SLIDE` | Dairesel Kayma | Rotational Slide | — |
| `TRANSLATIONAL_SLIDE` | Düzlemsel Kayma | Translational Slide | — |
| `FLOW` | Akma | Flow | — |
| `DEBRIS_FLOW` | Moloz Akması | Debris Flow | `debris_flow_submodule` |
| `LATERAL_SPREAD` | Yanal Yayılma | Lateral Spread | — |
| `COMPLEX` | Karmaşık Hareket | Complex | — |
| `UNKNOWN` | Bilinmiyor | Unknown | — |

### 3.2 Malzeme Sınıfı (`MaterialClass`)

| Kod | Türkçe | Tanım Özeti |
| --- | --- | --- |
| `ROCK` | Kaya | Hareket öncesi sağlam veya çatlaklı anakaya kütlesi |
| `DEBRIS` | Moloz / Kaba Taneli Zemin | %20–80 oranında >2 mm kaba tane içeren ayrışmamış mühendislik zemini |
| `EARTH` | Toprak / İnce Taneli Zemin | En az ~%80'i <2 mm (kil, silt, kum) ince taneli zemin |
| `UNKNOWN` | Bilinmiyor | Malzeme kanıtı yok |

### 3.3 Aktivite Durumu (`ActivityState` — WP/WLI)

| Kod | Türkçe | Tanım Özeti |
| --- | --- | --- |
| `ACTIVE` | Aktif | Gözlem anında hareket halinde |
| `SUSPENDED` | Askıda (Mevsimsel Durgun) | Son yıllık mevsim döngüsünde hareket etmiş, şu an durgun |
| `REACTIVATED` | Yeniden Aktifleşmiş | Pasif dönem sonrası yeniden hareketlenmiş |
| `DORMANT` | Pasif / Uyuyan | Hareket nedenleri sürer, yeniden aktifleşebilir |
| `STABILIZED` | Stabilize Edilmiş | Mühendislik veya doğal önlemle korunmuş |
| `RELICT` | Relikt / Fosil | Günümüzden farklı iklim/jeomorfoloji koşullarında oluşmuş |
| `UNKNOWN` | Bilinmiyor | Aktivite kanıtı yok |

### 3.4 Tetikleyici (`TriggerType`)

| Kod | Türkçe | Bilimsel Not |
| --- | --- | --- |
| `RAINFALL` | Yağış | Yoğun veya öncül yağışla boşluk suyu basıncı artışı |
| `EARTHQUAKE` | Deprem | Eş-sismik yer sarsıntısı; yalnız yakınlık nedensellik kanıtı değildir |
| `SNOWMELT` | Kar Erimesi | Hızlı kar erimesiyle sürekli sızma ve doygunluk |
| `HUMAN_ACTIVITY` | İnsan Etkisi | Yol kazısı, şev kesimi, dolgu, drenaj bozulması (Tanyaş et al., 2022) |
| `EROSION` | Erozyon / Topuk Oyulması | Akarsu, kıyı veya oyuntu erozyonuyla topuk desteğinin kaybı |
| `MULTIPLE` | Çoklu / Bileşik | İki veya daha fazla belgelenmiş tetikleyici |
| `UNKNOWN` | Bilinmiyor | Tetikleyici kanıtı yok |
