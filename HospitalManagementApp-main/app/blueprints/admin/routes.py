from flask import render_template,redirect,url_for
from flask_login import login_required,current_user
from . import admin_bp
from ...models import Doctor,Patient,Appointment
from datetime import date
from flask import render_template,redirect,url_for,flash,request
from ...extensions import db

@admin_bp.route('/dashboard')
@login_required
def dashboard():
    if current_user.role!='admin':
        return redirect(url_for('auth.login'))
    total_doctors=Doctor.query.count()
    total_patients=Patient.query.count()
    today_count=Appointment.query.filter_by(date=date.today()).count()
    return render_template('admin/dashboard.html',total_doctors=total_doctors,total_patients=total_patients,today_count=today_count)

@admin_bp.route('/doctors')
@login_required
def doctors_page():
    if current_user.role!='admin':
        return redirect(url_for('auth.login'))
    from ...models import Doctor,User,Department
    doctors=Doctor.query.join(User,Doctor.user_id==User.id).add_columns(Doctor.doctor_id,Doctor.full_name,Doctor.specialization,Department.name.label("dept_name"),User.email).join(Department,Doctor.department_id==Department.department_id)
    return render_template("admin/doctors.html",doctors=doctors)

@admin_bp.route('/doctors/add',methods=['GET','POST'])
@login_required
def add_doctor():
    if current_user.role!='admin':
        return redirect(url_for('auth.login'))
    from ...models import Department,User,Doctor,Availability
    from werkzeug.security import generate_password_hash
    from datetime import date,timedelta,time

    departments=Department.query.all()

    if request.method=="POST":
        full_name=request.form.get("full_name")
        email=request.form.get("email")
        password=request.form.get("password")
        dept_id=request.form.get("department")
        if not (full_name and email and password):
            flash("All fields are required","danger")
            return redirect(url_for("admin.add_doctor"))

        user=User(email=email,password_hash=generate_password_hash(password),role="doctor")
        db.session.add(user)
        db.session.flush()
        dept=Department.query.get(int(dept_id))
        doctor=Doctor(user_id=user.id,full_name=full_name,specialization=dept.name,department_id=dept.department_id)
        db.session.add(doctor)
        dept.doctors_registered+=1
        db.session.commit()
        today=date.today()
        for d in range(1,8):
            slot_date=today+timedelta(days=d)
            for hour in (9,10,11):
                db.session.add(Availability(doctor_id=doctor.doctor_id,date=slot_date,time=time(hour,0)))
        db.session.commit()
        flash("Doctor added successfully!","success")
        return redirect("/admin/doctors")

    return render_template("admin/add_doctor.html",departments=departments)
@admin_bp.route('/doctors/<int:doctor_id>/edit',methods=['GET','POST'])
@login_required
def edit_doctor(doctor_id):
    if current_user.role!='admin':
        return redirect(url_for('auth.login'))
    from ...models import Doctor,User,Department
    doctor=Doctor.query.get_or_404(doctor_id)
    user=User.query.get(doctor.user_id)
    departments=Department.query.all()
    if request.method=="POST":
        doctor.full_name=request.form.get("full_name")
        new_dept_id=request.form.get("department")
        user.email=request.form.get("email")
        if str(doctor.department_id)!=str(new_dept_id):
            dept=Department.query.get(int(new_dept_id))
            doctor.department_id=dept.department_id
            doctor.specialization=dept.name
        db.session.commit()
        flash("Doctor updated successfully!","success")
        return redirect("/admin/doctors")
    return render_template("admin/edit_doctor.html",doctor=doctor,user=user,departments=departments)

