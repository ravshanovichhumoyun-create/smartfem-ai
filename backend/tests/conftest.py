"""Sinovlar HAR DOIM vaqtinchalik bazada ishlaydi (haqiqiy agro.db ga tegilmaydi).
Bu fayl boshqa test fayllaridan oldin yuklanadi, shuning uchun app.db import qilinishidan oldin yo'l o'rnatiladi."""
import os
import tempfile

os.environ["AGRO_DB_PATH"] = os.path.join(tempfile.mkdtemp(prefix="agro-test-"), "test.db")
os.environ.setdefault("JWT_SECRET", "test-secret-test-secret-test-secret-12345")
