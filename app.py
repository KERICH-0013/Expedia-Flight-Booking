from flask import Flask, render_template, request, redirect, url_for, session, flash
import json
import os
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'your-secret-key-change-this'

USERS_FILE = 'users.json'
BOOKINGS_FILE = 'bookings.json'
FLIGHTS_FILE = 'flights.json'
HOTELS_FILE = 'hotels.json'               # NEW
HOTEL_BOOKINGS_FILE = 'hotel_bookings.json'  # NEW

# ---------- Safe file helpers ----------
def load_json(filename, default=None):
    """Safely load JSON from a file. Returns default if file missing/empty/corrupt."""
    if default is None:
        default = {}
    if not os.path.exists(filename):
        return default
    try:
        with open(filename, 'r') as f:
            data = f.read().strip()
            if not data:
                return default
            return json.loads(data)
    except (json.JSONDecodeError, OSError):
        return default

def save_json(filename, data):
    """Save data to a JSON file."""
    with open(filename, 'w') as f:
        json.dump(data, f, indent=4)

# ---------- Load initial data ----------
users = load_json(USERS_FILE)
bookings = load_json(BOOKINGS_FILE)

# ========== FLIGHTS (global destinations) ==========
flights = load_json(FLIGHTS_FILE, default={
    # Europe
    "DXB-LHR": {"from": "Dubai (DXB)", "to": "London (LHR)", "price": 450},
    "DXB-CDG": {"from": "Dubai (DXB)", "to": "Paris (CDG)", "price": 480},
    "DXB-FRA": {"from": "Dubai (DXB)", "to": "Frankfurt (FRA)", "price": 520},
    "LHR-DXB": {"from": "London (LHR)", "to": "Dubai (DXB)", "price": 500},
    "CDG-DXB": {"from": "Paris (CDG)", "to": "Dubai (DXB)", "price": 490},
    
    # North America
    "DXB-JFK": {"from": "Dubai (DXB)", "to": "New York (JFK)", "price": 800},
    "DXB-LAX": {"from": "Dubai (DXB)", "to": "Los Angeles (LAX)", "price": 950},
    "DXB-YYZ": {"from": "Dubai (DXB)", "to": "Toronto (YYZ)", "price": 820},
    "JFK-DXB": {"from": "New York (JFK)", "to": "Dubai (DXB)", "price": 780},
    
    # Asia
    "DXB-SIN": {"from": "Dubai (DXB)", "to": "Singapore (SIN)", "price": 580},
    "DXB-HND": {"from": "Dubai (DXB)", "to": "Tokyo (HND)", "price": 720},
    "DXB-BKK": {"from": "Dubai (DXB)", "to": "Bangkok (BKK)", "price": 480},
    "SIN-DXB": {"from": "Singapore (SIN)", "to": "Dubai (DXB)", "price": 560},
    "HND-DXB": {"from": "Tokyo (HND)", "to": "Dubai (DXB)", "price": 700},
    
    # Australia / Pacific
    "DXB-SYD": {"from": "Dubai (DXB)", "to": "Sydney (SYD)", "price": 1000},
    "SYD-DXB": {"from": "Sydney (SYD)", "to": "Dubai (DXB)", "price": 980},
    
    # Africa
    "DXB-JNB": {"from": "Dubai (DXB)", "to": "Johannesburg (JNB)", "price": 600},
    "DXB-CPT": {"from": "Dubai (DXB)", "to": "Cape Town (CPT)", "price": 650},
    "JNB-DXB": {"from": "Johannesburg (JNB)", "to": "Dubai (DXB)", "price": 590},
    
    # South America
    "DXB-GRU": {"from": "Dubai (DXB)", "to": "São Paulo (GRU)", "price": 880},
    "GRU-DXB": {"from": "São Paulo (GRU)", "to": "Dubai (DXB)", "price": 860},
    
    # Middle East
    "DXB-AUH": {"from": "Dubai (DXB)", "to": "Abu Dhabi (AUH)", "price": 120},
    "DXB-DOH": {"from": "Dubai (DXB)", "to": "Doha (DOH)", "price": 150},
    "AUH-DXB": {"from": "Abu Dhabi (AUH)", "to": "Dubai (DXB)", "price": 110},
})

