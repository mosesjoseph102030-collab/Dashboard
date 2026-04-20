from flask import Flask, render_template, url_for, redirect, flash, session, request, abort
from forms import loginForm, RegisterForm, ServiceForm
from models import db, User, Service, Customer, Appointment 
from config import Config
from datetime import date, time, datetime, timedelta 
import datetime as dt
#from utils.email import mail, send_verification_email
import os
import re
from flask_login import LoginManager, login_user, logout_user, login_required, current_user 



app = Flask(__name__)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'  # ← Redirect to login page if not authenticated

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))
app.config.from_object(Config)

from dotenv import load_dotenv
load_dotenv()


db.init_app(app)

# ==================== ADMIN SECURITY ====================

# List of IP addresses allowed to access admin panel
ALLOWED_ADMIN_IPS = [
    '102.89.42.138',  # ← REPLACE with YOUR home IP
    '102.88.70.203',   # ← ADD your office IP (optional)
      # ← ADD your phone hotspot IP (optional)
]

def check_admin_ip():
    """
    Check if the person trying to access admin is YOU!
    Returns True if IP is allowed, False if blocked
    """
    # Get the IP address of whoever is trying to access
    client_ip = request.headers.get('X-Forwarded-For', request.remote_addr)
    
    # If running on local computer (testing), always allow
    if client_ip in ['127.0.0.1', 'localhost'] or client_ip.startswith('192.168'):
        return True  # Allow local testing
    
    # Check if their IP is in our allowed list
    if client_ip in ALLOWED_ADMIN_IPS:
        print(f"✅ ADMIN ACCESS GRANTED to IP: {client_ip}")
        return True  # Allow access
    
    # If IP not allowed, log the attempt and block
    print(f"⚠️ BLOCKED UNAUTHORIZED ADMIN ACCESS from IP: {client_ip}")
    return False  # Block access

# ==================== END ADMIN SECURITY ====================

# mail.init_app(app)

with app.app_context():
    db.create_all()
@app.context_processor
def inject_user_data():
    """Make business_name and slug available to all templates"""
    if 'user_id' in session:
        try:
            user = User.query.get(session['user_id'])
            if user:
                return {
                    'business_name': user.business_name,
                    'slug': user.slug
                }
        except:
            pass
    
    return {
        'business_name': 'MicroBiz',
        'slug': None
    }

def check_subscription():
    """Check if user's subscription is active"""
    if 'user_id' in session:
        user = User.query.get(session['user_id'])
        if user and not user.is_subscription_active():
            return False
    return True

def generate_business_slug(business_name):
    """Generate unique URL-friendly slug from business name"""
    slug = business_name.lower().strip()
    slug = re.sub(r'[^\w\s-]', '', slug)  # Remove special characters
    slug = re.sub(r'[-\s]+', '-', slug)   # Replace spaces/hyphens
    slug = slug[:50]  # Max 50 chars
    
    # Make unique if exists
    original_slug = slug 
    counter = 1
    while User.query.filter_by(slug=slug).first():
        slug = f"{original_slug}-{counter}"
        counter += 1
    return slug


@app.route('/signup', methods=["POST", "GET"])
def signup():
    form = RegisterForm()

    if request.method == 'POST':
        print("="*60)
        print("POST REQUEST RECEIVED!")
        print(f"Form data: username={form.username.data}, email={form.email.data}, business={form.business_name.data}")
        print(f"Form validates? {form.validate()}")
        print(f"Form errors: {form.errors}")
        print("="*60)
    if form.validate_on_submit():
        try:
            existing_user = User.query.filter_by(username=form.username.data).first()
            if existing_user:
                flash("Username already exists.", "error")
                return render_template("signUp.html", form=form)

            print("Calling generate_business_slug...")
            slug = generate_business_slug(form.business_name.data)
            print(f"Slug generated: {slug}")
            
            # Calculate trial end date (14 days from now)
            trial_end = datetime.utcnow() + timedelta(days=14)
            
            # Create user with email
            user = User(
                username=form.username.data,
                email=form.email.data.lower(),  # ← ADD email
                business_name=form.business_name.data,
                slug =slug,
                is_verified=True,
                verification_token =None,
                verification_sent_at =None,  # ← Not verified yet
                subscription_status='trial',  # ← NEW: Start with trial
                trial_ends=trial_end  # ← NEW: 14 days free trial
            )

            
            user.set_password(form.password.data)
            
            # Generate verification token
            # token = user.generate_verification_token()
            
            db.session.add(user)
            db.session.commit()

            print(f"✅ User created: {user.business_name}")
            print(f"   Slug: {slug}")
            print(f"   Landing page: /salon/{slug}")
            print(f"   Trial ends: {trial_end}")

            flash(f"Account created! Your landing page: /salon/{slug}", "success")
            return redirect(url_for("login"))

            # Send verification email
            # verification_url = url_for('verify_email', token=token, _external=True)
            # send_verification_email(user, verification_url)

            # flash("Account created successfully!", "success!")
            # return redirect(url_for("Login"))
            
        except Exception as e:
            db.session.rollback()
            flash(f"Error: {str(e)}", "error")
            print(f"Error: {e}")
    
    return render_template("SignUp.html", form=form)


