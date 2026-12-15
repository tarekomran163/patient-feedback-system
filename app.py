import importlib
import re

import pandas as pd
import plotly.express as px
import streamlit as st

import fallback_ui
import fallbacks

st.set_page_config(page_title="Patient Feedback Analysis System", page_icon="🏥", layout="wide")

SENTIMENT_LABELS = ["Positive", "Neutral", "Negative"]
COMPLAINT_TYPES = [
    "Waiting Time",
    "Staff Behavior",
    "Medical Care",
    "Billing",
    "Cleanliness",
    "Facilities",
    "Appointments",
    "Other",
    "No Complaint",
]

SENTIMENT_ALIASES = {
    "positive": "Positive",
    "pos": "Positive",
    "ايجابي": "Positive",
    "إيجابي": "Positive",
    "negative": "Negative",
    "neg": "Negative",
    "سلبي": "Negative",
    "neutral": "Neutral",
    "neu": "Neutral",
    "محايد": "Neutral",
}

TYPE_LOOKUP = {name.lower(): name for name in COMPLAINT_TYPES}

DATABASE_FUNCTIONS = ["init_db", "add_feedback", "get_all_feedback", "verify_admin"]

MODULE_SPECS = [
    ("Member 2", "sentiment", ["clean_text", "analyze_sentiment"], fallbacks),
    ("Member 3", "classifier", ["classify_complaint"], fallbacks),
    ("Member 3", "evaluation", ["evaluate"], fallbacks),
    ("Member 4", "data_utils", ["load_demo_data", "load_test_set"], fallbacks),
    ("Member 5", "database", DATABASE_FUNCTIONS, fallbacks),
    ("Member 6", "frontend", ["render_patient_page", "render_dashboard", "render_complaints_page"], fallback_ui),
]

