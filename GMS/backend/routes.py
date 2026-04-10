from flask import render_template, url_for, flash, redirect, request, Blueprint, abort, jsonify, current_app
from flask_login import login_user, current_user, logout_user, login_required
from backend.app import db
from backend.models import User, Grievance, Notification
from backend.forms import (RegistrationForm, LoginForm, GrievanceForm, 
                           GrievanceUpdateStatusForm, GrievanceResolutionForm,
                           RequestResetForm, ResetPasswordForm)
import random
from sqlalchemy.orm import joinedload # Import for eager loading
import re # Import for regular expressions
from datetime import datetime # Import datetime for timezone handling
import pytz
import time # Added for timing measurements # Import pytz for timezone operations
import os
import secrets

# Create a Blueprint for authentication routes
auth_bp = Blueprint('auth', __name__)
main_bp = Blueprint('main', __name__)

def save_picture(form_picture):
    random_hex = secrets.token_hex(8)
    _, f_ext = os.path.splitext(form_picture.filename)
    picture_fn = random_hex + f_ext
    picture_path = os.path.join(current_app.root_path, 'static/grievance_pics', picture_fn)

    # Ensure the directory exists
    if not os.path.exists(os.path.join(current_app.root_path, 'static/grievance_pics')):
        os.makedirs(os.path.join(current_app.root_path, 'static/grievance_pics'))

    form_picture.save(picture_path)
    return picture_fn

@auth_bp.route("/register", methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('main.home'))
    form = RegistrationForm()
    if form.validate_on_submit():
        user = User(username=form.username.data, email=form.email.data,
                    full_name=form.full_name.data, roll_number=form.roll_number.data,
                    section=form.section.data, branch=form.branch.data)
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()
        flash('Your account has been created! You are now able to log in', 'success')
        return redirect(url_for('auth.login'))
    return render_template('register.html', title='Register', form=form)