# @app.route('/verify-email/<token>')
# def verify_email(token):
#     """Verify email with token"""
#     user = User.query.filter_by(verification_token=token).first()
    
#     if not user:
#         flash("Invalid verification link.", "error")
#         return redirect(url_for('Login'))
    
#     # Check if expired (24 hours)
#     if user.verification_sent_at:
#         expiry = user.verification_sent_at + timedelta(hours=24)
#         if datetime.utcnow() > expiry:
#             flash("Link expired. Please signup again.", "error")
#             return redirect(url_for('signup'))
    
#     # Verify user
#     user.is_verified = True
#     user.verification_token = None
#     db.session.commit()
    
#     flash("Email verified! You can now login.", "success")
#     return redirect(url_for('Login'))

@app.route('/login', methods=["POST", "GET"])
def login():
    form = loginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        
        if user and user.check_password(form.password.data): 
            login_user(user, remember=form.remember.data)  # ← Flask-Login
            session['user_id'] = user.id
            # if not user.is_verified:
            #     flash("Please verify your email first. Check your inbox.", "error")
            #     return render_template("Login.html", form=form)

            session['user_id'] = user.id  
            session['username'] = user.username
            session['business_name'] = user.business_name
            session['slug'] = user.slug
            # login_user(user, remember=form.remember.data)
            flash("Login successful!", "success")
            return redirect(url_for('dashboard')) 

            # login_user(user, remember=form.remember.data)
        else:
            flash("Invalid username or password.", "error")  
    
    return render_template("login.html", form=form)

@app.route('/dashboard')
@login_required  # ← Add this decorator!
def dashboard():
    try:
        print("🔍 Dashboard route called!")
        
        user = current_user  # ← Use current_user from Flask-Login
        
        print(f"✅ User: {user.username if user else 'None'}")
        
        if not user or not user.is_authenticated:
            print("❌ User not authenticated!")
            flash("Please log in first.", "error")
            return redirect(url_for('login'))
        
        # CHECK SUBSCRIPTION STATUS
        print("✅ Checking subscription...")
        if not user.is_subscription_active():
            print("❌ Subscription expired!")
            return redirect(url_for('subscription_expired'))
        
        # ========== DASHBOARD STATS ==========
        print("✅ Loading stats...")
        
        from datetime import date
        today = date.today()
        
        # Total bookings
        total_bookings = Appointment.query.filter_by(user_id=user.id).count()
        print(f"📊 Total bookings: {total_bookings}")
        
        # Today's completed appointments
        today_completed = Appointment.query.filter(
            Appointment.user_id == user.id,
            Appointment.appointment_date == today,
            Appointment.status == 'completed'
        ).all()
        
        # Calculate today's revenue
        today_revenue = 0
        for apt in today_completed:
            if apt.service and apt.service.price:
                today_revenue += apt.service.price
        
        print(f"💰 Today revenue: ₦{today_revenue}")
        
        # Total staff (set to 0 for now)
        total_staff = 0
        
        # Get upcoming bookings (today's appointments)
        upcoming_bookings = Appointment.query.filter(
            Appointment.user_id == user.id,
            Appointment.appointment_date == today
        ).order_by(Appointment.appointment_time).all()
        
        print(f"📅 Upcoming bookings: {len(upcoming_bookings)}")
        
        # Get pending appointments count
        pending_appointments = Appointment.query.filter_by(
            user_id=user.id, 
            status='pending'
        ).count()
        
        # Get total services
        total_services = Service.query.filter_by(user_id=user.id).count()
        
        print("✅ Rendering template...")
        
        return render_template("dashboard.html", 
                             user=user,
                             current_user=user,
                             total_bookings=total_bookings,
                             today_revenue=today_revenue,
                             total_staff=total_staff,
                             upcoming_bookings=upcoming_bookings,
                             pending_appointments=pending_appointments,
                             total_services=total_services,
                             business_name=user.business_name,
                             slug=user.slug)
    
    except Exception as e:
        print(f"💥 DASHBOARD ERROR: {e}")
        import traceback
        traceback.print_exc()
        flash(f"Error loading dashboard: {e}", "error")
        return redirect(url_for('login'))
    
    

