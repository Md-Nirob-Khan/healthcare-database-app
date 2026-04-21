
import streamlit as st
import sqlite3
import pandas as pd
from datetime import datetime, date
from contextlib import closing

st.set_page_config(
    page_title="Healthcare Database System for Disease Prediction",
    page_icon="🏥",
    layout="wide"
)

DB_FILE = "healthcare_system.db"

# -----------------------------
# STYLING
st.markdown("""
<style>
.main-header {
    background: linear-gradient(135deg, #0ea5e9, #2563eb, #7c3aed);
    padding: 24px;
    border-radius: 18px;
    color: white;
    margin-bottom: 18px;
    box-shadow: 0 10px 30px rgba(0,0,0,0.12);
}
.main-title {
    font-size: 34px;
    font-weight: 800;
    margin-bottom: 6px;
    color: white !important;
}
.sub-title {
    font-size: 15px;
    opacity: 0.95;
    color: white !important;
}
.section-card {
    background: linear-gradient(180deg, #ffffff, #f8fafc);
    padding: 18px;
    border-radius: 18px;
    border: 1px solid #e2e8f0;
    box-shadow: 0 8px 24px rgba(15, 23, 42, 0.08);
    margin-bottom: 16px;
    color: #111827 !important;
}
.metric-card {
    background: linear-gradient(135deg, #ecfeff, #eff6ff);
    padding: 18px;
    border-radius: 16px;
    border-left: 6px solid #06b6d4;
    box-shadow: 0 8px 18px rgba(0,0,0,0.05);
    color: #111827 !important;
}
.high-risk {
    background: linear-gradient(135deg, #fef2f2, #fff7ed);
    border-left: 8px solid #dc2626;
    padding: 18px;
    border-radius: 16px;
    color: #111827 !important;
}
.medium-risk {
    background: linear-gradient(135deg, #fffbeb, #fff7ed);
    border-left: 8px solid #f59e0b;
    padding: 18px;
    border-radius: 16px;
    color: #111827 !important;
}
.low-risk {
    background: linear-gradient(135deg, #f0fdf4, #ecfeff);
    border-left: 8px solid #16a34a;
    padding: 18px;
    border-radius: 16px;
    color: #111827 !important;
}
.footer-note {
    text-align: center;
    color: #475569 !important;
    font-size: 14px;
    margin-top: 16px;
}
.small-note {
    color: #475569 !important;
    font-size: 13px;
}

/* Force dark text inside all light cards */
.metric-card,
.metric-card *,
.section-card,
.section-card *,
.high-risk,
.high-risk *,
.medium-risk,
.medium-risk *,
.low-risk,
.low-risk * {
    color: #111827 !important;
}

/* Streamlit metric widget text */
div[data-testid="stMetricValue"] {
    color: #111827 !important;
}

div[data-testid="stMetricLabel"] {
    color: #111827 !important;
}
</style>
""", unsafe_allow_html=True)


# -----------------------------
# DATABASE HELPERS
# -----------------------------
def get_connection():
    conn = sqlite3.connect(DB_FILE, check_same_thread=False)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def execute_query(query, params=(), fetch=False, many=False):
    conn = get_connection()
    try:
        with closing(conn.cursor()) as cur:
            if many:
                cur.executemany(query, params)
            else:
                cur.execute(query, params)
            conn.commit()
            if fetch:
                return cur.fetchall()
            return None
    finally:
        conn.close()


def read_df(query, params=()):
    conn = get_connection()
    try:
        return pd.read_sql_query(query, conn, params=params)
    finally:
        conn.close()


def table_has_data(table_name):
    rows = execute_query(f"SELECT COUNT(*) FROM {table_name}", fetch=True)
    return rows[0][0] > 0


