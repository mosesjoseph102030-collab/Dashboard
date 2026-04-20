import os

class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY") or "dev secret-key"
    SQLALCHEMY_DATABASE_URI = "sqlite:///microbiz.new_db"
    
    SQLALCHEMY_TRACK_MODIFICATIONS = False


    MAIL_SERVER = os.environ.get('MAIL_SERVER') or 'smtp.gmail.com'
    MAIL_PORT = int(os.environ.get('MAIL_PORT') or 465)
    MAIL_USE_TLS = True
    MAIL_USERNAME = os.environ.get('MAIL_USERNAME')  # Your Gmail
    MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD')  # App password
    MAIL_DEFAULT_SENDER = os.environ.get('MAIL_DEFAULT_SENDER') or 'Microbiz <noreply@exampro.com>'
    





    