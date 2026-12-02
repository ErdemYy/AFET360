type Localized = [tr: string, en: string];
type Reference = [authors: string, year: number, title: string, doi?: string];
type Method = {
  name: Localized;
  capability: string;
  version?: string;
  scope: Localized;
  limits: Localized;
  reference?: Reference;
};

// Descriptions and citations are transcribed from the frozen method and literature documentation.
export const methods: Method[] = [
  { name: ["Katalog uzlaştırma", "Catalogue reconciliation"], capability: "reconciliation", version: "eq2.reconcile.v1",
    scope: ["Sağlayıcı çözümlerini kanonik olay ve eşleşme kanıtına dönüştürür.", "Links provider solutions to canonical events and match evidence."],
    limits: ["Zaman, konum ve büyüklük toleransları ile kaynak önceliğine bağlı. Belirsiz eşleşmeler incelemede kalır.",
      "Depends on time, location and magnitude tolerances and source priority. Ambiguous matches remain under review."] },
  { name: ["Büyüklük–frekans dağılımı", "Magnitude–frequency distribution"], capability: "mc_analysis", version: "eq4.seismicity_analytics.v1",
    scope: ["Katalog büyüklüklerini artımlı ve birikimli frekanslara ayırır.", "Bins catalogue magnitudes into incremental and cumulative frequencies."],
    limits: ["Büyüklük ailesi, yuvarlama ve katalog alt eşiği sonucu etkiler.", "Magnitude family, binning and catalogue floor affect the distribution."],
    reference: ["Gutenberg & Richter", 1944, "Frequency of earthquakes in California", "10.1785/BSSA0340040185"] },
  { name: ["Gutenberg–Richter", "Gutenberg–Richter"], capability: "gutenberg_richter", version: "eq4.gutenberg_richter.aki_utsu.v1",
    scope: ["Mc üzerindeki büyüklüklerden b-değeri ve destek ölçüleri kestirilir.", "Estimates b and its support from magnitudes above Mc."],
    limits: ["Aynı büyüklük ailesi, yeterli örneklem ve geçerli tamlık eşiği gerekir.", "Requires compatible magnitudes, sufficient support and a valid completeness threshold."],
    reference: ["Aki", 1965, "Maximum likelihood estimate of b in the formula log N = a − bM and its confidence limits"] },
  { name: ["Tamlık büyüklüğü (Mc)", "Magnitude of completeness (Mc)"], capability: "mc_analysis", version: "eq4.completeness.v1",
    scope: ["Büyüklük dağılımından katalog tamlık eşiğini değerlendirir.", "Estimates the catalogue completeness threshold from the magnitude distribution."],
    limits: ["Mekân, zaman, sağlayıcı ve edinim tabanı sol sansüre yol açabilir.", "Space, time, provider and acquisition floor can cause left censoring."],
    reference: ["Wiemer & Wyss", 2000, "Minimum Magnitude of Completeness in Earthquake Catalogs", "10.1785/0119990114"] },
  { name: ["Mekânsal ve zamansal kümelendirme", "Spatial and temporal clustering"], capability: "st_dbscan", version: "eq5.st_dbscan.geodesic.v1",
    scope: ["Katalog konum ve zamanlarından yoğunluk kümeleri ve gürültü üyelikleri çıkarır.", "Identifies density clusters and noise memberships from catalogue locations and times."],
    limits: ["Mekân ve zaman eşikleri ile örnekleme bağlıdır. Fiziksel dizi yorumu ek kanıt gerektirir.", "Depends on spatial and temporal thresholds and sampling. Physical interpretation requires separate evidence."],
    reference: ["Birant & Kut", 2007, "ST-DBSCAN: An algorithm for clustering spatial-temporal data", "10.1016/j.datak.2006.01.013"] },
  { name: ["Fay ilişkisi", "Fault association"], capability: "fault_proximity", version: "eq5.fault_association.eqh3.v1",
    scope: ["Küme konumlarını GEM yüzey izleri ve null model ile inceler.", "Evaluates cluster locations against GEM surface traces and a null model."],
    limits: ["Fay kapsaması, uzaklık ölçütü ve null model yorumu sınırlar. Nedensellik ek kanıt gerektirir.", "Fault coverage, distance definition and null models constrain interpretation. Causality requires additional evidence."],
    reference: ["Styron & Pagani", 2020, "The GEM Global Active Faults Database", "10.1177/8755293020944182"] },
  { name: ["Artçı dizi seçimi", "Aftershock sequence selection"], capability: "omori_utsu",
    scope: ["Ana şoka göre zaman, uzaklık ve büyüklük eşiğiyle araştırma kohortu oluşturur.", "Builds a research cohort using elapsed time, distance and magnitude thresholds relative to a mainshock."],
    limits: ["Aynı ana şokun farklı eşikleri tek fiziksel diziye aittir.", "Thresholds sharing a mainshock belong to one physical sequence."] },
  { name: ["Omori–Utsu", "Omori–Utsu"], capability: "omori_utsu", version: "eq6.omori_utsu.mle.v1",
    scope: ["Ana şok sonrası sürelerden tarihsel sönüm parametreleri kestirir.", "Estimates historical decay parameters from elapsed times after a mainshock."],
    limits: ["Erken kayıt eksikliği, eşik ve uyum penceresine duyarlıdır.", "Sensitive to early incompleteness, magnitude threshold and fit window."],
    reference: ["Utsu, Ogata & Matsu’ura", 1995, "The Centenary of the Omori Formula for a Decay Law of Aftershock Activity", "10.4294/jpe1952.43.1"] },
  { name: ["Zamansal ETAS", "Temporal ETAS"], capability: "temporal_etas", version: "eq6.etas.temporal_mle.v1",
    scope: ["Saatli ve büyüklüklü katalogdan arka plan ve tetikleme bileşenlerini kestirir.", "Estimates background and triggering from times and magnitudes."],
    limits: ["Sabit tamlık ve alt-kritiklik denetimi gerekir. Holdout değerlendirmesi ardışık ve retrospektiftir.", "Requires completeness and subcriticality checks. Holdout evaluation is sequential and retrospective."],
    reference: ["Ogata", 1988, "Statistical Models for Earthquake Occurrences and Residual Analysis for Point Processes", "10.1080/01621459.1988.10478560"] },
  { name: ["Homojen Poisson tabanı", "Homogeneous Poisson baseline"], capability: "poisson_baseline", version: "eq6.poisson.homogeneous.v1",
    scope: ["Eğitim penceresindeki olay sayısı ve maruziyetten sabit olay oranı çıkarır.", "Estimates a constant event rate from exposure and counts in the training window."],
    limits: ["Durağan hız ve bağımsız artış varsayımları model kapsamını belirler.", "A stationary rate and independent increments define the model scope."] },
  { name: ["Båth yasası", "Båth’s law"], capability: "bath_law", version: "eq6.bath_law.descriptive.v1",
    scope: ["Ana şok ile en büyük kayıtlı artçı arasındaki betimsel farkı verir.", "Describes the difference between the mainshock and the largest recorded aftershock."],
    limits: ["Uyumlu büyüklük ailesi ve tanımlı dizi penceresi gerekir.", "Requires compatible magnitude scales and a defined sequence window."],
    reference: ["Shcherbakov & Turcotte", 2004, "A Modified Form of Båth’s Law", "10.1785/012003162"] },
  { name: ["Ayrıştırma", "Declustering"], capability: "gardner_knopoff", version: "eq6.decluster.gardner_knopoff_1974.v1",
    scope: ["Katalog olaylarını pencere veya komşuluk modeline göre sınıflandırır.", "Classifies catalogue events by a window or neighbourhood model."],
    limits: ["Seçilen yöntem ve eşikler etiketleri belirler. Reasenberg fizibilite kapsamındadır.", "Method and thresholds determine the classifications. Reasenberg remains feasibility only."],
    reference: ["Gardner & Knopoff", 1974, "Is the sequence of earthquakes in Southern California, with aftershocks removed, Poissonian?", "10.1785/BSSA0640051363"] },
  { name: ["Yer hareketi modelleri", "Ground-motion models"], capability: "gmm", version: "eq6.gmm.akkar_sandikkaya_bommer_2014_rjb.v1",
    scope: ["Mw, Rjb, faylanma ve Vs30 ile PGA medyanı ve değişkenliğini kestirir.", "Estimates median PGA and variability using Mw, Rjb, faulting and Vs30."],
    limits: ["Kabuksal senaryo ve geçerli girdilerle sınırlıdır. Referans kaya yerel ölçüm gereksinimini karşılamaz.", "Limited to crustal scenarios and valid inputs. Reference rock does not replace site observations."],
    reference: ["Akkar, Sandıkkaya & Bommer", 2014, "Empirical ground-motion models for point- and extended-source crustal earthquake scenarios in Europe and the Middle East", "10.1007/s10518-013-9461-4"] },
  { name: ["Olasılıksal sismik tehlike", "Probabilistic seismic hazard"], capability: "psha", version: "eq6.hazard.eshm20_metadata.v1",
    scope: ["Konum, zemin ve zaman ufku için yer hareketi eşiği aşılmasını tanımlar.", "Defines shaking exceedance for location, site condition and time horizon."],
    limits: ["Yerel ürün ESHM20 metadata ve fizibilite kapsamındadır. Model mantığı ve mekânsal çıktı gereklidir.", "Local coverage is ESHM20 metadata and feasibility. Model logic and spatial outputs are required for curves."],
    reference: ["Cornell", 1968, "Engineering Seismic Risk Analysis", "10.1785/BSSA0580051583"] },
];

