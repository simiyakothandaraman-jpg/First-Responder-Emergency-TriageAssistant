from flask import Flask, request, jsonify, render_template, redirect, url_for, session
import json
import os
from datetime import datetime

app = Flask(__name__)
app.secret_key = "supersecretkey"  # Required for session management

# --------------------------
# JSON Database
# --------------------------
DATABASE_FILE = "database.json"

# --------------------------
# Expanded Triage rules
# --------------------------
TRIAGE_RULES = [
    # Cardiovascular
    {
        "keywords": ["chest pain", "dizzy", "palpitation", "shortness of breath", "pressure in chest", "syncope"],
        "differentials": ["Acute Coronary Syndrome", "Myocardial Infarction", "Angina Pectoris", "Aortic Dissection", "Heart Failure", "Arrhythmia"],
        "steps": ["Perform ECG immediately", "Check BP, HR, RR, SpO₂", "Give Aspirin 325mg if no allergy", "Start oxygen if SpO₂ < 94%", "Draw cardiac enzyme labs", "Consider IV access and continuous monitoring"]
    },
    # Respiratory
    {
        "keywords": ["cough", "shortness of breath", "wheeze", "chest tightness", "difficulty breathing", "sputum"],
        "differentials": ["Asthma Exacerbation", "COPD Exacerbation", "Pneumonia", "Pulmonary Embolism", "Heart Failure", "Pneumothorax"],
        "steps": ["Check vitals immediately", "Administer oxygen", "Perform chest X-ray", "Give bronchodilator if indicated", "Obtain arterial blood gas if needed", "Consider anticoagulation if PE suspected"]
    },
    # Infection / Fever
    {
        "keywords": ["fever", "cough", "body ache", "chills", "sore throat", "rash", "vomiting", "diarrhea"],
        "differentials": ["Viral Infection", "Bacterial Infection", "Sepsis", "Influenza", "COVID-19", "Meningitis", "Gastroenteritis"],
        "steps": ["Check vitals including temperature", "Give antipyretics like paracetamol", "Start IV fluids if needed", "Order CBC and blood cultures", "Isolate patient if infectious", "Consider lumbar puncture if meningitis suspected"]
    },
    # Neurological
    {
        "keywords": ["headache", "confusion", "weakness", "numbness", "dizziness", "seizure", "loss of consciousness", "visual changes"],
        "differentials": ["Stroke / TIA", "Migraine", "Hypoglycemia", "Meningitis", "Seizure disorder", "Intracranial hemorrhage", "Encephalopathy"],
        "steps": ["Check vitals", "Perform neurological examination", "Check blood glucose", "Order CT/MRI if stroke suspected", "Administer supportive care", "Monitor airway and neurological status"]
    },
    # Gastrointestinal
    {
        "keywords": ["abdominal pain", "nausea", "vomiting", "diarrhea", "constipation", "jaundice", "hematemesis"],
        "differentials": ["Gastroenteritis", "Appendicitis", "Peptic Ulcer Disease", "Pancreatitis", "Gallstones / Cholecystitis", "Hepatitis", "Bowel obstruction"],
        "steps": ["Check vitals", "Perform abdominal exam", "Order CBC, electrolytes", "Order ultrasound or CT abdomen", "Provide IV fluids and symptomatic treatment", "Consider surgical consult if acute abdomen"]
    },
    # Musculoskeletal / Trauma
    {
        "keywords": ["joint pain", "swelling", "stiffness", "muscle pain", "back pain", "trauma", "fracture", "bleeding"],
        "differentials": ["Osteoarthritis", "Rheumatoid Arthritis", "Gout", "Muscle Strain", "Fracture", "Sprain", "Soft tissue injury"],
        "steps": ["Perform musculoskeletal examination", "Order X-ray if fracture suspected", "Check inflammatory markers", "Give analgesics or NSAIDs", "Provide rest and supportive care", "Immobilize if fracture suspected"]
    },
    # Renal / Urological
    {
        "keywords": ["flank pain", "urination pain", "blood in urine", "frequent urination", "oliguria"],
        "differentials": ["Urinary Tract Infection", "Kidney Stones", "Acute Kidney Injury", "Pyelonephritis", "Bladder obstruction"],
        "steps": ["Check vitals and urine output", "Perform urinalysis", "Order renal function tests", "Start IV fluids if dehydrated", "Consider imaging like ultrasound or CT"]
    },
    # Endocrine / Metabolic
    {
        "keywords": ["polyuria", "polydipsia", "fatigue", "confusion", "weight loss", "high blood sugar", "low blood sugar"],
        "differentials": ["Diabetic Ketoacidosis", "Hypoglycemia", "Hyperosmolar Hyperglycemic State", "Thyroid Storm", "Adrenal Crisis"],
        "steps": ["Check vitals and glucose immediately", "Start IV fluids", "Administer insulin if DKA", "Correct electrolytes", "Monitor for complications"]
    },
    # Pediatric / Misc
    {
        "keywords": ["crying", "refusal to feed", "vomiting", "rash", "fever", "lethargy"],
        "differentials": ["Viral infection", "Bacterial infection", "Dehydration", "Meningitis", "Congenital conditions"],
        "steps": ["Assess airway, breathing, circulation", "Check vitals", "Start IV fluids if dehydrated", "Obtain labs if needed", "Monitor closely"]
    },
    # General / Unknown
    {
        "keywords": [],
        "differentials": ["Not enough information"],
        "steps": ["Take detailed medical history", "Perform complete physical examination", "Check full set of vitals", "Order basic lab tests", "Monitor patient closely"]
    }
]