@app.route('/subscription-expired')
def subscription_expired():
    """Show subscription expired page"""
    if 'user_id' not in session:
        return redirect(url_for('Login'))
    
    user = User.query.get(session['user_id'])
    
    if not user:
        session.clear()
        return redirect(url_for('Login'))
    
    # If subscription is active, redirect to dashboard
    if user.is_subscription_active():
        return redirect(url_for('dashboard'))
    
    return render_template('subscription_expired.html', user=user)

@app.route('/logout')
@login_required
def logout():
    logout_user()  # ← Flask-Login logout
    session.clear()
    flash("Logged out successfully.", "success")
    return redirect(url_for('login'))  # ← Changed from 'Login' to 'login'

# @app.route('/view-users')
# def view_users():
#     users = User.query.all()
    
#     html = "<h1>Users in Database</h1>"
#     html += f"<p><strong>Total: {len(users)}</strong></p><hr>"
    
#     if len(users) == 0:
#         html += "<p>No users yet!</p>"
#     else:
#         for user in users:
#             html += f"""
#             <div style='border:1px solid #ccc; padding:15px; margin:10px; background:#f9f9f9;'>
#                 <p><strong>ID:</strong> {user.id}</p>
#                 <p><strong>Username:</strong> {user.username}</p>
#                 <p><strong>Business:</strong> {user.business_name}</p>
#                 <p><strong>Password Hash:</strong> {user.password_hash[:50]}...</p>
#             </div>
#             """
    
#     html += "<br><a href='/signup'>Create New User</a> | <a href='/login'>Login</a>"
#     return html



    # ==================== SERVICE ROUTES ====================

@app.route('/services')
def services():
    """View all services for logged-in user"""
    if 'user_id' not in session:
        flash("Please log in first.", "error")
        return redirect(url_for('Login'))

    user = User.query.get(session['user_id'])
        # CHECK SUBSCRIPTION
    if not user.is_subscription_active():
        return redirect(url_for('subscription_expired'))
    
    # Get all services for this user
    user_services = Service.query.filter_by(user_id=session['user_id']).all()
    
    return render_template("services.html", services=user_services)


@app.route('/services/add', methods=['GET', 'POST'])
def add_service():
    """Add new service"""
    if 'user_id' not in session:
        flash("Please log in first.", "error")
        return redirect(url_for('Login'))
    user = User.query.get(session['user_id'])

    # CHECK SUBSCRIPTION
    if not user.is_subscription_active():
        return redirect(url_for('subscription_expired'))
    form = ServiceForm()
    
    if form.validate_on_submit():
        try:
            # Create new service
            service = Service(
                user_id=session['user_id'],
                name=form.name.data,
                price=form.price.data,
                duration=form.duration.data,
                description=form.description.data
            )
            
            # Save to database
            db.session.add(service)
            db.session.commit()
            
            flash(f"Service '{service.name}' added successfully!", "success")
            return redirect(url_for('services'))
            
        except Exception as e:
            db.session.rollback()
            flash(f"Error: {str(e)}", "error")
    
    return render_template("add_service.html", form=form)


