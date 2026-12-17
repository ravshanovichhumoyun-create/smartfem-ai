"""Suv moduli uchun jadvallar: Kc koeffitsientlari (FAO-56) va demo havza/kanal tizimlari."""

# FAO-56, 12-jadval: ekin koeffitsienti Kc = (boshlang'ich, o'rta/gullash, oxirgi/pishish)
KC = {
    "paxta": (0.35, 1.15, 0.70),
    "bug'doy": (0.30, 1.15, 0.25),
    "piyoz": (0.70, 1.05, 0.75),
    "sabzi": (0.70, 1.05, 0.95),
    "kartoshka": (0.50, 1.15, 0.75),
    "pomidor": (0.60, 1.15, 0.80),
    "olma": (0.45, 0.95, 0.70),
    "bodring": (0.60, 1.00, 0.75),
    "uzum": (0.30, 0.85, 0.45),
}
DEFAULT_KC = (0.70, 1.00, 0.70)  # ro'yxatda yo'q ekin uchun o'rtacha qiymat

# Havza -> kanal tizimi -> tumanlar. Kanal nomlari DEMO (haqiqiy emas, "(demo)" belgisi bilan).
BASINS = {
    "Sirdaryo": {
        "Katta Farg'ona kanali (demo)": ["Beshariq", "Oltiariq", "Quva", "Rishton"],
        "Shimoliy Farg'ona kanali (demo)": ["Asaka", "Marhamat", "Shahrixon", "Chust", "Kosonsoy", "Pop"],
        "Mirzacho'l kanali (demo)": ["Do'stlik", "G'allaorol", "Zomin", "Boyovut", "Guliston", "Sirdaryo"],
    },
    "Amudaryo": {
        "Shimoliy Amudaryo kanali (demo)": ["Chimboy", "Qo'ng'irot", "To'rtko'l"],
        "Xorazm kanali (demo)": ["Hazorasp", "Urganch", "Xonqa"],
        "Qarshi kanali (demo)": ["Kitob", "Koson", "Qarshi", "Shahrisabz"],
        "Surxon kanali (demo)": ["Denov", "Sherobod", "Termiz"],
    },
    "Zarafshon": {
        "Zarafshon-Buxoro kanali (demo)": ["G'ijduvon", "Qorako'l", "Vobkent"],
        "Zarafshon-Navoiy kanali (demo)": ["Karmana", "Nurota", "Xatirchi"],
        "Dargom kanali (demo)": ["Bulung'ur", "Jomboy", "Toyloq", "Urgut"],
    },
    "Chirchiq-Ohangaron": {
        "Bo'zsuv kanali (demo)": ["Qibray", "Zangiota", "Bektemir", "Sergeli", "Yangihayot"],
        "Ohangaron kanali (demo)": ["Bo'stonliq", "Parkent"],
    },
}

# Tuman nomi (" tumani"siz) -> (havza, kanal tizimi)
DISTRICT_CANAL = {d: (basin, canal) for basin, canals in BASINS.items() for canal, ds in canals.items() for d in ds}

# Tarixiy rejim (15-21 iyul 2026): iyuldagi ekin bosqichi (fermer kiritgan bosqich o'rniga). Kc shu bosqichdan olinadi.
# paxta, kartoshka, pomidor, bodring, olma, uzum, sabzi — o'rta (gullash/meva) davri; bug'doy va piyoz — pishish/yig'im davri.
JULY_STAGE = {
    "paxta": "gullash", "bug'doy": "hosil pishishi", "piyoz": "hosil pishishi", "sabzi": "gullash",
    "kartoshka": "gullash", "pomidor": "gullash", "olma": "gullash", "bodring": "gullash", "uzum": "gullash",
}
HISTORY_START, HISTORY_FROM, HISTORY_END = "2026-07-08", "2026-07-15", "2026-07-21"  # 8-14 iyul: "o'tgan 7 kun"

# Kanal limiti (DEMO): tuman sutkalik kanal suvi limiti = tuman maydoni (ga) × CANAL_NORM × koeffitsient.
# CANAL_NORM — yoz oylarida 1 ga ga taxminan kerak bo'ladigan suv (m³/ga/sutka). Koeffitsient 1 dan katta — ortiqcha (yashil),
# kichik — yetishmovchilik (qizil): bitta kanal tizimi ichida ataylab turlicha, shunda qayta taqsimlash tavsiyasi paydo bo'ladi.
# Real limitlar Suv xo'jaligi vazirligi bilan integratsiyadan keyin keladi.
CANAL_NORM_M3_HA_DAY = 75
CANAL_FACTOR = {
    "Beshariq": 0.25, "Oltiariq": 1.3, "Quva": 0.7, "Rishton": 1.15,
    "Asaka": 1.25, "Marhamat": 0.3, "Shahrixon": 0.8, "Chust": 1.2, "Kosonsoy": 0.35, "Pop": 0.95,
    "Do'stlik": 0.3, "G'allaorol": 1.2, "Zomin": 1.35, "Boyovut": 0.4, "Guliston": 1.1, "Sirdaryo": 0.75,
    "Chimboy": 1.3, "Qo'ng'irot": 0.8, "To'rtko'l": 0.3,
    "Hazorasp": 1.2, "Urganch": 0.35, "Xonqa": 1.0,
    "Kitob": 0.3, "Koson": 0.45, "Qarshi": 1.3, "Shahrisabz": 1.1,
    "Denov": 0.35, "Sherobod": 1.25, "Termiz": 0.85,
    "G'ijduvon": 1.2, "Qorako'l": 0.3, "Vobkent": 1.0,
    "Karmana": 1.15, "Nurota": 0.3, "Xatirchi": 0.7,
    "Bulung'ur": 0.3, "Jomboy": 1.3, "Toyloq": 1.1, "Urgut": 0.7,
    "Qibray": 0.3, "Zangiota": 1.3, "Bektemir": 0.75, "Sergeli": 1.2, "Yangihayot": 0.35,
    "Bo'stonliq": 1.25, "Parkent": 0.3,
}
