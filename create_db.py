# We import the 'app' and 'db' objects from our main application file
from app import app, db

# This is a special function that sets up the 'context' for our app
# It's necessary for SQLAlchemy to know which app it's working with
with app.app_context():
    print("Attempting to create database tables...")
    
    # This is the command that reads your User model and creates the table
    db.create_all()
    
    print("Database tables created successfully! (If they didn't exist already)")