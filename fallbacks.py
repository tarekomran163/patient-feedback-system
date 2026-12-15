import hashlib
import hmac
import os
import re
import sqlite3
import unicodedata
from contextlib import closing
from datetime import datetime

import pandas as pd

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
DB_PATH = os.path.join(BASE_DIR, "feedback.db")

DIACRITICS = re.compile("[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED]")
URL_PATTERN = re.compile(r"https?://\S+|www\.\S+")
NON_WORD = re.compile(r"[^\w\s]")
REPEATS = re.compile(r"(.)\1{2,}")
SPACES = re.compile(r"\s+")
ARABIC_CHAR = re.compile("[\u0600-\u06FF]")
ARABIC_PREFIXES = ("وال", "بال", "فال", "ال", "لل", "و")


def normalize_arabic(text):
    text = DIACRITICS.sub("", text)
    text = text.replace("\u0640", "")
    for letter in ("\u0623", "\u0625", "\u0622"):
        text = text.replace(letter, "\u0627")
    text = text.replace("\u0649", "\u064a")
    text = text.replace("\u0629", "\u0647")
    return text


def clean_text(text):
    if text is None:
        return ""
    text = unicodedata.normalize("NFKC", str(text))
    text = URL_PATTERN.sub(" ", text)
    text = normalize_arabic(text)
    text = text.lower()
    text = REPEATS.sub(lambda match: match.group(1) * 2, text)
    text = NON_WORD.sub(" ", text)
    return SPACES.sub(" ", text).strip()


def prepare_words(raw):
    return {clean_text(word) for word in raw.split() if clean_text(word)}


def token_variants(token):
    variants = [token]
    for prefix in ARABIC_PREFIXES:
        if token.startswith(prefix) and len(token) > len(prefix) + 1:
            variants.append(token[len(prefix):])
    return variants


POSITIVE_WORDS = prepare_words(
    "good great excellent amazing wonderful friendly helpful kind professional clean caring polite "
    "satisfied happy thank thanks love best fast quick perfect nice comfortable recommend pleased "
    "efficient outstanding smooth respectful attentive grateful awesome fantastic superb impressed "
    "easy spotless careful pleasant lovely "
    "جيد جيدة ممتاز ممتازة ممتازين رائع رائعة رائعين شكرا شكر اشكر اشكركم نظيف نظيفة محترم محترمين "
    "متعاون متعاونين لطيف لطيفة لطيفين سريع سريعة مريح مريحة راضي راضية سعيد سعيدة افضل أفضل احسن "
    "جميل جميلة ودود محترف محترفين مهذب مميز مميزة عظيم كويس حلو تحفة اهتمام انصح"
)

NEGATIVE_WORDS = prepare_words(
    "bad terrible awful horrible poor worst rude dirty slow long delay late unhappy disappointed "
    "disappointing angry expensive overcharged unprofessional ignored neglected painful unacceptable "
    "crowded noisy filthy disgusting frustrating frustrated waste careless mistake misdiagnosed "
    "incompetent useless broken smelly unclean shouted arrogant lazy unhelpful worse annoying "
    "outrageous ridiculous cancelled canceled fail failed failing fails failure dangerous worried "
    "سيء سيئ سيئة سيئين رديء رديئة بطيء بطيئ بطيئة طويل طويلة متأخر متأخرة تأخير قذر قذرة وسخ متسخ "
    "متسخة مزعج مزعجة وقح وقحة غالي غالية اهمال مهمل مهملة فوضى ازدحام زحمة مزدحم خطأ خاطئ خاطيء "
    "كارثة فظيع مقرف سوء معطل معطلة عطلان مستاء محبط فاشل غاضب زعلان مؤلم الغاء ملغي غلط ضوضاء كريهة"
)

NEGATORS = prepare_words(
    "not no never don didn doesn wasn isn weren aren couldn wouldn won cannot hardly without "
    "لا ليس ليست مش ما غير بدون لم لن"
)


def lexicon_value(token):
    for candidate in token_variants(token):
        if candidate in POSITIVE_WORDS:
            return 1
        if candidate in NEGATIVE_WORDS:
            return -1
    return 0