# -----------------------------
# SCHEMA
# -----------------------------
def init_db():
    execute_query("""
    CREATE TABLE IF NOT EXISTS patients (
        patient_id TEXT PRIMARY KEY,
        full_name TEXT NOT NULL,
        age INTEGER NOT NULL CHECK(age > 0 AND age <= 120),
        gender TEXT NOT NULL CHECK(gender IN ('Male', 'Female', 'Other')),
        blood_group TEXT NOT NULL CHECK(blood_group IN ('A+','A-','B+','B-','AB+','AB-','O+','O-')),
        phone TEXT,
        address TEXT,
        occupation TEXT,
        marital_status TEXT,
        allergies TEXT,
        smoking TEXT CHECK(smoking IN ('Yes', 'No')),
        alcohol TEXT CHECK(alcohol IN ('Yes', 'No')),
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    );
    """)

    execute_query("""
    CREATE TABLE IF NOT EXISTS providers (
        provider_id TEXT PRIMARY KEY,
        provider_name TEXT NOT NULL,
        specialty TEXT NOT NULL,
        license_no TEXT UNIQUE,
        room_no TEXT,
        availability TEXT,
        phone TEXT,
        created_at TEXT NOT NULL
    );
    """)

    execute_query("""
    CREATE TABLE IF NOT EXISTS symptoms (
        symptom_id INTEGER PRIMARY KEY AUTOINCREMENT,
        symptom_name TEXT NOT NULL UNIQUE
    );
    """)

    execute_query("""
    CREATE TABLE IF NOT EXISTS visits (
        visit_id TEXT PRIMARY KEY,
        patient_id TEXT NOT NULL,
        provider_id TEXT,
        visit_date TEXT NOT NULL,
        chief_complaint TEXT,
        previous_medical_history TEXT,
        blood_pressure INTEGER,
        blood_sugar INTEGER,
        temperature REAL,
        spo2 INTEGER,
        heart_rate INTEGER,
        weight_kg REAL,
        height_cm REAL,
        bmi REAL,
        notes TEXT,
        created_at TEXT NOT NULL,
        FOREIGN KEY(patient_id) REFERENCES patients(patient_id) ON DELETE CASCADE,
        FOREIGN KEY(provider_id) REFERENCES providers(provider_id) ON DELETE SET NULL
    );
    """)

    execute_query("""
    CREATE TABLE IF NOT EXISTS visit_symptoms (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        visit_id TEXT NOT NULL,
        symptom_id INTEGER NOT NULL,
        severity TEXT NOT NULL CHECK(severity IN ('Low', 'Medium', 'High')),
        duration_days INTEGER DEFAULT 1,
        UNIQUE(visit_id, symptom_id),
        FOREIGN KEY(visit_id) REFERENCES visits(visit_id) ON DELETE CASCADE,
        FOREIGN KEY(symptom_id) REFERENCES symptoms(symptom_id) ON DELETE CASCADE
    );
    """)

    execute_query("""
    CREATE TABLE IF NOT EXISTS diagnoses (
        diagnosis_id TEXT PRIMARY KEY,
        visit_id TEXT NOT NULL,
        confirmed_disease TEXT NOT NULL,
        icd_code TEXT,
        confidence_score REAL,
        confirmed_by_provider_id TEXT,
        confirmed_date TEXT NOT NULL,
        diagnosis_notes TEXT,
        FOREIGN KEY(visit_id) REFERENCES visits(visit_id) ON DELETE CASCADE,
        FOREIGN KEY(confirmed_by_provider_id) REFERENCES providers(provider_id) ON DELETE SET NULL
    );
    """)

    execute_query("""
    CREATE TABLE IF NOT EXISTS ai_predictions (
        prediction_id TEXT PRIMARY KEY,
        visit_id TEXT NOT NULL,
        predicted_disease TEXT NOT NULL,
        risk_level TEXT NOT NULL CHECK(risk_level IN ('Low', 'Medium', 'High')),
        risk_score REAL NOT NULL CHECK(risk_score >= 0 AND risk_score <= 100),
        model_name TEXT NOT NULL,
        recommended_provider_id TEXT,
        recommended_department TEXT,
        recommendation TEXT,
        prediction_time TEXT NOT NULL,
        FOREIGN KEY(visit_id) REFERENCES visits(visit_id) ON DELETE CASCADE,
        FOREIGN KEY(recommended_provider_id) REFERENCES providers(provider_id) ON DELETE SET NULL
    );
    """)

    execute_query("""
    CREATE TABLE IF NOT EXISTS treatments (
        treatment_id TEXT PRIMARY KEY,
        diagnosis_id TEXT NOT NULL,
        treatment_type TEXT NOT NULL,
        medicine_name TEXT,
        dosage TEXT,
        duration_days INTEGER,
        outcome TEXT,
        follow_up_date TEXT,
        created_at TEXT NOT NULL,
        FOREIGN KEY(diagnosis_id) REFERENCES diagnoses(diagnosis_id) ON DELETE CASCADE
    );
    """)

    execute_query("CREATE INDEX IF NOT EXISTS idx_visits_patient_id ON visits(patient_id);")
    execute_query("CREATE INDEX IF NOT EXISTS idx_visits_provider_id ON visits(provider_id);")
    execute_query("CREATE INDEX IF NOT EXISTS idx_ai_predictions_visit_id ON ai_predictions(visit_id);")
    execute_query("CREATE INDEX IF NOT EXISTS idx_diagnoses_visit_id ON diagnoses(visit_id);")
    execute_query("CREATE INDEX IF NOT EXISTS idx_visit_symptoms_visit_id ON visit_symptoms(visit_id);")

    seed_data()


