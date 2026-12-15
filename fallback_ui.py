import pandas as pd
import plotly.express as px
import streamlit as st

TEXT = {
    "en": {
        "title": "Share Your Experience",
        "intro": "Your feedback helps the hospital improve its services. Please describe your experience in English or Arabic.",
        "label": "Your feedback",
        "placeholder": "Write your feedback or complaint here...",
        "submit": "Submit Feedback",
        "empty_warning": "Please write your feedback before submitting.",
        "thanks": "Thank you. Your feedback has been recorded.",
        "sentiment": "Sentiment",
        "confidence": "Confidence",
        "complaint": "Complaint Type",
        "dash_title": "Feedback Dashboard",
        "total": "Total Feedback",
        "positive_share": "Positive Share",
        "negative_share": "Negative Share",
        "avg_confidence": "Average Confidence",
        "sentiment_chart": "Sentiment Distribution",
        "complaint_chart": "Complaint Types",
        "trend_chart": "Feedback Over Time",
        "score_chart": "Confidence Distribution",
        "count": "Count",
        "date": "Date",
        "no_data": "No feedback has been collected yet.",
        "complaints_title": "Complaints and Export",
        "filter_sentiment": "Filter by sentiment",
        "filter_type": "Filter by complaint type",
        "search": "Search in feedback text",
        "download": "Download CSV",
        "showing": "Showing {count} of {total} records",
        "id": "ID",
        "created_at": "Date and Time",
        "language": "Language",
        "text": "Feedback",
    },
    "ar": {
        "title": "شاركنا تجربتك",
        "intro": "ملاحظاتك تساعد المستشفى على تحسين خدماته. يرجى وصف تجربتك بالعربية أو الإنجليزية.",
        "label": "ملاحظاتك",
        "placeholder": "اكتب ملاحظاتك أو شكواك هنا...",
        "submit": "إرسال الملاحظات",
        "empty_warning": "يرجى كتابة ملاحظاتك قبل الإرسال.",
        "thanks": "شكرا لك، تم تسجيل ملاحظاتك.",
        "sentiment": "المشاعر",
        "confidence": "درجة الثقة",
        "complaint": "نوع الشكوى",
        "dash_title": "لوحة تحليل الملاحظات",
        "total": "إجمالي الملاحظات",
        "positive_share": "نسبة الإيجابية",
        "negative_share": "نسبة السلبية",
        "avg_confidence": "متوسط الثقة",
        "sentiment_chart": "توزيع المشاعر",
        "complaint_chart": "أنواع الشكاوى",
        "trend_chart": "الملاحظات عبر الزمن",
        "score_chart": "توزيع درجات الثقة",
        "count": "العدد",
        "date": "التاريخ",
        "no_data": "لم يتم جمع أي ملاحظات بعد.",
        "complaints_title": "الشكاوى والتصدير",
        "filter_sentiment": "تصفية حسب المشاعر",
        "filter_type": "تصفية حسب نوع الشكوى",
        "search": "بحث في نص الملاحظات",
        "download": "تحميل ملف CSV",
        "showing": "عرض {count} من {total} سجل",
        "id": "الرقم",
        "created_at": "التاريخ والوقت",
        "language": "اللغة",
        "text": "الملاحظات",
    },
}

LABELS_AR = {
    "Positive": "إيجابي",
    "Neutral": "محايد",
    "Negative": "سلبي",
    "Waiting Time": "وقت الانتظار",
    "Staff Behavior": "سلوك الموظفين",
    "Medical Care": "الرعاية الطبية",
    "Billing": "الفواتير والتكلفة",
    "Cleanliness": "النظافة",
    "Facilities": "المرافق",
    "Appointments": "المواعيد",
    "Other": "أخرى",
    "No Complaint": "لا توجد شكوى",
    "en": "الإنجليزية",
    "ar": "العربية",
}

LANGUAGE_NAMES_EN = {"en": "English", "ar": "Arabic"}

SENTIMENT_COLORS = {"Positive": "rgb(47,158,68)", "Neutral": "rgb(134,142,150)", "Negative": "rgb(224,49,49)"}

COLUMNS = ["id", "created_at", "language", "text", "sentiment", "score", "complaint_type"]


def label(value, lang):
    if lang == "ar":
        return LABELS_AR.get(value, value)
    return LANGUAGE_NAMES_EN.get(value, value)


def prepare(df):
    data = pd.DataFrame(df).copy() if df is not None else pd.DataFrame()
    for column in COLUMNS:
        if column not in data.columns:
            data[column] = None
    data["score"] = pd.to_numeric(data["score"], errors="coerce")
    data["created"] = pd.to_datetime(data["created_at"], errors="coerce")
    return data


def render_patient_page(analyze_fn, save_fn, lang="en"):
    t = TEXT[lang]
    st.header(t["title"])
    st.write(t["intro"])
    with st.form("patient_feedback_form", clear_on_submit=True):
        text = st.text_area(t["label"], height=170, placeholder=t["placeholder"])
        submitted = st.form_submit_button(t["submit"])
    if not submitted:
        return
    if not text.strip():
        st.warning(t["empty_warning"])
        return
    result = analyze_fn(text)
    save_fn(text, result, lang)
    st.success(t["thanks"])
    first, second, third = st.columns(3)
    first.metric(t["sentiment"], label(result["sentiment"], lang))
    second.metric(t["confidence"], f"{result['score'] * 100:.0f}%")
    third.metric(t["complaint"], label(result["complaint_type"], lang))


