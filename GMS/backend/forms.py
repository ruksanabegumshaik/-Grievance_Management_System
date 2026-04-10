from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed # Added File imports
from wtforms import StringField, PasswordField, SubmitField, BooleanField, TextAreaField, SelectField
from wtforms.validators import DataRequired, Length, Email, EqualTo, ValidationError
from .models import User

class RegistrationForm(FlaskForm):
    full_name = StringField('Full Name',
                            validators=[DataRequired(), Length(min=3, max=100)])
    roll_number = StringField('Roll Number',
                              validators=[DataRequired(), Length(min=5, max=15)])
    section = StringField('Section',
                          validators=[DataRequired(), Length(min=1, max=10)])
    branch = StringField('Branch',
                         validators=[DataRequired(), Length(min=2, max=50)])
    username = StringField('Username', # Keeping username as it's used in current_user.username
                           validators=[DataRequired(), Length(min=2, max=20)])
    email = StringField('Email',
                        validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])
    confirm_password = PasswordField('Confirm Password',
                                     validators=[DataRequired(), EqualTo('password')])
    submit = SubmitField('Sign Up')

    def validate_username(self, username):
        user = User.query.filter_by(username=username.data).first()
        if user:
            raise ValidationError('That username is taken. Please choose a different one.')

    def validate_email(self, email):
        user = User.query.filter_by(email=email.data).first()
        if user:
            raise ValidationError('That email is taken. Please choose a different one.')

    def validate_roll_number(self, roll_number):
        user = User.query.filter_by(roll_number=roll_number.data).first()
        if user:
            raise ValidationError('That Roll Number is already registered. Please use a different one.')

class LoginForm(FlaskForm):
    email = StringField('Email',
                        validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])
    submit = SubmitField('Login')

class GrievanceForm(FlaskForm):
    title = StringField('Title', validators=[DataRequired(), Length(min=5, max=100)])
    description = TextAreaField('Description', validators=[DataRequired(), Length(min=20)])
    photo = FileField('Upload Evidence Photo (Optional)', validators=[FileAllowed(['jpg', 'png', 'jpeg'])])
    submit = SubmitField('Submit Grievance')

class GrievanceUpdateStatusForm(FlaskForm):
    status = SelectField('Status', choices=[('Pending', 'Pending'), ('In Progress', 'In Progress'), ('Resolved', 'Resolved')], validators=[DataRequired()])
    submit = SubmitField('Update Status')

class GrievanceResolutionForm(FlaskForm):
    resolution_details = TextAreaField('Resolution Details', validators=[DataRequired(), Length(min=10)])
    submit = SubmitField('Save Resolution')

class RequestResetForm(FlaskForm):
    email = StringField('Email',
                        validators=[DataRequired(), Email()])
    submit = SubmitField('Request Password Reset')

    def validate_email(self, email):
        user = User.query.filter_by(email=email.data).first()
        if user is None:
            raise ValidationError('There is no account with that email. You must register first.')

class ResetPasswordForm(FlaskForm):
    password = PasswordField('Password', validators=[DataRequired()])
    confirm_password = PasswordField('Confirm Password',
                                     validators=[DataRequired(), EqualTo('password')])
    submit = SubmitField('Reset Password')