# ========== HOTELS (default list) ==========
hotels = load_json(HOTELS_FILE, default={
    "h1": {"name": "Burj Al Arab", "location": "Dubai, UAE", "country": "UAE", "price": 1200, "rating": 5, "image": "", "description": "The world's most luxurious hotel."},
    "h2": {"name": "The Ritz London", "location": "London, UK", "country": "UK", "price": 850, "rating": 5, "image": "", "description": "Iconic luxury in the heart of Mayfair."},
    "h3": {"name": "Marina Bay Sands", "location": "Singapore", "country": "Singapore", "price": 650, "rating": 5, "image": "", "description": "Infinity pool overlooking the city."},
    "h4": {"name": "Four Seasons New York", "location": "New York, USA", "country": "USA", "price": 900, "rating": 5, "image": "", "description": "Timeless elegance in Manhattan."},
    "h5": {"name": "Atlantis The Palm", "location": "Dubai, UAE", "country": "UAE", "price": 750, "rating": 4.5, "image": "", "description": "Waterpark and marine adventures."},
    "h6": {"name": "The Savoy", "location": "London, UK", "country": "UK", "price": 700, "rating": 4.5, "image": "", "description": "Art Deco landmark on the Strand."},
})

# ---------- Routes ----------
@app.route('/')
def index():
    if 'email' in session:
        return redirect(url_for('main'))
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if 'email' in session:
        return redirect(url_for('main'))

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        confirm = request.form.get('confirm', '')

        if not name or not email or not password:
            flash('All fields are required.', 'error')
            return render_template('register.html')

        if password != confirm:
            flash('Passwords do not match.', 'error')
            return render_template('register.html')

        if len(password) < 6:
            flash('Password must be at least 6 characters.', 'error')
            return render_template('register.html')

        users = load_json(USERS_FILE)
        if email in users:
            flash('Email already registered. Please log in.', 'error')
            return render_template('register.html')

        # First user becomes admin
        role = 'admin' if len(users) == 0 else 'user'
        users[email] = {'name': name, 'password': password, 'role': role}
        save_json(USERS_FILE, users)

        flash('Account created! Please log in.', 'success')
        return redirect(url_for('login'))

    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'email' in session:
        return redirect(url_for('main'))

    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')

        users = load_json(USERS_FILE)
        user = users.get(email)

        if user and user['password'] == password:
            session['email'] = email
            session['name'] = user['name']
            session['role'] = user.get('role', 'user')
            flash(f'Welcome back, {user["name"]}!', 'success')
            return redirect(url_for('main'))
        else:
            flash('Invalid email or password.', 'error')

    return render_template('login.html')

@app.route('/main', methods=['GET', 'POST'])
def main():
    if 'email' not in session:
        return redirect(url_for('login'))

    # Load all data
    users = load_json(USERS_FILE)
    bookings = load_json(BOOKINGS_FILE)
    flights = load_json(FLIGHTS_FILE)

    if request.method == 'POST':
        flight_id = request.form.get('flight_id')
        passengers = int(request.form.get('passengers', 1))
        date = request.form.get('date')
        flight = flights.get(flight_id)
        if not flight:
            flash('Flight not found.', 'error')
        else:
            booking_id = f"BK-{datetime.now().strftime('%Y%m%d%H%M%S')}"
            bookings[booking_id] = {
                'user': session['email'],
                'flight_id': flight_id,
                'from': flight['from'],
                'to': flight['to'],
                'date': date,
                'passengers': passengers,
                'price': flight['price'] * passengers,
                'booked_at': datetime.now().isoformat()
            }
            save_json(BOOKINGS_FILE, bookings)
            flash(f'✅ Booking confirmed! Total: ${flight["price"] * passengers}', 'success')

    # Compute stats for the dashboard
    user_count = len(users)
    admin_count = sum(1 for u in users.values() if u.get('role') == 'admin')
    booking_count = len(bookings)

    return render_template('main.html',
                           name=session.get('name', 'User'),
                           flights=flights,
                           role=session.get('role', 'user'),
                           users=users,
                           bookings=bookings,
                           user_count=user_count,
                           admin_count=admin_count,
                           booking_count=booking_count)

# ========== HOTEL ROUTES ==========
@app.route('/hotels')
def hotels_page():
    if 'email' not in session:
        flash('Please log in to view hotels.', 'error')
        return redirect(url_for('login'))
    
    hotels_data = load_json(HOTELS_FILE)
    return render_template('hotels.html', hotels=hotels_data, name=session.get('name', 'User'))