# --------------------------
# Database helpers
# --------------------------
def load_database():
    if not os.path.exists(DATABASE_FILE):
        with open(DATABASE_FILE, "w") as f:
            json.dump({"users": [], "patients": []}, f, indent=4)
    with open(DATABASE_FILE, "r") as f:
        return json.load(f)

def save_database(data):
    with open(DATABASE_FILE, "w") as f:
        json.dump(data, f, indent=4)

def create_user(username, password):
    db = load_database()
    if any(u["username"] == username for u in db["users"]):
        return False
    db["users"].append({"username": username, "password": password})
    save_database(db)
    return True

def authenticate(username, password):
    db = load_database()
    return any(u["username"] == username and u["password"] == password for u in db["users"])

def save_patient(entry):
    db = load_database()
    db["patients"].append(entry)
    save_database(db)

# --------------------------
# Routes
# --------------------------
@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        if authenticate(username, password):
            session["user"] = username
            return redirect(url_for("main"))
        else:
            return render_template("login.html", error="Invalid username or password")
    return render_template("login.html", error=None)

@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        confirm = request.form.get("confirm")
        if password != confirm:
            return render_template("signup.html", error="Passwords do not match")
        if create_user(username, password):
            return redirect(url_for("login"))
        else:
            return render_template("signup.html", error="Username already exists")
    return render_template("signup.html", error=None)

@app.route("/main")
def main():
    if "user" not in session:
        return redirect(url_for("login"))
    return render_template("main.html", user=session["user"])

@app.route("/triage", methods=["POST"])
def triage():
    data = request.json
    name = data.get("name", "Unknown")
    age = data.get("age", "Unknown")
    gender = data.get("gender", "Unknown")
    symptoms = data.get("symptoms", "").lower()

    matched_rule = None
    for rule in TRIAGE_RULES:
        if any(keyword in symptoms for keyword in rule["keywords"]):
            matched_rule = rule
            break
    if not matched_rule:
        matched_rule = TRIAGE_RULES[-1]

    entry = {
        "name": name,
        "age": age,
        "gender": gender,
        "symptoms": symptoms,
        "analysis": {
            "differentials": matched_rule["differentials"],
            "steps": matched_rule["steps"]
        },
        "timestamp": str(datetime.now())
    }

    save_patient(entry)
    return jsonify(entry)

@app.route("/logout")
def logout():
    session.pop("user", None)
    return redirect(url_for("login"))

# --------------------------
# Run server
# --------------------------
if __name__ == "__main__":
    app.run(debug=True)