@app.route('/services/edit/<int:service_id>', methods=['GET', 'POST'])
def edit_service(service_id):
    """Edit existing service"""
    if 'user_id' not in session:
        flash("Please log in first.", "error")
        return redirect(url_for('Login'))
    
    # Get the service
    service = Service.query.get_or_404(service_id)
    
    # Security check: Make sure this service belongs to logged-in user
    if service.user_id != session['user_id']:
        flash("You don't have permission to edit this service.", "error")
        return redirect(url_for('services'))
    
    form = ServiceForm()
    
    if form.validate_on_submit():
        try:
            # Update service details
            service.name = form.name.data
            service.price = form.price.data
            service.duration = form.duration.data
            service.description = form.description.data
            
            # Save changes
            db.session.commit()
            
            flash(f"Service '{service.name}' updated successfully!", "success")
            return redirect(url_for('services'))
            
        except Exception as e:
            db.session.rollback()
            flash(f"Error: {str(e)}", "error")
    
    # Pre-fill form with existing data (for GET request)
    elif request.method == 'GET':
        form.name.data = service.name
        form.price.data = service.price
        form.duration.data = service.duration
        form.description.data = service.description
    
    return render_template("edit_service.html", form=form, service=service)


@app.route('/services/delete/<int:service_id>', methods=['POST'])
def delete_service(service_id):
    """Delete a service"""
    if 'user_id' not in session:
        flash("Please log in first.", "error")
        return redirect(url_for('Login'))
    
    # Get the service
    service = Service.query.get_or_404(service_id)
    
    # Security check: Make sure this service belongs to logged-in user
    if service.user_id != session['user_id']:
        flash("You don't have permission to delete this service.", "error")
        return redirect(url_for('services'))
    
    try:
        service_name = service.name  # Store name before deleting
        db.session.delete(service)
        db.session.commit()
        
        flash(f"Service '{service_name}' deleted successfully!", "success")
        
    except Exception as e:
        db.session.rollback()
        flash(f"Error: {str(e)}", "error")
    
    return redirect(url_for('services'))


# ==================== PUBLIC ROUTES ====================

@app.route('/')
def index():
    """Main landing page"""

    print("="*60)
    print("INDEX ROUTE CALLED!")
    print(f"User in session: {'user_id' in session}")
    print("="*60)
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return render_template('index.html', business_name ="MicroBiz")


@app.route('/salon/<slug>')
def business_landing(slug):
    """Public landing page for specific business"""
    user = User.query.filter_by(slug=slug).first_or_404()
    services = Service.query.filter_by(user_id=user.id).all()
    today = date.today().isoformat()
    
    return render_template('business_landing.html', 
                         business=user,
                         services=services,
                         today=today)


@app.route('/salon/<slug>/book', methods=['POST'])
def book_appointment_for_business(slug):
    """Handle booking for specific business"""
    user = User.query.filter_by(slug=slug).first_or_404()
    
    try:
        customer_name = request.form.get('customer_name')
        customer_phone = request.form.get('customer_phone')
        service_id = request.form.get('service_id')
        appointment_date_str = request.form.get('appointment_date')
        appointment_time_str = request.form.get('appointment_time')
        notes = request.form.get('notes')
        
        if not all([customer_name, customer_phone, service_id, appointment_date_str, appointment_time_str]):
            flash("Please fill in all required fields.", "error")
            return redirect(url_for('business_landing', slug=slug))
        
        # Verify service belongs to this business
        service = Service.query.filter_by(id=service_id, user_id=user.id).first_or_404()
        
        # Check if customer exists
        customer = Customer.query.filter_by(phone=customer_phone, user_id=user.id).first()
        
        if not customer:
            customer = Customer(
                user_id=user.id,
                name=customer_name,
                phone=customer_phone
            )
            db.session.add(customer)
            db.session.flush()
        
        # CONVERT DATE AND TIME PROPERLY (THIS IS THE FIX!)
        appt_date = datetime.strptime(appointment_date_str, '%Y-%m-%d').date()
        appt_time = datetime.strptime(appointment_time_str, '%H:%M').time()
        
        # Create appointment with CONVERTED date/time
        appointment = Appointment(
            user_id=user.id,
            customer_id=customer.id,
            service_id=service_id,
            appointment_date=appt_date,  # ← Use converted date
            appointment_time=appt_time,  # ← Use converted time
            notes=notes,
            status='pending'
        )
        
        db.session.add(appointment)
        db.session.commit()
        
        flash(f"Appointment booked! We'll see you on {appointment_date_str} at {appointment_time_str}.", "success")
        return redirect(url_for('business_landing', slug=slug))
        
    except Exception as e:
        db.session.rollback()
        flash(f"Error: {str(e)}", "error")
        print(f"Booking error: {e}")  # Debug
        import traceback
        traceback.print_exc()  # Show full error
        return redirect(url_for('business_landing', slug=slug))