APP_TEXT = {
    "en": {
        "title": "Patient Feedback Analysis System",
        "subtitle": "Sentiment analysis and complaint classification for hospitals",
        "language": "Language / اللغة",
        "navigation": "Navigation",
        "nav_patient": "Patient Feedback",
        "nav_dashboard": "Dashboard",
        "nav_complaints": "Complaints and Export",
        "nav_evaluation": "Model Evaluation",
        "nav_status": "Integration Status",
        "admin_login": "Admin Login",
        "username": "Username",
        "password": "Password",
        "login": "Log in",
        "login_failed": "Incorrect username or password.",
        "logged_in": "Logged in as administrator",
        "logout": "Log out",
        "admin_hint": "Dashboard and reports are available after administrator login.",
        "eval_title": "Model Evaluation",
        "eval_intro": "Runs the unified analyze() function on the labelled test set and reports Accuracy, F1 score and the Confusion Matrix.",
        "eval_run": "Run Evaluation",
        "eval_running": "Evaluating the test set...",
        "eval_columns": "The test set must contain the columns: text, sentiment, complaint_type.",
        "sentiment_task": "Sentiment Analysis",
        "complaint_task": "Complaint Classification",
        "samples": "Test samples",
        "accuracy": "Accuracy",
        "f1_macro": "F1 (macro)",
        "f1_weighted": "F1 (weighted)",
        "confusion": "Confusion Matrix",
        "predicted": "Predicted",
        "actual": "Actual",
        "status_title": "Integration Status",
        "status_intro": "Shows which implementation is active for every team module. A module switches from the built-in fallback to the member version automatically once the file is uploaded with the agreed function names.",
        "try_label": "Try the unified analyze() function",
        "try_button": "Analyze",
        "col_member": "Member",
        "col_file": "File",
        "col_functions": "Required functions",
        "col_source": "Active source",
        "member_source": "Member module",
        "fallback_source": "Built-in fallback",
        "member_error": "The member module raised an error, so the built-in fallback was used instead.",
        "render_error": "The frontend function {name} raised an error, so the built-in fallback page was used.",
    },
    "ar": {
        "title": "نظام تحليل ملاحظات المرضى",
        "subtitle": "تحليل المشاعر وتصنيف الشكاوى للمستشفيات",
        "language": "Language / اللغة",
        "navigation": "التنقل",
        "nav_patient": "ملاحظات المرضى",
        "nav_dashboard": "لوحة التحليل",
        "nav_complaints": "الشكاوى والتصدير",
        "nav_evaluation": "تقييم النموذج",
        "nav_status": "حالة التكامل",
        "admin_login": "دخول المسؤول",
        "username": "اسم المستخدم",
        "password": "كلمة المرور",
        "login": "تسجيل الدخول",
        "login_failed": "اسم المستخدم أو كلمة المرور غير صحيحة.",
        "logged_in": "تم تسجيل الدخول كمسؤول",
        "logout": "تسجيل الخروج",
        "admin_hint": "لوحة التحليل والتقارير متاحة بعد تسجيل دخول المسؤول.",
        "eval_title": "تقييم النموذج",
        "eval_intro": "يشغّل الدالة الموحدة analyze() على مجموعة الاختبار المصنفة ويعرض الدقة ومقياس F1 ومصفوفة الارتباك.",
        "eval_run": "تشغيل التقييم",
        "eval_running": "جارٍ تقييم مجموعة الاختبار...",
        "eval_columns": "يجب أن تحتوي مجموعة الاختبار على الأعمدة: text, sentiment, complaint_type.",
        "sentiment_task": "تحليل المشاعر",
        "complaint_task": "تصنيف الشكاوى",
        "samples": "عدد عينات الاختبار",
        "accuracy": "الدقة",
        "f1_macro": "F1 (ماكرو)",
        "f1_weighted": "F1 (موزون)",
        "confusion": "مصفوفة الارتباك",
        "predicted": "المتوقع",
        "actual": "الفعلي",
        "status_title": "حالة التكامل",
        "status_intro": "يعرض النسخة المفعّلة لكل وحدة في الفريق. تتحول الوحدة تلقائيا من النسخة الاحتياطية إلى نسخة العضو عند رفع الملف بأسماء الدوال المتفق عليها.",
        "try_label": "جرّب الدالة الموحدة analyze()",
        "try_button": "تحليل",
        "col_member": "العضو",
        "col_file": "الملف",
        "col_functions": "الدوال المطلوبة",
        "col_source": "المصدر المفعّل",
        "member_source": "وحدة العضو",
        "fallback_source": "النسخة الاحتياطية",
        "member_error": "حدث خطأ في وحدة العضو لذلك تم استخدام النسخة الاحتياطية.",
        "render_error": "حدث خطأ في دالة الواجهة {name} لذلك تم استخدام الصفحة الاحتياطية.",
    },
}


def resolve(module_name, required, fallback_module):
    try:
        module = importlib.import_module(module_name)
        if all(callable(getattr(module, name, None)) for name in required):
            return module, "member"
    except Exception:
        pass
    return fallback_module, "fallback"


modules = {}
sources = {}
for member, module_name, required, fallback_module in MODULE_SPECS:
    modules[module_name], sources[module_name] = resolve(module_name, required, fallback_module)


def guarded(module_name, function_name):
    primary = getattr(modules[module_name], function_name)
    backup = getattr(fallbacks, function_name)

    def run(*args, **kwargs):
        try:
            return primary(*args, **kwargs)
        except Exception:
            return backup(*args, **kwargs)

    return run


clean_text = guarded("sentiment", "clean_text")
analyze_sentiment = guarded("sentiment", "analyze_sentiment")
classify_complaint = guarded("classifier", "classify_complaint")
evaluate = guarded("evaluation", "evaluate")
load_demo_data = guarded("data_utils", "load_demo_data")
load_test_set = guarded("data_utils", "load_test_set")


def normalize_sentiment(value):
    return SENTIMENT_ALIASES.get(str(value).strip().lower(), "Neutral")


def normalize_type(value):
    return TYPE_LOOKUP.get(str(value).strip().lower(), "Other")


