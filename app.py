from flask import Flask, render_template, request, redirect, flash, session, Response
import sqlite3
import pickle
import re
from datetime import datetime

app = Flask(__name__)
app.secret_key = "healthprediction"

# Load ML Model
model = pickle.load(open("health_model.pkl", "rb"))


# ---------------- VALIDATION ----------------

def validate_data(fullname, dob, email, glucose, haemoglobin, cholesterol):

    if fullname.strip() == "":
        return "Full Name is required"

    email_pattern = r'^[\w\.-]+@[\w\.-]+\.\w+$'

    if not re.match(email_pattern, email):
        return "Invalid Email Address"

    try:
        dob_date = datetime.strptime(dob, "%Y-%m-%d").date()

        if dob_date > datetime.today().date():
            return "Date of Birth cannot be a future date"

    except ValueError:
        return "Invalid Date"

    try:
        glucose = float(glucose)
        haemoglobin = float(haemoglobin)
        cholesterol = float(cholesterol)

    except ValueError:
        return "Blood values must be numeric"

    if glucose < 0:
        return "Glucose cannot be negative"

    if haemoglobin < 0:
        return "Haemoglobin cannot be negative"

    if cholesterol < 0:
        return "Cholesterol cannot be negative"

    return None


# ---------------- LOGIN ----------------

@app.route('/', methods=['GET', 'POST'])
def login():

    if request.method == 'POST':

        username = request.form['username']
        password = request.form['password']

        if username == "admin" and password == "admin123":

            session['user'] = username
            return redirect('/dashboard')

        flash("Invalid Username or Password", "danger")

    return render_template('login.html')


# ---------------- DASHBOARD ----------------

@app.route('/dashboard')
def dashboard():

    if 'user' not in session:
        return redirect('/')

    conn = sqlite3.connect('database.db')
    cur = conn.cursor()

    cur.execute("SELECT * FROM patients")
    patients = cur.fetchall()

    conn.close()

    total = len(patients)

    healthy = 0
    risk = 0

    for patient in patients:

        if "High" in str(patient[7]):
            risk += 1
        else:
            healthy += 1

    return render_template(
        'dashboard.html',
        total=total,
        healthy=healthy,
        risk=risk
    )


# ---------------- PATIENTS ----------------

@app.route('/patients', methods=['GET', 'POST'])
def patients():

    if 'user' not in session:
        return redirect('/')

    if request.method == 'POST':

        fullname = request.form['fullname']
        dob = request.form['dob']
        email = request.form['email']

        glucose = request.form['glucose']
        haemoglobin = request.form['haemoglobin']
        cholesterol = request.form['cholesterol']

        error = validate_data(
            fullname,
            dob,
            email,
            glucose,
            haemoglobin,
            cholesterol
        )

        if error:
            flash(error, "danger")
            return redirect('/patients')

        glucose = float(glucose)
        haemoglobin = float(haemoglobin)
        cholesterol = float(cholesterol)

        prediction = model.predict(
            [[glucose, haemoglobin, cholesterol]]
        )

        remarks = str(prediction[0])

        conn = sqlite3.connect('database.db')
        cur = conn.cursor()

        cur.execute("""
        INSERT INTO patients
        (
            fullname,
            dob,
            email,
            glucose,
            haemoglobin,
            cholesterol,
            remarks
        )
        VALUES (?,?,?,?,?,?,?)
        """,
        (
            fullname,
            dob,
            email,
            glucose,
            haemoglobin,
            cholesterol,
            remarks
        ))

        conn.commit()
        conn.close()

        flash("Patient Saved Successfully", "success")

        return redirect('/patients')

    conn = sqlite3.connect('database.db')
    cur = conn.cursor()

    cur.execute("SELECT * FROM patients")
    patient_list = cur.fetchall()

    conn.close()

    risk_count = 0
    healthy_count = 0

    for p in patient_list:

        if "High" in str(p[7]):
            risk_count += 1
        else:
            healthy_count += 1

    return render_template(
        'patients.html',
        patients=patient_list,
        risk_count=risk_count,
        healthy_count=healthy_count
    )


# ---------------- EDIT ----------------

@app.route('/edit/<int:id>', methods=['GET', 'POST'])
def edit(id):

    if 'user' not in session:
        return redirect('/')

    conn = sqlite3.connect('database.db')
    cur = conn.cursor()

    if request.method == 'POST':

        fullname = request.form['fullname']
        dob = request.form['dob']
        email = request.form['email']

        glucose = request.form['glucose']
        haemoglobin = request.form['haemoglobin']
        cholesterol = request.form['cholesterol']

        error = validate_data(
            fullname,
            dob,
            email,
            glucose,
            haemoglobin,
            cholesterol
        )

        if error:
            flash(error, "danger")
            return redirect(f'/edit/{id}')

        glucose = float(glucose)
        haemoglobin = float(haemoglobin)
        cholesterol = float(cholesterol)

        prediction = model.predict(
            [[glucose, haemoglobin, cholesterol]]
        )

        remarks = str(prediction[0])

        cur.execute("""
        UPDATE patients
        SET fullname=?,
            dob=?,
            email=?,
            glucose=?,
            haemoglobin=?,
            cholesterol=?,
            remarks=?
        WHERE id=?
        """,
        (
            fullname,
            dob,
            email,
            glucose,
            haemoglobin,
            cholesterol,
            remarks,
            id
        ))

        conn.commit()
        conn.close()

        flash("Patient Updated Successfully", "info")

        return redirect('/patients')

    cur.execute(
        "SELECT * FROM patients WHERE id=?",
        (id,)
    )

    patient = cur.fetchone()

    conn.close()

    return render_template(
        'edit.html',
        patient=patient
    )


# ---------------- DELETE ----------------

@app.route('/delete/<int:id>')
def delete(id):

    if 'user' not in session:
        return redirect('/')

    conn = sqlite3.connect('database.db')
    cur = conn.cursor()

    cur.execute(
        "DELETE FROM patients WHERE id=?",
        (id,)
    )

    conn.commit()
    conn.close()

    flash("Patient Deleted Successfully", "warning")

    return redirect('/patients')


# ---------------- EXPORT CSV ----------------

@app.route('/export')
def export():

    if 'user' not in session:
        return redirect('/')

    conn = sqlite3.connect('database.db')
    cur = conn.cursor()

    cur.execute("SELECT * FROM patients")
    rows = cur.fetchall()

    conn.close()

    csv_data = "ID,Name,DOB,Email,Glucose,Haemoglobin,Cholesterol,Remarks\n"

    for row in rows:
        csv_data += ",".join(map(str, row))
        csv_data += "\n"

    return Response(
        csv_data,
        mimetype="text/csv",
        headers={
            "Content-Disposition":
            "attachment; filename=patients.csv"
        }
    )


# ---------------- LOGOUT ----------------

@app.route('/logout')
def logout():

    session.clear()

    flash("Logged Out Successfully", "success")

    return redirect('/')


# ---------------- RUN ----------------

if __name__ == "__main__":
    app.run(debug=True)