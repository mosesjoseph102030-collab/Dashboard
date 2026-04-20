from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, FloatField, IntegerField, TextAreaField
from wtforms.validators import DataRequired,  EqualTo, Length, NumberRange, Email
from models import User
from wtforms import ValidationError

class RegisterForm(FlaskForm):
  from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, BooleanField, SubmitField
from wtforms.validators import DataRequired, Email, EqualTo, Length, ValidationError
from models import User


class RegisterForm(FlaskForm):
    # salon_name = StringField('Salon Name', validators=[
    #      DataRequired(), 
    #      Length(min=2, max=100, message='Salon name must be between 2-100 characters')
    #  ])

    business_name = StringField('Business Name', validators=[DataRequired(),
     Length(min=2, max=100, message='Business name must be between 2-100 characters')
     ])
    username = StringField('Full Name', validators=[
        DataRequired(), 
        Length(min=2, max=50, message='Name must be between 2-50 characters')
    ])
    email = StringField('Email', validators=[
        DataRequired(), 
        Email(message='Please enter a valid email address')
    ])
    phone = StringField('Phone Number', validators=[
        DataRequired(),
        Length(min=10, max=15, message='Please enter a valid phone number')
    ])
    password = PasswordField('Password', validators=[
        DataRequired(),
        Length(min=8, message='Password must be at least 8 characters')
    ])
    confirm_password = PasswordField('Confirm Password', validators=[
        DataRequired(),
        EqualTo('password', message='Passwords must match')
    ])
    submit = SubmitField('Sign Up')
    
    def validate_email(self, email):
        user = User.query.filter_by(email=email.data).first()
        if user:
            raise ValidationError('Email already registered. Please login.')  



class loginForm(FlaskForm):
    username = StringField("Username", validators = [DataRequired()])
    # email = StringField("Email", validators = [DataRequired()])
    password = PasswordField("password", validators = [DataRequired(), Length(min = 10)])
    email = StringField('Email', validators=[DataRequired(), Email()])
    remember = BooleanField('Remember Me')  # Add this line!
    submit = SubmitField("Login")


class ServiceForm(FlaskForm):
    name = StringField("Service Name", validators=[DataRequired(), Length(max=200)])
    price = FloatField("Price (₦)", validators=[DataRequired(), NumberRange(min=0, message="Price must be positive")])
    duration = IntegerField("Duration (minutes)", validators=[DataRequired(), NumberRange(min=1, max=480, message="Duration must be 1-480 minutes")])
    description = TextAreaField("Description (optional)")
    submit = SubmitField("Save Service")

    