import os
import json
import uuid
import datetime
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, jsonify, send_file, flash
from werkzeug.security import generate_password_hash, check_password_hash

# ReportLab imports for PDF generation
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.pdfgen import canvas
from reportlab.graphics.shapes import Drawing, Rect, String
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics import renderPDF

app = Flask(__name__)
app.secret_key = 'msb_cinemas_luxury_secret_key_cinema_red'

# File paths
DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data')
USERS_FILE = os.path.join(DATA_DIR, 'users.json')
MOVIES_FILE = os.path.join(DATA_DIR, 'movies.json')
BOOKINGS_FILE = os.path.join(DATA_DIR, 'bookings.json')

# Helper to ensure data files exist
def init_db():
    os.makedirs(DATA_DIR, exist_ok=True)
    for file_path, default in [(USERS_FILE, []), (MOVIES_FILE, []), (BOOKINGS_FILE, [])]:
        if not os.path.exists(file_path):
            with open(file_path, 'w') as f:
                json.dump(default, f, indent=2)

init_db()

# Database helper functions
def read_json(file_path):
    try:
        with open(file_path, 'r') as f:
            return json.load(f)
    except Exception as e:
        print(f"Error reading {file_path}: {e}")
        return []

def write_json(file_path, data):
    try:
        with open(file_path, 'w') as f:
            json.dump(data, f, indent=2)
        return True
    except Exception as e:
        print(f"Error writing to {file_path}: {e}")
        return False

# Authentication decorator
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_email' not in session:
            flash("Please log in to continue booking tickets.", "warning")
            return redirect(url_for('login', next=request.url))
        return f(*args, **kwargs)
    return decorated_function

# Context processor for templates
@app.context_processor
def inject_user():
    return dict(
        is_logged_in='user_email' in session,
        user_name=session.get('user_name', ''),
        user_email=session.get('user_email', '')
    )

# --- Routes ---

