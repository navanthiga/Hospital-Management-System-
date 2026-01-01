import os
from werkzeug.security import generate_password_hash
from datetime import date,time,timedelta
from ..application import create_app
from ..extensions import db
from ..models import User,Department,Doctor,Patient,Availability

def seed(app):
    with app.app_context():
        print('Creating database tables...')
        db.create_all()
        admin_email='admin@hospital.local'
        if not User.query.filter_by(email=admin_email).first():
            print('Seeding admin user...')
            admin=User(email=admin_email,password_hash=generate_password_hash('AdminPass123!'),role='admin')
            db.session.add(admin)
            db.session.commit()
        else:
            print('Admin already exists')
        departments=[('Cardiology','Heart-related care'),('General Medicine','Primary care & general consultations'),('Neurology','Brain and nerve disorders')]
        for name,desc in departments:
            if not Department.query.filter_by(name=name).first():
                d=Department(name=name,description=desc)
                db.session.add(d)
        db.session.commit()
        print('Seeding doctors...')
        doc_info=[('a.rao@hospital.local','Dr. A. Rao','Cardiology'),('n.singh@hospital.local','Dr. Neha Singh','Cardiology'),('v.kumar@hospital.local','Dr. Vivek Kumar','General Medicine'),('p.patel@hospital.local','Dr. Priya Patel','General Medicine'),('s.iyer@hospital.local','Dr. S. Iyer','Neurology'),('r.das@hospital.local','Dr. R. Das','Neurology'),]
        for email,full_name,dept_name in doc_info:
            if User.query.filter_by(email=email).first():
                continue
            user=User(email=email,password_hash=generate_password_hash('DocPass123!'),role='doctor')
            db.session.add(user)
            db.session.flush()
            dept=Department.query.filter_by(name=dept_name).first()
            doc=Doctor(user_id=user.id,full_name=full_name,specialization=dept.name,department_id=dept.department_id)
            db.session.add(doc)
            dept.doctors_registered+=1
        db.session.commit()
        print('Seeding patients...')
        patients=[('kamal@patient.local','Kamal R'),('anita@patient.local','Anita S')]
        for email,full_name in patients:
            if User.query.filter_by(email=email).first():
                continue
            user=User(email=email,password_hash=generate_password_hash('Patient123!'),role='patient')
            db.session.add(user)
            db.session.flush()
            patient=Patient(user_id=user.id,full_name=full_name)
            db.session.add(patient)
        db.session.commit()
        print('Seeding availability slots...')
        today=date.today()
        doctors=Doctor.query.all()
        for doc in doctors:
            for d_offset in range(1,4):
                slot_date=today+timedelta(days=d_offset)
                for hour in (9,10,11):
                    slot_time=time(hour,0,0)
                    exists=Availability.query.filter_by(doctor_id=doc.doctor_id,date=slot_date,time=slot_time).first()
                    if not exists:
                        av=Availability(doctor_id=doc.doctor_id,date=slot_date,time=slot_time)
                        db.session.add(av)
        db.session.commit()
        print('Seeding complete.')

if __name__=='__main__':
    app=create_app()
    print("DB PATH:",app.config["SQLALCHEMY_DATABASE_URI"])
    seed(app)