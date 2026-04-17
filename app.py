from flask import Flask, render_template, request
from flask_socketio import SocketIO
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

# =========================
# 🔷 APP CONFIG
# =========================

app = Flask(__name__)

app.config['SECRET_KEY'] = "Cisco@2025_BTHDC"
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///bthdcmyclinicapp.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

# SocketIO
socketio = SocketIO(app, async_mode='threading')

# =========================
# 🔷 DATABASE MODELS
# =========================

class Investigation(db.Model):
    __tablename__ = 'investigations'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)


class Patient(db.Model):
    __tablename__ = 'patients'

    patid = db.Column(db.Integer, primary_key=True)
    fullname = db.Column(db.String(150))
    phone = db.Column(db.String(20))
    timereg = db.Column(db.DateTime, default=datetime.utcnow)
    investigation_id = db.Column(db.Integer, db.ForeignKey('investigations.id'))
    produration = db.Column(db.Integer)
    status = db.Column(db.String(50), default='waiting')


# =========================
# 🔷 AUTO CREATE TABLES + DEFAULT DATA
# =========================

def setup_database():
    with app.app_context():
        db.create_all()

        # Insert default data if not exists
        if not Investigation.query.first():
            ct = Investigation(name="CT")
            mri = Investigation(name="MRI")

            db.session.add(ct)
            db.session.add(mri)
            db.session.commit()

        print("✅ Database ready")


# =========================
# 🔷 ROUTES
# =========================

@app.route('/')
def display():
    patients = Patient.query.all()

    ct_list = []
    mri_list = []

    for p in patients:
        if p.investigation_id == 1:
            ct_list.append(p.fullname)
        elif p.investigation_id == 2:
            mri_list.append(p.fullname)

    return render_template('display.html', ct=ct_list, mri=mri_list)


@app.route('/add-page')
def add_page():
    return render_template('add.html')


@app.route('/add', methods=['POST'])
def add_patient():
    name = request.form['name']
    dept = request.form['department']

    # Map CT/MRI → investigation_id
    investigation_id = 1 if dept == "CT" else 2

    patient = Patient(
        fullname=name,
        investigation_id=investigation_id,
        produration=30
    )

    db.session.add(patient)
    db.session.commit()

    # 🔥 Send updated queue instantly
    patients = Patient.query.all()

    data = {
        "CT": [p.fullname for p in patients if p.investigation_id == 1],
        "MRI": [p.fullname for p in patients if p.investigation_id == 2]
    }

    socketio.emit('queue_update', data)

    return "Patient added"


# =========================
# 🔷 RUN APP
# =========================

if __name__ == '__main__':
    setup_database()   # 👈 call it here
    socketio.run(app, debug=True)