def normalize_score(value):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return 0.0
    if number != number:
        return 0.0
    return round(min(1.0, max(0.0, number)), 4)


def read_sentiment_result(raw):
    if isinstance(raw, dict):
        return raw.get("sentiment"), raw.get("score")
    if isinstance(raw, (tuple, list)) and len(raw) >= 2:
        return raw[0], raw[1]
    return raw, 0.5


def analyze(text):
    text = str(text or "").strip()
    if not text:
        return {"sentiment": "Neutral", "score": 0.0, "complaint_type": "No Complaint"}
    label, score = read_sentiment_result(analyze_sentiment(text))
    sentiment = normalize_sentiment(label)
    if sentiment == "Positive":
        complaint_type = "No Complaint"
    else:
        complaint_type = normalize_type(classify_complaint(clean_text(text)))
        if complaint_type == "No Complaint":
            complaint_type = "Other"
    return {"sentiment": sentiment, "score": normalize_score(score), "complaint_type": complaint_type}


def detect_language(text):
    arabic = len(re.findall("[\u0600-\u06FF]", text))
    letters = len(re.findall("[A-Za-z\u0600-\u06FF]", text))
    if letters and arabic / letters > 0.5:
        return "ar"
    return "en"


def seed_demo_data(database_module):
    demo = load_demo_data()
    for row in demo.to_dict("records"):
        text = str(row.get("text", "")).strip()
        if not text:
            continue
        result = analyze(text)
        language = detect_language(text)
        created_at = row.get("created_at")
        if created_at is None or pd.isna(created_at):
            created_at = None
        try:
            database_module.add_feedback(
                text, result["sentiment"], result["score"], result["complaint_type"], language, created_at
            )
        except TypeError:
            database_module.add_feedback(
                text, result["sentiment"], result["score"], result["complaint_type"], language
            )
        except Exception:
            continue


@st.cache_resource
def prepare_database():
    module, source = resolve("database", DATABASE_FUNCTIONS, fallbacks)
    try:
        module.init_db()
        count = len(module.get_all_feedback())
    except Exception:
        module, source = fallbacks, "error"
        module.init_db()
        count = len(module.get_all_feedback())
    if count == 0:
        seed_demo_data(module)
    return module, source


database_module, database_source = prepare_database()
modules["database"] = database_module
sources["database"] = database_source


def save_feedback(text, result, lang):
    database_module.add_feedback(
        str(text).strip(),
        result["sentiment"],
        result["score"],
        result["complaint_type"],
        detect_language(str(text)),
    )


def fetch_feedback():
    try:
        data = database_module.get_all_feedback()
    except Exception:
        data = fallbacks.get_all_feedback()
    return pd.DataFrame(data)


def render_frontend(function_name, *args, lang="en"):
    try:
        getattr(modules["frontend"], function_name)(*args)
    except Exception:
        st.warning(APP_TEXT[lang]["render_error"].format(name=function_name))
        getattr(fallback_ui, function_name)(*args)


def check_admin(username, password):
    try:
        return bool(database_module.verify_admin(username, password))
    except Exception:
        return False


def source_text(key, lang):
    t = APP_TEXT[lang]
    if sources[key] == "member":
        return t["member_source"]
    if sources[key] == "error":
        return t["member_error"]
    return t["fallback_source"]