@auth_bp.route("/login", methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        if current_user.is_admin:
            return redirect(url_for('main.admin_dashboard'))
        return redirect(url_for('main.home'))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        if user and user.check_password(form.password.data):
            login_user(user)
            next_page = request.args.get('next')
            if current_user.is_admin:
                return redirect(url_for('main.admin_dashboard'))
            return redirect(next_page) if next_page else redirect(url_for('main.home'))
        else:
            flash('Login Unsuccessful. Please check email and password', 'danger')
    
    # Check if this is an admin login attempt to hide register/forgot links
    is_admin_login = request.args.get('admin', 'false') == 'true'
    return render_template('login.html', title='Login', form=form, is_admin=is_admin_login)

@auth_bp.route("/reset_password", methods=['GET', 'POST'])
def reset_request():
    if current_user.is_authenticated:
        return redirect(url_for('main.home'))
    form = RequestResetForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        # Immediately redirect to the new password form without intermediate messages
        return redirect(url_for('auth.reset_token', email=user.email))
    return render_template('reset_request.html', title='Reset Password', form=form)

@auth_bp.route("/reset_password/<email>", methods=['GET', 'POST'])
def reset_token(email):
    if current_user.is_authenticated:
        return redirect(url_for('main.home'))
    user = User.query.filter_by(email=email).first_or_404()
    form = ResetPasswordForm()
    if form.validate_on_submit():
        user.set_password(form.password.data)
        db.session.commit()
        flash('Your password has been updated! You are now able to log in', 'success')
        return redirect(url_for('auth.login'))
    return render_template('reset_password.html', title='Reset Password', form=form)

@main_bp.route("/admin/dashboard")
@login_required
def admin_dashboard():
    if not current_user.is_admin:
        abort(403) # Forbidden

    base_query = Grievance.query

    if current_user.department:
        # Admins with a specific department can only see grievances for that category
        dashboard_title = f"{current_user.department} Admin Dashboard"
        admin_query = base_query.filter_by(category=current_user.department)
    else:
        # Super admin (no specific department) sees all grievances
        dashboard_title = "Super Admin Dashboard"
        admin_query = base_query

    grievances = admin_query.options(joinedload(Grievance.author)).order_by(Grievance.timestamp.desc()).all()
    
    # Calculate counts for the dashboard cards
    total_count = admin_query.count()
    pending_count = admin_query.filter_by(status='Pending').count()
    in_progress_count = admin_query.filter_by(status='In Progress').count()
    resolved_count = admin_query.filter_by(status='Resolved').count()

    categories = ['Academic', 'Hostel', 'Infrastructure', 'Transport', 'Other']

    return render_template('admin_dashboard.html', 
                           title=dashboard_title, 
                           grievances=grievances,
                           total_count=total_count,
                           pending_count=pending_count,
                           in_progress_count=in_progress_count,
                           resolved_count=resolved_count,
                           categories=categories)

@auth_bp.route("/logout")
def logout():
    logout_user()
    return redirect(url_for('main.home'))

# Main routes for the application
@main_bp.route("/")
@main_bp.route("/home")
def home():
    grievances = []
    if current_user.is_authenticated:
        grievances = Grievance.query.filter_by(author=current_user).order_by(Grievance.timestamp.desc()).all()
    return render_template('home.html', title='Home', grievances=grievances)

def categorize_grievance(description):
    """
    Analyzes the grievance description using exact word matching to assign a category.
    This prevents false positives like 'syllabus' matching the keyword 'bus'.
    """
    # Clean and split into a set of words for fast, exact matching
    words = set(re.sub(r'[^\w\s]', '', description.lower()).split())
    
    # Keywords for each category
    infrastructure_keywords = {'wifi', 'lan', 'internet', 'classroom', 'water', 'power', 'electricity', 'canteen', 'library', 'furniture', 'building', 'maintenance'}
    academic_keywords = {'exam', 'course', 'grade', 'teacher', 'faculty', 'lecture', 'curriculum', 'assignment', 'syllabus', 'results'}
    hostel_keywords = {'room', 'mess', 'warden', 'dormitory', 'lodging', 'accommodation', 'hostel'}
    transport_keywords = {'bus', 'route', 'delay', 'late', 'punctual', 'transport', 'vehicle', 'commute'}

    # Check for exact word intersection (Academic and Hostel checked first for specificity)
    if words.intersection(academic_keywords):
        return 'Academic'
    elif words.intersection(hostel_keywords):
        return 'Hostel'
    elif words.intersection(infrastructure_keywords):
        return 'Infrastructure'
    elif words.intersection(transport_keywords):
        return 'Transport'
    else:
        return 'Other'

from textblob import TextBlob # Added for ML-based sentiment analysis

def analyze_grievance(description):
    """
    Analyzes the grievance description using Machine Learning (TextBlob) 
    to automatically assign sentiment and priority based on polarity scores.
    """
    analysis = TextBlob(description)
    polarity = analysis.sentiment.polarity # Ranges from -1 (very negative) to +1 (very positive)
    
    sentiment = 'Neutral'
    priority = 'Low'
    resolution_days = '7 days' # Default

    # Refined Machine Learning Logic for Sentiment
    if polarity < -0.15: # More sensitive threshold for 'Angry'
        sentiment = 'Angry'
    elif polarity < 0:
        sentiment = 'Sad'
    elif polarity > 0.3:
        sentiment = 'Happy/Positive' # Though rare in grievances

    # Machine Learning Logic for Priority
    if polarity < -0.4: # Priority is high for very negative scores
        priority = 'High'
        resolution_days = '1-2 days'
    elif polarity < -0.1:
        priority = 'Medium'
        resolution_days = '4-5 days'
    
    # Manual keyword override for specific emergency terms
    urgent_keywords = ['emergency', 'critical', 'not working', 'completely broken', 'down', 'crippling', 'abysmal', 'terrible']
    if any(keyword in description.lower() for keyword in urgent_keywords):
        priority = 'High'
        resolution_days = '1-2 days'

    return sentiment, priority, resolution_days

@main_bp.route("/grievance/new", methods=['GET', 'POST'])
@login_required
def new_grievance():
    form = GrievanceForm()
    if form.validate_on_submit():
        token = str(random.randint(100000, 999999))
        
        # Handle photo upload
        picture_file = None
        if form.photo.data:
            picture_file = save_picture(form.photo.data)

        # Automatically determine category, sentiment, priority, and resolution_days
        category = categorize_grievance(form.description.data)
        sentiment, priority, _ = analyze_grievance(form.description.data) # _ to ignore resolution_days
        
        grievance = Grievance(title=form.title.data, 
                              description=form.description.data, 
                              category=category,
                              sentiment=sentiment,
                              priority=priority,
                              author=current_user,
                              token_id=token,
                              image_file=picture_file)
        db.session.add(grievance)
        db.session.commit()
        flash(f'Your grievance has been submitted! Your tracking token is {token}', 'success')
        return redirect(url_for('main.home'))
    return render_template('create_grievance.html', title='New Grievance', form=form)

@main_bp.route("/grievance/<token_id>")
@login_required
def grievance_detail(token_id):
    grievance = Grievance.query.filter_by(token_id=token_id).first_or_404()
    
    # Initialize forms for admin actions
    status_form = GrievanceUpdateStatusForm(obj=grievance) # Populate with current status
    resolution_form = GrievanceResolutionForm()

    return render_template('grievance_detail.html', 
                           title=grievance.title, 
                           grievance=grievance,
                           status_form=status_form,
                           resolution_form=resolution_form)

@main_bp.route("/chatbot_query", methods=['POST'])
def chatbot_query():
    start_time = time.time()
    
    data = request.get_json()
    user_query = data.get('query', '').lower().strip()
    last_known_token_id = data.get('last_known_token_id')

    # 1. Handle Greetings
    greetings = ['hi', 'hello', 'hey', 'hola', 'greetings', 'morning', 'afternoon', 'evening']
    if any(greet in user_query for greet in greetings) and len(user_query.split()) <= 3:
        responses = [
            "Hello! How can I help you today with your campus grievances?",
            "Hi there! I'm your Grievance Assistant. How are things going?",
            "Greetings! Is there a specific grievance you'd like to check on?",
            "Hello! I'm here to help. Do you have a Token ID for a complaint?"
        ]
        return jsonify({'message': random.choice(responses)})

    # 2. Handle Well-being / Social
    if any(phrase in user_query for phrase in ['how are you', 'how are u', 'how\'s it going', 'how do you do']):
        responses = [
            "I'm doing great, thank you for asking! Ready to help you with your queries.",
            "I'm functioning perfectly and ready to assist! How can I help you today?",
            "I'm here and eager to help! What's on your mind regarding campus issues?"
        ]
        return jsonify({'message': random.choice(responses)})

    # 3. Handle Gratitude / Closing
    thanks_keywords = ['thank', 'thanks', 'thx', 'appreciate', 'grateful', 'ok thank', 'okay thank']
    if any(word in user_query for word in thanks_keywords):
        responses = [
            "You're very welcome! I'm glad I could help.",
            "Anytime! Feel free to ask if you have more questions later.",
            "Happy to help! Have a great day ahead.",
            "No problem at all! I'm here whenever you need an update."
        ]
        return jsonify({'message': random.choice(responses)})

    # 4. Handle Emotional / Frustrated Queries
    frustration_keywords = ['frustrated', 'upset', 'angry', 'mad', 'unhappy', 'annoyed', 'sad', 'slow', 'taking too long', 'disappointed']
    if any(word in user_query for word in frustration_keywords):
        responses = [
            "I'm sorry to hear that you're feeling this way. I understand it's frustrating when things don't move as fast as we'd like. Our team is working hard to resolve each issue.",
            "I apologize for the frustration. Please know that your grievance is important to us, and we are aiming to get it resolved as soon as possible.",
            "It sounds like you're having a tough time. I'm here to provide whatever updates I can. Is there a specific part of the process you're concerned about?",
            "I hear you. Dealing with campus issues can be stressful. We appreciate your patience while the administrators look into it."
        ]
        return jsonify({'message': random.choice(responses)})

    # 5. Handle General System Info
    system_keywords = ['system', 'project', 'portal', 'what is this', 'who are you', 'help', 'capabilities', 'what can you do']
    if any(word in user_query for word in system_keywords):
        return jsonify({'message': "I am the Campus Help Center AI. I can track your grievances, tell you who's handling them, estimate resolution times, and categorize your issues. Just mention your 6-digit Token ID!"})

    # 5. Grievance Tracking Logic
    # Try to extract token ID (6 digits) from current query
    token_match = re.search(r'(\d{6})', user_query)
    token_id = token_match.group(1) if token_match else None

    # If no token in current query, use last known token
    if not token_id and last_known_token_id and re.match(r'^\d{6}$', str(last_known_token_id)):
        token_id = last_known_token_id

    if token_id:
        grievance = Grievance.query.filter_by(token_id=token_id).first()

        if grievance:
            # Convert UTC timestamp to local timezone for display
            utc_dt = pytz.utc.localize(grievance.timestamp)
            local_tz = pytz.timezone('Asia/Kolkata')
            local_dt = utc_dt.astimezone(local_tz)
            formatted_local_time = local_dt.strftime('%Y-%m-%d %H:%M')

            _, _, resolution_days = analyze_grievance(grievance.description)

            # --- Refined Intent Matching for Grievances ---
            if any(word in user_query for word in ['status', 'state', 'condition', 'update']):
                response_message = f"The current status of your grievance {token_id} ('{grievance.title}') is: **{grievance.status}**."
            elif any(word in user_query for word in ['priority', 'urgent', 'importance']):
                response_message = f"Grievance {token_id} is marked as '**{grievance.priority}**' priority."
            elif any(word in user_query for word in ['days', 'time', 'how long', 'resolve', 'when']):
                response_message = f"For a '{grievance.priority}' priority issue like this, we usually aim for resolution within **{resolution_days}**."
            elif any(word in user_query for word in ['who', 'handler', 'person', 'assigned', 'admin']):
                admin_type = grievance.category if grievance.category != 'Other' else 'General'
                response_message = f"Grievance {token_id} is being handled by the **{admin_type} department admin**."
            elif any(word in user_query for word in ['category', 'type', 'department']):
                response_message = f"This grievance is categorized under '**{grievance.category}**'."
            elif any(word in user_query for word in ['detail', 'info', 'more', 'everything', 'all', 'complete', 'full', 'tell me']):
                 # Acknowledge sentiment in full details
                 sentiment_note = ""
                 if grievance.sentiment == 'Angry':
                     sentiment_note = " (I've noted the urgency due to the frustrated tone of the report.)"
                 elif grievance.sentiment == 'Sad':
                     sentiment_note = " (I've flagged this as a sensitive issue for the admin.)"
                 
                 response_message = f"**Full Details for {token_id}:**\n• Title: {grievance.title}\n• Category: {grievance.category}\n• Status: {grievance.status}\n• Priority: {grievance.priority}\n• Submitted: {formatted_local_time}{sentiment_note}"
            else:
                # If they just provided a token or a generic query with a token, give a summary with suggestions
                response_message = f"I've found grievance {token_id}: '{grievance.title}'. It's currently '{grievance.status}'.\n\n*You can ask me: 'Who is handling this?', 'How long will it take?', or 'Give me full details'.*"
        else:
            response_message = f"I'm sorry, I couldn't find any record for Token ID '{token_id}'. Please double-check the number."
    else:
        # Fallback if no intent or token is found
        response_message = "I'm not quite sure I understand. Could you please provide your 6-digit Token ID, or ask a specific question about the grievance system?"

    end_time = time.time()
    print(f"Chatbot: Total execution took {end_time - start_time:.4f} seconds")

    return jsonify({'message': response_message})
@main_bp.route("/admin/grievance/<token_id>/update_status", methods=['POST'])
@login_required
def update_grievance_status(token_id):
    if not current_user.is_admin:
        abort(403)
    grievance = Grievance.query.filter_by(token_id=token_id).first_or_404()
    form = GrievanceUpdateStatusForm()
    if form.validate_on_submit():
        # Check if the admin has permission to update this category
        if current_user.department and current_user.department != grievance.category:
            flash('You do not have permission to update grievances in this category.', 'danger')
            return redirect(url_for('main.grievance_detail', token_id=grievance.token_id))
        
        grievance.status = form.status.data
        
        # Create notification for student
        notification = Notification(message=f"Your grievance '{grievance.title}' status has been updated to '{grievance.status}'.", user_id=grievance.user_id)
        db.session.add(notification)
        
        db.session.commit()
        flash('Grievance status updated successfully!', 'success')
    else:
        flash('Error updating grievance status.', 'danger')
    return redirect(url_for('main.grievance_detail', token_id=grievance.token_id))

@main_bp.route("/admin/grievance/<token_id>/add_resolution", methods=['POST'])
@login_required
def add_grievance_resolution(token_id):
    if not current_user.is_admin:
        abort(403)
    grievance = Grievance.query.filter_by(token_id=token_id).first_or_404()
    form = GrievanceResolutionForm()
    if form.validate_on_submit():
        # Check if the admin has permission to update this category
        if current_user.department and current_user.department != grievance.category:
            flash('You do not have permission to add resolution details for grievances in this category.', 'danger')
            return redirect(url_for('main.grievance_detail', token_id=grievance.token_id))
            
        grievance.resolution_details = form.resolution_details.data
        
        # Create notification for student
        notification = Notification(message=f"Resolution details have been added to your grievance '{grievance.title}'.", user_id=grievance.user_id)
        db.session.add(notification)
        
        db.session.commit()
        flash('Resolution details added successfully!', 'success')
    else:
        flash('Error adding resolution details.', 'danger')
    return redirect(url_for('main.grievance_detail', token_id=grievance.token_id))

@main_bp.route("/profile")
@login_required
def profile():
    grievances = Grievance.query.filter_by(author=current_user).order_by(Grievance.timestamp.desc()).all()
    return render_template('profile.html', title='Profile', grievances=grievances)

@main_bp.route("/notifications/mark-read", methods=['POST'])
@login_required
def mark_notifications_read():
    unread_notifications = Notification.query.filter_by(user_id=current_user.id, is_read=False).all()
    for notif in unread_notifications:
        notif.is_read = True
    db.session.commit()
    return jsonify({'status': 'success'})