def analyze_sentiment(text):
    tokens = clean_text(text).split()
    total = 0
    for index, token in enumerate(tokens):
        value = lexicon_value(token)
        if value == 0:
            continue
        window = tokens[max(0, index - 2):index]
        if any(word in NEGATORS for word in window):
            value = -value
        total += value
    if total > 0:
        return {"sentiment": "Positive", "score": round(min(0.99, 0.6 + 0.1 * total), 2)}
    if total < 0:
        return {"sentiment": "Negative", "score": round(min(0.99, 0.6 + 0.1 * abs(total)), 2)}
    return {"sentiment": "Neutral", "score": 0.5}


CATEGORY_KEYWORDS = {
    "Waiting Time": "wait, delay, queue, hour, slow, late, forever, long time, انتظار, انتظر, انتظرت, "
                    "انتظرنا, تاخير, تاخر, ساعه, ساعات, ساعتين, طابور, بطيء, طويل, وقت طويل",
    "Staff Behavior": "rude, nurse, staff, receptionist, behavior, behaviour, attitude, disrespectful, "
                      "unprofessional, ignored, shouted, yelled, arrogant, impolite, careless, unfriendly, "
                      "employee, security guard, manner, وقح, اسلوب, تعامل, معامله, ممرض, موظف, استقبال, "
                      "صراخ, صرخ, اهمال, استهتار",
    "Medical Care": "doctor, treatment, diagnosis, diagnosed, misdiagnosed, medication, medicine, "
                    "prescription, prescribed, surgery, surgeon, pain, painful, symptom, examination, "
                    "test results, negligence, دكتور, طبيب, علاج, تشخيص, دواء, ادويه, وصفه, عمليه, جراحه, "
                    "الم, فحص, تحاليل, نتائج, اعراض, طوارئ, رعايه طبيه",
    "Billing": "bill, billing, price, cost, expensive, charge, overcharge, fee, payment, insurance, "
               "invoice, refund, money, pay, paid, فاتوره, فواتير, سعر, اسعار, غالي, مكلف, تكلفه, رسوم, "
               "دفع, تامين, مبلغ, فلوس, استرداد, مصاريف",
    "Cleanliness": "dirty, clean, cleanliness, filthy, smell, smelly, hygiene, toilet, bathroom, restroom, "
                   "trash, garbage, dust, unclean, sanitary, bug, cockroach, نظافه, نظيف, وسخ, قذر, متسخ, "
                   "رائحه, روائح, حمام, دورات المياه, زباله, قمامه, تعقيم, حشرات, صراصير",
    "Facilities": "parking, room, bed, elevator, lift, equipment, air conditioning, crowded, noisy, noise, "
                  "building, wifi, chair, food, cafeteria, broken, facility, temperature, entrance, "
                  "موقف سيارات, موقف, غرفه, غرف, سرير, مصعد, اجهزه, جهاز, تكييف, مكيف, ازدحام, مزدحم, "
                  "زحمه, ضوضاء, ازعاج, مبنى, كراسي, طعام, كافيتريا, مرافق",
    "Appointments": "appointment, booking, book, schedule, reschedule, cancel, cancelled, canceled, "
                    "reservation, app, website, system, online, portal, reminder, notification, موعد, "
                    "مواعيد, حجز, حجوزات, الغاء, تطبيق, موقع, نظام, تذكير, اشعار, تاجيل, جدول",
}


def compile_keywords(raw):
    patterns = []
    for item in raw.split(","):
        keyword = clean_text(item)
        if not keyword:
            continue
        if ARABIC_CHAR.search(keyword):
            pattern = r"(?<!\w)(?:وال|بال|فال|ال|لل|و|ب|)" + re.escape(keyword) + r"(?:ه|ات|ين|ون|ها|هم|ي|كم|نا)?(?!\w)"
        else:
            pattern = r"\b" + re.escape(keyword) + r"(?:s|es|ed|ing|d)?\b"
        patterns.append(re.compile(pattern))
    return patterns


COMPILED_KEYWORDS = {label: compile_keywords(raw) for label, raw in CATEGORY_KEYWORDS.items()}


def classify_complaint(text):
    cleaned = clean_text(text)
    best_label = "Other"
    best_score = 0
    for label, patterns in COMPILED_KEYWORDS.items():
        score = sum(1 for pattern in patterns if pattern.search(cleaned))
        if score > best_score:
            best_label = label
            best_score = score
    return best_label


