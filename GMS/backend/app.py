from flask import Flask, render_template, request # Added request for Babel locale selector
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_babel import Babel, _, lazy_gettext as _l, format_datetime # Added format_datetime
import pytz # Added pytz import # Added Babel imports
from .config import Config

db = SQLAlchemy()
login_manager = LoginManager()
login_manager.login_view = 'login'
login_manager.login_message_category = 'info'

babel = Babel() # Initialize Babel

def get_locale():
    # or look at the request.accept_languages
    return request.accept_languages.best_match(['en', 'es']) # You can customize supported languages

def get_timezone(): # New function to define timezone
    return pytz.timezone('Asia/Kolkata') # Explicitly set timezone

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)
    login_manager.init_app(app)
    babel.init_app(app, locale_selector=get_locale, timezone_selector=get_timezone) # Added timezone_selector

    # Register custom jinja filters
    app.jinja_env.filters['datetimeformat'] = format_datetime

    # Import and register blueprints here
    from backend.routes import auth_bp, main_bp
    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)

    return app

from . import models # Import models after db is defined to avoid circular imports and ensure db is initialized
