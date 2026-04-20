from flask_sqlalchemy import SQLAlchemy 
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import secrets
from flask_login import UserMixin
db = SQLAlchemy()

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    business_name = db.Column(db.String(50), unique=True, nullable=False)
    slug = db.Column(db.String(100), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)

    services = db.relationship('Service', backref='owner', lazy=True, cascade='all, delete-orphan')  
    customers = db.relationship('Customer', backref='business', lazy=True, cascade='all, delete-orphan')
    appointments = db.relationship('Appointment', backref='business', lazy=True, cascade='all, delete-orphan')


    is_verified = db.Column(db.Boolean, default=False)  # ← Email verified?
    verification_token = db.Column(db.String(100))      # ← Token for verification
    verification_sent_at = db.Column(db.DateTime)

    subscription_status = db.Column(db.String(20), default='trial')  # trial, active, expired
    subscription_expires = db.Column(db.DateTime)  # When trial/subscription ends
    trial_ends = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow) 
    
    def generate_verification_token(self):
        """Generate unique token for email verification"""
        self.verification_token = secrets.token_urlsafe(32)
        self.verification_sent_at = datetime.utcnow()
        return self.verification_token
       # ← When we sent email
    
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

         # ADD THIS METHOD
    def is_subscription_active(self):
        """Check if user can access dashboard"""
        from datetime import datetime
        
        # Check trial status
        if self.subscription_status == 'trial':
            if self.trial_ends and datetime.utcnow() < self.trial_ends:
                return True
            else:
                # Trial expired
                self.subscription_status = 'expired'
                db.session.commit()
                return False

                # Check active subscription
        if self.subscription_status == 'active':
            if self.subscription_expires and datetime.utcnow() < self.subscription_expires:
                return True
            else:
                # Subscription expired
                self.subscription_status = 'expired'
                db.session.commit()
                return False
        
        # If expired or any other status
        return False
    
    def __repr__(self):
        return f'<User {self.username}>'
        

# NEW MODEL - Service
class Service(db.Model):
    __tablename__ = 'services'
    
    id = db.Column(db.Integer, primary_key=True)
    
    # Foreign Key - Links to User (business owner)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    # Service details
    name = db.Column(db.String(200), nullable=False)
    price = db.Column(db.Float, nullable=False)
    duration = db.Column(db.Integer, nullable=False)  # in minutes
    description = db.Column(db.Text)  # optional description
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<Service {self.name}>'


    # ... Your existing User and Service models ...

class Customer(db.Model):
    __tablename__ = 'customers'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)  # Which business
    
    name = db.Column(db.String(200), nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    email = db.Column(db.String(120))
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    appointments = db.relationship('Appointment', back_populates='customer', lazy=True, cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Customer {self.name}>'


class Appointment(db.Model):
    __tablename__ = 'appointments'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)  # Business owner
    customer_id = db.Column(db.Integer, db.ForeignKey('customers.id'), nullable=False)
    service_id = db.Column(db.Integer, db.ForeignKey('services.id'), nullable=False)
    
    # Appointment details
    appointment_date = db.Column(db.Date, nullable=False)
    appointment_time = db.Column(db.Time, nullable=False)
    
    # Status: pending, confirmed, completed, cancelled
    status = db.Column(db.String(20), default='pending')
    notes = db.Column(db.Text)    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationship to access service details easily
    service = db.relationship('Service')
    customer = db.relationship('Customer', back_populates='appointments') 
    
    def __repr__(self): 
        return f'<Appointment {self.id} - {self.status}>'

