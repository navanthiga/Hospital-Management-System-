from flask import render_template,redirect,url_for,request,flash
from flask_login import login_required,current_user
from ...utils.decorators import require_not_blacklisted
from . import patient_bp
from ...models import Patient

@patient_bp.route('/dashboard')
@require_not_blacklisted
@login_required
def dashboard():
    if current_user.role!='patient':
        return redirect(url_for('auth.login'))
    patient=Patient.query.filter_by(user_id=current_user.id).first()
    return render_template("patient/dashboard.html",patient=patient)

@patient_bp.route('/doctors')
@login_required
def doctors_list():
    if current_user.role!='patient':
        return redirect(url_for('auth.login'))
    from ...models import Doctor,Department,User
    specialization=getattr(current_user,'specialization',None)
    doctors=(Doctor.query.join(User,Doctor.user_id==User.id).join(Department,Doctor.department_id==Department.department_id).add_columns(Doctor.doctor_id,Doctor.full_name,Doctor.specialization,Department.name.label("dept_name"),User.email).all())
    return render_template("patient/doctors.html",doctors=doctors)

@patient_bp.route('/doctors/<int:doctor_id>')
@login_required
def doctor_profile(doctor_id):
    if current_user.role!='patient':
        return redirect(url_for('auth.login'))
    from ...models import Doctor,User,Department,Availability
    doctor=(Doctor.query.join(User,Doctor.user_id==User.id).join(Department,Doctor.department_id==Department.department_id).add_columns(Doctor.doctor_id,Doctor.full_name,Doctor.specialization,Department.name.label("dept_name"),User.email,Doctor.bio,Doctor.phone).filter(Doctor.doctor_id==doctor_id).first_or_404())
    from datetime import date
    today=date.today()
    slots=Availability.query.filter(Availability.doctor_id==doctor_id,Availability.date>=today,Availability.is_booked==False).order_by(Availability.date.asc(),Availability.time.asc()).all()
    return render_template("patient/doctor_profile.html",doctor=doctor,slots=slots)

@patient_bp.route('/book/<int:availability_id>')
@login_required
def book_appointment(availability_id):
    if current_user.role!='patient':
        return redirect(url_for('auth.login'))
    from ...models import Availability,Appointment,Patient
    from ...extensions import db
    from datetime import datetime
    slot=Availability.query.get_or_404(availability_id)
    if slot.is_booked:
        flash("That slot is already booked.","danger")
        return redirect("/patient/doctors")
    patient=Patient.query.filter_by(user_id=current_user.id).first()
    appt=Appointment(patient_id=patient.patient_id,doctor_id=slot.doctor_id,date=slot.date,time=slot.time,status="Booked",reason="Patient booked online")
    db.session.add(appt)
    slot.is_booked=True
    db.session.commit()
    flash("Appointment booked successfully!","success")
    return redirect("/patient/appointments")

@patient_bp.route("/appointments")
@login_required
def my_appointments():
    if current_user.role!="patient":
        return redirect(url_for("auth.login"))
    from ...models import Patient,Appointment,Doctor
    patient=Patient.query.filter_by(user_id=current_user.id).first()
    appointments=(Appointment.query.filter_by(patient_id=patient.patient_id).order_by(Appointment.date.asc(),Appointment.time.asc()).all())
    return render_template("patient/appointments.html",appointments=appointments)

@patient_bp.route("/history")
@login_required
def history():
    if current_user.role!="patient":
        return redirect(url_for("auth.login"))
    from ...models import Patient,Appointment,Treatment,Doctor
    patient=Patient.query.filter_by(user_id=current_user.id).first()
    history=(Appointment.query.filter_by(patient_id=patient.patient_id).filter(Appointment.status!="Booked").order_by(Appointment.date.desc(),Appointment.time.desc()).all())
    return render_template("patient/history.html",history=history)

@patient_bp.route("/appointments/<int:appointment_id>/cancel",methods=["POST"])
@login_required
def cancel_appointment(appointment_id):
    if current_user.role!="patient":
        return redirect(url_for("auth.login"))
    from ...models import Patient,Appointment,Availability
    from ...extensions import db
    patient=Patient.query.filter_by(user_id=current_user.id).first()
    appt=Appointment.query.filter_by(appointment_id=appointment_id,patient_id=patient.patient_id).first_or_404()
    appt.status="Cancelled"
    slot=Availability.query.filter_by(doctor_id=appt.doctor_id,date=appt.date,time=appt.time).first()
    if slot:
        slot.is_booked=False
    db.session.commit()
    flash("Appointment cancelled.","warning")
    return redirect("/patient/appointments")

@patient_bp.route("/appointments/<int:appointment_id>/reschedule")
@login_required
def reschedule_page(appointment_id):
    if current_user.role!="patient":
        return redirect(url_for("auth.login"))
    from ...models import Appointment,Patient,Doctor,Availability
    patient=Patient.query.filter_by(user_id=current_user.id).first()
    appt=Appointment.query.filter_by(appointment_id=appointment_id,patient_id=patient.patient_id).first_or_404()
    slots=Availability.query.filter_by(doctor_id=appt.doctor_id,is_booked=False).order_by(Availability.date,Availability.time).all()
    return render_template("patient/reschedule.html",appointment=appt,slots=slots)

@patient_bp.route("/appointments/<int:appointment_id>/reschedule",methods=["POST"])
@login_required
def reschedule(appointment_id):
    if current_user.role!="patient":
        return redirect(url_for("auth.login"))
    from ...models import Appointment,Availability,Patient
    from ...extensions import db
    from datetime import date,time
    patient=Patient.query.filter_by(user_id=current_user.id).first()
    appt=Appointment.query.filter_by(appointment_id=appointment_id,patient_id=patient.patient_id).first_or_404()
    new_date_str=request.form.get("date")
    new_time_str=request.form.get("time")
    new_date_obj=date.fromisoformat(new_date_str)
    parts=new_time_str.split(":")
    if len(parts)==2:
        h,m=map(int,parts)
        new_time_obj=time(h,m)
    elif len(parts)==3:
        h,m,s=map(int,parts)
        new_time_obj=time(h,m,s)
    else:
        raise ValueError("Invalid time format")
    old_slot=Availability.query.filter_by(doctor_id=appt.doctor_id,date=appt.date,time=appt.time).first()
    if old_slot:
        old_slot.is_booked=False
    new_slot=Availability.query.filter_by(doctor_id=appt.doctor_id,date=new_date_obj,time=new_time_obj).first()
    if not new_slot:
        flash("Slot no longer available!","danger")
        return redirect(f"/patient/appointments/{appointment_id}/reschedule")
    new_slot.is_booked=True
    appt.date=new_date_obj
    appt.time=new_time_obj
    db.session.commit()
    flash("Appointment rescheduled successfully!","success")
    return redirect("/patient/appointments")