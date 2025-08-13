# Import necessary tools
import os
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import or_, func
from markupsafe import escape
from werkzeug.security import generate_password_hash, check_password_hash
from flask_mail import Mail, Message

# Create the Flask application
app = Flask(__name__)

# --- Custom template filter for line breaks ---
@app.template_filter('nl2br')
def nl2br_filter(s):
    """Converts newlines in a string to HTML <br> tags."""
    return escape(s).replace('\n', '<br>\n')

# --- CONFIGURATION ---
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'your-secret-key')

# Database Configuration with PostgreSQL support for Railway
database_url = os.getenv('DATABASE_URL', 'sqlite:///quickdesk.db')
# Handle Railway's Postgres URL format
if database_url.startswith("postgres://"):
    database_url = database_url.replace("postgres://", "postgresql://", 1)
app.config['SQLALCHEMY_DATABASE_URI'] = database_url
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# --- Email Configuration ---
app.config['MAIL_SERVER'] = os.getenv('MAIL_SERVER', 'smtp.gmail.com')
app.config['MAIL_PORT'] = int(os.getenv('MAIL_PORT', '587'))
app.config['MAIL_USE_TLS'] = os.getenv('MAIL_USE_TLS', 'True') == 'True'
app.config['MAIL_USERNAME'] = os.getenv('MAIL_USERNAME')
app.config['MAIL_PASSWORD'] = os.getenv('MAIL_PASSWORD')

# Initialize Extensions
mail = Mail(app)
db = SQLAlchemy(app)

# --- DATABASE MODELS ---
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='End User')
    tickets = db.relationship('Ticket', backref='author', lazy=True)
    responses = db.relationship('Response', backref='author', lazy=True)

class Ticket(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(20), nullable=False, default='Open')
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    responses = db.relationship('Response', backref='ticket_ref', lazy=True, cascade="all, delete-orphan")

