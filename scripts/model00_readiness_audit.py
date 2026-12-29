"""AFET360 MODEL-00: National Multi-Hazard Scientific Data & Model Readiness Audit Tool.

Read-only scientific audit engine that:
1. Verifies registered local artifacts via streaming SHA-256 (never mutates files,
   never fabricates missing files, excludes synthetic and superseded artifacts
   from active training readiness).
2. Builds the canonical 8-hazard x 34-product model readiness registry using the
   exact MODEL-00 readiness status taxonomy.
3. Builds the canonical 81-province x 8-hazard x 7-coverage-dimension matrix
   from the verified `TURKEY_PROVINCES_81` reference table, strictly separating
   geographic reference coverage from real historical events, physical variables,
   high-res terrain, training samples, independent validation, and live data.
4. Exports machine-readable JSON and CSV matrices under `docs/reports/`.

Zero external network transfer (0 B). Zero frontend/backend scientific engine
changes. Zero model training (`MODEL_NOT_TRAINED`).
"""

from __future__ import annotations

import csv
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
API_ROOT = REPO_ROOT / "apps" / "api"
if str(API_ROOT) not in sys.path:
    sys.path.insert(0, str(API_ROOT))

from afet360_api.flood.provinces_ref import TURKEY_PROVINCES_81  # noqa: E402
from afet360_api.integration.artifact_registry import (  # noqa: E402
    default_local_artifact_specs,
    verify_artifact,
)

ALLOWED_READINESS_STATUSES: frozenset[str] = frozenset(
    {
        "READY_FOR_RESEARCH_BASELINE",
        "READY_FOR_LIMITED_PILOT_MODEL",
        "DATA_COMPLETION_REQUIRED",
        "LABEL_INSUFFICIENT",
        "SPATIAL_SUPPORT_INSUFFICIENT",
        "TEMPORAL_SUPPORT_INSUFFICIENT",
        "PHYSICAL_INPUTS_INSUFFICIENT",
        "VALIDATION_DATA_INSUFFICIENT",
        "LICENSE_OR_ACCESS_BLOCKED",
        "PENDING_WILDFIRE_DATASET",
        "NOT_MODEL_READY",
    }
)

ALLOWED_HAZARDS: tuple[str, ...] = (
    "earthquake",
    "flood",
    "landslide",
    "meteorology",
    "drought",
    "avalanche",
    "tsunami",
    "wildfire",
)

ALLOWED_PRODUCT_TYPES: frozenset[str] = frozenset(
    {
        "static_susceptibility",
        "dynamic_hazard",
        "event_detection",
        "probabilistic_forecast",
        "physical_simulation",
        "exposure",
        "impact_estimation",
        "official_warning",
    }
)

# Verified coastal 28 provinces from TSUNAMI-1R (GEOMETRICALLY_RECONCILED_EXACT_MATCH)
COASTAL_28_PROVINCE_CODES: frozenset[str] = frozenset(
    {
        "01", "07", "08", "09", "10", "16", "17", "22", "28", "31",
        "33", "34", "35", "37", "39", "41", "48", "52", "53", "54",
        "55", "57", "59", "61", "67", "74", "77", "81",
    }
)

# Verified 6 avalanche mountain pilot AOI provinces (AV-1R..AV-8R)
AVALANCHE_PILOT_PROVINCE_CODES: frozenset[str] = frozenset(
    {"04", "13", "25", "30", "53", "65"}
)

# Verified 5 Open-Meteo LIVE-1/2 discrete pilot provinces
MET_LIVE_PILOT_PROVINCE_CODES: frozenset[str] = frozenset(
    {"06", "25", "34", "35", "48"}
)

# Verified Eastern Black Sea landslide pilot provinces (LS-2/LS-3/LS-4)
LANDSLIDE_EBS_PILOT_PROVINCE_CODES: frozenset[str] = frozenset(
    {"08", "28", "52", "53", "61"}
)

# Verified Aegean / Western Türkiye dense earthquake pilot provinces (EQ-2/4/5/6)
EARTHQUAKE_AEGEAN_PILOT_PROVINCE_CODES: frozenset[str] = frozenset(
    {"09", "10", "17", "20", "35", "45", "48"}
)

# Verified Drought MODIS pilot provinces (Konya, Çukurova/Adana, Harran/Şanlıurfa)
DROUGHT_MODIS_PILOT_PROVINCE_CODES: frozenset[str] = frozenset(
    {"01", "42", "63"}
)

# Verified Wildfire Muğla pilot province
WILDFIRE_PILOT_PROVINCE_CODES: frozenset[str] = frozenset({"48"})

# Verified IOC live sea-level measurement pilot provinces (bodr=Muğla, sino=Sinop)
TSUNAMI_LIVE_MEASUREMENT_PROVINCE_CODES: frozenset[str] = frozenset({"48", "57"})


@dataclass(frozen=True)
class ModelReadinessEntry:
    product_id: str
    hazard: str
    hazard_tr: str
    product_type: str
    target_product_tr: str
    existing_real_data: str
    label_adequacy: str
    spatial_coverage: str
    candidate_models: str
    readiness_status: str
    critical_gaps: str
    estimated_additional_transfer: str
    recommended_compute_env: str
    next_step: str
    next_transition_gate: str


