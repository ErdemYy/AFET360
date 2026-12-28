"""Verified canonical reference table for the 81 provinces of Türkiye.

Separates official Turkish province names (preserving Turkish diacritics: Ç, Ğ, İ, Ö, Ş, Ü, ı, â)
from independent English/ISO-3166-2:TR / English exonym names rather than blindly duplicating
upstream GeoJSON `shapeName` fields.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CanonicalProvinceRef:
    province_code: str  # Official Turkish plate code "01".."81"
    iso_code: str  # ISO 3166-2:TR code "TR-01".."TR-81"
    name_tr: str  # Official Turkish name (TÜİK / İçişleri Bakanlığı)
    name_en: str  # Verified English / standard international exonym/romanization
    en_verification_note: str


# Canonical 81-province registry ordered by official plate code (01-81).
TURKEY_PROVINCES_81: tuple[CanonicalProvinceRef, ...] = (
    CanonicalProvinceRef(
        "01", "TR-01", "Adana", "Adana", "ISO 3166-2:TR / English standard"
    ),
    CanonicalProvinceRef(
        "02", "TR-02", "Adıyaman", "Adiyaman", "Verified English ASCII romanization"
    ),
    CanonicalProvinceRef(
        "03",
        "TR-03",
        "Afyonkarahisar",
        "Afyonkarahisar",
        "ISO 3166-2:TR / English standard",
    ),
    CanonicalProvinceRef(
        "04", "TR-04", "Ağrı", "Agri", "Verified English ASCII romanization"
    ),
    CanonicalProvinceRef(
        "05", "TR-05", "Amasya", "Amasya", "ISO 3166-2:TR / English standard"
    ),
    CanonicalProvinceRef(
        "06", "TR-06", "Ankara", "Ankara", "ISO 3166-2:TR / English standard"
    ),
    CanonicalProvinceRef(
        "07", "TR-07", "Antalya", "Antalya", "ISO 3166-2:TR / English standard"
    ),
    CanonicalProvinceRef(
        "08", "TR-08", "Artvin", "Artvin", "ISO 3166-2:TR / English standard"
    ),
    CanonicalProvinceRef(
        "09", "TR-09", "Aydın", "Aydin", "Verified English ASCII romanization"
    ),
    CanonicalProvinceRef(
        "10", "TR-10", "Balıkesir", "Balikesir", "Verified English ASCII romanization"
    ),
    CanonicalProvinceRef(
        "11", "TR-11", "Bilecik", "Bilecik", "ISO 3166-2:TR / English standard"
    ),
    CanonicalProvinceRef(
        "12", "TR-12", "Bingöl", "Bingol", "Verified English ASCII romanization"
    ),
    CanonicalProvinceRef(
        "13", "TR-13", "Bitlis", "Bitlis", "ISO 3166-2:TR / English standard"
    ),
    CanonicalProvinceRef(
        "14", "TR-14", "Bolu", "Bolu", "ISO 3166-2:TR / English standard"
    ),
    CanonicalProvinceRef(
        "15", "TR-15", "Burdur", "Burdur", "ISO 3166-2:TR / English standard"
    ),
    CanonicalProvinceRef(
        "16", "TR-16", "Bursa", "Bursa", "ISO 3166-2:TR / English standard"
    ),
    CanonicalProvinceRef(
        "17", "TR-17", "Çanakkale", "Canakkale", "Verified English ASCII romanization"
    ),
    CanonicalProvinceRef(
        "18", "TR-18", "Çankırı", "Cankiri", "Verified English ASCII romanization"
    ),
    CanonicalProvinceRef(
        "19", "TR-19", "Çorum", "Corum", "Verified English ASCII romanization"
    ),
    CanonicalProvinceRef(
        "20", "TR-20", "Denizli", "Denizli", "ISO 3166-2:TR / English standard"
    ),
    CanonicalProvinceRef(
        "21", "TR-21", "Diyarbakır", "Diyarbakir", "Verified English ASCII romanization"
    ),
    CanonicalProvinceRef(
        "22", "TR-22", "Edirne", "Edirne", "ISO 3166-2:TR / English standard"
    ),
    CanonicalProvinceRef(
        "23", "TR-23", "Elazığ", "Elazig", "Verified English ASCII romanization"
    ),
    CanonicalProvinceRef(
        "24", "TR-24", "Erzincan", "Erzincan", "ISO 3166-2:TR / English standard"
    ),
    CanonicalProvinceRef(
        "25", "TR-25", "Erzurum", "Erzurum", "ISO 3166-2:TR / English standard"
    ),
    CanonicalProvinceRef(
        "26", "TR-26", "Eskişehir", "Eskisehir", "Verified English ASCII romanization"
    ),
    CanonicalProvinceRef(
        "27", "TR-27", "Gaziantep", "Gaziantep", "ISO 3166-2:TR / English standard"
    ),
    CanonicalProvinceRef(
        "28", "TR-28", "Giresun", "Giresun", "ISO 3166-2:TR / English standard"
    ),
    CanonicalProvinceRef(
        "29", "TR-29", "Gümüşhane", "Gumushane", "Verified English ASCII romanization"
    ),
    CanonicalProvinceRef(
        "30", "TR-30", "Hakkâri", "Hakkari", "Verified English ASCII romanization"
    ),
    CanonicalProvinceRef(
        "31", "TR-31", "Hatay", "Hatay", "ISO 3166-2:TR / English standard"
    ),
    CanonicalProvinceRef(
        "32", "TR-32", "Isparta", "Isparta", "ISO 3166-2:TR / English standard"
    ),
    CanonicalProvinceRef(
        "33", "TR-33", "Mersin", "Mersin", "ISO 3166-2:TR / English standard"
    ),
    CanonicalProvinceRef(
        "34", "TR-34", "İstanbul", "Istanbul", "Verified English exonym"
    ),
    CanonicalProvinceRef("35", "TR-35", "İzmir", "Izmir", "Verified English exonym"),
    CanonicalProvinceRef(
        "36", "TR-36", "Kars", "Kars", "ISO 3166-2:TR / English standard"
    ),
    CanonicalProvinceRef(
        "37", "TR-37", "Kastamonu", "Kastamonu", "ISO 3166-2:TR / English standard"
    ),
    CanonicalProvinceRef(
        "38", "TR-38", "Kayseri", "Kayseri", "ISO 3166-2:TR / English standard"
    ),
    CanonicalProvinceRef(
        "39", "TR-39", "Kırklareli", "Kirklareli", "Verified English ASCII romanization"
    ),
    CanonicalProvinceRef(
        "40", "TR-40", "Kırşehir", "Kirsehir", "Verified English ASCII romanization"
    ),
    CanonicalProvinceRef(
        "41", "TR-41", "Kocaeli", "Kocaeli", "ISO 3166-2:TR / English standard"
    ),
    CanonicalProvinceRef(
        "42", "TR-42", "Konya", "Konya", "ISO 3166-2:TR / English standard"
    ),
    CanonicalProvinceRef(
        "43", "TR-43", "Kütahya", "Kutahya", "Verified English ASCII romanization"
    ),
    CanonicalProvinceRef(
        "44", "TR-44", "Malatya", "Malatya", "ISO 3166-2:TR / English standard"
    ),
    CanonicalProvinceRef(
        "45", "TR-45", "Manisa", "Manisa", "ISO 3166-2:TR / English standard"
    ),
    CanonicalProvinceRef(
        "46",
        "TR-46",
        "Kahramanmaraş",
        "Kahramanmaras",
        "Verified English ASCII romanization",
    ),
    CanonicalProvinceRef(
        "47", "TR-47", "Mardin", "Mardin", "ISO 3166-2:TR / English standard"
    ),
    CanonicalProvinceRef(
        "48", "TR-48", "Muğla", "Mugla", "Verified English ASCII romanization"
    ),
    CanonicalProvinceRef(
        "49", "TR-49", "Muş", "Mus", "Verified English ASCII romanization"
    ),
    CanonicalProvinceRef(
        "50", "TR-50", "Nevşehir", "Nevsehir", "Verified English ASCII romanization"
    ),
    CanonicalProvinceRef(
        "51", "TR-51", "Niğde", "Nigde", "Verified English ASCII romanization"
    ),
    CanonicalProvinceRef(
        "52", "TR-52", "Ordu", "Ordu", "ISO 3166-2:TR / English standard"
    ),
    CanonicalProvinceRef(
        "53", "TR-53", "Rize", "Rize", "ISO 3166-2:TR / English standard"
    ),
    CanonicalProvinceRef(
        "54", "TR-54", "Sakarya", "Sakarya", "ISO 3166-2:TR / English standard"
    ),
    CanonicalProvinceRef(
        "55", "TR-55", "Samsun", "Samsun", "ISO 3166-2:TR / English standard"
    ),
    CanonicalProvinceRef(
        "56", "TR-56", "Siirt", "Siirt", "ISO 3166-2:TR / English standard"
    ),
    CanonicalProvinceRef(
        "57", "TR-57", "Sinop", "Sinop", "ISO 3166-2:TR / English standard"
    ),
    CanonicalProvinceRef(
        "58", "TR-58", "Sivas", "Sivas", "ISO 3166-2:TR / English standard"
    ),
    CanonicalProvinceRef(
        "59", "TR-59", "Tekirdağ", "Tekirdag", "Verified English ASCII romanization"
    ),
    CanonicalProvinceRef(
        "60", "TR-60", "Tokat", "Tokat", "ISO 3166-2:TR / English standard"
    ),
    CanonicalProvinceRef(
        "61", "TR-61", "Trabzon", "Trabzon", "ISO 3166-2:TR / English standard"
    ),
    CanonicalProvinceRef(
        "62", "TR-62", "Tunceli", "Tunceli", "ISO 3166-2:TR / English standard"
    ),
    CanonicalProvinceRef(
        "63", "TR-63", "Şanlıurfa", "Sanliurfa", "Verified English ASCII romanization"
    ),
    CanonicalProvinceRef(
        "64", "TR-64", "Uşak", "Usak", "Verified English ASCII romanization"
    ),
    CanonicalProvinceRef(
        "65", "TR-65", "Van", "Van", "ISO 3166-2:TR / English standard"
    ),
    CanonicalProvinceRef(
        "66", "TR-66", "Yozgat", "Yozgat", "ISO 3166-2:TR / English standard"
    ),
    CanonicalProvinceRef(
        "67", "TR-67", "Zonguldak", "Zonguldak", "ISO 3166-2:TR / English standard"
    ),
    CanonicalProvinceRef(
        "68", "TR-68", "Aksaray", "Aksaray", "ISO 3166-2:TR / English standard"
    ),
    CanonicalProvinceRef(
        "69", "TR-69", "Bayburt", "Bayburt", "ISO 3166-2:TR / English standard"
    ),
    CanonicalProvinceRef(
        "70", "TR-70", "Karaman", "Karaman", "ISO 3166-2:TR / English standard"
    ),
    CanonicalProvinceRef(
        "71", "TR-71", "Kırıkkale", "Kirikkale", "Verified English ASCII romanization"
    ),
    CanonicalProvinceRef(
        "72", "TR-72", "Batman", "Batman", "ISO 3166-2:TR / English standard"
    ),
    CanonicalProvinceRef(
        "73", "TR-73", "Şırnak", "Sirnak", "Verified English ASCII romanization"
    ),
    CanonicalProvinceRef(
        "74", "TR-74", "Bartın", "Bartin", "Verified English ASCII romanization"
    ),
    CanonicalProvinceRef(
        "75", "TR-75", "Ardahan", "Ardahan", "ISO 3166-2:TR / English standard"
    ),
    CanonicalProvinceRef(
        "76", "TR-76", "Iğdır", "Igdir", "Verified English ASCII romanization"
    ),
    CanonicalProvinceRef(
        "77", "TR-77", "Yalova", "Yalova", "ISO 3166-2:TR / English standard"
    ),
    CanonicalProvinceRef(
        "78", "TR-78", "Karabük", "Karabuk", "Verified English ASCII romanization"
    ),
    CanonicalProvinceRef(
        "79", "TR-79", "Kilis", "Kilis", "ISO 3166-2:TR / English standard"
    ),
    CanonicalProvinceRef(
        "80", "TR-80", "Osmaniye", "Osmaniye", "ISO 3166-2:TR / English standard"
    ),
    CanonicalProvinceRef(
        "81", "TR-81", "Düzce", "Duzce", "Verified English ASCII romanization"
    ),
)

PROVINCE_REF_BY_CODE: dict[str, CanonicalProvinceRef] = {
    p.province_code: p for p in TURKEY_PROVINCES_81
}


def resolve_canonical_province(
    raw_iso_code: str | None, raw_shape_name: str | None
) -> tuple[CanonicalProvinceRef, str]:
    """Match an upstream GeoJSON province feature against the verified 81-province registry.

    Returns (CanonicalProvinceRef, verification_status).
    Raises KeyError if the plate code cannot be matched to 01..81.
    """
    code = ""
    if raw_iso_code:
        cleaned = raw_iso_code.strip().upper()
        if cleaned.startswith("TR-"):
            code = cleaned[3:].zfill(2)
        elif cleaned.isdigit():
            code = cleaned.zfill(2)
    if code not in PROVINCE_REF_BY_CODE:
        raise KeyError(
            f"Unrecognized Türkiye province code: iso={raw_iso_code!r}, shapeName={raw_shape_name!r}"
        )
    ref = PROVINCE_REF_BY_CODE[code]
    if raw_shape_name and raw_shape_name.strip() == ref.name_tr:
        status = "VERIFIED_EXACT_MATCH"
    else:
        status = f"VERIFIED_CANONICAL_OVERRIDE(raw={raw_shape_name!r})"
    return ref, status