@app.route('/book_hotel', methods=['POST'])
def book_hotel():
    if 'email' not in session:
        return redirect(url_for('login'))
    
    hotel_id = request.form.get('hotel_id')
    check_in = request.form.get('check_in')
    check_out = request.form.get('check_out')
    guests = int(request.form.get('guests', 1))
    
    hotels_data = load_json(HOTELS_FILE)
    hotel = hotels_data.get(hotel_id)
    if not hotel:
        flash('Hotel not found.', 'error')
        return redirect(url_for('hotels_page'))
    
    # Calculate number of nights
    check_in_date = datetime.strptime(check_in, '%Y-%m-%d')
    check_out_date = datetime.strptime(check_out, '%Y-%m-%d')
    nights = (check_out_date - check_in_date).days
    if nights <= 0:
        flash('Check-out must be after check-in.', 'error')
        return redirect(url_for('hotels_page'))
    
    # Store hotel booking
    hotel_bookings = load_json(HOTEL_BOOKINGS_FILE)
    booking_id = f"HB-{datetime.now().strftime('%Y%m%d%H%M%S')}"
    hotel_bookings[booking_id] = {
        'user': session['email'],
        'hotel_id': hotel_id,
        'hotel_name': hotel['name'],
        'location': hotel['location'],
        'check_in': check_in,
        'check_out': check_out,
        'guests': guests,
        'nights': nights,
        'price': hotel['price'] * guests * nights,
        'booked_at': datetime.now().isoformat()
    }
    save_json(HOTEL_BOOKINGS_FILE, hotel_bookings)
    flash(f'✅ Hotel booked! Total: ${hotel_bookings[booking_id]["price"]}', 'success')
    return redirect(url_for('hotels_page'))

# ---------- Other routes ----------
@app.route('/profile', methods=['GET', 'POST'])
def profile():
    if 'email' not in session:
        return redirect(url_for('login'))

    users_data = load_json(USERS_FILE)
    user = users_data.get(session['email'])

    if request.method == 'POST':
        new_name = request.form.get('name', '').strip()
        new_password = request.form.get('password', '')
        confirm = request.form.get('confirm', '')

        if new_name:
            user['name'] = new_name
            session['name'] = new_name

        if new_password:
            if new_password != confirm:
                flash('Passwords do not match.', 'error')
                return render_template('profile.html', user=user)
            if len(new_password) < 6:
                flash('Password must be at least 6 characters.', 'error')
                return render_template('profile.html', user=user)
            user['password'] = new_password

        users_data[session['email']] = user
        save_json(USERS_FILE, users_data)
        flash('Profile updated successfully!', 'success')

    return render_template('profile.html', user=user)

@app.route('/booking_history')
def booking_history():
    if 'email' not in session:
        return redirect(url_for('login'))

    bookings_data = load_json(BOOKINGS_FILE)
    user_bookings = {k: v for k, v in bookings_data.items() if v['user'] == session['email']}
    return render_template('booking_history.html', bookings=user_bookings)

@app.route('/admin')
def admin_dashboard():
    if 'email' not in session or session.get('role') != 'admin':
        flash('Access denied. Admin only.', 'error')
        return redirect(url_for('main'))

    users_data = load_json(USERS_FILE)
    bookings_data = load_json(BOOKINGS_FILE)
    return render_template('admin.html', users=users_data, bookings=bookings_data)

@app.route('/admin/delete_user/<email>')
def delete_user(email):
    if 'email' not in session or session.get('role') != 'admin':
        flash('Access denied.', 'error')
        return redirect(url_for('main'))

    users_data = load_json(USERS_FILE)
    if email in users_data and email != session['email']:
        del users_data[email]
        save_json(USERS_FILE, users_data)
        flash(f'User {email} deleted.', 'success')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/manage_flights', methods=['GET', 'POST'])
def manage_flights():
    if 'email' not in session or session.get('role') != 'admin':
        flash('Access denied.', 'error')
        return redirect(url_for('main'))

    if request.method == 'POST':
        flight_id = request.form.get('flight_id')
        from_city = request.form.get('from')
        to_city = request.form.get('to')
        price = int(request.form.get('price', 0))

        if flight_id and from_city and to_city and price > 0:
            flights_data = load_json(FLIGHTS_FILE)
            flights_data[flight_id] = {'from': from_city, 'to': to_city, 'price': price}
            save_json(FLIGHTS_FILE, flights_data)
            flash(f'Flight {flight_id} added/updated.', 'success')

    flights_data = load_json(FLIGHTS_FILE)
    return render_template('manage_flights.html', flights=flights_data)

@app.route('/admin/delete_flight/<flight_id>')
def delete_flight(flight_id):
    if 'email' not in session or session.get('role') != 'admin':
        flash('Access denied.', 'error')
        return redirect(url_for('main'))

    flights_data = load_json(FLIGHTS_FILE)
    if flight_id in flights_data:
        del flights_data[flight_id]
        save_json(FLIGHTS_FILE, flights_data)
        flash(f'Flight {flight_id} deleted.', 'success')
    return redirect(url_for('manage_flights'))

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)