def build_model_readiness_matrix() -> list[ModelReadinessEntry]:
    """Canonical 8-hazard x 34-product scientific readiness registry (MODEL-00)."""
    entries = [
        # 1. EARTHQUAKE
        ModelReadinessEntry(
            product_id="EQ-P1",
            hazard="earthquake",
            hazard_tr="Deprem",
            product_type="dynamic_hazard",
            target_product_tr="Mekânsal-zamansal katalog, Mc ve b-değeri analizi",
            existing_real_data="103.832 kanonik olay (USGS/EMSC/ISC), 215 GEM GAF fay, 11.026 kümeleme",
            label_adequacy="Pozitif katalog zengin; AFAD/KOERI eksik, Mc mekânsal heterojen",
            spatial_coverage="Ege/Muğla yoğun + ulusal referans katalog",
            candidate_models="Tinti-Mulargia MLE, Gutenberg-Richter, çekirdek yoğunluk, kümeleme",
            readiness_status="READY_FOR_RESEARCH_BASELINE",
            critical_gaps="AFAD/KOERI yerel büyüklük homojenizasyonu ve ISC 2023-2026 gecikmesi",
            estimated_additional_transfer="0-50 MiB (açık USGS/EMSC ulusal tamamlama)",
            recommended_compute_env="Yerel CPU (Ryzen 7 7735HS)",
            next_step="MODEL-01'de ulusal katalog homojenizasyonu ve kronolojik Mc/b-değeri baseline'ı",
            next_transition_gate="Ulusal 81 il katalog tamlığı ve büyüklük homojenizasyonu raporu",
        ),
        ModelReadinessEntry(
            product_id="EQ-P2",
            hazard="earthquake",
            hazard_tr="Deprem",
            product_type="probabilistic_forecast",
            target_product_tr="Artçı deprem olasılığı (Omori-Utsu & Zamansal ETAS)",
            existing_real_data="15 artçı dizisi (6.656 üye), 2017 Bodrum-Kos & 2020 Samos dizileri",
            label_adequacy="Büyük dizilerde yeterli (M>=3.0); 2019 Bozkurt INSUFFICIENT_SAMPLE",
            spatial_coverage="Ege / Batı Türkiye seçili diziler (ulusal değil)",
            candidate_models="Homojen Poisson (referans), Omori-Utsu, Zamansal ETAS",
            readiness_status="READY_FOR_LIMITED_PILOT_MODEL",
            critical_gaps="as_of_eligible=false; sabit-başlangıç çok-adımlı değerlendirme; 2023 Kahramanmaraş dizisi eklenmeli",
            estimated_additional_transfer="5-30 MiB (ek açık USGS/EMSC büyük anaşok dizileri)",
            recommended_compute_env="Yerel CPU",
            next_step="Strict as-of revizyon zaman damgası ve çok-dizi kronolojik ETAS doğrulaması",
            next_transition_gate="En az 5 bağımsız büyük dizide sabit-başlangıçlı ileriye dönük log-likelihood & N-test",
        ),
        ModelReadinessEntry(
            product_id="EQ-P3",
            hazard="earthquake",
            hazard_tr="Deprem",
            product_type="static_susceptibility",
            target_product_tr="Olasılıksal sismik tehlike (PSHA / ESHM20 referans kaya)",
            existing_real_data="ESHM20 252 sayısal tehlike eğrisi + 8 COG + 215 GEM GAF fay",
            label_adequacy="Referans kaya (Vs30=800 m/s) mevcut; yerel zemin amplifikasyonu yok",
            spatial_coverage="Ege/Muğla ağırlıklı + ulusal referans noktaları",
            candidate_models="ESHM20 PSHA, Akkar-Sandıkkaya-Bommer (2014) GMM",
            readiness_status="READY_FOR_LIMITED_PILOT_MODEL",
            critical_gaps="Ulusal Vs30 zemin haritası ve AFAD TBDY-2018 açık sayısal karşılaştırma",
            estimated_additional_transfer="20-80 MiB (USGS Global Vs30 slope proxy)",
            recommended_compute_env="Yerel CPU",
            next_step="Referans kaya vs Vs30 belirsizlik duyarlılığı araştırması",
            next_transition_gate="81 il referans istasyonlarında ESHM20–GMM çapraz doğrulaması",
        ),
        ModelReadinessEntry(
            product_id="EQ-P4",
            hazard="earthquake",
            hazard_tr="Deprem",
            product_type="event_detection",
            target_product_tr="Canlı sismik olay izleme (USGS ComCat)",
            existing_real_data="LIVE-1/2 USGS ComCat akışı (6 gerçek olay + revizyon geçmişi)",
            label_adequacy="Olay tespiti mevcut; mikro-sismisite (M<2.5) için AFAD/KOERI yok",
            spatial_coverage="Ulusal (M>=2.5-3.0 global USGS eşiği)",
            candidate_models="Kural/katalog tabanlı olay birleştirme (ML değil)",
            readiness_status="READY_FOR_LIMITED_PILOT_MODEL",
            critical_gaps="AFAD/KOERI kurumsal erişim ve zamanlayıcı onaylı sürekli çalışma",
            estimated_additional_transfer="<5 MiB/gün (canlı akış)",
            recommended_compute_env="Yerel CPU / API Worker",
            next_step="AFAD/KOERI açık veri erişim protokolü ve revizyon gecikmesi izleme",
            next_transition_gate="Çok kaynaklı canlı revizyon gecikmesi (latency) ölçümü",
        ),
        ModelReadinessEntry(
            product_id="EQ-P5",
            hazard="earthquake",
            hazard_tr="Deprem",
            product_type="probabilistic_forecast",
            target_product_tr="Deterministik gelecek deprem tahmini (tarih/yer/büyüklük)",
            existing_real_data="Yüksek kaliteli tarihsel kataloglar mevcut",
            label_adequacy="Bilimsel olarak fiziksel öncü kanıtı yoktur",
            spatial_coverage="Uygulanamaz",
            candidate_models="YASAKLI / BİLİMSEL OLARAK GEÇERSİZ",
            readiness_status="NOT_MODEL_READY",
            critical_gaps="Deterministik deprem tahmini günümüz sismolojisinde bilimsel olarak çözümsüzdür",
            estimated_additional_transfer="0 B (kapsam dışı)",
            recommended_compute_env="Uygulanamaz",
            next_step="Kesinlikle geliştirilmez; yalnızca PSHA ve artçı olasılığı çalışılır",
            next_transition_gate="KAPALI — bilimsel sınır gereği asla üretime alınmaz",
        ),
        ModelReadinessEntry(
            product_id="EQ-P6",
            hazard="earthquake",
            hazard_tr="Deprem",
            product_type="official_warning",
            target_product_tr="Resmî deprem erken uyarısı (EEW)",
            existing_real_data="0 gerçek zamanlı ivmeölçer dalga formu",
            label_adequacy="Operasyonel erken uyarı verisi ve yetkisi yok",
            spatial_coverage="0/81 il (yetki yok)",
            candidate_models="Kapsam dışı (AFAD / KOERI resmî yetkisi)",
            readiness_status="LICENSE_OR_ACCESS_BLOCKED",
            critical_gaps="Gerçek zamanlı sismik istasyon ağı (SEEDLink) ve resmî yasal yetki",
            estimated_additional_transfer="0 B (kurumsal kilitli)",
            recommended_compute_env="Uygulanamaz",
            next_step="Yalnızca resmî AFAD/KOERI bülten bağlantısı gösterilir",
            next_transition_gate="Resmî kurumsal protokol olmadan kapalı",
        ),
        # 2. FLOOD
        ModelReadinessEntry(
            product_id="FL-P1",
            hazard="flood",
            hazard_tr="Sel ve Taşkın",
            product_type="static_susceptibility",
            target_product_tr="Statik taşkın duyarlılığı (RF / LightGBM / XGBoost)",
            existing_real_data="239 HydroBASINS L6, 81 il, pilot DEM (HAND/TWI), 2 onaylı CEMS olayı",
            label_adequacy="Yetersiz: 2 onaylı CEMS (61 DFO lisans-engelli); 0 doğrulanmış negatif etiket",
            spatial_coverage="81 il havza geometrisi; onaylı olay kapsamı 2/81 il",
            candidate_models="HAND/TWI topografik referans; yeterli etiketle RF / LightGBM / XGBoost",
            readiness_status="LABEL_INSUFFICIENT",
            critical_gaps="Doğrulanmış ulusal taşkın izi (footprint) envanteri ve lisanslı olay kataloğu",
            estimated_additional_transfer="300-800 MiB (CEMS tam arşiv + ulusal Copernicus DEM 30m/90m)",
            recommended_compute_env="Yerel CPU (pilot) / Kaggle CPU (ulusal raster)",
            next_step="CEMS Rapid Mapping Türkiye tam arşivi + Global Flood Database / açık uydu izleri",
            next_transition_gate="En az 50+ coğrafi hassasiyeti yüksek doğrulanmış taşkın izi ve havza holdout",
        ),
        ModelReadinessEntry(
            product_id="FL-P2",
            hazard="flood",
            hazard_tr="Sel ve Taşkın",
            product_type="dynamic_hazard",
            target_product_tr="Dinamik yağış-akış hidrolojik taşkın tahmini",
            existing_real_data="HydroBASINS L6/L8; 0 DSİ akım istasyonu; 0 GloFAS/GPM akış arşivi",
            label_adequacy="Debi ve su seviyesi gözlemi yok (0 istasyon)",
            spatial_coverage="0/81 il akım gözlemi",
            candidate_models="Kavramsal yağış-akış (HBV/GR4J), GloFAS yeniden analiz kalibrasyonu",
            readiness_status="PHYSICAL_INPUTS_INSUFFICIENT",
            critical_gaps="DSİ akım/baraj gözlemleri, GloFAS v4 reanalysis ve GPM IMERG / ERA5 günlük yağış",
            estimated_additional_transfer="1,5-3,0 GiB (GloFAS v4 + GPM IMERG / ERA5 günlük yağış)",
            recommended_compute_env="Kaggle CPU / Yerel CPU",
            next_step="ERA5 ulusal günlük yağış + GloFAS v4 açık reanalysis edinim planı",
            next_transition_gate="En az 10 havzada doğrulanmış günlük debi serisi ve NSE/KGE baz ölçümü",
        ),
        ModelReadinessEntry(
            product_id="FL-P3",
            hazard="flood",
            hazard_tr="Sel ve Taşkın",
            product_type="physical_simulation",
            target_product_tr="Fiziksel 2B hidrodinamik taşkın yayılım simülasyonu",
            existing_real_data="Yalnızca 30 m Copernicus DSM (çıplak zemin DTM ve batimetri yok)",
            label_adequacy="Doğrulanmış su derinliği / yüksek su izi (HWM) yok",
            spatial_coverage="0/81 il hidrodinamik girdi",
            candidate_models="LISFLOOD-FP / HEC-RAS 2B (girdi engelli)",
            readiness_status="PHYSICAL_INPUTS_INSUFFICIENT",
            critical_gaps="<=1-5 m çıplak zemin LiDAR DTM, nehir kesit batimetrisi, baraj işletme kuralları",
            estimated_additional_transfer="Kurumsal / >10 GiB (açık kaynakta yok)",
            recommended_compute_env="Harici HPC / Fiziksel Simülasyon İş İstasyonu",
            next_step="SYGM / DSİ resmi taşkın yönetim planı iş birliği veya pilot yüksek çözünürlüklü DTM",
            next_transition_gate="Doğrulanmış nehir batimetrisi + yüksek su izi (HWM) doğrulama verisi",
        ),
        ModelReadinessEntry(
            product_id="FL-P4",
            hazard="flood",
            hazard_tr="Sel ve Taşkın",
            product_type="official_warning",
            target_product_tr="Canlı akım izleme ve resmî taşkın uyarısı",
            existing_real_data="LIVE-1/2 sözleşmesi mevcut; DSİ/SYGM/GloFAS kilitli",
            label_adequacy="Canlı akım verisi yok",
            spatial_coverage="0/81 il canlı akım",
            candidate_models="Kapsam dışı (DSİ / MGM / AFAD resmî yetkisi)",
            readiness_status="LICENSE_OR_ACCESS_BLOCKED",
            critical_gaps="DSİ/SYGM resmi API ve lisans izni",
            estimated_additional_transfer="0 B (yetki kilitli)",
            recommended_compute_env="Uygulanamaz",
            next_step="Fail-closed koruma sürdürülür",
            next_transition_gate="Resmî kurumsal veri paylaşım protokolü",
        ),
        # 3. LANDSLIDE
        ModelReadinessEntry(
            product_id="LS-P1",
            hazard="landslide",
            hazard_tr="Heyelan",
            product_type="static_susceptibility",
            target_product_tr="Statik heyelan duyarlılığı — Doğu Karadeniz / Rize pilotu",
            existing_real_data="1.211 Doğu Karadeniz heyelan izi (Zenodo CC-BY-4.0), 17 Rize 30m COG, yamaç birimleri, SoilGrids",
            label_adequacy="Rize/EBS pilotunda 1.211 pozitif poligon; 0 doğrulanmış negatif (PU-learning gerekli)",
            spatial_coverage="Doğu Karadeniz / Rize pilotu (~2.333 km², 1-5 il kısmi)",
            candidate_models="Eğim baseline, Logistic Regression, Random Forest, LightGBM, XGBoost",
            readiness_status="READY_FOR_LIMITED_PILOT_MODEL",
            critical_gaps="Mekânsal blok holdout, PU/pseudo-absence yanlılık denetimi, MTA 1:25k litoloji (ücretli)",
            estimated_additional_transfer="0-50 MiB (GLiM açık litoloji + mevcut Rize arşivi)",
            recommended_compute_env="Yerel CPU",
            next_step="MODEL-01'de Rize yamaç birimleri üzerinde mekânsal blok CV ile LR/RF/LightGBM pilotu",
            next_transition_gate="Mekânsal blok AUC/PR-AUC + kalibrasyon (Brier/ECE) + PU duyarlılık denetimi",
        ),
        ModelReadinessEntry(
            product_id="LS-P2",
            hazard="landslide",
            hazard_tr="Heyelan",
            product_type="static_susceptibility",
            target_product_tr="Ulusal 81 il statik heyelan duyarlılığı",
            existing_real_data="Yalnızca Doğu Karadeniz pilotu; 76+ ilde lisanslı envanter ve 30m arazi özeti yok",
            label_adequacy="Ulusal envanter yok (AFAD/MTA ulusal heyelan katmanı kilitli)",
            spatial_coverage="<=5/81 il (Doğu Karadeniz pilotu)",
            candidate_models="LR / RF / LightGBM / XGBoost (ulusal kapsam engelli)",
            readiness_status="SPATIAL_SUPPORT_INSUFFICIENT",
            critical_gaps="Ulusal 81 il heyelan envanteri, ulusal 30m/90m DEM türevleri ve ulusal litoloji",
            estimated_additional_transfer="1,5-3,5 GiB (ulusal Copernicus DEM + açık envanter derlemesi)",
            recommended_compute_env="Kaggle CPU",
            next_step="Ulusal Copernicus DEM 90m/30m + açık uydu/literatür heyelan envanteri genişletmesi",
            next_transition_gate="En az 5+ farklı iklim/jeoloji bölgesinde bağımsız il holdout kapsamı",
        ),
        ModelReadinessEntry(
            product_id="LS-P3",
            hazard="landslide",
            hazard_tr="Heyelan",
            product_type="dynamic_hazard",
            target_product_tr="Zamansal yağış tetiklenme tahmini (I-D eşikleri / dinamik ML)",
            existing_real_data="5 tarihsel yağış epizotu (Hopa, Beşikdüzü, Perşembe, Kaptanpaşa, Doğankent; Open-Meteo ERA5)",
            label_adequacy="Çok yetersiz: yalnızca 5 tarihli epizot (3 epizot engelli); 0 negatif yağış fırtınası",
            spatial_coverage="Doğu Karadeniz 5 nokta",
            candidate_models="Yağış I-D ampirik eşiği, öncül yağış + toprak nemi GBDT",
            readiness_status="LABEL_INSUFFICIENT",
            critical_gaps="Saatlik/günlük kesin tarihli en az 50-100+ tetiklenme olayı + heyelansız aşırı yağış negatifleri",
            estimated_additional_transfer="0,5-1,5 GiB (ERA5 ulusal günlük/saatlik yağış ortak arşivi)",
            recommended_compute_env="Yerel CPU",
            next_step="Tarihli olay kataloğu genişletmesi + ortak ERA5 yağış & SSMI toprak nemi bağlantısı",
            next_transition_gate="Kronolojik ayrım ile yanlış alarm / kaçırılan olay (FAR/POD) ölçümü",
        ),
        ModelReadinessEntry(
            product_id="LS-P4",
            hazard="landslide",
            hazard_tr="Heyelan",
            product_type="physical_simulation",
            target_product_tr="Fiziksel yamaç kararlılığı (Infinite Slope / TRIGRS / Newmark)",
            existing_real_data="30m DEM + SoilGrids 250m yüzey tekstürü (kohezyon/sürtünme açısı/derinlik yok)",
            label_adequacy="Saha geoteknik parametreleri (c', phi', z, Ks) ve boşluk suyu basıncı yok",
            spatial_coverage="0/81 il geoteknik veri",
            candidate_models="Infinite Slope, TRIGRS, Newmark (girdi engelli)",
            readiness_status="PHYSICAL_INPUTS_INSUFFICIENT",
            critical_gaps="Ölçülmüş geoteknik toprak derinliği, kohezyon, içsel sürtünme açısı ve hidrolik iletkenlik",
            estimated_additional_transfer="Saha ölçümü / kurumsal (açık dijital veri yok)",
            recommended_compute_env="Yerel CPU (yerel saha vakası)",
            next_step="Geoteknik parametre varsayımı yasaktır; yalnız saha verisi olan akademik vakalarda",
            next_transition_gate="Doğrulanmış sondaj / laboratuvar geoteknik veri seti",
        ),
        # 4. METEOROLOGY
        ModelReadinessEntry(
            product_id="MET-P1",
            hazard="meteorology",
            hazard_tr="Meteorolojik Afetler",
            product_type="static_susceptibility",
            target_product_tr="Ulusal sıcaklık/yağış klimatolojisi & aşırı indeksler (ETCCDI)",
            existing_real_data="59 GHCN-Daily (1991-2025, 9/177 WMO tam), 150 ISD metadata (7 pilot), ERA5 smoke 1-3/3",
            label_adequacy="WMO >=24/30 tam yıl şartı yalnız 9/177 seride (PRCP=0); ulusal 35y ERA5 0/105",
            spatial_coverage="78/81 il istasyon metadata; 54/81 GHCN; 0/81 ulusal 35y ERA5 grid",
            candidate_models="ETCCDI ampirik yüzdelikler, GEV/GPD aşırı değer istatistiği",
            readiness_status="TEMPORAL_SUPPORT_INSUFFICIENT",
            critical_gaps="35 yıllık ulusal ERA5 günlük istatistiklerinin (105/105) tamamlanması",
            estimated_additional_transfer="1,1-1,25 GiB (MET-3 35y ERA5 günlük ulusal tamamlama)",
            recommended_compute_env="Colab / Kaggle CPU (CDS çekimi) + Yerel CPU",
            next_step="Kullanıcı onayıyla 35 yıllık ulusal ERA5 günlük ediniminin tamamlanması",
            next_transition_gate="105/105 ulusal ERA5 günlük dosyasının SHA-256 doğrulaması ve 1991-2020 baseline freeze",
        ),
        ModelReadinessEntry(
            product_id="MET-P2",
            hazard="meteorology",
            hazard_tr="Meteorolojik Afetler",
            product_type="probabilistic_forecast",
            target_product_tr="Sıcaklık & rüzgâr NWP ensemble kalibrasyonu (EMOS / Quantile Mapping)",
            existing_real_data="16 GFS günü (n=227 T2m, 228 rüzgâr) + 8 tam 31-üyeli GEFS günü (n=20) + 14 ISD istasyon-yıl",
            label_adequacy="Pilot doğrulama var (GEFS Spread/Skill=0.207); kalibrasyon eğitimi için gün sayısı çok az",
            spatial_coverage="7 ISD pilot istasyonu (ulusal 81 il değil)",
            candidate_models="Persistence, Klimatoloji, EMOS, Quantile Mapping, Gradient Boosting",
            readiness_status="DATA_COMPLETION_REQUIRED",
            critical_gaps="En az 1-3 yıllık eşleşmiş GEFS/IFS reforecast + tam 71-il ISD saatlik gözlem arşivi",
            estimated_additional_transfer="1,5-3,0 GiB (ISD 71 il 3-5 yıl + GEFS reforecast/arşiv örnekleri)",
            recommended_compute_env="Yerel CPU / Kaggle CPU",
            next_step="ISD ulusal istasyon gözlem tamamlama + çok-mevsimli GEFS/GFS arşiv eşleştirmesi",
            next_transition_gate="En az 365+ bağımsız tahmin başlatma günü üzerinde CRPS/Brier iyileşmesi",
        ),
        ModelReadinessEntry(
            product_id="MET-P3",
            hazard="meteorology",
            hazard_tr="Meteorolojik Afetler",
            product_type="probabilistic_forecast",
            target_product_tr="Aşırı yağış & konvektif ortam (dolu, hortum, fırtına) tahmini",
            existing_real_data="4 konvektif vaka profili (Giresun, Edirne, Çankırı, Kütahya) + MGM 2023/2025 toplu özet",
            label_adequacy="0 olay-bazlı lisanslı etiket (ESWD/MGM/AFAD kapalı); 0 negatif etiket",
            spatial_coverage="4 pilot vaka noktası",
            candidate_models="CAPE/Shear fiziksel ortam endeksi; etiketle Logistic Regression / GBDT",
            readiness_status="LABEL_INSUFFICIENT",
            critical_gaps="Lisanslı tarih/konum bazlı şiddetli hava olay envanteri (ESWD/MGM) ve radar/yıldırım verisi",
            estimated_additional_transfer="Kurumsal lisans + 1-2 GiB (ERA5 basınç seviyesi / konvektif ortam)",
            recommended_compute_env="Kaggle CPU",
            next_step="ESWD/MGM akademik araştırma veri anlaşması veya açık ERA5 konvektif ortam klimatolojisi",
            next_transition_gate="En az 200+ doğrulanmış şiddetli hava olayı ve mevsimsel/mekânsal holdout",
        ),
        ModelReadinessEntry(
            product_id="MET-P4",
            hazard="meteorology",
            hazard_tr="Meteorolojik Afetler",
            product_type="dynamic_hazard",
            target_product_tr="Kar/kış tehlikeleri, sis ve atmosferik toz (CAMS)",
            existing_real_data="59 GHCN SNWD, 14 ISD görüş/present-weather, Kütahya donan yağmur; CAMS ADS METADATA_ONLY",
            label_adequacy="GHCN kar derinliği raporlama yanlılığı yüksek; CAMS toz/aerosol verisi yok",
            spatial_coverage="7 ISD pilot istasyonu; CAMS 0/81 il",
            candidate_models="Fiziksel donma-yağmuru / görüş eşikleri, CAMS ensemble kalibrasyonu",
            readiness_status="LICENSE_OR_ACCESS_BLOCKED",
            critical_gaps="CAMS ADS API kimlik doğrulaması ve ulusal MGM kar/sis gözlemleri",
            estimated_additional_transfer="300-800 MiB (CAMS ADS toz + ISD tüm istasyonlar)",
            recommended_compute_env="Yerel CPU",
            next_step="CAMS ADS açık API hesabı onayı ve tüm Türkiye ISD görüş/hava durumu çekimi",
            next_transition_gate="CAMS ADS doğrulanmış AOD/PM10 serisi + istasyon PM10/görüş çapraz doğrulaması",
        ),
        ModelReadinessEntry(
            product_id="MET-P5",
            hazard="meteorology",
            hazard_tr="Meteorolojik Afetler",
            product_type="official_warning",
            target_product_tr="Canlı meteorolojik tahmin (Open-Meteo) ve resmî uyarı (MGM)",
            existing_real_data="LIVE-1/2 Open-Meteo 5 pilot nokta (240 tahmin, strict_as_of_eligible=false)",
            label_adequacy="Dış sağlayıcı çıktısı; kalibrasyon ve resmî uyarı yetkisi yok",
            spatial_coverage="5/81 il ayrık pilot noktası",
            candidate_models="Kapsam dışı (MGM resmî uyarı yetkisi)",
            readiness_status="LICENSE_OR_ACCESS_BLOCKED",
            critical_gaps="MGM resmî uyarı API yetkisi ve strict as-of arşivleme",
            estimated_additional_transfer="<10 MiB/gün (canlı akış)",
            recommended_compute_env="API Worker",
            next_step="Fail-closed MGM sınırı korunur; Open-Meteo yalnızca araştırma önizlemesi kalır",
            next_transition_gate="Resmî MGM protokolü olmadan uyarı kapalı",
        ),
        # 5. DROUGHT
        ModelReadinessEntry(
            product_id="DR-P1",
            hazard="drought",
            hazard_tr="Kuraklık",
            product_type="probabilistic_forecast",
            target_product_tr="Ulusal aylık kuraklık indeksi tahmini (SPI/SPEI/SSMI/SRI V2/V3)",
            existing_real_data="444 ay ERA5-Land (1989-2025, 8.258 kara hücresi, %98,94 TR), aktif SPI/SPEI/SSMI V2 & SRI V3 (ECMWF 00:00 UTC hatası onarılmış)",
            label_adequacy="Sürekli fiziksel indeks hedefi tam (420-444 ay); 1991-2020 referans + 2021-2025 kronolojik test hazır (etkin bağımsız zaman örneği ~140-420 ay)",
            spatial_coverage="81/81 il (%98,94 ulusal kara alanı, 115 HydroBASINS L6)",
            candidate_models="Persistence, Seasonal Climatology, AR/ARIMA, LightGBM / XGBoost (hafif tablo)",
            readiness_status="READY_FOR_RESEARCH_BASELINE",
            critical_gaps="C3S mevsimsel dinamik ensemble tahmini eksik; indeks hesabı ≠ geleceği öngörme; grid hücreleri bağımsız zaman örneği değildir",
            estimated_additional_transfer="0 B (mevcut onarılmış V2/V3 NPZ arşivi ile hemen başlanabilir)",
            recommended_compute_env="Yerel CPU (il/havza & grid tabanlı AR/GBDT)",
            next_step="MODEL-01'de 1-6 ay lead-time için Persistence/Climatology/AR/GBDT kronolojik doğrulaması",
            next_transition_gate="2021-2025 kronolojik holdout üzerinde Persistence ve Climatology'ye göre pozitif skill score (CRPSS/MAE)",
        ),
        ModelReadinessEntry(
            product_id="DR-P2",
            hazard="drought",
            hazard_tr="Kuraklık",
            product_type="probabilistic_forecast",
            target_product_tr="Mevsimsel ensemble kalibrasyonu (C3S) & zamansal derin modeller (LSTM)",
            existing_real_data="ERA5-Land 444 ay hedef serisi hazır; C3S mevsimsel hindcast = 0 B (REQUEST_NOT_SUBMITTED)",
            label_adequacy="Tekil aylık zaman serisinde 420 ay derin LSTM için sınırlı etkin bağımsız örnek (~35 yıl)",
            spatial_coverage="81/81 il hedef var; C3S tahmin girdisi 0/81 il",
            candidate_models="C3S EMOS / Quantile Mapping kalibrasyonu; yalnız panel/transfer kanıtıyla hafif LSTM",
            readiness_status="DATA_COMPLETION_REQUIRED",
            critical_gaps="C3S Seasonal Forecast hindcast (SEAS5) 1993-2025 indirilmesi ve strict as-of yayın zamanı",
            estimated_additional_transfer="1,0-2,5 GiB (C3S SEAS5 aylık mevsimsel hindcast Türkiye kutusu)",
            recommended_compute_env="Kaggle CPU / Kaggle GPU (panel zamansal model deneyleri)",
            next_step="C3S SEAS5 aylık hindcast edinim planı (kullanıcı onayıyla)",
            next_transition_gate="C3S 1993-2025 hindcast doğrulaması + 35 yıllık leave-one-year-out / kronolojik CRPSS",
        ),
        ModelReadinessEntry(
            product_id="DR-P3",
            hazard="drought",
            hazard_tr="Kuraklık",
            product_type="dynamic_hazard",
            target_product_tr="Flaş kuraklık (Flash Drought — EDDI / SESR pentad)",
            existing_real_data="Motor hazır (pentad roundtrip 0.0); Konya günlük ERA5-Land CDS isteği kuyrukta",
            label_adequacy="Gerçek günlük/pentad ERA5-Land zaman serisi henüz edinilmedi",
            spatial_coverage="0/81 il (Konya pilotu PENDING_PROVIDER_QUEUE)",
            candidate_models="EDDI / SESR pentad izleme, GBDT flaş kuraklık başlangıç sınıflandırıcısı",
            readiness_status="TEMPORAL_SUPPORT_INSUFFICIENT",
            critical_gaps="Günlük ERA5-Land toprak nemi + ET0 ulusal/bölgesel serisi",
            estimated_additional_transfer="1,0-2,0 GiB (günlük ERA5-Land / ortak MET-3 günlük arşivi)",
            recommended_compute_env="Colab / Kaggle CPU",
            next_step="Ortak ulusal günlük ERA5 edinimi ile entegre pentad serisi üretimi",
            next_transition_gate="En az 20 yıllık günlük/pentad seride doğrulanmış flaş kuraklık epizotları",
        ),
        ModelReadinessEntry(
            product_id="DR-P4",
            hazard="drought",
            hazard_tr="Kuraklık",
            product_type="impact_estimation",
            target_product_tr="İl/havza tarımsal verim ve hidrolojik kuraklık etki tahmini",
            existing_real_data="World Bank WDI ulusal 34 yıl tahıl serisi + 5 MODIS tarım pilotu + 5 JRC göl ROI",
            label_adequacy="İl bazlı TÜİK verim serisi ve DSİ baraj/akım verisi yok (ulusal 34 satır yetersiz)",
            spatial_coverage="Ulusal 1 makro seri + 3-5 MODIS pilotu (81 il tarım verisi yok)",
            candidate_models="Panel regresyon, Regularized Linear / GBDT",
            readiness_status="VALIDATION_DATA_INSUFFICIENT",
            critical_gaps="TÜİK 81 il ürün verimi (1991-2025) + sulama maskesi + DSİ baraj/akım gözlemleri",
            estimated_additional_transfer="5-50 MiB (TÜİK açık il tarım tabloları + tüm TR MODIS)",
            recommended_compute_env="Yerel CPU",
            next_step="TÜİK 81 il açık tarım istatistikleri derlemesi ve ulusal MODIS genişlemesi",
            next_transition_gate="81 il x 20+ yıl panel verisinde il-dışı (leave-province-out) verim doğrulaması",
        ),
        # 6. AVALANCHE
        ModelReadinessEntry(
            product_id="AV-P1",
            hazard="avalanche",
            hazard_tr="Çığ",
            product_type="static_susceptibility",
            target_product_tr="Topografik potansiyel başlangıç alanı (PRA) duyarlılığı — 6 dağlık pilot",
            existing_real_data="19 DEM paftası (11 öncelikli dağlık, 77 türetim), 643 PRA poligonu, WorldCover, 36 MODIS/S2 sahnesi",
            label_adequacy="PRA fiziksel/topografik adaydır, gerçek çığ olayı etiketi değildir; 0 gözlenmiş yayılım izi",
            spatial_coverage="%14,48 tam fiziksel destek (6 dağlık pilot); %85,52 UNASSESSED",
            candidate_models="Bühler/Veitinger bulanık topografik PRA (kural tabanlı, ML değil)",
            readiness_status="READY_FOR_LIMITED_PILOT_MODEL",
            critical_gaps="Gözlenmiş çığ başlangıç poligonlarıyla nicel doğrulama ve ulusal dağlık DEM tamamlama",
            estimated_additional_transfer="0 B (6 pilot hazır); ulusal dağlık DEM için ~800 MiB",
            recommended_compute_env="Yerel CPU",
            next_step="Topografik PRA duyarlılık analizi (gerçek olay etiketi iddiası olmadan)",
            next_transition_gate="En az 50+ bağımsız gözlenmiş çığ başlangıç poligonu ile doğrulama",
        ),
        ModelReadinessEntry(
            product_id="AV-P2",
            hazard="avalanche",
            hazard_tr="Çığ",
            product_type="probabilistic_forecast",
            target_product_tr="Denetimli ML çığ tahmini (RF / Gradient Boosting)",
            existing_real_data="11 kanonik tarihsel olay (1850s-2009), 4.320 saatlik ERA5-Land (3 kış epizodu)",
            label_adequacy="Kritik yetersiz: 0/11 eğitim adayı (tarih/konum/uyum eksik); 0 negatif etiket",
            spatial_coverage="6 dağlık pilot (%14,48)",
            candidate_models="Random Forest / Gradient Boosting (etiket yetersizliği nedeniyle engelli)",
            readiness_status="LABEL_INSUFFICIENT",
            critical_gaps="AFAD TABB / literatür tabanlı kesin tarihli ve konumlu 200+ çığ olayı + çığsız kar günleri",
            estimated_additional_transfer="Kurumsal (AFAD TABB / MGM kar istasyonu)",
            recommended_compute_env="Yerel CPU (etiket tamamlanınca)",
            next_step="AFAD TABB / akademik çığ kataloğu erişimi sağlanana kadar ML eğitimi başlatılmaz",
            next_transition_gate="En az 100+ kesin tarihli olay + doğrulanmış kar-günü gözlem fırsatı",
        ),
        ModelReadinessEntry(
            product_id="AV-P3",
            hazard="avalanche",
            hazard_tr="Çığ",
            product_type="physical_simulation",
            target_product_tr="Fiziksel kar paketi (SNOWPACK) & dinamik yayılım (AvaFrame / Voellmy)",
            existing_real_data="643 PRA, D8 geometrik alpha-beta zarfları (kalibre edilmemiş); 0 kar profili, 0 gözlenmiş iz",
            label_adequacy="Zayıf katman / kar paketi stratigrafisi ve gözlenmiş yayılım izi (footprint) yok",
            spatial_coverage="6 dağlık pilot (kalibrasyon verisi 0/6)",
            candidate_models="SNOWPACK / Crocus, ampirik alpha-beta, AvaFrame com1DFA (engelli)",
            readiness_status="PHYSICAL_INPUTS_INSUFFICIENT",
            critical_gaps="MGM otomatik kar istasyonları (kar derinliği/SWE/radyasyon), zayıf katman profili ve gerçek yayılım izleri",
            estimated_additional_transfer="50-200 MiB (saatlik meteoroloji + yüksek çözünürlüklü pilot DEM)",
            recommended_compute_env="Yerel CPU / Fiziksel Simülasyon",
            next_step="Yabancı eşikler Türkiye'de resmî eşik sunulmaz; gözlenmiş yayılım izi derlemesi beklenir",
            next_transition_gate="En az 10+ haritalanmış gerçek çığ yayılım izi ile Voellmy sürtünme kalibrasyonu",
        ),
        ModelReadinessEntry(
            product_id="AV-P4",
            hazard="avalanche",
            hazard_tr="Çığ",
            product_type="official_warning",
            target_product_tr="Resmî çığ uyarısı ve tehlike bölgesi",
            existing_real_data="Yalnızca araştırma amaçlı maruziyet katmanı (OSM/WorldPop)",
            label_adequacy="Resmî uyarı verisi ve yetkisi yok",
            spatial_coverage="0/81 il resmî yetki",
            candidate_models="Kapsam dışı (AFAD / MGM resmî yetkisi)",
            readiness_status="LICENSE_OR_ACCESS_BLOCKED",
            critical_gaps="AFAD/MGM resmî çığ bülteni ve yasal yetki",
            estimated_additional_transfer="0 B (yetki kilitli)",
            recommended_compute_env="Uygulanamaz",
            next_step="Resmî uyarı ayrımı korunur",
            next_transition_gate="Resmî kurumsal protokol olmadan kapalı",
        ),
        # 7. TSUNAMI
        ModelReadinessEntry(
            product_id="TS-P1",
            hazard="tsunami",
            hazard_tr="Tsunami",
            product_type="physical_simulation",
            target_product_tr="Analitik sismik kaynak deformasyonu (Okada / Tanioka-Satake / Kajiura)",
            existing_real_data="90 USGS M>=6 olayı, 2020 Samos & 2017 Bodrum-Kos moment tensörleri, 5/5 analitik benchmark PASS",
            label_adequacy="Analitik fiziksel model; homojen kayma (uniform slip) varsayımı sınırlaması açık",
            spatial_coverage="28 kıyı ili / 4 deniz sistemi (Ege, Akdeniz, Marmara, Karadeniz)",
            candidate_models="Okada (1985), Tanioka-Satake (1996), Kajiura (1963)",
            readiness_status="READY_FOR_RESEARCH_BASELINE",
            critical_gaps="Sonlu fay (finite-fault) kayma dağılımı ve denizaltı heyelan kaynakları",
            estimated_additional_transfer="0-10 MiB (USGS finite-fault JSON modelleri)",
            recommended_compute_env="Yerel CPU",
            next_step="MODEL-01'de tarihsel sonlu-fay duyarlılık kütüphanesi genişletmesi",
            next_transition_gate="Tarihsel DART/mareograf dalga formlarıyla kaynak ters-çözüm karşılaştırması",
        ),
        ModelReadinessEntry(
            product_id="TS-P2",
            hazard="tsunami",
            hazard_tr="Tsunami",
            product_type="physical_simulation",
            target_product_tr="Açık deniz / şelf 2B LSWE dalga yayılımı ve varış süresi",
            existing_real_data="GEBCO_2020 (15s), EMODnet DTM 2024 (4 havza), 5 GEBCO pilot koşusu, 273 tarihsel olay (814 run-up)",
            label_adequacy="Varış süresi doğrulaması çok dar (2020 Samos n=3, MAE=16,33 dk); run-up=NULL",
            spatial_coverage="4 deniz havzası açık deniz (boğaz/liman çözünürlüğü yetersiz)",
            candidate_models="2B LSWE (staggered FD), Dijkstra su-içi varış süresi, GeoClaw (NLSWE)",
            readiness_status="READY_FOR_LIMITED_PILOT_MODEL",
            critical_gaps="Yüksek çözünürlüklü kıyı/liman batimetrisi, daha fazla mareograf dalga formu doğrulaması",
            estimated_additional_transfer="100-400 MiB (EMODnet tam Türkiye kıyıları + tarihsel mareograf serileri)",
            recommended_compute_env="Yerel CPU (LSWE) / Kaggle CPU veya HPC (GeoClaw AMR)",
            next_step="2017 Bodrum-Kos & 2020 Samos çok-istasyonlu mareograf dalga formu doğrulaması",
            next_transition_gate="En az 10+ mareograf kaydında varış süresi ve ilk dalga genliği doğrulaması",
        ),
        ModelReadinessEntry(
            product_id="TS-P3",
            hazard="tsunami",
            hazard_tr="Tsunami",
            product_type="physical_simulation",
            target_product_tr="Nonlineer kıyı su basması (NLSWE / GeoClaw / AMR wetting-drying)",
            existing_real_data="51/51 Copernicus DEM GLO-30 DSM (çıplak zemin değil); dikey datum uzlaştırması YOK",
            label_adequacy="IoU=NULL; 0 doğrulanmış datum dönüşümü; 0 LiDAR çıplak zemin DTM",
            spatial_coverage="0/28 kıyı ili su basması modeline hazır",
            candidate_models="GeoClaw / COMCOT / NLSWE grid-nesting & wetting-drying (girdi engelli)",
            readiness_status="PHYSICAL_INPUTS_INSUFFICIENT",
            critical_gaps="Dikey datum uzlaştırma (MSL/LAT/WGS84/EGM2008), <=1-5 m LiDAR DTM, liman batimetrisi",
            estimated_additional_transfer="Kurumsal / >5 GiB (açık kaynakta yok)",
            recommended_compute_env="Harici HPC / GeoClaw Fortran+OpenMP",
            next_step="Dikey datum dönüşüm ağı ve yerel kıyı DTM edinilmeden su basması tahmini yapılmaz",
            next_transition_gate="Doğrulanmış datum dönüşümü + 2020 Sığacık saha run-up/su basması IoU doğrulaması",
        ),
        ModelReadinessEntry(
            product_id="TS-P4",
            hazard="tsunami",
            hazard_tr="Tsunami",
            product_type="official_warning",
            target_product_tr="Canlı mareograf izleme (IOC) ve resmî tsunami erken uyarısı",
            existing_real_data="LIVE-1/2 UNESCO IOC 60 katalog + 2 istasyonda 1.425 ölçüm (bodr, sino; UNVERIFIED_STATION_DATUM)",
            label_adequacy="Mareograf ölçümü tek başına tsunami tahmin yeterliliği değildir",
            spatial_coverage="2/28 kıyı ili canlı ölçüm (Muğla, Sinop)",
            candidate_models="Kapsam dışı (KOERI-RETMC / AFAD / NEAMTWS resmî yetkisi)",
            readiness_status="LICENSE_OR_ACCESS_BLOCKED",
            critical_gaps="TUDES/KOERI resmi istasyon ağı, doğrulanmış datum ve resmî uyarı yetkisi",
            estimated_additional_transfer="<5 MiB/gün (canlı IOC akışı)",
            recommended_compute_env="API Worker",
            next_step="Fail-closed uyarı ayrımı ve UNVERIFIED_STATION_DATUM etiketi korunur",
            next_transition_gate="Resmî kurumsal protokol olmadan uyarı kapalı",
        ),
        # 8. WILDFIRE
        ModelReadinessEntry(
            product_id="WF-P1",
            hazard="wildfire",
            hazard_tr="Orman Yangını",
            product_type="probabilistic_forecast",
            target_product_tr="Muğla pilotu yangın duyarlılığı & başlangıç olasılığı (LR/RF/XGBoost/FWI)",
            existing_real_data="Kaggle bağımsız denetimli 8.189 VIIRS çifti (8.184 tam PASS, 0 bozuk/eksik/mükerrer), 229/813 hücre (199/651 gözlemli), 30m DEM, Muğla 2021-2025",
            label_adequacy="8.189 VIIRS çifti bağımsız yangın olayı değildir; WF-DATASET-R2 bilimsel uzlaştırma & swath/bulut/feature bağlantısı devam ediyor",
            spatial_coverage="1/81 il (yalnızca Muğla TR-48 pilotu)",
            candidate_models="FWI tabanlı referans, Logistic Regression, Random Forest, XGBoost, LightGBM",
            readiness_status="PENDING_WILDFIRE_DATASET",
            critical_gaps="WF-DATASET-R2 uzlaştırma tamamlanması, gözlem fırsatı (swath/bulut) ve strict as-of feature eşleşmesi",
            estimated_additional_transfer="0 B (Kaggle/Drive mevcut; WF-DATASET-R2'ye müdahale edilmez)",
            recommended_compute_env="Kaggle CPU / Yerel CPU (WF-DATASET-R2 sonrası)",
            next_step="WF-DATASET-R2 sonuçlandıktan sonra Muğla kronolojik holdout ile FWI + LR/RF/XGBoost",
            next_transition_gate="WF-DATASET-R2 kabul raporu + olay-kümelemeli bağımsız yangın sayısı + 0 veri sızıntısı",
        ),
        ModelReadinessEntry(
            product_id="WF-P2",
            hazard="wildfire",
            hazard_tr="Orman Yangını",
            product_type="static_susceptibility",
            target_product_tr="Ulusal 81 il orman yangını tehlike/duyarlılık modeli",
            existing_real_data="Yalnızca Muğla TR-48 pilotu; 80 ilde VIIRS/OGM birleştirilmiş eğitim verisi yok",
            label_adequacy="Muğla dışı 80 ilde doğrulanmış eğitim/doğrulama etiketi yok",
            spatial_coverage="1/81 il (Muğla)",
            candidate_models="FWI + RF / XGBoost / LightGBM (ulusal kapsam engelli)",
            readiness_status="SPATIAL_SUPPORT_INSUFFICIENT",
            critical_gaps="Ulusal VIIRS genişlemesi (henüz başlatılmaz), OGM yangın envanteri, ulusal yanıcı madde/CORINE",
            estimated_additional_transfer="3-8 GiB (ulusal çok-yıllı VIIRS + ERA5 FWI + CORINE/WorldCover; onay bekler)",
            recommended_compute_env="Kaggle CPU / Kaggle GPU",
            next_step="Önce Muğla WF-DATASET-R2 ve pilot baseline tamamlanır; sonra ulusal genişleme kararı",
            next_transition_gate="Muğla pilot başarısı + farklı iklim bölgelerinden bağımsız il holdout verisi",
        ),
        ModelReadinessEntry(
            product_id="WF-P3",
            hazard="wildfire",
            hazard_tr="Orman Yangını",
            product_type="event_detection",
            target_product_tr="Canlı aktif yangın tespiti (NASA FIRMS) ve resmî uyarı",
            existing_real_data="NASA FIRMS adaptörü hazır, AUTH_REQUIRED (MAP_KEY kullanıcı onayı kilitli)",
            label_adequacy="Aktif termal anomali tespiti ≠ yangın başlangıç tahmini",
            spatial_coverage="0/81 il canlı akış (MAP_KEY kilitli)",
            candidate_models="Uydu termal anomali tespiti (NASA FIRMS; resmî uyarı OGM/AFAD yetkisindedir)",
            readiness_status="LICENSE_OR_ACCESS_BLOCKED",
            critical_gaps="NASA FIRMS MAP_KEY kullanıcı onayı ve OGM/AFAD resmî uyarı ayrımı",
            estimated_additional_transfer="<5 MiB/gün (onaylı canlı akış)",
            recommended_compute_env="API Worker",
            next_step="Kullanıcı onayıyla FIRMS MAP_KEY salt okunur izleme; resmî uyarı ayrı tutulur",
            next_transition_gate="MAP_KEY erişim doğrulaması ve termal anomali ≠ resmi uyarı etiketi",
        ),
    ]
    # Validate all enums strictly
    for item in entries:
        assert item.hazard in ALLOWED_HAZARDS, f"Invalid hazard: {item.hazard}"
        assert item.product_type in ALLOWED_PRODUCT_TYPES, f"Invalid product_type: {item.product_type}"
        assert item.readiness_status in ALLOWED_READINESS_STATUSES, f"Invalid status: {item.readiness_status}"
    return entries