@app.route('/appointments')
def appointments():
    """View all appointments for logged-in business owner"""
    if 'user_id' not in session:
        flash("Please log in first.", "error")
        return redirect(url_for('login'))
    
    user = User.query.get(session['user_id'])  # ← MOVED HERE (correct position!)
    
    if not user:
        flash("User not found. Please login again.", "error")
        session.clear()
        return redirect(url_for('login'))
    
    # CHECK SUBSCRIPTION
    if not user.is_subscription_active():
        return redirect(url_for('subscription_expired'))
    
    # Get all appointments for this business
    all_appointments = Appointment.query.filter_by(user_id=session['user_id']).order_by(Appointment.appointment_date.desc(), Appointment.appointment_time.desc()).all()
    
    # Group by status for easy filtering
    pending = [a for a in all_appointments if a.status == 'pending']
    confirmed = [a for a in all_appointments if a.status == 'confirmed']
    completed = [a for a in all_appointments if a.status == 'completed']
    cancelled = [a for a in all_appointments if a.status == 'cancelled']
    
    return render_template('appointments.html', 
                         all_appointments=all_appointments,
                         pending=pending,
                         confirmed=confirmed,
                         completed=completed,
                         cancelled=cancelled)               



@app.route('/appointments/update/<int:appointment_id>/<status>')
def update_appointment_status(appointment_id, status):
    """Update appointment status (confirm, cancel, complete)"""
    if 'user_id' not in session:
        flash("Please log in first.", "error")
        return redirect(url_for('login'))
    
    # Valid statuses
    valid_statuses = ['pending', 'confirmed', 'completed', 'cancelled']
    
    if status not in valid_statuses:
        flash("Invalid status.", "error")
        return redirect(url_for('appointments'))
    
    appointment = Appointment.query.get_or_404(appointment_id)
    
    # Security check
    if appointment.user_id != session['user_id']:
        flash("You don't have permission to update this appointment.", "error")
        return redirect(url_for('appointments'))
    
    try:
        appointment.status = status
        db.session.commit()
        
        flash(f"Appointment status updated to '{status}'.", "success")
        
    except Exception as e:
        db.session.rollback()
        flash(f"Error: {str(e)}", "error")
    
    return redirect(url_for('appointments'))


# @app.route('/test-email')
# def test_email():
#     """Test if email dey work"""
#     from flask_mail import Message
    
#     try:
#         msg = Message(
#             subject='Test Email from MicroBiz',
#             recipients=['youremail@gmail.com'],  # ← Put your email here
#             body='If you see this, email don dey work!',
#             sender=app.config['MAIL_DEFAULT_SENDER']
#         )
#         mail.send(msg)
#         return "Email sent! Check your inbox."
#     except Exception as e:
#         return f"Error: {str(e)}"




# ==================== ADMIN PANEL ====================

# @app.route('/admin/login', methods=['GET', 'POST'])
# def admin_login():
#     """Admin login page with hashed password"""
#     if request.method == 'POST':
#         password = request.form.get('password')
        
#         # Get hashed password from .env
#         ADMIN_PASSWORD_HASH = os.environ.get('ADMIN_PASSWORD_HASH')

#         print("="*60)
#         print(f"Entered password: {password}")
#         print(f"Hash from .env: {ADMIN_PASSWORD_HASH[:50]}..." if ADMIN_PASSWORD_HASH else "Hash is None!")
#         print("="*60)
        
#         if not ADMIN_PASSWORD_HASH:
#             flash("Admin password not configured! Check .env file.", "error")
#             return render_template('admin_login.html')
        
#         from werkzeug.security import check_password_hash
        
#         # Check if entered password matches hash
#         if check_password_hash(ADMIN_PASSWORD_HASH,password):
#             session['is_admin'] = True
#             flash("Admin login successful!", "success")
#             return redirect(url_for('admin_dashboard'))
#         else:
#             flash("Invalid admin password!", "error")
#             print("password check failed!")
    
