"""Demo ma'lumotlar uchun ro'yxatlar (seed.py ishlatadi)."""

REGIONS = {
    "Qoraqalpog'iston Respublikasi": ["Chimboy", "Qo'ng'irot", "To'rtko'l"],
    "Andijon viloyati": ["Asaka", "Marhamat", "Shahrixon"],
    "Buxoro viloyati": ["G'ijduvon", "Qorako'l", "Vobkent"],
    "Farg'ona viloyati": ["Beshariq", "Oltiariq", "Quva", "Rishton"],
    "Jizzax viloyati": ["Do'stlik", "G'allaorol", "Zomin"],
    "Xorazm viloyati": ["Hazorasp", "Urganch", "Xonqa"],
    "Namangan viloyati": ["Chust", "Kosonsoy", "Pop"],
    "Navoiy viloyati": ["Karmana", "Nurota", "Xatirchi"],
    "Qashqadaryo viloyati": ["Kitob", "Koson", "Qarshi", "Shahrisabz"],
    "Samarqand viloyati": ["Bulung'ur", "Jomboy", "Toyloq", "Urgut"],
    "Sirdaryo viloyati": ["Boyovut", "Guliston", "Sirdaryo"],
    "Surxondaryo viloyati": ["Denov", "Sherobod", "Termiz"],
    "Toshkent viloyati": ["Bo'stonliq", "Parkent", "Qibray", "Zangiota"],
    "Toshkent shahri": ["Bektemir", "Sergeli", "Yangihayot"],
}

MALE_NAMES = [
    "Akmal", "Alisher", "Anvar", "Aziz", "Bahodir", "Baxtiyor", "Botir", "Davron", "Dilshod", "Elyor",
    "Farhod", "G'ayrat", "Hamid", "Ikrom", "Ilhom", "Jahongir", "Jamshid", "Kamol", "Laziz", "Mansur",
    "Murod", "Nodir", "Odil", "Otabek", "Ravshan", "Rustam", "Sardor", "Sherzod", "Ulug'bek", "Zafar",
]
FEMALE_NAMES = ["Dilfuza", "Feruza", "Gulnora", "Mavluda", "Nargiza", "Nilufar", "Oydin", "Saodat", "Zulfiya"]
SURNAMES = [
    "Abdullayev", "Ahmedov", "Aliyev", "Boboyev", "Ergashev", "Fayziyev", "G'aniyev", "Hakimov", "Hamidov",
    "Ibragimov", "Ismoilov", "Jo'rayev", "Karimov", "Mahmudov", "Mirzayev", "Nazarov", "Normatov", "Olimov",
    "Qodirov", "Qosimov", "Rahimov", "Rasulov", "Sobirov", "Saidov", "Tojiyev", "To'xtayev", "Umarov",
    "Usmonov", "Xolmatov", "Yo'ldoshev", "Yusupov", "Zokirov",
]

# Ishlab chiqaruvchi turi: (dalalar soni, bitta dala maydoni ga, mos ekinlar)
PRODUCERS = {
    "fermer": ((2, 4), (3.0, 14.0),
               ["paxta", "bug'doy", "piyoz", "sabzi", "pomidor", "kartoshka", "uzum", "olma"]),
    "dehqon xo'jaligi": ((1, 3), (0.5, 2.5),
                         ["piyoz", "sabzi", "pomidor", "kartoshka", "bodring", "uzum"]),
    "tomorqa": ((1, 2), (0.05, 0.3), ["pomidor", "bodring", "sabzi", "piyoz"]),
}

STAGES = ["ekishga tayyorgarlik", "o'sish", "gullash", "hosil pishishi"]

# Ish turi: (birlik, 1 ga uchun miqdor, 1 birlik narxi so'm, gap bo'lagi)
WORKS = {
    "sug'orish": ("m³", (600, 900), (70, 110), "sug'orildi"),
    "o'g'itlash": ("kg", (80, 150), (4500, 6000), "karbamid bilan o'g'itlandi"),
    "dorilash": ("litr", (0.5, 1.5), (120_000, 190_000), "kasallik va zararkunandaga qarshi dorilandi"),
    "kultivatsiya": ("ga", (1, 1), (220_000, 320_000), "qator orasi yumshatildi"),
    "o'toq qilish": ("kishi-kun", (2, 5), (110_000, 150_000), "begona o'tlardan tozalandi"),
}

# Sotiladigan ekinlar narxi (so'm/kg) va bir terimdagi hosil (kg/ga)
HARVEST = {
    "pomidor": ((4000, 7000), (1500, 3000)),
    "bodring": ((4500, 8000), (1500, 3000)),
    "piyoz": ((1500, 2800), (3000, 6000)),
    "sabzi": ((2000, 3500), (2500, 5000)),
    "kartoshka": ((3500, 5500), (2500, 5000)),
    "uzum": ((6000, 11000), (1500, 3000)),
    "olma": ((5000, 9000), (2000, 4000)),
}

# Ishdan tashqari oddiy xarajatlar: (kategoriya, summa oralig'i)
OTHER_EXPENSES = [
    ("yoqilg'i", (300_000, 2_500_000)),
    ("ehtiyot qism", (200_000, 1_800_000)),
    ("transport", (150_000, 900_000)),
    ("elektr energiyasi", (200_000, 1_200_000)),
]

