from flask import render_template,redirect,url_for,flash,request
from werkzeug.security import check_password_hash,generate_password_hash
from flask_login import login_user,logout_user,current_user,login_required
from . import auth_bp
from ...extensions import db,login_manager
from ...models import User,Patient
from .forms import LoginForm,RegisterForm

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

@auth_bp.route('/login',methods=['GET','POST'])
def login():
    if request.method=='POST':
        email=request.form.get('email','').strip()
        password=request.form.get('password','')
        if not email or not password:
            flash("Email and password are required.","danger")
            return redirect(url_for('auth.login'))
        user=User.query.filter_by(email=email).first()
        if not user:
            flash("No user found with that email.","danger")
            return redirect(url_for('auth.login'))
        if user.blacklisted:
            flash("You are blacklisted. Contact admin.","danger")
            return redirect(url_for('auth.login'))
        if check_password_hash(user.password_hash,password):
            login_user(user)
            flash("Login successful!","success")
            if user.role=='admin':
                return redirect('/admin/dashboard')
            elif user.role=='doctor':
                return redirect('/doctor/dashboard')
            else:
                return redirect('/patient/dashboard')
        else:
            flash("Incorrect password.","danger")
            return redirect(url_for('auth.login'))
    return render_template('auth/login.html')

@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash("Logged out successfully.","success")
    return redirect(url_for('auth.login'))
@auth_bp.route('/register',methods=['GET','POST'])
def register():
    form=RegisterForm()
    if form.validate_on_submit():
        existing=User.query.filter_by(email=form.email.data).first()
        if existing:
            flash("Email already exists.","danger")
            return redirect(url_for('auth.register'))
        user=User(email=form.email.data,password_hash=generate_password_hash(form.password.data),role='patient')
        db.session.add(user)
        db.session.flush()
        patient=Patient(user_id=user.id,full_name=form.full_name.data)
        db.session.add(patient)
        db.session.commit()
        flash("Registration successful! Please login.","success")
        return redirect(url_for('auth.login'))
    return render_template('auth/register.html',form=form)