def build_81_province_coverage_matrix() -> list[dict[str, Any]]:
    """Build explicit 81-province x 8-hazard x 7-coverage-dimension audit matrix.

    Strictly separates:
      1. geo_reference_coverage (81 provinces via geoBoundaries ADM1 TUR)
      2. historical_event_coverage
      3. physical_variable_coverage
      4. high_res_terrain_coverage
      5. real_training_sample_coverage
      6. independent_validation_coverage
      7. live_data_coverage

    Never classifies provinces without data as zero-risk (`UNASSESSED_NO_DATA`).
    """
    rows: list[dict[str, Any]] = []
    for prov in TURKEY_PROVINCES_81:
        code = prov.province_code
        is_coastal = code in COASTAL_28_PROVINCE_CODES
        is_av_pilot = code in AVALANCHE_PILOT_PROVINCE_CODES
        is_met_live = code in MET_LIVE_PILOT_PROVINCE_CODES
        is_ls_pilot = code in LANDSLIDE_EBS_PILOT_PROVINCE_CODES
        is_eq_pilot = code in EARTHQUAKE_AEGEAN_PILOT_PROVINCE_CODES
        is_dr_modis = code in DROUGHT_MODIS_PILOT_PROVINCE_CODES
        is_wf_pilot = code in WILDFIRE_PILOT_PROVINCE_CODES
        is_ts_live = code in TSUNAMI_LIVE_MEASUREMENT_PROVINCE_CODES

        hazard_profiles = {
            "earthquake": {
                "geo_reference": "COVERED_81",
                "historical_events": "PILOT_DENSE" if is_eq_pilot else "REGIONAL_OPEN_CATALOG",
                "physical_variables": "PILOT_ESHM20_AND_FAULTS" if is_eq_pilot else "PARTIAL_GEM_FAULTS_ONLY",
                "high_res_terrain": "PILOT_30M_MUGLA" if code == "48" else "UNASSESSED_NO_VS30",
                "training_samples": "PILOT_AFTERSHOCK_SEQUENCES" if is_eq_pilot else "INSUFFICIENT_LOCAL_CATALOG",
                "independent_validation": "PILOT_CHRONOLOGICAL_ONLY" if is_eq_pilot else "UNASSESSED_NO_DATA",
                "live_data": "OPEN_USGS_M25_PLUS",
            },
            "flood": {
                "geo_reference": "COVERED_81_HYDROBASINS",
                "historical_events": "CEMS_PILOT_2_EVENTS_ONLY" if code in {"37", "57"} else "LICENSE_BLOCKED_OR_NONE",
                "physical_variables": "STATIC_BASIN_ONLY_NO_DISCHARGE",
                "high_res_terrain": "PILOT_30M_DEM" if code in {"48", "53"} else "UNASSESSED_NO_DTM",
                "training_samples": "INSUFFICIENT_0_NEGATIVES",
                "independent_validation": "UNASSESSED_NO_DATA",
                "live_data": "LOCKED_DSI_GLOFAS_GPM",
            },
            "landslide": {
                "geo_reference": "COVERED_81",
                "historical_events": "PILOT_EBS_ZENODO_1211" if is_ls_pilot else "UNASSESSED_NO_DATA",
                "physical_variables": "PILOT_DEM_SOILGRIDS_5_EPISODES" if is_ls_pilot else "UNASSESSED_NO_DATA",
                "high_res_terrain": "PILOT_30M_SLOPE_UNITS" if code == "53" else "UNASSESSED_NO_DATA",
                "training_samples": "PILOT_PU_ONLY_0_NEGATIVES" if is_ls_pilot else "UNASSESSED_NO_DATA",
                "independent_validation": "SPATIAL_BLOCK_PENDING" if is_ls_pilot else "UNASSESSED_NO_DATA",
                "live_data": "NONE_STATIC_ONLY",
            },
            "meteorology": {
                "geo_reference": "COVERED_81",
                "historical_events": "AGGREGATE_MGM_ONLY_NO_EVENT_TABLE",
                "physical_variables": "GHCN_ISD_METADATA_NO_35Y_ERA5",
                "high_res_terrain": "UNASSESSED_NO_NATIONAL_30M_DEM",
                "training_samples": "PILOT_16D_GFS_8D_GEFS" if is_met_live else "INSUFFICIENT_ERA5_0_OF_105",
                "independent_validation": "PILOT_ISD_7_STATIONS" if is_met_live else "UNASSESSED_NO_DATA",
                "live_data": "OPEN_METEO_5_PILOT_POINTS" if is_met_live else "NO_LIVE_PILOT_POINT",
            },
            "drought": {
                "geo_reference": "COVERED_81_ERA5_LAND_010DEG",
                "historical_events": "NATIONAL_SPI_SPEI_SSMI_SRI_1989_2025",
                "physical_variables": "ERA5_LAND_444M_PLUS_MODIS_PILOT" if is_dr_modis else "ERA5_LAND_444M_NATIONAL",
                "high_res_terrain": "NOT_PRIMARY_010DEG_GRID",
                "training_samples": "READY_420M_INDEX_SERIES_NO_C3S",
                "independent_validation": "CHRONOLOGICAL_2021_2025_NO_TUIK_PROVINCE",
                "live_data": "MONTHLY_OFFLINE_ONLY_NO_LIVE",
            },
            "avalanche": {
                "geo_reference": "COVERED_81",
                "historical_events": "PILOT_11_EVENTS_0_TRAINABLE" if is_av_pilot else "UNASSESSED_NO_DATA",
                "physical_variables": "PILOT_ERA5L_3_EPISODES_36_S2" if is_av_pilot else "UNASSESSED_NO_DATA",
                "high_res_terrain": "PILOT_30M_11_TILES_643_PRA" if is_av_pilot else "UNASSESSED_85PCT_NATIONAL",
                "training_samples": "INSUFFICIENT_0_OF_11_TRAINABLE",
                "independent_validation": "UNASSESSED_NO_FOOTPRINTS",
                "live_data": "LOCKED_MGM_AFAD",
            },
            "tsunami": {
                "geo_reference": "COASTAL_28_RECONCILED" if is_coastal else "INLAND_NOT_APPLICABLE",
                "historical_events": "NOAA_NCEI_273_REGIONAL_298_TR_RUNUPS" if is_coastal else "INLAND_NOT_APPLICABLE",
                "physical_variables": "GEBCO_EMODNET_NO_DATUM_TRANSFORM" if is_coastal else "INLAND_NOT_APPLICABLE",
                "high_res_terrain": "COASTAL_51_GLO30_DSM_NO_LIDAR_DTM" if is_coastal else "INLAND_NOT_APPLICABLE",
                "training_samples": "ANALYTICAL_OKADA_LSWE_5_PILOTS" if is_coastal else "INLAND_NOT_APPLICABLE",
                "independent_validation": "LIMITED_2020_SAMOS_N3_ARRIVAL" if code in {"09", "35", "48"} else ("UNASSESSED_NO_DATA" if is_coastal else "INLAND_NOT_APPLICABLE"),
                "live_data": "IOC_LIVE_MEASUREMENT_PILOT" if is_ts_live else ("IOC_CATALOG_ONLY_NO_SERIES" if is_coastal else "INLAND_NOT_APPLICABLE"),
            },
            "wildfire": {
                "geo_reference": "COVERED_81",
                "historical_events": "PILOT_MUGLA_8189_VIIRS_KAGGLE" if is_wf_pilot else "UNASSESSED_NO_DATA",
                "physical_variables": "PILOT_MUGLA_ERA5_DEM_WF_R2_PENDING" if is_wf_pilot else "UNASSESSED_NO_DATA",
                "high_res_terrain": "PILOT_30M_MUGLA_COG" if is_wf_pilot else "UNASSESSED_NO_DATA",
                "training_samples": "PENDING_WF_DATASET_R2" if is_wf_pilot else "UNASSESSED_NO_DATA",
                "independent_validation": "PENDING_WF_DATASET_R2" if is_wf_pilot else "UNASSESSED_NO_DATA",
                "live_data": "LOCKED_FIRMS_MAP_KEY",
            },
        }

        for hazard in ALLOWED_HAZARDS:
            prof = hazard_profiles[hazard]
            rows.append(
                {
                    "province_code": prov.province_code,
                    "iso_code": prov.iso_code,
                    "province_name_tr": prov.name_tr,
                    "hazard": hazard,
                    **prof,
                }
            )
    return rows