def evaluate(y_true, y_pred, labels=None):
    from sklearn.metrics import accuracy_score, confusion_matrix, f1_score

    y_true = [str(value) for value in y_true]
    y_pred = [str(value) for value in y_pred]
    if labels is None:
        labels = sorted(set(y_true) | set(y_pred))
    labels = list(labels)
    present = [label for label in labels if label in set(y_true)]
    matrix = confusion_matrix(y_true, y_pred, labels=labels)
    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "f1_macro": float(f1_score(y_true, y_pred, labels=present, average="macro", zero_division=0)),
        "f1_weighted": float(f1_score(y_true, y_pred, labels=present, average="weighted", zero_division=0)),
        "labels": labels,
        "confusion_matrix": matrix.tolist(),
    }


EMBEDDED_DEMO = [
    ("The doctor was kind and the service was fast", "2026-12-10 09:30:00"),
    ("I waited three hours and nobody told me anything", "2026-12-11 11:10:00"),
    ("الموظفين لطيفين والخدمة ممتازة", "2026-12-12 14:45:00"),
    ("الفاتورة غالية جدا", "2026-12-13 16:05:00"),
]

EMBEDDED_TEST = [
    ("The doctor was excellent", "Positive", "No Complaint"),
    ("I waited for hours and the delay was terrible", "Negative", "Waiting Time"),
    ("The nurse was rude", "Negative", "Staff Behavior"),
    ("الفاتورة غالية جدا", "Negative", "Billing"),
]


def read_csv_safely(filename):
    path = os.path.join(DATA_DIR, filename)
    if not os.path.exists(path):
        return None
    try:
        return pd.read_csv(path, encoding="utf-8-sig")
    except Exception:
        return None


def load_demo_data():
    frame = read_csv_safely("demo_feedback.csv")
    if frame is None or "text" not in frame.columns:
        frame = pd.DataFrame(EMBEDDED_DEMO, columns=["text", "created_at"])
    return frame


def load_test_set():
    frame = read_csv_safely("test_set.csv")
    needed = {"text", "sentiment", "complaint_type"}
    if frame is None or not needed.issubset(frame.columns):
        frame = pd.DataFrame(EMBEDDED_TEST, columns=["text", "sentiment", "complaint_type"])
    return frame


def connect():
    return sqlite3.connect(DB_PATH)


def hash_password(password):
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def init_db():
    username = os.environ.get("ADMIN_USERNAME", "admin")
    password = os.environ.get("ADMIN_PASSWORD", "admin123")
    with closing(connect()) as connection:
        with connection:
            connection.execute(
                "CREATE TABLE IF NOT EXISTS feedback ("
                "id INTEGER PRIMARY KEY AUTOINCREMENT, "
                "text TEXT NOT NULL, "
                "language TEXT, "
                "sentiment TEXT, "
                "score REAL, "
                "complaint_type TEXT, "
                "created_at TEXT)"
            )
            connection.execute(
                "CREATE TABLE IF NOT EXISTS admins ("
                "username TEXT PRIMARY KEY, "
                "password_hash TEXT NOT NULL)"
            )
            connection.execute(
                "INSERT OR REPLACE INTO admins (username, password_hash) VALUES (?, ?)",
                (username, hash_password(password)),
            )


def add_feedback(text, sentiment, score, complaint_type, language="en", created_at=None):
    timestamp = str(created_at) if created_at else datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with closing(connect()) as connection:
        with connection:
            cursor = connection.execute(
                "INSERT INTO feedback (text, language, sentiment, score, complaint_type, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (str(text), language, sentiment, float(score), complaint_type, timestamp),
            )
            return cursor.lastrowid


def get_all_feedback():
    with closing(connect()) as connection:
        return pd.read_sql_query(
            "SELECT id, text, language, sentiment, score, complaint_type, created_at "
            "FROM feedback ORDER BY id DESC",
            connection,
        )


def verify_admin(username, password):
    with closing(connect()) as connection:
        row = connection.execute(
            "SELECT password_hash FROM admins WHERE username = ?", (str(username).strip(),)
        ).fetchone()
    if row is None:
        return False
    return hmac.compare_digest(row[0], hash_password(str(password)))
