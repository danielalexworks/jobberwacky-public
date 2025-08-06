from flask import Flask
from flask_sqlalchemy import SQLAlchemy
import os

db = SQLAlchemy()


def create_app():
    app = Flask(__name__)
    
    # Configure SQLite database
    app.config.from_pyfile(os.path.join(os.path.dirname(os.path.dirname(__file__)), 'config.py'))
    

    db.init_app(app)

    # Import routes
    from .routes import main
    app.register_blueprint(main)
    app.secret_key = os.urandom(24)

    return app