def render_dashboard(df, lang="en"):
    t = TEXT[lang]
    st.header(t["dash_title"])
    data = prepare(df)
    if data.empty:
        st.info(t["no_data"])
        return
    data["sentiment_label"] = data["sentiment"].map(lambda value: label(value, lang))
    data["type_label"] = data["complaint_type"].map(lambda value: label(value, lang))
    total = len(data)
    positive = (data["sentiment"] == "Positive").mean() * 100
    negative = (data["sentiment"] == "Negative").mean() * 100
    average = data["score"].mean()
    average = 0.0 if pd.isna(average) else average
    columns = st.columns(4)
    columns[0].metric(t["total"], f"{total}")
    columns[1].metric(t["positive_share"], f"{positive:.0f}%")
    columns[2].metric(t["negative_share"], f"{negative:.0f}%")
    columns[3].metric(t["avg_confidence"], f"{average * 100:.0f}%")

    color_map = {label(key, lang): color for key, color in SENTIMENT_COLORS.items()}
    left, right = st.columns(2)
    with left:
        pie = px.pie(
            data,
            names="sentiment_label",
            hole=0.45,
            color="sentiment_label",
            color_discrete_map=color_map,
            title=t["sentiment_chart"],
        )
        st.plotly_chart(pie)
    with right:
        complaints = data[data["complaint_type"] != "No Complaint"]
        counts = complaints["type_label"].value_counts().reset_index()
        counts.columns = ["type", "count"]
        if counts.empty:
            st.info(t["no_data"])
        else:
            bar = px.bar(
                counts.sort_values("count"),
                x="count",
                y="type",
                orientation="h",
                title=t["complaint_chart"],
                labels={"count": t["count"], "type": t["complaint"]},
                color_discrete_sequence=["rgb(25,113,194)"],
            )
            st.plotly_chart(bar)

    left, right = st.columns(2)
    with left:
        dated = data.dropna(subset=["created"]).copy()
        if dated.empty:
            st.info(t["no_data"])
        else:
            dated["day"] = dated["created"].dt.normalize()
            trend = dated.groupby(["day", "sentiment_label"]).size().reset_index(name="count")
            line = px.line(
                trend,
                x="day",
                y="count",
                color="sentiment_label",
                markers=True,
                color_discrete_map=color_map,
                title=t["trend_chart"],
                labels={"day": t["date"], "count": t["count"], "sentiment_label": t["sentiment"]},
            )
            st.plotly_chart(line)
    with right:
        scores = data.dropna(subset=["score"])
        if scores.empty:
            st.info(t["no_data"])
        else:
            histogram = px.histogram(
                scores,
                x="score",
                nbins=10,
                color="sentiment_label",
                color_discrete_map=color_map,
                title=t["score_chart"],
                labels={"score": t["confidence"], "sentiment_label": t["sentiment"]},
            )
            st.plotly_chart(histogram)


def render_complaints_page(df, lang="en"):
    t = TEXT[lang]
    st.header(t["complaints_title"])
    data = prepare(df)
    if data.empty:
        st.info(t["no_data"])
        return
    sentiments = [value for value in ["Positive", "Neutral", "Negative"] if value in set(data["sentiment"])]
    types = sorted(set(data["complaint_type"].dropna()))
    first, second, third = st.columns(3)
    chosen_sentiments = first.multiselect(
        t["filter_sentiment"], sentiments, default=sentiments, format_func=lambda value: label(value, lang)
    )
    chosen_types = second.multiselect(
        t["filter_type"], types, default=types, format_func=lambda value: label(value, lang)
    )
    query = third.text_input(t["search"]).strip()
    mask = data["sentiment"].isin(chosen_sentiments) & data["complaint_type"].isin(chosen_types)
    if query:
        mask &= data["text"].astype(str).str.contains(query, case=False, regex=False)
    filtered = data[mask]
    st.caption(t["showing"].format(count=len(filtered), total=len(data)))

    view = filtered[COLUMNS].copy()
    view["sentiment"] = view["sentiment"].map(lambda value: label(value, lang))
    view["complaint_type"] = view["complaint_type"].map(lambda value: label(value, lang))
    view["language"] = view["language"].map(lambda value: label(value, lang))
    view = view.rename(
        columns={
            "id": t["id"],
            "created_at": t["created_at"],
            "language": t["language"],
            "text": t["text"],
            "sentiment": t["sentiment"],
            "score": t["confidence"],
            "complaint_type": t["complaint"],
        }
    )
    st.dataframe(view, hide_index=True)
    export = filtered[COLUMNS].to_csv(index=False).encode("utf-8-sig")
    st.download_button(t["download"], data=export, file_name="patient_feedback_export.csv", mime="text/csv")
