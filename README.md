Patient Feedback Analysis System
================================

A bilingual (Arabic / English) Streamlit application that collects patient feedback for a hospital, analyses the sentiment of each comment, classifies the complaint type, stores everything in SQLite and presents the results in an administrator dashboard.

Project 8 - Beneficiary: Hospital - AI component: sentiment analysis and complaint classification.

Project structure
-----------------

    patient-feedback-analysis/
        app.py              Member 1  Integration layer and main Streamlit app
        fallbacks.py        Member 1  Built-in fallback AI, data and database
        fallback_ui.py      Member 1  Built-in fallback frontend
        requirements.txt    Member 1  Python dependencies
        README.md           Member 1  This file
        sentiment.py        Member 2  clean_text, analyze_sentiment
        classifier.py       Member 3  classify_complaint
        evaluation.py       Member 3  evaluate
        data_utils.py       Member 4  load_demo_data, load_test_set
        database.py         Member 5  init_db, add_feedback, get_all_feedback, verify_admin
        frontend.py         Member 6  render_patient_page, render_dashboard, render_complaints_page
        data/
            demo_feedback.csv   Member 4  demo comments
            test_set.csv        Member 4  labelled test set

The files of Members 2 to 6 are optional at first. Until a member uploads a file, app.py runs the matching built-in fallback, so the application always works. Once a member file with the agreed function names is uploaded, app.py switches to it automatically.

Unified analysis function
-------------------------

    analyze(text) -> {"sentiment": "Positive" | "Neutral" | "Negative",
                      "score": float between 0 and 1,
                      "complaint_type": one of the nine agreed complaint types}

Agreed complaint types: Waiting Time, Staff Behavior, Medical Care, Billing, Cleanliness, Facilities, Appointments, Other, No Complaint.

Integration contract
--------------------

Member 2 - sentiment.py
    clean_text(text) -> str
    analyze_sentiment(text) -> {"sentiment": str, "score": float}

Member 3 - classifier.py and evaluation.py
    classify_complaint(text) -> str (one of the agreed complaint types)
    evaluate(y_true, y_pred) -> {"accuracy": float, "f1_macro": float, "f1_weighted": float, "labels": list, "confusion_matrix": list of lists}

Member 4 - data_utils.py and data folder
    load_demo_data() -> DataFrame with columns text and optionally created_at
    load_test_set() -> DataFrame with columns text, sentiment, complaint_type

Member 5 - database.py
    init_db() -> None
    add_feedback(text, sentiment, score, complaint_type, language="en", created_at=None) -> int
    get_all_feedback() -> DataFrame with columns id, text, language, sentiment, score, complaint_type, created_at
    verify_admin(username, password) -> bool

Member 6 - frontend.py
    render_patient_page(analyze_fn, save_fn, lang)
    render_dashboard(df, lang)
    render_complaints_page(df, lang)
    lang is "en" or "ar". save_fn(text, result, lang) stores a feedback record.

Administrator access
--------------------

The default administrator account is admin with password admin123. Change it on Streamlit Cloud by adding the following lines in the app Settings under Secrets:

    ADMIN_USERNAME = "your-username"
    ADMIN_PASSWORD = "your-strong-password"

Pages
-----

Patient Feedback is public. Dashboard, Complaints and Export, Model Evaluation and Integration Status appear after administrator login.

Notes
-----

SQLite data on Streamlit Cloud is not permanent: the database file is recreated and re-seeded with the demo data whenever the app restarts.
