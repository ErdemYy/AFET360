import type { Layer, Locale, Mode } from "./catalog";

export type Translate = (tr: string, en: string) => string;
export const translator = (locale: Locale): Translate => (tr, en) => locale === "tr" ? tr : en;

export function modeName(t: Translate, mode: Mode) {
  return {
    map: t("Ana Harita", "Main Map"), wildfire: t("Orman Yangını", "Wildfire"),
    weather: t("Meteoroloji", "Weather"), earthquake: t("Deprem", "Earthquake"),
    quality: t("Veri Kalitesi", "Data Quality"), sources: t("Veri Kaynakları", "Data Sources"),
  }[mode];
}

export function layerName(t: Translate, layer: Layer) {
  return {
    reference: t("Pilot referans sınırı", "Pilot reference boundary"),
    aoi: t("Araştırma AOI", "Research AOI"), grid: t("Araştırma grid", "Research grid"),
    "firms-historical": t("VIIRS · Tarihsel", "VIIRS · Historical"),
    "firms-live": t("VIIRS · Canlı ürün", "VIIRS · Live product"),
    "weather-live": t("Meteoroloji · Tahmin", "Weather · Forecast"),
    "weather-historical": t("Meteoroloji · Arşiv", "Weather · Archive"),
    usgs: t("USGS · Tarihsel katalog", "USGS · Historical catalog"),
    availability: t("Örneklenmemiş hücre", "Unsampled cell"),
  }[layer];
}

export function stateName(t: Translate, state: string) {
  return ({
    UNKNOWN: t("Bilinmiyor", "Unknown"), NOT_SAMPLED: t("Örneklenmedi", "Not sampled"),
    SAMPLED: t("Örneklendi", "Sampled"), LIVE: t("Canlı ürün", "Live product"),
    HISTORICAL: t("Tarihsel", "Historical"), ACCEPTED: t("Kabul edildi", "Accepted"),
    EMPTY_VALID: t("Geçerli, boş yanıt", "Valid empty response"), STALE: t("Güncelliğini yitirdi", "Stale"),
    UNAVAILABLE: t("Kullanılamıyor", "Unavailable"), DISABLED: t("Kapalı", "Disabled"),
    OUTSIDE_AOI: t("AOI dışında", "Outside AOI"), ASSIGNED: t("Eşleştirildi", "Assigned"),
    BOUNDARY_TIE: t("Sınır eşleşmesi", "Boundary tie"), LICENSE_REVIEW_REQUIRED: t("Lisans incelemesi gerekli", "License review required"),
    ACCESS_VERIFIED: t("Erişim doğrulandı", "Access verified"),
    NOT_IMPLEMENTED: t("Uygulanmadı", "Not implemented"), IMPLEMENTED: t("Uygulandı", "Implemented"),
    TERMS_DOCUMENTED: t("Koşullar belgelendi", "Terms documented"), AUTH_REQUIRED: t("Kimlik doğrulaması gerekli", "Authentication required"),
    NOT_CHECKED: t("Kontrol edilmedi", "Not checked"), MISSING: t("Eksik", "Missing"),
    VALID: t("Geçerli", "Valid"), UNVERIFIED: t("Doğrulanmadı", "Unverified"),
    FORECAST: t("Tahmin", "Forecast"), REANALYSIS: t("Reanaliz", "Reanalysis"),
    PARTIAL: t("Kısmi", "Partial"), FRESH: t("Güncel", "Fresh"),
    LOW: t("Düşük", "Low"), NOMINAL: t("Nominal", "Nominal"), HIGH: t("Yüksek", "High"),
    AVAILABLE: t("Kullanılabilir", "Available"), NO_DATA: t("Veri Bulunmuyor", "No Data"),
    NO_VALID_PIXELS: t("Geçerli piksel yok", "No valid pixels"),
    ASSET_MISSING: t("Raster varlığı eksik", "Raster asset missing"),
    TERRAIN_AVAILABLE: t("Arazi hazır", "Terrain available"),
    NOT_GENERATED: t("Üretilmedi", "Not generated"),
    OUTSIDE_RASTER: t("Raster kapsamı dışı", "Outside raster"),
  } as Record<string, string>)[state] ?? state;
}

export function time(locale: Locale, value: unknown, dateOnly = false) {
  if (typeof value !== "string" || !Number.isFinite(Date.parse(value))) return "—";
  return new Intl.DateTimeFormat(locale === "tr" ? "tr-TR" : "en-GB", {
    dateStyle: "medium", ...(dateOnly ? {} : { timeStyle: "short" }), timeZone: "UTC",
  }).format(new Date(value));
}

export function count(locale: Locale, value: number, fraction = 0) {
  return new Intl.NumberFormat(locale === "tr" ? "tr-TR" : "en-GB", { maximumFractionDigits: fraction }).format(value);
}

export const sourceName = (key: string) => ({ open_meteo: "Open-Meteo", nasa_firms: "NASA FIRMS", usgs: "USGS", afad: "AFAD", openstreetmap: "OpenStreetMap" })[key] ?? key;