def run_audit(write_outputs: bool = True) -> dict[str, Any]:
    """Execute read-only MODEL-00 audit and optionally write JSON/CSV matrices."""
    specs = default_local_artifact_specs()
    verified_records = [verify_artifact(spec) for spec in specs]
    readiness_entries = build_model_readiness_matrix()
    province_rows = build_81_province_coverage_matrix()

    artifact_summary: dict[str, int] = {}
    for rec in verified_records:
        artifact_summary[rec.status] = artifact_summary.get(rec.status, 0) + 1

    readiness_summary: dict[str, int] = {}
    for entry in readiness_entries:
        readiness_summary[entry.readiness_status] = (
            readiness_summary.get(entry.readiness_status, 0) + 1
        )

    payload: dict[str, Any] = {
        "schema_version": "afet360.model00.readiness_matrix.v1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "audit_status": "REVIEW_REQUIRED_WITH_LIMITATIONS",
        "model_training_started": False,
        "new_external_transfer_bytes": 0,
        "frontend_source_changes": 0,
        "backend_scientific_engine_changes": 0,
        "migration_changes": 0,
        "hazards_audited": list(ALLOWED_HAZARDS),
        "provinces_audited": len(TURKEY_PROVINCES_81),
        "products_audited": len(readiness_entries),
        "registered_artifact_status_counts": artifact_summary,
        "readiness_status_counts": readiness_summary,
        "products": [asdict(e) for e in readiness_entries],
        "registered_artifacts": [r.to_dict() for r in verified_records],
    }

    if write_outputs:
        reports_dir = REPO_ROOT / "docs" / "reports"
        reports_dir.mkdir(parents=True, exist_ok=True)

        json_path = reports_dir / "model_00_readiness_matrix.json"
        json_path.write_text(
            json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

        csv_path = reports_dir / "model_00_readiness_matrix.csv"
        fieldnames = list(asdict(readiness_entries[0]).keys())
        with csv_path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fieldnames)
            writer.writeheader()
            for entry in readiness_entries:
                writer.writerow(asdict(entry))

        prov_csv_path = reports_dir / "model_00_81_province_coverage.csv"
        prov_fields = list(province_rows[0].keys())
        with prov_csv_path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=prov_fields)
            writer.writeheader()
            writer.writerows(province_rows)

    return payload


if __name__ == "__main__":
    result = run_audit(write_outputs=True)
    print(
        json.dumps(
            {
                "audit_status": result["audit_status"],
                "products_audited": result["products_audited"],
                "provinces_audited": result["provinces_audited"],
                "registered_artifact_status_counts": result[
                    "registered_artifact_status_counts"
                ],
                "readiness_status_counts": result["readiness_status_counts"],
            },
            indent=2,
            ensure_ascii=False,
        )
    )