class Response(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    content = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    ticket_id = db.Column(db.Integer, db.ForeignKey('ticket.id'), nullable=False)

# --- ROUTES ---
@app.route('/', methods=['GET', 'POST'])
def login_page():
    if request.method == 'POST':
        user = User.query.filter_by(username=request.form['username']).first()
        if user and check_password_hash(user.password, request.form['password']):
            session['user_id'] = user.id
            return redirect(url_for('dashboard_page'))
        flash('Invalid username or password.', 'danger')
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register_page():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        if User.query.filter_by(username=username).first() or User.query.filter_by(email=email).first():
            flash('Username or email already exists.', 'warning')
            return redirect(url_for('register_page'))
        hashed_password = generate_password_hash(password)
        new_user = User(username=username, email=email, password=hashed_password)
        if User.query.count() == 0:
            new_user.role = 'Agent'
        db.session.add(new_user)
        db.session.commit()
        flash('Registration successful! Please log in.', 'success')
        return redirect(url_for('login_page'))
    return render_template('register.html')

@app.route('/dashboard')
def dashboard_page():
    if 'user_id' not in session:
        return redirect(url_for('login_page'))
    current_user = User.query.get(session['user_id'])
    query = request.args.get('search')
    status_filter = request.args.get('status')
    tickets_query = Ticket.query
    if query:
        tickets_query = tickets_query.filter(or_(Ticket.title.contains(query), Ticket.description.contains(query)))
    if status_filter and status_filter != 'all':
        tickets_query = tickets_query.filter(Ticket.status == status_filter)
    tickets = tickets_query.order_by(Ticket.created_at.desc()).all()
    total_tickets = Ticket.query.count()
    total_responses = Response.query.count()
    status_counts = dict(db.session.query(Ticket.status, func.count(Ticket.status)).group_by(Ticket.status).all())
    return render_template('dashboard.html', tickets=tickets, search_query=query, selected_status=status_filter,
                           total_tickets=total_tickets, total_responses=total_responses,
                           status_counts=status_counts, current_user=current_user)

@app.route('/ticket/<int:ticket_id>', methods=['GET', 'POST'])
def ticket_detail_page(ticket_id):
    if 'user_id' not in session:
        return redirect(url_for('login_page'))
    
    ticket = Ticket.query.get_or_404(ticket_id)
    current_user = User.query.get(session['user_id'])
    if request.method == 'POST':
        content = request.form['content']
        if content:
            new_response = Response(content=content, user_id=current_user.id, ticket_id=ticket.id)
            db.session.add(new_response)
            db.session.commit()
            if ticket.author.id != current_user.id:
                try:
                    msg = Message(subject=f"New Response on Your Ticket: '{ticket.title}'",
                                  sender=app.config['MAIL_USERNAME'],
                                  recipients=[ticket.author.email])
                    msg.body = f"Hello {ticket.author.username},\n\nA new response has been posted by {current_user.username}.\nView it here: {url_for('ticket_detail_page', ticket_id=ticket.id, _external=True)}"
                    mail.send(msg)
                    flash('Your response has been posted and a notification sent.', 'success')
                except Exception as e:
                    flash('Response posted, but the notification email failed.', 'warning')
            else:
                flash('Your response has been posted.', 'success')
        return redirect(url_for('ticket_detail_page', ticket_id=ticket.id))
    return render_template('ticket_detail.html', ticket=ticket, current_user=current_user)

@app.route('/ticket/<int:ticket_id>/update_status', methods=['POST'])
def update_status(ticket_id):
    if 'user_id' not in session:
        return redirect(url_for('login_page'))
    current_user = User.query.get(session['user_id'])
    if current_user.role != 'Agent':
        flash('You do not have permission to perform this action.', 'danger')
        return redirect(url_for('ticket_detail_page', ticket_id=ticket_id))
    ticket = Ticket.query.get_or_404(ticket_id)
    ticket.status = request.form.get('status')
    db.session.commit()
    flash(f'Ticket status updated to {ticket.status}.', 'success')
    return redirect(url_for('ticket_detail_page', ticket_id=ticket_id))

@app.route('/create-ticket', methods=['GET', 'POST'])
def create_ticket():
    if 'user_id' not in session:
        return redirect(url_for('login_page'))
    if request.method == 'POST':
        new_ticket = Ticket(title=request.form['title'], description=request.form['description'], user_id=session['user_id'])
        db.session.add(new_ticket)
        db.session.commit()
        flash('Your question has been posted!', 'success')
        return redirect(url_for('dashboard_page'))
    return render_template('create_ticket.html')

@app.route('/profile')
def profile_page():
    if 'user_id' not in session:
        return redirect(url_for('login_page'))
    user = User.query.get_or_404(session['user_id'])
    return render_template('profile.html', user=user)

@app.route('/profile/change_password', methods=['POST'])
def change_password():
    if 'user_id' not in session:
        return redirect(url_for('login_page'))
    user = User.query.get(session['user_id'])
    current_password = request.form.get('current_password')
    new_password = request.form.get('new_password')
    confirm_password = request.form.get('confirm_password')
    if not check_password_hash(user.password, current_password):
        flash('Your current password was incorrect.', 'danger')
        return redirect(url_for('profile_page'))
    if new_password != confirm_password:
        flash('New passwords do not match.', 'danger')
        return redirect(url_for('profile_page'))
    user.password = generate_password_hash(new_password)
    db.session.commit()
    flash('Your password has been updated successfully!', 'success')
    return redirect(url_for('profile_page'))

@app.route('/admin')
def admin_panel():
    if 'user_id' not in session:
        return redirect(url_for('login_page'))
    current_user = User.query.get(session['user_id'])
    if current_user.role != 'Agent':
        flash('You do not have permission to access the admin panel.', 'danger')
        return redirect(url_for('dashboard_page'))
    all_users = User.query.all()
    return render_template('admin.html', all_users=all_users)

@app.route('/admin/change_role/<int:user_id>', methods=['POST'])
def admin_change_role(user_id):
    if 'user_id' not in session:
        return redirect(url_for('login_page'))
    current_user = User.query.get(session['user_id'])
    if current_user.role != 'Agent':
        flash('You do not have permission to perform this action.', 'danger')
        return redirect(url_for('dashboard_page'))
    user_to_change = User.query.get_or_404(user_id)
    new_role = request.form.get('role')
    if user_to_change.role == 'Agent' and User.query.filter_by(role='Agent').count() <= 1:
        flash('Cannot change the role of the last agent.', 'warning')
        return redirect(url_for('admin_panel'))
    if new_role in ['End User', 'Agent']:
        user_to_change.role = new_role
        db.session.commit()
        flash(f"User {user_to_change.username}'s role updated to {new_role}.", 'success')
    return redirect(url_for('admin_panel'))

@app.route('/logout')
def logout():
    session.pop('user_id', None)
    flash('You have been logged out.', 'info')
    return redirect(url_for('login_page'))

if __name__ == '__main__':
    port = int(os.getenv('PORT', 5000))
    app.run(host='0.0.0.0', port=port)