@app.route('/')
def index():
    movies = read_json(MOVIES_FILE)
    featured = [m for m in movies if m.get('status') == 'featured']
    upcoming = [m for m in movies if m.get('status') == 'upcoming']
    return render_template('index.html', featured=featured, upcoming=upcoming)

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/contact', methods=['GET', 'POST'])
def contact():
    if request.method == 'POST':
        # Feedback logic (could log to a file or show flash message)
        name = request.form.get('name')
        flash(f"Thank you, {name}! Your message has been sent to MSB Cinemas support.", "success")
        return redirect(url_for('contact'))
    return render_template('contact.html')

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if 'user_email' in session:
        return redirect(url_for('index'))
        
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip().lower()
        mobile = request.form.get('mobile', '').strip()
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')

        if not (name and email and mobile and password and confirm_password):
            flash("All fields are required.", "danger")
            return render_template('signup.html')

        if password != confirm_password:
            flash("Passwords do not match.", "danger")
            return render_template('signup.html')

        users = read_json(USERS_FILE)
        if any(u['email'] == email for u in users):
            flash("An account with this email already exists.", "danger")
            return render_template('signup.html')

        # Create new user
        new_user = {
            "name": name,
            "email": email,
            "mobile": mobile,
            "password": generate_password_hash(password)
        }
        users.append(new_user)
        write_json(USERS_FILE, users)

        flash("Registration successful! You can now log in.", "success")
        return redirect(url_for('login'))

    return render_template('signup.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'user_email' in session:
        return redirect(url_for('index'))

    next_url = request.args.get('next', '')
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password')

        users = read_json(USERS_FILE)
        user = next((u for u in users if u['email'] == email), None)

        if user and check_password_hash(user['password'], password):
            session['user_email'] = user['email']
            session['user_name'] = user['name']
            session['user_mobile'] = user['mobile']
            flash(f"Welcome back to MSB Cinemas, {user['name']}!", "success")
            
            if next_url:
                return redirect(next_url)
            return redirect(url_for('index'))
        else:
            flash("Invalid email or password.", "danger")

    return render_template('login.html', next=next_url)

@app.route('/logout')
def logout():
    session.clear()
    flash("You have been logged out successfully.", "success")
    return redirect(url_for('index'))

@app.route('/book', methods=['GET', 'POST'])
@login_required
def book():
    movies = read_json(MOVIES_FILE)
    featured_movies = [m for m in movies if m.get('status') == 'featured']
    
    if request.method == 'POST':
        # Booking submission - store temporary selections in session for payment page
        movie_id = request.form.get('movie_id')
        show_date = request.form.get('show_date')
        show_time = request.form.get('show_time')
        seats_str = request.form.get('selected_seats') # Comma-separated list e.g. "A1,A2"
        
        if not (movie_id and show_date and show_time and seats_str):
            flash("Missing booking selections.", "danger")
            return redirect(url_for('book'))
            
        seats = [s.strip() for s in seats_str.split(',') if s.strip()]
        if not seats:
            flash("No seats selected.", "danger")
            return redirect(url_for('book'))

        movie = next((m for m in movies if m['id'] == movie_id), None)
        if not movie:
            flash("Selected movie not found.", "danger")
            return redirect(url_for('book'))

        # Check double booking in data/bookings.json before moving to payment
        bookings = read_json(BOOKINGS_FILE)
        for b in bookings:
            if b['movie_id'] == movie_id and b['show_date'] == show_date and b['show_time'] == show_time:
                for seat in seats:
                    if seat in b['seats']:
                        flash(f"Seat {seat} has already been booked by another user. Please select other seats.", "danger")
                        return redirect(url_for('book'))

        # Store temp booking in session
        ticket_price = 250.00  # Base ticket price in INR
        subtotal = len(seats) * ticket_price
        gst = subtotal * 0.18 # 18% GST
        total = subtotal + gst

        session['temp_booking'] = {
            "movie_id": movie_id,
            "movie_title": movie['title'],
            "show_date": show_date,
            "show_time": show_time,
            "seats": seats,
            "ticket_count": len(seats),
            "subtotal": subtotal,
            "gst": gst,
            "total": total
        }
        return redirect(url_for('payment'))

    return render_template('book.html', movies=featured_movies)

@app.route('/api/booked-seats')
@login_required
def booked_seats():
    movie_id = request.args.get('movie_id')
    show_date = request.args.get('show_date')
    show_time = request.args.get('show_time')

    if not (movie_id and show_date and show_time):
        return jsonify({"seats": []})

    bookings = read_json(BOOKINGS_FILE)
    booked = []
    for b in bookings:
        if b['movie_id'] == movie_id and b['show_date'] == show_date and b['show_time'] == show_time:
            booked.extend(b['seats'])
            
    return jsonify({"seats": list(set(booked))})

@app.route('/payment', methods=['GET', 'POST'])
@login_required
def payment():
    temp_booking = session.get('temp_booking')
    if not temp_booking:
        flash("No active booking session found.", "warning")
        return redirect(url_for('book'))

    if request.method == 'POST':
        payment_method = request.form.get('payment_method')
        if not payment_method:
            flash("Please select a payment method.", "danger")
            return render_template('payment.html', booking=temp_booking)

        # Check once more if seats are still available
        bookings = read_json(BOOKINGS_FILE)
        movie_id = temp_booking['movie_id']
        show_date = temp_booking['show_date']
        show_time = temp_booking['show_time']
        seats = temp_booking['seats']

        for b in bookings:
            if b['movie_id'] == movie_id and b['show_date'] == show_date and b['show_time'] == show_time:
                for seat in seats:
                    if seat in b['seats']:
                        session.pop('temp_booking', None)
                        flash(f"Oops! Seat {seat} was booked while you were checking out. Please try booking again.", "danger")
                        return redirect(url_for('book'))

        # Create final booking record
        booking_id = f"MSB-{uuid.uuid4().hex[:8].upper()}"
        new_booking = {
            "booking_id": booking_id,
            "user_email": session['user_email'],
            "user_name": session['user_name'],
            "user_mobile": session.get('user_mobile', ''),
            "movie_id": movie_id,
            "movie_title": temp_booking['movie_title'],
            "show_date": show_date,
            "show_time": show_time,
            "seats": seats,
            "ticket_count": temp_booking['ticket_count'],
            "subtotal": temp_booking['subtotal'],
            "gst": temp_booking['gst'],
            "total": temp_booking['total'],
            "payment_method": payment_method,
            "booking_date": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }

        bookings.append(new_booking)
        write_json(BOOKINGS_FILE, bookings)

        # Clear temp booking
        session.pop('temp_booking', None)

        return redirect(url_for('confirmation', booking_id=booking_id))

    return render_template('payment.html', booking=temp_booking)

@app.route('/confirmation/<booking_id>')
@login_required
def confirmation(booking_id):
    bookings = read_json(BOOKINGS_FILE)
    booking = next((b for b in bookings if b['booking_id'] == booking_id), None)
    
    if not booking:
        flash("Booking not found.", "danger")
        return redirect(url_for('index'))

    # Verify authorization
    if booking['user_email'] != session['user_email']:
        flash("Access denied.", "danger")
        return redirect(url_for('index'))

    return render_template('confirmation.html', booking=booking)

@app.route('/download-ticket/<booking_id>')
@login_required
def download_ticket(booking_id):
    bookings = read_json(BOOKINGS_FILE)
    booking = next((b for b in bookings if b['booking_id'] == booking_id), None)

    if not booking:
        flash("Booking not found.", "danger")
        return redirect(url_for('index'))

    if booking['user_email'] != session['user_email']:
        flash("Access denied.", "danger")
        return redirect(url_for('index'))

    # Generate PDF Ticket using ReportLab
    pdf_filename = f"ticket_{booking_id}.pdf"
    pdf_path = os.path.join(DATA_DIR, pdf_filename)

    try:
        # Create canvas with custom ticket dimensions (600 width, 260 height)
        c = canvas.Canvas(pdf_path, pagesize=(600, 260))

        # --- Background Styling ---
        # Dark color theme
        c.setFillColor(colors.HexColor('#0F0F0F'))
        c.rect(0, 0, 600, 260, fill=1, stroke=0)

        # Border
        c.setStrokeColor(colors.HexColor('#FFD700')) # Gold border
        c.setLineWidth(2)
        c.rect(5, 5, 590, 250, fill=0, stroke=1)

        # Red accent bar on the left
        c.setFillColor(colors.HexColor('#E50914')) # Cinema Red
        c.rect(5, 5, 15, 250, fill=1, stroke=0)

        # --- Ticket Cut Marks (Side circular notches) ---
        # Draw background colored circles on borders to mimic punch marks
        c.setFillColor(colors.HexColor('#FFFFFF')) # Background/white for notch illusion
        # We can draw circles covering the border
        # Right border stub separator notches
        c.setFillColor(colors.HexColor('#0B0B0B'))
        c.circle(440, 5, 10, fill=1, stroke=0)
        c.circle(440, 255, 10, fill=1, stroke=0)

        # Redraw borders near notches to look clean
        c.setStrokeColor(colors.HexColor('#FFD700'))
        c.setLineWidth(1.5)
        # Dashed line separating the main body and the stub
        c.setDash(4, 4)
        c.line(440, 15, 440, 245)
        c.setDash() # Reset dash

        # --- Header Content ---
        c.setFillColor(colors.HexColor('#FFD700')) # Gold
        c.setFont("Helvetica-Bold", 16)
        c.drawString(40, 220, "MSB CINEMAS")
        c.setFillColor(colors.HexColor('#E50914')) # Red
        c.drawString(160, 220, "•   ADMIT ONE")

        # Ticket details
        c.setFont("Helvetica-Bold", 10)
        c.setFillColor(colors.HexColor('#888888'))
        c.drawString(40, 195, "MOVIE")
        c.drawString(40, 145, "SHOW DATE & TIME")
        c.drawString(40, 95, "SEATS")
        c.drawString(250, 95, "QUANTITY")
        
        c.drawString(40, 45, "CUSTOMER")
        c.drawString(250, 45, "BOOKING ID")

        # Details values (White)
        c.setFillColor(colors.HexColor('#FFFFFF'))
        c.setFont("Helvetica-Bold", 14)
        c.drawString(40, 175, booking['movie_title'].upper())

        c.setFont("Helvetica-Bold", 12)
        c.drawString(40, 125, f"{booking['show_date']}  |  {booking['show_time']}")
        c.drawString(40, 75, ", ".join(booking['seats']))
        c.drawString(250, 75, str(booking['ticket_count']))
        
        c.setFont("Helvetica", 10)
        c.drawString(40, 28, booking['user_name'])
        c.setFont("Helvetica-Bold", 10)
        c.drawString(250, 28, booking['booking_id'])

        # --- Right Stub (Ticket Receipt) ---
        c.setFillColor(colors.HexColor('#FFD700'))
        c.setFont("Helvetica-Bold", 12)
        c.drawCentredString(520, 220, "TICKET STUB")

        c.setFont("Helvetica", 8)
        c.setFillColor(colors.HexColor('#888888'))
        c.drawCentredString(520, 200, "TOTAL AMOUNT")
        c.setFont("Helvetica-Bold", 12)
        c.setFillColor(colors.HexColor('#FFFFFF'))
        c.drawCentredString(520, 185, f"INR {booking['total']:.2f}")

        c.setFont("Helvetica", 8)
        c.setFillColor(colors.HexColor('#888888'))
        c.drawCentredString(520, 165, f"PAYMENT: {booking['payment_method'].upper()}")

        # Add QR Code
        qr_widget = QrCodeWidget(f"MSB-VERIFIED:{booking['booking_id']}")
        bounds = qr_widget.getBounds()
        w = bounds[2] - bounds[0]
        h = bounds[3] - bounds[1]
        qr_draw = Drawing(75, 75, transform=[75/w, 0, 0, 75/h, 0, 0])
        qr_draw.add(qr_widget)
        renderPDF.draw(qr_draw, c, 482, 75)

        c.setFont("Helvetica", 8)
        c.setFillColor(colors.HexColor('#888888'))
        c.drawCentredString(520, 50, "SCAN AT COUNTER")

        # Decorative film strip side indicators on the far left and far right inside border
        c.setFillColor(colors.HexColor('#222222'))
        for y in range(15, 245, 12):
            # Left sprocket holes
            c.rect(23, y, 4, 6, fill=1, stroke=0)

        # Save page
        c.showPage()
        c.save()

        return send_file(pdf_path, as_attachment=True, download_name=f"MSB_Ticket_{booking_id}.pdf", mimetype="application/pdf")

    except Exception as e:
        print(f"Error generating PDF ticket: {e}")
        flash("An error occurred while generating your PDF ticket. Please try again.", "danger")
        return redirect(url_for('confirmation', booking_id=booking_id))

if __name__ == '__main__':
    app.run(debug=True, port=5000)