def seed_data():
    if not table_has_data("providers"):
        now = datetime.now().isoformat(timespec="seconds")
        providers = [
            ("DR-101", "Dr. Hasan", "Medicine", "LIC-2001", "101", "9 AM - 2 PM", "01700010001", now),
            ("DR-102", "Dr. Amina", "Neurology", "LIC-2002", "202", "10 AM - 4 PM", "01700010002", now),
            ("DR-103", "Dr. John", "Cardiology", "LIC-2003", "303", "1 PM - 6 PM", "01700010003", now),
            ("DR-104", "Dr. Lee", "Endocrinology", "LIC-2004", "404", "9 AM - 1 PM", "01700010004", now),
            ("DR-105", "Dr. Rahman", "General Medicine", "LIC-2005", "105", "8 AM - 12 PM", "01700010005", now),
        ]
        execute_query("""
            INSERT INTO providers
            (provider_id, provider_name, specialty, license_no, room_no, availability, phone, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, providers, many=True)

    if not table_has_data("symptoms"):
        symptom_names = [
            ("Fever",), ("Cough",), ("Fatigue",), ("Headache",), ("Chest Pain",),
            ("Breathing Issue",), ("Body Pain",), ("Dizziness",), ("Nausea",),
            ("Sore Throat",), ("Vomiting",), ("Diarrhea",), ("Joint Pain",)
        ]
        execute_query("INSERT INTO symptoms (symptom_name) VALUES (?)", symptom_names, many=True)

    if not table_has_data("patients"):
        now = datetime.now().isoformat(timespec="seconds")
        patients = [
            ("P-101", "Ali Hasan", 30, "Male", "A+", "01700000001", "Dhaka", "Engineer", "Single", "None", "No", "No", now, now),
            ("P-102", "Sara Islam", 24, "Female", "B+", "01700000002", "Chittagong", "Student", "Single", "Dust", "No", "No", now, now),
            ("P-103", "John Mathew", 45, "Male", "O+", "01700000003", "Beaumont", "Manager", "Married", "Penicillin", "No", "No", now, now),
        ]
        execute_query("""
            INSERT INTO patients (
                patient_id, full_name, age, gender, blood_group, phone, address, occupation,
                marital_status, allergies, smoking, alcohol, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, patients, many=True)

    if not table_has_data("visits"):
        now = datetime.now().isoformat(timespec="seconds")
        sample_visits = [
            ("V-1001", "P-101", "DR-101", "2026-04-07", "Fever and cough", "No major history", 128, 100, 101.2, 97, 92, 65, 170, 22.5, "Initial consultation", now),
            ("V-1002", "P-102", "DR-102", "2026-04-07", "Headache and fever", "Migraine history", 118, 95, 99.8, 98, 80, 54, 160, 21.1, "Observation required", now),
            ("V-1003", "P-103", "DR-103", "2026-04-07", "Chest pain and high BP", "Family cardiac history", 158, 130, 98.8, 95, 110, 74, 172, 25.0, "High priority case", now),
        ]
        execute_query("""
            INSERT INTO visits (
                visit_id, patient_id, provider_id, visit_date, chief_complaint, previous_medical_history,
                blood_pressure, blood_sugar, temperature, spo2, heart_rate, weight_kg, height_cm, bmi,
                notes, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, sample_visits, many=True)

        symptom_map = read_df("SELECT symptom_id, symptom_name FROM symptoms")
        symptom_lookup = dict(zip(symptom_map["symptom_name"], symptom_map["symptom_id"]))

        visit_symptoms = [
            ("V-1001", symptom_lookup["Fever"], "High", 3),
            ("V-1001", symptom_lookup["Cough"], "Medium", 3),
            ("V-1001", symptom_lookup["Fatigue"], "Medium", 2),
            ("V-1002", symptom_lookup["Headache"], "High", 2),
            ("V-1002", symptom_lookup["Fever"], "Low", 1),
            ("V-1003", symptom_lookup["Chest Pain"], "High", 1),
            ("V-1003", symptom_lookup["Dizziness"], "Medium", 1),
        ]
        execute_query("""
            INSERT INTO visit_symptoms (visit_id, symptom_id, severity, duration_days)
            VALUES (?, ?, ?, ?)
        """, visit_symptoms, many=True)

        sample_predictions = [
            ("PR-1001", "V-1001", "Flu / Viral Infection", "High", 78, "Rule-Based + Decision Support", "DR-101", "Medicine", "Rest, fluids, and physician consultation advised.", now),
            ("PR-1002", "V-1002", "Migraine / Fever-related Illness", "Medium", 52, "Rule-Based + Decision Support", "DR-102", "Neurology", "Neurology review if symptoms persist.", now),
            ("PR-1003", "V-1003", "Hypertension / Cardiac Risk", "High", 84, "Rule-Based + Decision Support", "DR-103", "Cardiology", "Immediate cardiology consultation is recommended.", now),
        ]
        execute_query("""
            INSERT INTO ai_predictions (
                prediction_id, visit_id, predicted_disease, risk_level, risk_score, model_name,
                recommended_provider_id, recommended_department, recommendation, prediction_time
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, sample_predictions, many=True)

        sample_diagnoses = [
            ("DG-1001", "V-1001", "Flu / Viral Infection", "J11", 0.78, "DR-101", "2026-04-07", "Confirmed after examination"),
            ("DG-1002", "V-1002", "Migraine / Fever-related Illness", "G43", 0.70, "DR-102", "2026-04-07", "Observed and confirmed"),
            ("DG-1003", "V-1003", "Hypertension / Cardiac Risk", "I10", 0.84, "DR-103", "2026-04-07", "Requires monitoring"),
        ]
        execute_query("""
            INSERT INTO diagnoses (
                diagnosis_id, visit_id, confirmed_disease, icd_code, confidence_score,
                confirmed_by_provider_id, confirmed_date, diagnosis_notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, sample_diagnoses, many=True)

        sample_treatments = [
            ("TR-1001", "DG-1001", "Medication", "Paracetamol", "500 mg twice daily", 5, "Improving", "2026-04-12", now),
            ("TR-1002", "DG-1002", "Medication", "Migraine Relief Tablet", "1 tablet as needed", 7, "Stable", "2026-04-14", now),
            ("TR-1003", "DG-1003", "Monitoring + Medication", "BP Control Medicine", "As prescribed", 14, "Under observation", "2026-04-21", now),
        ]
        execute_query("""
            INSERT INTO treatments (
                treatment_id, diagnosis_id, treatment_type, medicine_name, dosage,
                duration_days, outcome, follow_up_date, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, sample_treatments, many=True)


# -----------------------------
# PREDICTION LOGIC
# -----------------------------
def predict_disease(symptoms, bp, sugar, temp, spo2, heart_rate, bmi):
    score = 0

    if "Fever" in symptoms:
        score += 12
    if "Cough" in symptoms:
        score += 10
    if "Fatigue" in symptoms:
        score += 8
    if "Headache" in symptoms:
        score += 8
    if "Chest Pain" in symptoms:
        score += 22
    if "Breathing Issue" in symptoms:
        score += 20
    if "Body Pain" in symptoms:
        score += 8
    if "Dizziness" in symptoms:
        score += 10
    if "Nausea" in symptoms:
        score += 8
    if "Sore Throat" in symptoms:
        score += 8
    if "Vomiting" in symptoms:
        score += 8
    if "Diarrhea" in symptoms:
        score += 8
    if "Joint Pain" in symptoms:
        score += 7

    if bp > 140:
        score += 16
    if sugar > 180:
        score += 16
    if temp > 100.4:
        score += 12
    if spo2 < 94:
        score += 18
    if heart_rate > 110:
        score += 10
    if bmi > 30:
        score += 8

    disease = "General Checkup Needed"
    provider_id = "DR-105"
    doctor = "Dr. Rahman"
    department = "General Medicine"
    recommendation = "Maintain healthy lifestyle and regular follow-up."

    if "Chest Pain" in symptoms and bp > 140:
        disease = "Hypertension / Cardiac Risk"
        provider_id = "DR-103"
        doctor = "Dr. John"
        department = "Cardiology"
        recommendation = "Immediate cardiology consultation is recommended."

    elif "Cough" in symptoms and "Breathing Issue" in symptoms and spo2 < 94:
        disease = "Respiratory Infection / Asthma Risk"
        provider_id = "DR-101"
        doctor = "Dr. Hasan"
        department = "Pulmonology"
        recommendation = "Chest examination and respiratory support needed."

    elif "Fever" in symptoms and "Cough" in symptoms and "Fatigue" in symptoms:
        disease = "Flu / Viral Infection"
        provider_id = "DR-101"
        doctor = "Dr. Hasan"
        department = "Medicine"
        recommendation = "Rest, fluids, medication, and physician consultation advised."

    elif sugar > 180 and "Fatigue" in symptoms:
        disease = "Diabetes Risk"
        provider_id = "DR-104"
        doctor = "Dr. Lee"
        department = "Endocrinology"
        recommendation = "Blood sugar control, test follow-up, and endocrinology review advised."

    elif "Headache" in symptoms and "Fever" in symptoms:
        disease = "Migraine / Fever-related Illness"
        provider_id = "DR-102"
        doctor = "Dr. Amina"
        department = "Neurology"
        recommendation = "Neurology review if symptoms persist."

    if score >= 70:
        risk = "High"
    elif score >= 40:
        risk = "Medium"
    else:
        risk = "Low"

    return {
        "disease": disease,
        "risk_level": risk,
        "risk_score": min(score, 100),
        "provider_id": provider_id,
        "doctor": doctor,
        "department": department,
        "recommendation": recommendation,
        "model_name": "Rule-Based + Decision Support",
    }


# -----------------------------
# ID GENERATORS
# -----------------------------
def next_custom_id(prefix, table, column):
    rows = execute_query(f"SELECT {column} FROM {table} ORDER BY {column} DESC LIMIT 1", fetch=True)
    if not rows:
        return f"{prefix}-1001"
    last_val = rows[0][0]
    try:
        number = int(str(last_val).split("-")[1]) + 1
    except Exception:
        number = 1001
    return f"{prefix}-{number}"


# -----------------------------
# UI COMPONENTS
# -----------------------------
def render_header():
    st.markdown("""
    <div class="main-header">
        <div class="main-title">🏥 Healthcare Database System for Disease Prediction</div>
        <div class="sub-title">
            Developed by <b>Md Nirob Khan</b> | Lamar ID: <b>L20658219</b><br>
            INEN5394 Engineering Database Design | Lamar University | Spring 2026
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("""
    <div class="section-card">
    This upgraded version uses a real SQLite relational database with normalized tables for patients,
    providers, visits, symptoms, AI predictions, confirmed diagnoses, and treatments.
    It is designed for a database-focused software demonstration with decision support features.
    </div>
    """, unsafe_allow_html=True)


def dashboard_page():
    st.subheader("📊 Dashboard Overview")

    totals = {
        "patients": execute_query("SELECT COUNT(*) FROM patients", fetch=True)[0][0],
        "providers": execute_query("SELECT COUNT(*) FROM providers", fetch=True)[0][0],
        "visits": execute_query("SELECT COUNT(*) FROM visits", fetch=True)[0][0],
        "diagnoses": execute_query("SELECT COUNT(*) FROM diagnoses", fetch=True)[0][0],
    }

    risk_df = read_df("""
        SELECT risk_level, COUNT(*) AS total
        FROM ai_predictions
        GROUP BY risk_level
    """)
    risk_map = {row["risk_level"]: int(row["total"]) for _, row in risk_df.iterrows()}

    c1, c2, c3, c4 = st.columns(4)
    c1.markdown(f'<div class="metric-card"><h3>Total Patients</h3><h2>{totals["patients"]}</h2></div>', unsafe_allow_html=True)
    c2.markdown(f'<div class="metric-card"><h3>Total Visits</h3><h2>{totals["visits"]}</h2></div>', unsafe_allow_html=True)
    c3.markdown(f'<div class="metric-card"><h3>Providers</h3><h2>{totals["providers"]}</h2></div>', unsafe_allow_html=True)
    c4.markdown(f'<div class="metric-card"><h3>Diagnoses</h3><h2>{totals["diagnoses"]}</h2></div>', unsafe_allow_html=True)

    st.write("")
    c5, c6, c7 = st.columns(3)
    c5.metric("High Risk Cases", risk_map.get("High", 0))
    c6.metric("Medium Risk Cases", risk_map.get("Medium", 0))
    c7.metric("Low Risk Cases", risk_map.get("Low", 0))

    st.markdown("### Recent Visit Records")
    recent_visits = read_df("""
        SELECT v.visit_id, p.full_name, v.visit_date, v.chief_complaint,
               ap.predicted_disease, ap.risk_level, ap.risk_score
        FROM visits v
        JOIN patients p ON p.patient_id = v.patient_id
        LEFT JOIN ai_predictions ap ON ap.visit_id = v.visit_id
        ORDER BY v.visit_date DESC, v.visit_id DESC
        LIMIT 10
    """)
    st.dataframe(recent_visits, use_container_width=True)

    col1, col2 = st.columns(2)
    with col1:
        st.markdown("### Risk Level Distribution")
        if not risk_df.empty:
            st.bar_chart(risk_df.set_index("risk_level"))
        else:
            st.info("No risk data available yet.")

    with col2:
        st.markdown("### Department-wise Predicted Cases")
        dept_df = read_df("""
            SELECT recommended_department AS department, COUNT(*) AS total
            FROM ai_predictions
            GROUP BY recommended_department
            ORDER BY total DESC
        """)
        if not dept_df.empty:
            st.bar_chart(dept_df.set_index("department"))
        else:
            st.info("No department data available yet.")


def patient_registration_page():
    st.subheader("🧾 Add New Patient")
    new_patient_id = next_custom_id("P", "patients", "patient_id")
    now = datetime.now().isoformat(timespec="seconds")

    with st.form("new_patient_form"):
        col1, col2, col3 = st.columns(3)

        with col1:
            patient_id = st.text_input("Patient ID", value=new_patient_id)
            name = st.text_input("Full Name")
            age = st.number_input("Age", min_value=1, max_value=120, value=25)
            gender = st.selectbox("Gender", ["Male", "Female", "Other"])
            blood_group = st.selectbox("Blood Group", ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"])

        with col2:
            phone = st.text_input("Phone")
            address = st.text_area("Address")
            occupation = st.text_input("Occupation")
            marital_status = st.selectbox("Marital Status", ["Single", "Married", "Divorced", "Widowed"])

        with col3:
            allergies = st.text_input("Allergies")
            smoking = st.selectbox("Smoking", ["No", "Yes"])
            alcohol = st.selectbox("Alcohol", ["No", "Yes"])

        submitted = st.form_submit_button("💾 Save Patient", use_container_width=True)

    if submitted:
        if not name.strip():
            st.error("Patient name is required.")
            return

        try:
            execute_query("""
                INSERT INTO patients (
                    patient_id, full_name, age, gender, blood_group, phone, address, occupation,
                    marital_status, allergies, smoking, alcohol, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                patient_id, name.strip(), age, gender, blood_group, phone.strip(), address.strip(),
                occupation.strip(), marital_status, allergies.strip(), smoking, alcohol, now, now
            ))
            st.success(f"Patient {name} saved successfully.")
        except sqlite3.IntegrityError as e:
            st.error(f"Could not save patient. Reason: {e}")


def visit_prediction_page():
    st.subheader("🩺 New Visit + AI Prediction")
    patients = read_df("SELECT patient_id, full_name FROM patients ORDER BY full_name")
    providers = read_df("SELECT provider_id, provider_name, specialty FROM providers ORDER BY provider_name")
    symptoms_df = read_df("SELECT symptom_id, symptom_name FROM symptoms ORDER BY symptom_name")

    if patients.empty:
        st.warning("Please add at least one patient first.")
        return

    patient_options = {f'{row["full_name"]} ({row["patient_id"]})': row["patient_id"] for _, row in patients.iterrows()}
    provider_options = {
        f'{row["provider_name"]} - {row["specialty"]} ({row["provider_id"]})': row["provider_id"]
        for _, row in providers.iterrows()
    }
    symptom_names = symptoms_df["symptom_name"].tolist()
    symptom_lookup = dict(zip(symptoms_df["symptom_name"], symptoms_df["symptom_id"]))

    with st.form("visit_form"):
        col1, col2, col3 = st.columns(3)

        with col1:
            selected_patient = st.selectbox("Select Patient", list(patient_options.keys()))
            visit_date_val = st.date_input("Visit Date", value=date.today())
            chief_complaint = st.text_area("Chief Complaint")
            previous_history = st.text_area("Previous Medical History")

        with col2:
            selected_provider = st.selectbox("Attending Provider", list(provider_options.keys()))
            bp = st.slider("Blood Pressure", 80, 220, 120)
            sugar = st.slider("Blood Sugar", 70, 350, 100)
            temp = st.slider("Body Temperature (F)", 95.0, 106.0, 98.6)

        with col3:
            spo2 = st.slider("SpO2 (%)", 70, 100, 98)
            heart_rate = st.slider("Heart Rate", 40, 160, 78)
            weight = st.number_input("Weight (kg)", min_value=20.0, max_value=200.0, value=60.0)
            height_cm = st.number_input("Height (cm)", min_value=80.0, max_value=230.0, value=165.0)

        symptoms = st.multiselect("Select Symptoms", symptom_names)
        severity_default = st.selectbox("Default Symptom Severity", ["Low", "Medium", "High"], index=1)
        duration_days = st.number_input("Default Symptom Duration (days)", min_value=1, max_value=30, value=3)
        notes = st.text_area("Clinical Notes")

        submit_visit = st.form_submit_button("🔍 Save Visit & Run Prediction", use_container_width=True)

    if submit_visit:
        if not symptoms:
            st.error("Please select at least one symptom.")
            return

        visit_id = next_custom_id("V", "visits", "visit_id")
        prediction_id = next_custom_id("PR", "ai_predictions", "prediction_id")
        patient_id = patient_options[selected_patient]
        provider_id = provider_options[selected_provider]
        bmi = weight / ((height_cm / 100) ** 2)

        prediction = predict_disease(symptoms, bp, sugar, temp, spo2, heart_rate, bmi)

        created_at = datetime.now().isoformat(timespec="seconds")

        execute_query("""
            INSERT INTO visits (
                visit_id, patient_id, provider_id, visit_date, chief_complaint, previous_medical_history,
                blood_pressure, blood_sugar, temperature, spo2, heart_rate, weight_kg, height_cm, bmi,
                notes, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            visit_id, patient_id, provider_id, str(visit_date_val), chief_complaint.strip(),
            previous_history.strip(), bp, sugar, temp, spo2, heart_rate, weight, height_cm,
            round(bmi, 2), notes.strip(), created_at
        ))

        symptom_rows = [
            (visit_id, symptom_lookup[symptom], severity_default, int(duration_days))
            for symptom in symptoms
        ]
        execute_query("""
            INSERT INTO visit_symptoms (visit_id, symptom_id, severity, duration_days)
            VALUES (?, ?, ?, ?)
        """, symptom_rows, many=True)

        execute_query("""
            INSERT INTO ai_predictions (
                prediction_id, visit_id, predicted_disease, risk_level, risk_score, model_name,
                recommended_provider_id, recommended_department, recommendation, prediction_time
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            prediction_id, visit_id, prediction["disease"], prediction["risk_level"],
            prediction["risk_score"], prediction["model_name"], prediction["provider_id"],
            prediction["department"], prediction["recommendation"], created_at
        ))

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Visit ID", visit_id)
        c2.metric("Risk Score", f'{prediction["risk_score"]}%')
        c3.metric("Risk Level", prediction["risk_level"])
        c4.metric("BMI", f"{bmi:.1f}")

        st.markdown(f"""
        <div class="section-card">
            <h3>Prediction Result</h3>
            <p><b>Possible Disease:</b> {prediction["disease"]}</p>
            <p><b>Recommended Doctor:</b> {prediction["doctor"]}</p>
            <p><b>Department:</b> {prediction["department"]}</p>
            <p><b>Recommendation:</b> {prediction["recommendation"]}</p>
            <p><b>Stored In:</b> visits, visit_symptoms, and ai_predictions tables</p>
        </div>
        """, unsafe_allow_html=True)

        if prediction["risk_level"] == "High":
            st.markdown('<div class="high-risk"><b>⚠️ Emergency Alert:</b> High-risk patient detected. Immediate medical attention required.</div>', unsafe_allow_html=True)
        elif prediction["risk_level"] == "Medium":
            st.markdown('<div class="medium-risk"><b>⚠️ Moderate Risk:</b> Clinical consultation recommended soon.</div>', unsafe_allow_html=True)
        else:
            st.markdown('<div class="low-risk"><b>✅ Low Risk:</b> Regular monitoring and follow-up advised.</div>', unsafe_allow_html=True)

        st.success("Visit record and AI prediction saved successfully.")


def patient_database_page():
    st.subheader("📂 Patient Database")
    df = read_df("""
        SELECT patient_id, full_name, age, gender, blood_group, phone, address,
               occupation, marital_status, allergies, smoking, alcohol, created_at
        FROM patients
        ORDER BY full_name
    """)

    if df.empty:
        st.info("No patient records found.")
        return

    col1, col2 = st.columns(2)
    with col1:
        search_name = st.text_input("Search by Patient Name")
    with col2:
        filter_gender = st.selectbox("Filter by Gender", ["All", "Male", "Female", "Other"])

    result = df.copy()
    if search_name:
        result = result[result["full_name"].str.contains(search_name, case=False, na=False)]
    if filter_gender != "All":
        result = result[result["gender"] == filter_gender]

    st.dataframe(result, use_container_width=True)

    csv = result.to_csv(index=False).encode("utf-8")
    st.download_button(
        "⬇ Download Patient Table as CSV",
        data=csv,
        file_name="patients_table.csv",
        mime="text/csv"
    )

    st.markdown("### Update Patient Record")
    patient_ids = df["patient_id"].tolist()
    selected_patient_id = st.selectbox("Choose Patient ID to Update", patient_ids)

    row = df[df["patient_id"] == selected_patient_id].iloc[0]
    with st.form("update_patient_form"):
        colu1, colu2 = st.columns(2)
        with colu1:
            new_name = st.text_input("Full Name", value=row["full_name"])
            new_age = st.number_input("Age", min_value=1, max_value=120, value=int(row["age"]))
            new_phone = st.text_input("Phone", value=row["phone"] if pd.notna(row["phone"]) else "")
            new_address = st.text_area("Address", value=row["address"] if pd.notna(row["address"]) else "")
        with colu2:
            new_occupation = st.text_input("Occupation", value=row["occupation"] if pd.notna(row["occupation"]) else "")
            new_allergies = st.text_input("Allergies", value=row["allergies"] if pd.notna(row["allergies"]) else "")
            new_smoking = st.selectbox("Smoking", ["No", "Yes"], index=1 if row["smoking"] == "Yes" else 0)
            new_alcohol = st.selectbox("Alcohol", ["No", "Yes"], index=1 if row["alcohol"] == "Yes" else 0)

        update_submit = st.form_submit_button("Update Patient")

    if update_submit:
        execute_query("""
            UPDATE patients
            SET full_name = ?, age = ?, phone = ?, address = ?, occupation = ?, allergies = ?,
                smoking = ?, alcohol = ?, updated_at = ?
            WHERE patient_id = ?
        """, (
            new_name.strip(), int(new_age), new_phone.strip(), new_address.strip(),
            new_occupation.strip(), new_allergies.strip(), new_smoking, new_alcohol,
            datetime.now().isoformat(timespec="seconds"), selected_patient_id
        ))
        st.success("Patient record updated. Refreshing page...")
        st.rerun()

    st.markdown("### Delete Patient Record")
    st.caption("Deleting a patient will also remove linked visits due to cascading relationships.")
    delete_patient_id = st.selectbox("Choose Patient ID to Delete", patient_ids, key="delete_patient")
    if st.button("🗑️ Delete Selected Patient"):
        execute_query("DELETE FROM patients WHERE patient_id = ?", (delete_patient_id,))
        st.success(f"Patient {delete_patient_id} deleted.")
        st.rerun()


def visits_history_page():
    st.subheader("📋 Visit History")
    visits = read_df("""
        SELECT v.visit_id, v.visit_date, p.full_name, pr.provider_name, v.chief_complaint,
               v.blood_pressure, v.blood_sugar, v.temperature, v.spo2, v.heart_rate, v.bmi
        FROM visits v
        JOIN patients p ON p.patient_id = v.patient_id
        LEFT JOIN providers pr ON pr.provider_id = v.provider_id
        ORDER BY v.visit_date DESC, v.visit_id DESC
    """)

    if visits.empty:
        st.info("No visits found.")
        return

    col1, col2 = st.columns(2)
    with col1:
        name_search = st.text_input("Search by Patient")
    with col2:
        date_filter = st.text_input("Filter by Visit Date (YYYY-MM-DD)")

    result = visits.copy()
    if name_search:
        result = result[result["full_name"].str.contains(name_search, case=False, na=False)]
    if date_filter:
        result = result[result["visit_date"].astype(str).str.contains(date_filter)]

    st.dataframe(result, use_container_width=True)

    st.markdown("### Visit Symptom Details")
    visit_ids = result["visit_id"].tolist()
    if visit_ids:
        selected_visit = st.selectbox("Select Visit ID", visit_ids)
        symptom_detail = read_df("""
            SELECT vs.visit_id, s.symptom_name, vs.severity, vs.duration_days
            FROM visit_symptoms vs
            JOIN symptoms s ON s.symptom_id = vs.symptom_id
            WHERE vs.visit_id = ?
        """, (selected_visit,))
        st.dataframe(symptom_detail, use_container_width=True)


def ai_predictions_page():
    st.subheader("🤖 AI Prediction Log")
    pred_df = read_df("""
        SELECT ap.prediction_id, ap.visit_id, p.full_name, ap.predicted_disease, ap.risk_level,
               ap.risk_score, ap.model_name, ap.recommended_department, ap.prediction_time
        FROM ai_predictions ap
        JOIN visits v ON v.visit_id = ap.visit_id
        JOIN patients p ON p.patient_id = v.patient_id
        ORDER BY ap.prediction_time DESC
    """)

    if pred_df.empty:
        st.info("No AI predictions found.")
        return

    risk_filter = st.selectbox("Filter by Risk Level", ["All", "High", "Medium", "Low"])
    result = pred_df.copy()
    if risk_filter != "All":
        result = result[result["risk_level"] == risk_filter]

    st.dataframe(result, use_container_width=True)
    st.caption("This table stores AI predictions separately from confirmed diagnoses for proper database design.")


def diagnosis_treatment_page():
    st.subheader("🧠 Confirm Diagnosis & Add Treatment")
    visit_options_df = read_df("""
        SELECT v.visit_id, p.full_name, v.visit_date, ap.predicted_disease
        FROM visits v
        JOIN patients p ON p.patient_id = v.patient_id
        LEFT JOIN ai_predictions ap ON ap.visit_id = v.visit_id
        ORDER BY v.visit_date DESC, v.visit_id DESC
    """)
    providers = read_df("SELECT provider_id, provider_name FROM providers ORDER BY provider_name")

    if visit_options_df.empty:
        st.warning("No visits available.")
        return

    visit_options = {
        f'{row["visit_id"]} | {row["full_name"]} | {row["visit_date"]} | Predicted: {row["predicted_disease"]}': row["visit_id"]
        for _, row in visit_options_df.iterrows()
    }
    provider_options = {f'{row["provider_name"]} ({row["provider_id"]})': row["provider_id"] for _, row in providers.iterrows()}

    with st.form("diagnosis_form"):
        selected_visit_label = st.selectbox("Select Visit", list(visit_options.keys()))
        confirmed_disease = st.text_input("Confirmed Disease")
        icd_code = st.text_input("ICD Code")
        confidence_score = st.slider("Confidence Score", 0.0, 1.0, 0.80, 0.01)
        confirmed_provider = st.selectbox("Confirmed By", list(provider_options.keys()))
        diagnosis_notes = st.text_area("Diagnosis Notes")
        create_diag = st.form_submit_button("✅ Save Confirmed Diagnosis", use_container_width=True)

    if create_diag:
        if not confirmed_disease.strip():
            st.error("Confirmed disease is required.")
        else:
            diagnosis_id = next_custom_id("DG", "diagnoses", "diagnosis_id")
            execute_query("""
                INSERT INTO diagnoses (
                    diagnosis_id, visit_id, confirmed_disease, icd_code, confidence_score,
                    confirmed_by_provider_id, confirmed_date, diagnosis_notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                diagnosis_id,
                visit_options[selected_visit_label],
                confirmed_disease.strip(),
                icd_code.strip(),
                float(confidence_score),
                provider_options[confirmed_provider],
                str(date.today()),
                diagnosis_notes.strip()
            ))
            st.success(f"Diagnosis {diagnosis_id} saved successfully.")

    st.markdown("---")
    st.markdown("### Add Treatment")
    diagnosis_df = read_df("""
        SELECT d.diagnosis_id, d.confirmed_disease, p.full_name, d.confirmed_date
        FROM diagnoses d
        JOIN visits v ON v.visit_id = d.visit_id
        JOIN patients p ON p.patient_id = v.patient_id
        ORDER BY d.confirmed_date DESC, d.diagnosis_id DESC
    """)

    if diagnosis_df.empty:
        st.info("No diagnoses available yet for treatment entry.")
        return

    diagnosis_options = {
        f'{row["diagnosis_id"]} | {row["full_name"]} | {row["confirmed_disease"]}': row["diagnosis_id"]
        for _, row in diagnosis_df.iterrows()
    }

    with st.form("treatment_form"):
        selected_diag_label = st.selectbox("Select Diagnosis", list(diagnosis_options.keys()))
        treatment_type = st.selectbox("Treatment Type", ["Medication", "Therapy", "Monitoring", "Surgery", "Lifestyle Advice"])
        medicine_name = st.text_input("Medicine Name")
        dosage = st.text_input("Dosage")
        duration_days = st.number_input("Duration (days)", min_value=1, max_value=365, value=7)
        outcome = st.selectbox("Outcome", ["Planned", "Stable", "Improving", "Recovered", "Under observation"])
        follow_up_date = st.date_input("Follow Up Date", value=date.today())
        add_treatment = st.form_submit_button("💊 Save Treatment", use_container_width=True)

    if add_treatment:
        treatment_id = next_custom_id("TR", "treatments", "treatment_id")
        execute_query("""
            INSERT INTO treatments (
                treatment_id, diagnosis_id, treatment_type, medicine_name, dosage,
                duration_days, outcome, follow_up_date, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            treatment_id,
            diagnosis_options[selected_diag_label],
            treatment_type,
            medicine_name.strip(),
            dosage.strip(),
            int(duration_days),
            outcome,
            str(follow_up_date),
            datetime.now().isoformat(timespec="seconds")
        ))
        st.success(f"Treatment {treatment_id} saved successfully.")

    st.markdown("### Existing Diagnosis and Treatment Records")
    combined_df = read_df("""
        SELECT d.diagnosis_id, p.full_name, d.confirmed_disease, d.icd_code, d.confirmed_date,
               t.treatment_id, t.treatment_type, t.medicine_name, t.dosage, t.outcome, t.follow_up_date
        FROM diagnoses d
        JOIN visits v ON v.visit_id = d.visit_id
        JOIN patients p ON p.patient_id = v.patient_id
        LEFT JOIN treatments t ON t.diagnosis_id = d.diagnosis_id
        ORDER BY d.confirmed_date DESC
    """)
    st.dataframe(combined_df, use_container_width=True)


def provider_directory_page():
    st.subheader("👨‍⚕️ Provider Directory")
    provider_df = read_df("""
        SELECT provider_id, provider_name, specialty, license_no, room_no, availability, phone
        FROM providers
        ORDER BY provider_name
    """)
    st.dataframe(provider_df, use_container_width=True)

    st.markdown("### Add New Provider")
    with st.form("provider_form"):
        provider_id = st.text_input("Provider ID", value=next_custom_id("DR", "providers", "provider_id"))
        provider_name = st.text_input("Provider Name")
        specialty = st.text_input("Specialty")
        license_no = st.text_input("License Number")
        room_no = st.text_input("Room No")
        availability = st.text_input("Availability")
        phone = st.text_input("Phone")
        provider_submit = st.form_submit_button("Add Provider")

    if provider_submit:
        if not provider_name.strip() or not specialty.strip():
            st.error("Provider name and specialty are required.")
        else:
            try:
                execute_query("""
                    INSERT INTO providers (
                        provider_id, provider_name, specialty, license_no, room_no, availability, phone, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    provider_id.strip(), provider_name.strip(), specialty.strip(), license_no.strip(),
                    room_no.strip(), availability.strip(), phone.strip(),
                    datetime.now().isoformat(timespec="seconds")
                ))
                st.success("Provider added successfully.")
                st.rerun()
            except sqlite3.IntegrityError as e:
                st.error(f"Could not add provider. Reason: {e}")


def reports_analytics_page():
    st.subheader("📈 Reports & Analytics")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("### Predicted Disease Distribution")
        disease_df = read_df("""
            SELECT predicted_disease, COUNT(*) AS total
            FROM ai_predictions
            GROUP BY predicted_disease
            ORDER BY total DESC
        """)
        if not disease_df.empty:
            st.bar_chart(disease_df.set_index("predicted_disease"))
        else:
            st.info("No prediction data available.")

    with col2:
        st.markdown("### Confirmed Diagnosis Distribution")
        diag_df = read_df("""
            SELECT confirmed_disease, COUNT(*) AS total
            FROM diagnoses
            GROUP BY confirmed_disease
            ORDER BY total DESC
        """)
        if not diag_df.empty:
            st.bar_chart(diag_df.set_index("confirmed_disease"))
        else:
            st.info("No diagnosis data available.")

    c3, c4 = st.columns(2)
    with c3:
        st.markdown("### Provider Workload")
        workload_df = read_df("""
            SELECT pr.provider_name, COUNT(v.visit_id) AS total_visits
            FROM providers pr
            LEFT JOIN visits v ON v.provider_id = pr.provider_id
            GROUP BY pr.provider_name
            ORDER BY total_visits DESC
        """)
        if not workload_df.empty:
            st.bar_chart(workload_df.set_index("provider_name"))
        else:
            st.info("No workload data available.")

    with c4:
        st.markdown("### High Risk Cases")
        high_risk_df = read_df("""
            SELECT p.full_name, v.visit_id, ap.predicted_disease, ap.risk_score, ap.prediction_time
            FROM ai_predictions ap
            JOIN visits v ON v.visit_id = ap.visit_id
            JOIN patients p ON p.patient_id = v.patient_id
            WHERE ap.risk_level = 'High'
            ORDER BY ap.risk_score DESC
        """)
        st.dataframe(high_risk_df, use_container_width=True)

    st.markdown("### Download Report Tables")
    all_reports = {
        "patients.csv": read_df("SELECT * FROM patients"),
        "visits.csv": read_df("SELECT * FROM visits"),
        "ai_predictions.csv": read_df("SELECT * FROM ai_predictions"),
        "diagnoses.csv": read_df("SELECT * FROM diagnoses"),
        "treatments.csv": read_df("SELECT * FROM treatments"),
    }

    for fname, df in all_reports.items():
        st.download_button(
            label=f"Download {fname}",
            data=df.to_csv(index=False).encode("utf-8"),
            file_name=fname,
            mime="text/csv"
        )


def hospital_map_page():
    st.subheader("🗺️ Nearby Hospital & Clinic Map")
    hospital_data = pd.DataFrame({
        "Hospital": [
            "City Hospital",
            "Care Medical Center",
            "Health Plus Clinic",
            "Lamar Emergency Care"
        ],
        "lat": [30.0802, 30.0855, 30.0780, 30.0745],
        "lon": [-94.1266, -94.1300, -94.1200, -94.1180]
    })
    st.write("Sample nearby healthcare centers for patient referral and emergency support.")
    st.map(hospital_data)
    st.dataframe(hospital_data, use_container_width=True)


def schema_page():
    st.subheader("🗄️ Database Schema & Normalization")

    schema_df = pd.DataFrame([
        ["patients", "patient_id", "Stores patient demographic data", "1 patient → many visits"],
        ["providers", "provider_id", "Stores doctor/provider details", "1 provider → many visits"],
        ["symptoms", "symptom_id", "Stores symptom master list", "1 symptom → many visit_symptoms"],
        ["visits", "visit_id", "Stores visit-specific clinical records", "Links patients + providers"],
        ["visit_symptoms", "id", "Junction table for visit and symptoms", "Many-to-many resolution"],
        ["ai_predictions", "prediction_id", "Stores AI-generated disease predictions", "1 visit → many predictions possible"],
        ["diagnoses", "diagnosis_id", "Stores doctor-confirmed diagnoses", "1 visit → many diagnoses possible"],
        ["treatments", "treatment_id", "Stores treatment details", "1 diagnosis → many treatments"],
    ], columns=["Table", "Primary Key", "Purpose", "Relationship"])

    st.dataframe(schema_df, use_container_width=True)

    st.markdown("""
    <div class="section-card">
        <h3>Normalization Notes</h3>
        <ul>
            <li><b>1NF:</b> Each field stores atomic values only. No repeating groups in a single column.</li>
            <li><b>2NF:</b> Partial dependencies are removed by separating entities into dedicated tables.</li>
            <li><b>3NF:</b> Transitive dependencies are reduced by storing providers, diagnoses, treatments, and symptoms in their own tables.</li>
            <li><b>Referential Integrity:</b> Foreign keys are enforced in SQLite with cascading relationships where appropriate.</li>
        </ul>
    </div>
    """, unsafe_allow_html=True)

    st.code("""
patients(patient_id PK, ...)
providers(provider_id PK, ...)
visits(visit_id PK, patient_id FK, provider_id FK, ...)
symptoms(symptom_id PK, symptom_name)
visit_symptoms(id PK, visit_id FK, symptom_id FK, ...)
ai_predictions(prediction_id PK, visit_id FK, recommended_provider_id FK, ...)
diagnoses(diagnosis_id PK, visit_id FK, confirmed_by_provider_id FK, ...)
treatments(treatment_id PK, diagnosis_id FK, ...)
    """, language="sql")


def project_summary_page():
    st.subheader("📘 Project Summary")

    st.markdown("""
    <div style="
        background:#f8fafc;
        padding:20px;
        border-radius:15px;
        border:1px solid #cbd5e1;
        margin-bottom:15px;
        color:black;
    ">
        <h3>What makes this version stronger for a database course?</h3>
        <ul>
            <li>Uses a real SQLite relational database instead of temporary session memory</li>
            <li>Implements normalized tables for patients, visits, symptoms, diagnoses, providers, treatments, and AI predictions</li>
            <li>Includes CRUD operations</li>
            <li>Separates AI prediction from doctor-confirmed diagnosis</li>
            <li>Supports reports and analytics</li>
        </ul>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("""
    <div style="
        background:#eef2ff;
        padding:20px;
        border-radius:15px;
        border:1px solid #c7d2fe;
        margin-bottom:15px;
        color:black;
    ">
        <h3>Suggested Presentation Talking Points</h3>
        <ol>
            <li>Explain the healthcare data problem</li>
            <li>Show database schema</li>
            <li>Add patient</li>
            <li>Create visit + prediction</li>
            <li>Add diagnosis + treatment</li>
            <li>Show analytics dashboard</li>
        </ol>
    </div>
    """, unsafe_allow_html=True)

    st.markdown(
        '<div class="footer-note">Healthcare Database System Demo | SQLite + Streamlit + AI Decision Support</div>',
        unsafe_allow_html=True
    )


# -----------------------------
# MAIN APP
# -----------------------------
init_db()
render_header()

st.sidebar.title("📌 Navigation")
page = st.sidebar.radio(
    "Select Module",
    [
        "Dashboard",
        "Patient Registration",
        "New Visit & Prediction",
        "Patient Database",
        "Visit History",
        "AI Prediction Log",
        "Diagnosis & Treatment",
        "Provider Directory",
        "Reports & Analytics",
        "Hospital Map",
        "Database Schema",
        "Project Summary"
    ]
)

if page == "Dashboard":
    dashboard_page()
elif page == "Patient Registration":
    patient_registration_page()
elif page == "New Visit & Prediction":
    visit_prediction_page()
elif page == "Patient Database":
    patient_database_page()
elif page == "Visit History":
    visits_history_page()
elif page == "AI Prediction Log":
    ai_predictions_page()
elif page == "Diagnosis & Treatment":
    diagnosis_treatment_page()
elif page == "Provider Directory":
    provider_directory_page()
elif page == "Reports & Analytics":
    reports_analytics_page()
elif page == "Hospital Map":
    hospital_map_page()
elif page == "Database Schema":
    schema_page()
elif page == "Project Summary":
    project_summary_page()