@admin_bp.route('/doctors/<int:doctor_id>/delete')
@login_required
def delete_doctor(doctor_id):
    if current_user.role!='admin':
        return redirect(url_for('auth.login'))
    from ...models import Doctor,User,Availability,Appointment,Treatment
    doctor=Doctor.query.get_or_404(doctor_id)
    user=User.query.get(doctor.user_id)
    Availability.query.filter_by(doctor_id=doctor_id).delete()
    doctor_appts=Appointment.query.filter_by(doctor_id=doctor_id).all()
    for appt in doctor_appts:
        Treatment.query.filter_by(appointment_id=appt.appointment_id).delete()
    Appointment.query.filter_by(doctor_id=doctor_id).delete()
    db.session.delete(doctor)
    db.session.delete(user)
    db.session.commit()
    flash("Doctor deleted successfully!","success")
    return redirect("/admin/doctors")

from flask import request

@admin_bp.route('/appointments')
@login_required
def admin_appointments():
    if current_user.role!='admin':
        return redirect(url_for('auth.login'))
    from ...models import Appointment,Patient,Doctor
    appts=(Appointment.query.join(Patient,Appointment.patient_id==Patient.patient_id).join(Doctor,Appointment.doctor_id==Doctor.doctor_id).add_columns(Appointment.appointment_id,Appointment.date,Appointment.time,Appointment.status,Patient.full_name.label("patient_name"),Doctor.full_name.label("doctor_name")).order_by(Appointment.date.desc(),Appointment.time.desc()).all())
    doctors=Doctor.query.all()
    return render_template('admin/appointments.html',appts=appts,doctors=doctors)


@admin_bp.route('/appointments/<int:appointment_id>/cancel',methods=['POST'])
@login_required
def admin_cancel_appointment(appointment_id):
    if current_user.role!='admin':
        return redirect(url_for('auth.login'))
    from ...models import Appointment,Availability
    from ...extensions import db
    appt=Appointment.query.get_or_404(appointment_id)
    appt.status="Cancelled"
    slot=Availability.query.filter_by(doctor_id=appt.doctor_id,date=appt.date,time=appt.time).first()
    if slot:
        slot.is_booked=False
    db.session.commit()
    flash("Appointment cancelled.","warning")
    return redirect(url_for('admin.admin_appointments'))


@admin_bp.route('/appointments/<int:appointment_id>/reassign',methods=['POST'])
@login_required
def admin_reassign_appointment(appointment_id):
    if current_user.role!='admin':
        return redirect(url_for('auth.login'))
    from ...models import Appointment,Doctor,Availability
    from ...extensions import db
    new_doctor_id=request.form.get('doctor_id',type=int)
    appt=Appointment.query.get_or_404(appointment_id)
    old_doctor=appt.doctor_id
    slot=Availability.query.filter_by(doctor_id=new_doctor_id,date=appt.date,time=appt.time,is_booked=False).first()
    if not slot:
        flash("Selected doctor is not available for this slot.","danger")
        return redirect(url_for('admin.admin_appointments'))
    old_slot=Availability.query.filter_by(doctor_id=old_doctor,date=appt.date,time=appt.time).first()
    if old_slot:
        old_slot.is_booked=False
    slot.is_booked=True
    appt.doctor_id=new_doctor_id
    db.session.commit()
    flash("Appointment reassigned successfully.","success")
    return redirect(url_for('admin.admin_appointments'))

@admin_bp.route('/users')
@login_required
def admin_users():
    if current_user.role!='admin':
        return redirect(url_for('auth.login'))
    from ...models import User,Patient,Doctor
    q=request.args.get('q','').strip()
    query=User.query
    if q:
        query=query.filter(User.email.ilike(f"%{q}%"))
    users=query.order_by(User.created_at.desc()).all()
    return render_template('admin/users.html',users=users,q=q)

@admin_bp.route('/users/<int:user_id>/blacklist',methods=['POST'])
@login_required
def admin_blacklist(user_id):
    if current_user.role!='admin':
        return redirect(url_for('auth.login'))
    from ...models import User
    from ...extensions import db
    user=User.query.get_or_404(user_id)
    user.blacklisted=not user.blacklisted
    db.session.commit()
    flash('User blacklisted.' if user.blacklisted else 'User removed from blacklist.','success')
    return redirect(url_for('admin.admin_users'))