export const hypotheses: [string, string, Localized, Localized][] = [
  ["EQ-H1", "NOT_YET_PROVEN", ["Katalog uzlaştırma", "Catalogue reconciliation"], ["AFAD/KOERI erişim sınırı ulusal çapraz doğrulamayı kısıtladı.", "AFAD/KOERI access limits constrained national cross-validation."]],
  ["EQ-H2", "PARTIALLY_SUPPORTED", ["Tamlık ve b-değeri", "Completeness and b-value"], ["ISC gecikmesi ve mekânsal Mc değişkenliği açık.", "ISC lag and spatial Mc heterogeneity remain."]],
  ["EQ-H3", "PARTIALLY_SUPPORTED", ["Fay–küme ilişkisi", "Fault–cluster association"], ["İki null model farklı kanıt düzeyi verdi. Yüzey izi nedensellik kanıtı sağlamaz.", "Two null models gave different evidence. Surface traces do not establish causality."]],
  ["EQ-H4", "PARTIALLY_SUPPORTED", ["Artçı sönüm ve ETAS", "Aftershock decay and ETAS"], ["Koşullu retrospektif kanıt, belirli Bodrum–Kos kohortuyla sınırlı.", "Conditional retrospective evidence is limited to a Bodrum–Kos cohort."]],
  ["EQ-H5", "RESEARCH_SCENARIO_ONLY", ["Referans kaya senaryosu", "Reference-rock scenario"], ["ASB14 bağlamı ve ESHM20 DOI metadata doğrulandı. EFEHR portalı TLS engelli.", "The ASB14 context and ESHM20 DOI metadata were verified. EFEHR portal access is blocked by TLS."]],
];