def render_evaluation_page(lang):
    t = APP_TEXT[lang]
    st.header(t["eval_title"])
    st.write(t["eval_intro"])
    if st.button(t["eval_run"]):
        test_set = pd.DataFrame(load_test_set())
        if not {"text", "sentiment", "complaint_type"}.issubset(test_set.columns):
            st.error(t["eval_columns"])
        else:
            with st.spinner(t["eval_running"]):
                predictions = [analyze(text) for text in test_set["text"].astype(str)]
                true_sentiment = [normalize_sentiment(value) for value in test_set["sentiment"]]
                true_type = [normalize_type(value) for value in test_set["complaint_type"]]
                st.session_state["evaluation_results"] = {
                    "samples": len(test_set),
                    "sentiment": evaluate(true_sentiment, [item["sentiment"] for item in predictions]),
                    "complaint": evaluate(true_type, [item["complaint_type"] for item in predictions]),
                }
    results = st.session_state.get("evaluation_results")
    if not results:
        return
    st.caption(f"{t['samples']}: {results['samples']}")
    for key, title_key in (("sentiment", "sentiment_task"), ("complaint", "complaint_task")):
        result = results[key]
        st.subheader(t[title_key])
        first, second, third = st.columns(3)
        first.metric(t["accuracy"], f"{result['accuracy'] * 100:.1f}%")
        second.metric(t["f1_macro"], f"{result['f1_macro'] * 100:.1f}%")
        third.metric(t["f1_weighted"], f"{result['f1_weighted'] * 100:.1f}%")
        figure = px.imshow(
            result["confusion_matrix"],
            x=result["labels"],
            y=result["labels"],
            text_auto=True,
            color_continuous_scale="Blues",
            labels={"x": t["predicted"], "y": t["actual"], "color": "n"},
            aspect="auto",
            title=t["confusion"],
        )
        st.plotly_chart(figure)


def render_status_page(lang):
    t = APP_TEXT[lang]
    st.header(t["status_title"])
    st.write(t["status_intro"])
    rows = []
    for member, module_name, required, fallback_module in MODULE_SPECS:
        rows.append(
            {
                t["col_member"]: member,
                t["col_file"]: f"{module_name}.py",
                t["col_functions"]: ", ".join(required),
                t["col_source"]: source_text(module_name, lang),
            }
        )
    st.dataframe(pd.DataFrame(rows), hide_index=True)
    st.subheader(t["try_label"])
    sample = st.text_area(t["try_label"], value="The nurse was rude and I waited for three hours", label_visibility="collapsed")
    if st.button(t["try_button"]):
        st.json(analyze(sample))


language_choice = st.sidebar.radio(APP_TEXT["en"]["language"], ["English", "العربية"], horizontal=True)
lang = "ar" if language_choice == "العربية" else "en"
t = APP_TEXT[lang]

if lang == "ar":
    st.markdown(
        "<style>"
        "[data-testid='stAppViewContainer'], [data-testid='stSidebar'] {direction: rtl; text-align: right;}"
        "textarea, input {direction: rtl; text-align: right;}"
        ".js-plotly-plot {direction: ltr;}"
        "</style>",
        unsafe_allow_html=True,
    )

if "is_admin" not in st.session_state:
    st.session_state["is_admin"] = False

st.sidebar.title(t["title"])
st.sidebar.caption(t["subtitle"])

if st.session_state["is_admin"]:
    st.sidebar.success(t["logged_in"])
    if st.sidebar.button(t["logout"]):
        st.session_state["is_admin"] = False
        st.rerun()
else:
    with st.sidebar.expander(t["admin_login"]):
        with st.form("admin_login_form"):
            username = st.text_input(t["username"])
            password = st.text_input(t["password"], type="password")
            login_submitted = st.form_submit_button(t["login"])
    if login_submitted:
        if check_admin(username, password):
            st.session_state["is_admin"] = True
            st.rerun()
        else:
            st.sidebar.error(t["login_failed"])
    st.sidebar.caption(t["admin_hint"])

pages = ["patient"]
if st.session_state["is_admin"]:
    pages = ["patient", "dashboard", "complaints", "evaluation", "status"]

page = st.sidebar.radio(t["navigation"], pages, format_func=lambda key: t["nav_" + key])

st.title(t["title"])

if page == "patient":
    render_frontend("render_patient_page", analyze, save_feedback, lang, lang=lang)
elif page == "dashboard":
    render_frontend("render_dashboard", fetch_feedback(), lang, lang=lang)
elif page == "complaints":
    render_frontend("render_complaints_page", fetch_feedback(), lang, lang=lang)
elif page == "evaluation":
    render_evaluation_page(lang)
else:
    render_status_page(lang)