# Ekinga xos kasalliklar (fitoftoroz faqat Qibray uchun seed.py da alohida qo'shiladi)
DISEASES = {
    "paxta": "vilt (so'lish)",
    "bug'doy": "sariq zang",
    "piyoz": "peronosporoz",
    "sabzi": "alternarioz",
    "pomidor": "alternarioz",
    "kartoshka": "parsha (qo'tir)",
    "bodring": "un shudring",
    "uzum": "oidium",
    "olma": "parsha (qo'tir)",
}
DISEASE_ACTIONS = [
    "Kasallangan barglarni yig'ib, daladan tashqarida yo'q qiling",
    "Tavsiya etilgan fungitsid bilan ertalab yoki kechqurun ishlov bering",
    "Sug'orishni kamaytiring, barglarni ho'llamang",
    "5-7 kundan keyin dalani qayta ko'rikdan o'tkazing",
]

# Ekin rejasi me'yorga nisbatan necha foiz (85%+ ortiqcha hisoblanadi)
CROP_PLAN_PERCENT = {
    "paxta": 80, "bug'doy": 83, "piyoz": 92, "sabzi": 60, "pomidor": 75,
    "kartoshka": 68, "bodring": 71, "uzum": 55, "olma": 64,
}

# Tuman markazlari koordinatasi (kenglik, uzunlik): ob-havo shu nuqta bo'yicha olinadi
DISTRICT_COORDS = {
    "Chimboy": (42.93, 59.78), "Qo'ng'irot": (43.07, 58.90), "To'rtko'l": (41.55, 61.00),
    "Asaka": (40.64, 72.24), "Marhamat": (40.50, 72.33), "Shahrixon": (40.71, 72.06),
    "G'ijduvon": (40.10, 64.68), "Qorako'l": (39.50, 63.85), "Vobkent": (40.03, 64.52),
    "Beshariq": (40.43, 70.61), "Oltiariq": (40.39, 71.48), "Quva": (40.52, 72.07), "Rishton": (40.36, 71.28),
    "Do'stlik": (40.52, 68.04), "G'allaorol": (40.03, 67.59), "Zomin": (39.96, 68.40),
    "Hazorasp": (41.32, 61.07), "Urganch": (41.55, 60.63), "Xonqa": (41.47, 60.78),
    "Chust": (41.00, 71.24), "Kosonsoy": (41.25, 71.55), "Pop": (40.87, 71.11),
    "Karmana": (40.14, 65.36), "Nurota": (40.56, 65.69), "Xatirchi": (40.03, 65.95),
    "Kitob": (39.12, 66.88), "Koson": (39.04, 65.58), "Qarshi": (38.86, 65.80), "Shahrisabz": (39.06, 66.83),
    "Bulung'ur": (39.76, 67.27), "Jomboy": (39.70, 67.09), "Toyloq": (39.59, 67.09), "Urgut": (39.40, 67.25),
    "Boyovut": (40.40, 69.10), "Guliston": (40.49, 68.78), "Sirdaryo": (40.84, 68.66),
    "Denov": (38.27, 67.90), "Sherobod": (37.67, 67.00), "Termiz": (37.25, 67.30),
    "Bo'stonliq": (41.56, 69.77), "Parkent": (41.29, 69.68), "Qibray": (41.39, 69.47), "Zangiota": (41.19, 69.14),
    "Bektemir": (41.21, 69.33), "Sergeli": (41.22, 69.22), "Yangihayot": (41.20, 69.20),
}

# Demo davlat xodimlari: (email, ism, rol, tuman yoki viloyat nomi: DISTRICT uchun tuman, REGION uchun viloyat). Parol hammasida DEMO_PASSWORD (README'da yozilgan)
DEMO_PASSWORD = "Demo2026!"
STAFF_USERS = [
    ("qibray@agro.demo", "Qibray tumani xodimi (demo)", "DISTRICT", "Qibray"),
    ("zangiota@agro.demo", "Zangiota tumani xodimi (demo)", "DISTRICT", "Zangiota"),
    ("respublika@agro.demo", "Qishloq xo'jaligi vazirligi xodimi (demo)", "REPUBLIC", None),
    ("republic@agro.demo", "Qishloq xo'jaligi vazirligi xodimi (demo)", "REPUBLIC", None),
    ("toshkent.viloyat@agro.demo", "Toshkent viloyati xodimi (demo)", "REGION", "Toshkent viloyati"),
    ("andijon.viloyat@agro.demo", "Andijon viloyati xodimi (demo)", "REGION", "Andijon viloyati"),
]

# Hamkor do'konlar (hammasi demo): (tuman, nomi, kategoriya, chegirma %, promokod)
PARTNERS = [
    ("Qibray", "Qibray Agro Dori (demo)", "dori", 10, "QIBRAY10"),
    ("Qibray", "Yashil Dala o'g'itlari (demo)", "o'g'it", 7, "DALA7"),
    ("Qibray", "Toshkent Urug' Markazi (demo)", "urug'", 12, "URUG12"),
    ("Zangiota", "Zangiota Texnika Servis (demo)", "texnika", 5, "TEXNO5"),
    ("Parkent", "Parkent Bog'bon Dori (demo)", "dori", 10, "BOGBON10"),
    ("Urgut", "Samarqand Agrokimyo (demo)", "dori", 8, "SAMAGRO8"),
    ("Rishton", "Farg'ona Hosil Do'koni (demo)", "o'g'it", 10, "HOSIL10"),
    ("Asaka", "Andijon Urug'chilik (demo)", "urug'", 9, "ANDURUG9"),
    ("Qarshi", "Qashqadaryo Agro Texnika (demo)", "texnika", 6, "QARSHI6"),
    ("G'ijduvon", "Buxoro Dehqon Dorixonasi (demo)", "dori", 10, "BUXORO10"),
]
