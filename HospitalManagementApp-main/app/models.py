from .extensions import db
from flask_login import UserMixin
class User(db.Model,UserMixin):
    __tablename__='users'
    id=db.Column(db.Integer,primary_key=True)
    email=db.Column(db.String(255),unique=True,nullable=False,index=True)
    password_hash=db.Column(db.String(255),nullable=False)
    role=db.Column(db.String(20),nullable=False)
    is_active=db.Column(db.Boolean,default=True,nullable=False)
    blacklisted=db.Column(db.Boolean,default=False,nullable=False)
    created_at=db.Column(db.DateTime,server_default=db.func.now())
class Department(db.Model):
    __tablename__='departments'
    department_id=db.Column(db.Integer,primary_key=True)
    name=db.Column(db.String(120),unique=True,nullable=False)
    description=db.Column(db.Text)
    doctors_registered=db.Column(db.Integer,default=0,nullable=False)
class Doctor(db.Model):
    __tablename__='doctors'
    doctor_id=db.Column(db.Integer,primary_key=True)
    user_id=db.Column(db.Integer,db.ForeignKey('users.id'),nullable=False,unique=True)
    department_id=db.Column(db.Integer,db.ForeignKey('departments.department_id'))
    full_name=db.Column(db.String(255),nullable=False)
    specialization=db.Column(db.String(255))
    bio=db.Column(db.Text)
    phone=db.Column(db.String(30))
    created_at=db.Column(db.DateTime,server_default=db.func.now())
    user=db.relationship('User')
    department=db.relationship('Department',backref='doctors')
class Patient(db.Model):
    __tablename__='patients'
    patient_id=db.Column(db.Integer,primary_key=True)
    user_id=db.Column(db.Integer,db.ForeignKey('users.id'),nullable=False,unique=True)
    full_name=db.Column(db.String(255),nullable=False)
    age=db.Column(db.Integer)
    gender=db.Column(db.String(10))
    phone=db.Column(db.String(30))
    address=db.Column(db.Text)
    created_at=db.Column(db.DateTime,server_default=db.func.now())
    user=db.relationship('User')
class Availability(db.Model):
    __tablename__='availability'
    availability_id=db.Column(db.Integer,primary_key=True)
    doctor_id=db.Column(db.Integer,db.ForeignKey('doctors.doctor_id'),nullable=False)
    date=db.Column(db.Date,nullable=False)
    time=db.Column(db.Time,nullable=False)
    is_booked=db.Column(db.Boolean,default=False,nullable=False)
    created_at=db.Column(db.DateTime,server_default=db.func.now())
    __table_args__=(db.UniqueConstraint('doctor_id','date','time',name='uix_doctor_date_time'),)
class Appointment(db.Model):
    __tablename__='appointments'
    appointment_id=db.Column(db.Integer,primary_key=True)
    patient_id=db.Column(db.Integer,db.ForeignKey('patients.patient_id'),nullable=False)
    doctor_id=db.Column(db.Integer,db.ForeignKey('doctors.doctor_id'),nullable=False)
    date=db.Column(db.Date,nullable=False)
    time=db.Column(db.Time,nullable=False)
    status=db.Column(db.String(20),nullable=False,default='Booked')
    reason=db.Column(db.Text)
    created_at=db.Column(db.DateTime,server_default=db.func.now())
    doctor=db.relationship('Doctor')
    patient=db.relationship('Patient')
    treatment=db.relationship('Treatment',backref='appointment',uselist=False)
    __table_args__=(db.UniqueConstraint('doctor_id','date','time',name='uix_appointment_slot'),)
class Treatment(db.Model):
    __tablename__='treatments'
    treatment_id=db.Column(db.Integer,primary_key=True)
    appointment_id=db.Column(db.Integer,db.ForeignKey('appointments.appointment_id'),nullable=False,unique=True)
    doctor_id=db.Column(db.Integer,db.ForeignKey('doctors.doctor_id'),nullable=False)
    diagnosis=db.Column(db.Text,nullable=False)
    prescription=db.Column(db.Text)
    notes=db.Column(db.Text)
    created_at=db.Column(db.DateTime,server_default=db.func.now())