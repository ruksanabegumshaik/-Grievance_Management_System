from datetime import datetime
import pytz # Added for local time support
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin
from .app import db, login_manager # Corrected import from .app instead of app

def get_ist_time():
    return datetime.now(pytz.timezone('Asia/Kolkata'))

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(20), unique=True, nullable=False) # Keeping username for login, but registration will use roll_number too
    full_name = db.Column(db.String(100), nullable=False)
    roll_number = db.Column(db.String(20), unique=True, nullable=False)
    section = db.Column(db.String(10), nullable=False)
    branch = db.Column(db.String(50), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(128))
    is_admin = db.Column(db.Boolean, default=False)
    department = db.Column(db.String(50), nullable=True) # Only for admins

    # This relationship defines the grievances a user has submitted.
    grievances = db.relationship('Grievance', foreign_keys='Grievance.user_id', backref='author', lazy=True)
    # This relationship defines the grievances an admin is assigned to.
    assigned_grievances = db.relationship('Grievance', foreign_keys='Grievance.assigned_admin_id', backref='assigned_admin', lazy=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f"User('{self.username}', '{self.email}', 'Admin: {self.is_admin}')"

class Grievance(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    token_id = db.Column(db.String(36), unique=True, nullable=False) # UUID for tracking
    title = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=False)
    timestamp = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    image_file = db.Column(db.String(20), nullable=True) # For uploaded photos
    
    # AI/NLP fields
    category = db.Column(db.String(50), nullable=False, default='Uncategorized') # academic, hostel, infrastructure
    sentiment = db.Column(db.String(20), nullable=False, default='Neutral') # angry, sad, neutral
    priority = db.Column(db.String(20), nullable=False, default='Low') # High, Medium, Low

    # Status and resolution
    status = db.Column(db.String(20), nullable=False, default='Pending') # Pending, In Progress, Resolved
    resolution_details = db.Column(db.Text, nullable=True)
    
    # Relationships
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    assigned_admin_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True) # Admin who is handling it

    def __repr__(self):
        return f"Grievance('{self.title}', '{self.timestamp}', '{self.category}', '{self.status}')"

class Notification(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    message = db.Column(db.String(255), nullable=False)
    timestamp = db.Column(db.DateTime, nullable=False, default=get_ist_time)
    is_read = db.Column(db.Boolean, default=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

    user = db.relationship('User', backref='notifications', lazy=True)