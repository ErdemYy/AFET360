# AFET360 — AVALANCHE-5 Bileşik Dinamik Araştırma Göstergeleri Raporu

**Tarih:** 27 Aralık 2026 · **Statü:** `RESEARCH_PARAMETER_SET_NOT_CALIBRATED` · `dynamic_trigger_indicator_is_event_probability = false`

## 1. Altı Ayrı Bileşen ve Sıfır Sessiz Ağırlık Yeniden Dağıtımı

Üretilen 6 ayrı bileşen: `NEW_SNOW_LOADING_CONTEXT` (`0,25`), `WIND_SNOW_TRANSPORT_ENVIRONMENT` (`0,20`), `RAPID_WARMING_CONTEXT` (`0,15`), `FREEZE_THAW_CONTEXT` (`0,10`), `RAIN_ON_SNOW_CONTEXT` (`0,15`), `SNOWMELT_CONTEXT` (`0,15`).

- Herhangi bir bileşen eksikse (`NULL`), kalan bileşenlerin ağırlıkları **asla yükseltilmez** (`silent_weight_redistribution_used = false`); bileşik gösterge `COMPOUND_UNASSESSED_MISSING_COMPONENTS` (`NULL`) olarak kalır ve mevcut bileşenler ayrı sunulur.

## 2. 18 Pilot-Epizot Özeti

- **Tam 6/6 bileşenle hesaplanan (`COMPOUND_RESEARCH_INDICATOR_COMPUTED`):** **`9 / 18` pilot-epizot** (`0,1622` – `0,5360`; en yüksek: `toroslar_aladaglar / 2020-02` `0,5360`, `hakkari_cilo / 2020-02` `0,4253`, `rize_kackar / 2020-02` `0,4213`).
- **Eksik `Sx` azimut desteği nedeniyle fail-closed bileşik değerlendirilmeyen (`COMPOUND_UNASSESSED_MISSING_COMPONENTS`):** **`9 / 18` pilot-epizot** (`compound_research_score_0_1 = NULL`).
- `[0, 1]` araştırma skoru kesinlikle çığ olay olasılığı veya EAWS tehlike derecesi değildir.