#     return render_template('admin_login.html')
@app.route('/wb-check-admin-login-45xy', methods=['GET', 'POST'])
def admin_login():
    """Admin login page - SIMPLE VERSION FOR TESTING"""
    if not check_admin_ip():
        abort(403)  # Block access! Show "403 Forbidden" error
    
    if request.method == 'POST':
        password = request.form.get('password')
        
        # SIMPLE: Just check plain password from .env
        ADMIN_PASSWORD = os.environ.get('ADMIN_PASSWORD') or 'admin123'
        
        # print("="*60)
        # print(f"Entered password: '{password}'")
        # print(f"Expected password: '{ADMIN_PASSWORD}'")
        # print(f"Match: {password == ADMIN_PASSWORD}")
        # print("="*60)
        
        if password == ADMIN_PASSWORD:
            session['is_admin'] = True
            flash("Admin login successful!", "success")
            return redirect(url_for('admin_dashboard'))
        else:
            flash("Invalid admin password!", "error")
    
    return render_template('admin_login.html')


@app.route('/wb-check-dashboard-45xy')
def admin_dashboard():
    """Admin dashboard - view all users"""

    if not check_admin_ip():
        abort(403)
    if not session.get('is_admin'):
        flash("Admin access required.", "error")
        return redirect(url_for('admin_login'))
    
    # Get all users
    all_users = User.query.order_by(User.created_at.desc()).all()
    
    # Group by status
    trial_users = [u for u in all_users if u.subscription_status == 'trial']
    active_users = [u for u in all_users if u.subscription_status == 'active']
    expired_users = [u for u in all_users if u.subscription_status == 'expired']
    
    return render_template('admin_dashboard.html',
                         all_users=all_users,
                         trial_users=trial_users,
                         active_users=active_users,
                         expired_users=expired_users)


@app.route('/wb-check-activate-45xy/<int:user_id>/<int:months>')
def admin_activate(user_id, months):
    """Activate user subscription"""

    if not check_admin_ip():
        abort(403)
    if not session.get('is_admin'):
        return "Unauthorized", 403
    
    user = User.query.get_or_404(user_id)
    
    # Activate subscription
    user.subscription_status = 'active'
    user.subscription_expires = datetime.utcnow() + timedelta(days=30 * months)
    
    db.session.commit()
    
    flash(f"✅ Activated {user.business_name} for {months} month(s)!", "success")
    return redirect(url_for('admin_dashboard'))


@app.route('/wb-check-logout-45xy')
def admin_logout():
    """Admin logout"""
    if not check_admin_ip():
        abort(403)
    session.pop('is_admin', None)
    flash("Admin logged out.", "success")
    return redirect(url_for('admin_login'))

# @app.route('/generate-admin-hash')
# def generate_admin_hash():
#     """Generate hash for admin password"""
#     from werkzeug.security import generate_password_hash
    
#     # PUT YOUR EXACT PASSWORD HERE (the one you go dey use to login)
#     my_password = "joseph4455"  # ← CHANGE THIS!
    
#     hashed = generate_password_hash(my_password)
    
#     return f"""
#     <html>
#     <head>
#         <style>
#             body {{ font-family: monospace; padding: 40px; background: #f5f5f5; }}
#             .container {{ background: white; padding: 30px; border-radius: 8px; max-width: 900px; margin: 0 auto; }}
#             code {{ background: #f0f0f0; padding: 10px; display: block; margin: 10px 0; word-break: break-all; border: 2px solid #ddd; }}
#             .warning {{ color: red; font-weight: bold; margin-top: 20px; padding: 15px; background: #fee; border-radius: 5px; }}
#             .success {{ color: green; font-weight: bold; padding: 15px; background: #efe; border-radius: 5px; margin: 20px 0; }}
#         </style>
#     </head>
#     <body>
#         <div class="container">
#             <h1>🔐 Admin Password Hash Generator</h1>
            
#             <div class="success">
#                 ✅ Hash generated successfully!
#             </div>
            
