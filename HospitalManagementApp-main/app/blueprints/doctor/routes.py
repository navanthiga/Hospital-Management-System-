from flask import render_template,redirect,url_for,flash,request
from flask_login import login_required,current_user
from datetime import date
from . import doctor_bp
from ...extensions import db
from ...models import Doctor,Appointment
from ...utils.decorators import require_not_blacklisted

@doctor_bp.route('/dashboard')
@require_not_blacklisted
@login_required
def dashboard():
    if current_user.role!='doctor':
        return redirect(url_for('auth.login'))
    doctor=Doctor.query.filter_by(user_id=current_user.id).first()
    from datetime import date
    today=date.today()
    today_count=Appointment.query.filter_by(doctor_id=doctor.doctor_id,date=today).count()
    upcoming=Appointment.query.filter(Appointment.doctor_id==doctor.doctor_id,Appointment.date>today).count()
    return render_template("doctor/dashboard.html",doctor=doctor,today_count=today_count,upcoming=upcoming)

@doctor_bp.route('/appointments')
@require_not_blacklisted
@login_required
def appointments():
    if current_user.role!='doctor':
        return redirect(url_for('auth.login'))
    from ...models import Doctor,Appointment,Patient
    doctor=Doctor.query.filter_by(user_id=current_user.id).first()
    appointments=(Appointment.query.filter_by(doctor_id=doctor.doctor_id).join(Patient,Appointment.patient_id==Patient.patient_id).add_columns(Appointment.appointment_id,Appointment.date,Appointment.time,Appointment.status,Patient.full_name.label("patient_name")).order_by(Appointment.date.asc(),Appointment.time.asc()).all())
    return render_template("doctor/appointments.html",appointments=appointments)

@doctor_bp.route('/appointments/<int:appointment_id>')
@require_not_blacklisted
@login_required
def view_appointment(appointment_id):
    if current_user.role!='doctor':
        return redirect(url_for('auth.login'))
    from ...models import Appointment,Patient,Doctor,Treatment
    from sqlalchemy.orm import joinedload
    doctor=Doctor.query.filter_by(user_id=current_user.id).first()
    appointment=(Appointment.query.options(joinedload(Appointment.treatment),joinedload(Appointment.doctor),joinedload(Appointment.patient)).filter_by(appointment_id=appointment_id,doctor_id=doctor.doctor_id).first_or_404())
    return render_template("doctor/view_appointment.html",appt=appointment)

@doctor_bp.route('/appointments/<int:appointment_id>/complete',methods=['POST'])
@require_not_blacklisted
@login_required
def complete_appointment(appointment_id):
    if current_user.role!="doctor":
        return redirect(url_for("auth.login"))
    from ...models import Appointment,Treatment,Doctor
    from ...extensions import db
    doctor=Doctor.query.filter_by(user_id=current_user.id).first()
    appt=Appointment.query.filter_by(appointment_id=appointment_id,doctor_id=doctor.doctor_id).first_or_404()
    diagnosis=request.form.get("diagnosis")
    prescription=request.form.get("prescription")
    notes=request.form.get("notes")
    treatment=Treatment(appointment_id=appt.appointment_id,doctor_id=doctor.doctor_id,diagnosis=diagnosis,prescription=prescription,notes=notes)
    db.session.add(treatment)
    appt.status="Completed"
    db.session.commit()
    flash("Appointment marked as completed and treatment saved!","success")
    return redirect(f"/doctor/appointments/{appointment_id}")

@doctor_bp.route('/appointments/<int:appointment_id>/cancel',methods=['POST'])
@login_required
def cancel_appointment(appointment_id):
    if current_user.role!='doctor':
        return redirect(url_for('auth.login'))
    from ...models import Appointment,Doctor
    from ...extensions import db
    doctor=Doctor.query.filter_by(user_id=current_user.id).first()
    appt=Appointment.query.filter_by(appointment_id=appointment_id,doctor_id=doctor.doctor_id).first_or_404()
    appt.status="Cancelled"
    db.session.commit()
    flash("Appointment cancelled.","warning")
    return redirect("/doctor/appointments")
    
@doctor_bp.route('/availability',methods=['GET','POST'])
@login_required
def availability():
    if current_user.role!='doctor':
        return redirect(url_for('auth.login'))
    from ...models import Availability,Doctor
    from ...extensions import db
    from datetime import date,time,timedelta
    doctor=Doctor.query.filter_by(user_id=current_user.id).first()
    if request.method=="POST":
        slot_date=request.form.get("date")
        slot_time=request.form.get("time")
        if not slot_date or not slot_time:
            flash("Please select both date and time.","danger")
            return redirect("/doctor/availability")
        slot_date=date.fromisoformat(slot_date)
        hour,minute=map(int,slot_time.split(":"))
        slot_time=time(hour,minute)
        exists=Availability.query.filter_by(doctor_id=doctor.doctor_id,date=slot_date,time=slot_time).first()
        if exists:
            flash("Slot already exists.","warning")
        else:
            new_slot=Availability(doctor_id=doctor.doctor_id,date=slot_date,time=slot_time)
            db.session.add(new_slot)
            db.session.commit()
            flash("Availability added!","success")
        return redirect("/doctor/availability")
    today=date.today()
    upcoming=Availability.query.filter(Availability.doctor_id==doctor.doctor_id,Availability.date>=today).order_by(Availability.date.asc(),Availability.time.asc()).all()
    return render_template("doctor/availability.html",slots=upcoming,today=date.today().isoformat())