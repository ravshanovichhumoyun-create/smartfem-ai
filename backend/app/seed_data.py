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
