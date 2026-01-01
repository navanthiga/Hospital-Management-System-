from flask import Flask
from .config import Config
from .extensions import db,login_manager

def create_app(config_object=Config):
    app=Flask(__name__,static_folder='static',template_folder='templates')
    app.config.from_object(config_object)
    print("[USING DB]",app.config["SQLALCHEMY_DATABASE_URI"])
    db.init_app(app)
    login_manager.init_app(app)
    from . import models
    from .blueprints.auth import auth_bp
    app.register_blueprint(auth_bp,url_prefix="/auth")
    from .blueprints.admin import admin_bp
    app.register_blueprint(admin_bp,url_prefix="/admin")
    from .blueprints.doctor import doctor_bp
    app.register_blueprint(doctor_bp,url_prefix="/doctor")
    from .blueprints.patient import patient_bp
    app.register_blueprint(patient_bp,url_prefix="/patient")
    @app.route('/')
    def index():
        return 'Hospital Management System - Skeleton Running'
    return app
    
if __name__=='__main__':
    app=create_app()
    app.run(debug=True)