#             <p><strong>1. Your Login Password (memorize this!):</strong></p>
#             <code style="font-size: 20px; color: green; font-weight: bold;">{my_password}</code>
            
    #         <p><strong>2. Copy this ENTIRE hash to .env file:</strong></p>
    #         <code style="font-size: 14px;">{hashed}</code>
            
    #         <hr style="margin: 30px 0;">
            
    #         <h3>📋 Copy-Paste Instructions:</h3>
    #         <ol style="line-height: 2;">
    #             <li>Click inside the hash box above</li>
    #             <li>Press Ctrl+A (select all)</li>
    #             <li>Press Ctrl+C (copy)</li>
    #             <li>Open .env file</li>
    #             <li>Find or add: <code>ADMIN_PASSWORD_HASH=</code></li>
    #             <li>Paste the ENTIRE hash after the equals sign</li>
    #             <li>NO spaces, NO quotes!</li>
    #             <li>Save .env file</li>
    #             <li>Stop Flask (Ctrl+C)</li>
    #             <li>Start Flask again: <code>python app.py</code></li>
    #             <li>Login with: <strong style="color: green;">{my_password}</strong></li>
    #         </ol>
            
    #         <div class="warning">
    #             ⚠️ IMPORTANT:<br>
    #             • The hash is VERY LONG - make sure you copy EVERYTHING!<br>
    #             • Login with: <strong>{my_password}</strong> (NOT the hash!)<br>
    #             • DELETE this /generate-admin-hash route after use!
    #         </div>
    #     </div>
    # </body>
    # </html>
    

@app.route('/test-subscription')
def test_subscription():
    """Test subscription pages"""
    if 'user_id' not in session:
        return "Login first! <a href='/login'>Login</a>"
    
    user = User.query.get(session['user_id'])

    if not user:
        return """
        <h1>❌ User Not Found!</h1>
        <p>Your session has an old user ID that doesn't exist in the database.</p>
        <p><a href='/logout'>Logout and Login Again</a></p>
        """
    
    html = f"""
    <html>
    <head>
        <style>
            body {{ font-family: Arial; padding: 40px; background: #f5f5f5; }}
            .container {{ background: white; padding: 30px; border-radius: 8px; max-width: 800px; margin: 0 auto; }}
            a {{ display: block; padding: 15px; background: #667eea; color: white; text-decoration: none; margin: 10px 0; border-radius: 5px; text-align: center; }}
            a:hover {{ background: #5568d3; }}
            .info {{ background: #e3f2fd; padding: 15px; border-radius: 5px; margin: 20px 0; }}
        </style>
    </head>
    <body>
    <h1>Subscription Test Page</h1>
    
    <h2>Current Status:</h2>
    <p>Business: {user.business_name}</p>
    <p>Status: {user.subscription_status}</p>
   <p>Trial Ends: {user.trial_ends}</p>
     <p>Subscription Expires: {user.subscription_expires}</p>
    
     <hr>
    
    <h2>Test Actions:</h2>
    <p><a href="/test-expire-trial">1. Expire My Trial</a> (sets trial to yesterday)</p>
    <p><a href="/dashboard">2. Try Access Dashboard</a> (should redirect to payment page)</p>
    <p><a href="/subscription-expired">3. Go Directly to Payment Page</a></p>
    
    <hr>
    <p><a href="/logout">Logout</a></p>
     """
    
    return html


@app.route('/test-expire-trial')
def test_expire_trial():
    """Expire current user's trial"""
    if 'user_id' not in session:
        return redirect(url_for('Login'))
    
    user = User.query.get(session['user_id'])
    user.trial_ends = datetime.utcnow() - timedelta(days=1)  # Yesterday
    user.subscription_status = 'expired'

    db.session.commit()
    
    flash("Trial expired! Try accessing dashboard now.", "success")
    return redirect(url_for('test_subscription'))
@app.route('/debug-routes')
def debug_routes():
    routes = []
    for rule in app.url_map.iter_rules():
        routes.append(f"{rule.endpoint}: {rule.rule}")
    return "<br>".join(routes)

# @app.route('/test-session')
# def test_session():
#     return f"""
#     <h1>Session Test</h1>
#     <p>Session data: {dict(session)}</p>
#     <p>User ID: {session.get('user_id', 'Not set')}</p>
#     <p><a href="/set-session">Set Test Session</a></p>
#     <p><a href="/clear-session">Clear Session</a></p>
#     """

# @app.route('/set-session')
# def set_session():
#     session['test'] = 'working'
#     session['user_id'] = 1
#     return "Session set! <a href='/test-session'>Check</a>"

# @app.route('/clear-session')
# def clear_session():
#     session.clear()
#     return "Session cleared! <a href='/test-session'>Check</a>"
if __name__ == "__main__":
    app.run(debug=True)