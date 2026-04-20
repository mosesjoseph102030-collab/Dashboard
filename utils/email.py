from flask_mail import Mail, Message
from flask import render_template

mail = Mail()

def send_verification_email(user, verification_url):
    """Send verification email to new business owner"""
    try:
        msg = Message(
            subject='Verify Your MicroBiz Account',
            recipients=[user.email],
            html=render_template('emails/verify_email.html', user=user, verification_url=verification_url),
            sender='MicroBiz <noreply@microbiz.com>'
        )
        
        mail.send(msg)
        print(f"✅ Email sent to {user.email}")
        
    except Exception as e:
        print(f"❌ Email error: {str(e)}")
