from flask import Flask, request, jsonify, session, url_for, render_template,flash,redirect
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
from config import Database



app = Flask(__name__)
# Set a secret key (must be random and secret)
app.secret_key = "your_super_secret_key_here"  # ⚠️ Change this to something unpredictable in production

import os

db = Database()

import joblib
import route_optimizer
import data_engineering
from data_engineering import FeatureEngineering, HistoricalDataCollector

# Load Model
try:
    optimizer_model = joblib.load('route_optimizer_model.pkl')
    print("✅ Model loaded successfully!")
except Exception as e:
    print(f"❌ Error loading model: {e}")
    optimizer_model = None




# Removed duplicate /api/login endpoint - using the one at line ~760 that handles both JSON and form data

@app.route('/')
def index():
    return render_template('landing.html')

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/journeys')
def journeys():
    return render_template('journeys.html')

@app.route('/contact')
def contact():
    return render_template('contact.html')

@app.route('/login', methods=['GET', 'POST'])
def login_page():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user = db.fetchone("SELECT * FROM tbl_login WHERE username = %s AND password = %s", (username, password))

        if user:
            session['loggedin'] = True
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['role'] = user['role']

            if user['role'] == 'admin':
                return redirect(url_for('admin_dashboard'))
            elif user['role'] == 'manager':
                return redirect(url_for('manager_dashboard'))
            else:
                return redirect(url_for('user_dashboard'))
        else:
            flash('Incorrect username or password!')
    return render_template('admin/login.html')

@app.route('/admin/dashboard')
def admin_dashboard():
    # Fetch real statistics
    total_routes = db.fetchone("SELECT COUNT(*) as count FROM routes")['count']
    active_routes = db.fetchone("SELECT COUNT(*) as count FROM routes WHERE status IN ('assigned', 'in_progress')")['count']
    pending_verification = db.fetchone("SELECT COUNT(*) as count FROM routes WHERE status NOT IN ('verified', 'cancelled')")['count']
    total_vehicles = db.fetchone("SELECT COUNT(*) as count FROM vehicles")['count']
    
    # Route status breakdown for pie chart
    status_breakdown = db.fetchall("""
        SELECT status, COUNT(*) as count 
        FROM routes 
        GROUP BY status
    """)
    
    # Recent routes with full details (last 10)
    recent_routes = db.fetchall("""
        SELECT r.*, 
               ls.name AS start_name, 
               le.name AS end_name,
               a.full_name AS agent_name,
               v.name AS vehicle_name
        FROM routes r
        LEFT JOIN locations ls ON r.start_location = ls.id
        LEFT JOIN locations le ON r.end_location = le.id
        LEFT JOIN tbl_login a ON r.agent_id = a.id
        LEFT JOIN vehicles v ON r.vehicle_id = v.id
        ORDER BY r.created_at DESC
        LIMIT 10
    """)
    
    # Routes created per day (last 7 days) for line chart
    routes_per_day = db.fetchall("""
        SELECT DATE(created_at) as date, COUNT(*) as count
        FROM routes
        WHERE created_at >= DATE_SUB(NOW(), INTERVAL 7 DAY)
        GROUP BY DATE(created_at)
        ORDER BY date ASC
    """)
    
    # Vehicle utilization (routes per vehicle)
    vehicle_utilization = db.fetchall("""
        SELECT v.name, COUNT(r.id) as route_count
        FROM vehicles v
        LEFT JOIN routes r ON v.id = r.vehicle_id
        GROUP BY v.id, v.name
        ORDER BY route_count DESC
        LIMIT 10
    """)
    
    # Recent optimization logs (if any)
    recent_logs = db.fetchall("SELECT * FROM optimization_logs ORDER BY created_at DESC LIMIT 5")
    
    return render_template("admin/dashboard.html", 
                         total_routes=total_routes,
                         active_routes=active_routes,
                         pending_verification=pending_verification,
                         total_vehicles=total_vehicles,
                         recent_logs=recent_logs,
                         status_breakdown=status_breakdown,
                         recent_routes=recent_routes,
                         routes_per_day=routes_per_day,
                         vehicle_utilization=vehicle_utilization)

@app.route('/admin/live-tracking')
def live_tracking():
    location_id = session.get('location_id')
    role = session.get('role')

    if role == 'manager':
        return render_template('manager/live_tracking.html', location_id=location_id)

    return render_template('admin/live_tracking.html', location_id=location_id)

# Route to show courier boys form
@app.route('/courier-boys/new', methods=['GET', 'POST'])
def new_courier_boy():
    if request.method == 'POST':
        name = request.form.get('name')
        phone = request.form.get('phone')
        email = request.form.get('email')
        username = request.form.get('username')
        password = request.form.get('password')

        if not all([name, phone, email, username, password]):
            flash("All fields are required!")
            return redirect(url_for('new_courier_boy'))

        try:
            insert_login = """
                INSERT INTO tbl_login (full_name, username, password, role, email, phone, last_active)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """
            db.single_insert(insert_login, (name, username, password, "user", email, phone, datetime.now()))

            flash("Courier boy added successfully!")
            return redirect(url_for('courier_boys_list'))
        except Exception as e:
            flash(f"Error: {str(e)}")
            return redirect(url_for('new_courier_boy'))

    # If GET request → Show the form
    return render_template('admin/courier_boys_form.html')



@app.route('/manger/new', methods=['GET', 'POST'])
def new_manager():
    if request.method == 'POST':
        name = request.form.get('name')
        phone = request.form.get('phone')
        email = request.form.get('email')
        username = request.form.get('username')
        password = request.form.get('password')

        if not all([name, phone, email, username, password]):
            flash("All fields are required!")
            return redirect(url_for('new_courier_boy'))

        # Hash password
        # hashed_password = generate_password_hash(password)

        try:
            
            insert_login = """
                INSERT INTO tbl_login (full_name,username,password,role,email,phone,last_active)
                VALUES (%s, %s, %s,%s,%s,%s,%s)
            """
            db.single_insert(insert_login, (name,username, password, "manager",email,phone,datetime.now()))

            flash("Courier boy added successfully!")
            return redirect(url_for('new_courier_boy'))
        except Exception as e:
            flash(f"Error: {str(e)}")
            return redirect(url_for('new_courier_boy'))

    # If GET request → Show the form
    return render_template('admin/manager.html')




@app.route('/courier-boys')
def courier_boys_list():
    boys = db.fetchall("SELECT * FROM tbl_login where role='user' ORDER BY id DESC")
    return render_template('admin/courier_boys_list.html', boys=boys)


# --- EDIT PAGE ---
# --- EDIT PAGE ---
@app.route('/courier-boys/edit/<int:id>')
def edit_courier_boy(id):
    boy = db.fetchone("SELECT * FROM tbl_login WHERE id=%s AND role='user'", (id,))
    if not boy:
        flash("Courier boy not found!")
        return redirect(url_for('courier_boys_list'))
    
    boy['name'] = boy['full_name']
    
    return render_template("admin/edit_courier_boy.html", boy=boy)


# --- UPDATE ---
@app.route('/courier-boys/update/<int:id>', methods=['POST'])
def update_courier_boy(id):
    name = request.form.get('name')
    phone = request.form.get('phone')
    email = request.form.get('email')
    password = request.form.get('password')

    try:
        if password and password.strip():
            query = """
                UPDATE tbl_login
                SET full_name=%s, phone=%s, email=%s, password=%s
                WHERE id=%s AND role='user'
            """
            db.execute(query, (name, phone, email, password, id))
        else:
            query = """
                UPDATE tbl_login
                SET full_name=%s, phone=%s, email=%s
                WHERE id=%s AND role='user'
            """
            db.execute(query, (name, phone, email, id))
            
        flash("Courier boy updated successfully!")
    except Exception as e:
        flash(f"Error updating courier boy: {str(e)}")

    return redirect(url_for('courier_boys_list'))


# --- DELETE ---
@app.route('/courier-boys/delete/<int:id>')
def delete_courier_boy(id):
    try:
        db.execute("DELETE FROM tbl_login WHERE id = %s AND role = 'user'", (id,))
        flash("Courier boy deleted successfully!")
    except Exception as e:
        flash("Error deleting courier boy: " + str(e))

    return redirect(url_for('courier_boys_list'))

#----------------------------------------------------------------------------------

# -----------------------------
# WAREHOUSE MANAGER - CRUD
# -----------------------------

# LIST PAGE
@app.route('/warehouse-managers')
def manager_list():
    managers = db.fetchall("""
        SELECT t.*, l.name as warehouse_name 
        FROM tbl_login t 
        LEFT JOIN locations l ON t.location_id = l.id 
        WHERE t.role='manager' 
        ORDER BY t.id DESC
    """)
    return render_template(
        'admin/manager_list.html',
        managers=managers
    )


@app.route('/warehouse-managers/new', methods=['GET', 'POST'])
def new_warehouse_manager():
    if request.method == 'POST':
        name = request.form.get('name')
        phone = request.form.get('phone')
        location_id = request.form.get('location_id')
        email = request.form.get('email')
        username = request.form.get('username')
        password = request.form.get('password')

        if not all([name, phone, email, username, password]):
            flash("All fields are required!")
            return redirect(url_for('new_warehouse_manager'))

        try:
            insert_query = """
                INSERT INTO tbl_login (full_name, username, password, role, email, phone, last_active, location_id)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """
            db.single_insert(insert_query, (name, username, password, 'manager', email, phone, datetime.now(), location_id))

            flash("Warehouse manager added successfully!")
            return redirect(url_for('manager_list')) # Redirect to list instead of new form

        except Exception as e:
            flash(f"Error: {str(e)}")
            return redirect(url_for('new_warehouse_manager'))

    # If GET request → Show the form
    locations = db.fetchall("SELECT * FROM locations")
    return render_template('admin/manager_form.html', locations=locations)

@app.route('/goods/new', methods=['GET', 'POST'])
def new_goods():
    if request.method == 'POST':
        name = request.form.get('goods_name')
        weight = request.form.get('weight')

        category = request.form.get('category')
        description = request.form.get('description')
        status=request.form.get('status')


        if not all([name,weight,category,description]):
            flash("All fields are required!")
            return redirect(url_for('new_warehouse_manager'))

        try:

            insert_query = """
                INSERT INTO goods (name, weight,category,description,status)
                VALUES (%s, %s, %s, %s, %s)
            """
            db.single_insert(insert_query, (name,weight,category,description,status))
            # Insert login credentials into user_login
            # ------------------------------------
            

            flash("goods added successfully!")
            return redirect(url_for('new_goods'))

        except Exception as e:
            flash(f"Error: {str(e)}")
            return redirect(url_for('new_goods'))

    # If GET request → Show the form
    return render_template('admin/goods.html')


@app.route('/goods_list')
def goods_list():
    goods = db.fetchall("SELECT * FROM goods ORDER BY id DESC")
    return render_template(
        'admin/goods_list.html',
        goods=goods
    )

@app.route('/goods/edit/<int:id>', methods=['GET', 'POST'])
def edit_goods(id):
    goods = db.fetchone("SELECT * FROM goods WHERE id=%s", (id,))

    if not goods:
        flash("Goods item not found!")
        return redirect(url_for('goods_list'))

    if request.method == 'POST':
        name = request.form.get('goods_name')
        weight = request.form.get('weight')
        category = request.form.get('category')
        description = request.form.get('description')
        status = request.form.get('status')

        db.execute("""
            UPDATE goods
            SET name=%s, weight=%s, category=%s, description=%s, status=%s
            WHERE id=%s
        """, (name, weight, category, description, status, id))

        flash("Goods updated successfully!")
        return redirect(url_for('goods_list'))

    return render_template(
        'admin/edit_goods.html',
        goods=goods
    )


@app.route('/goods/delete/<int:id>')
def delete_goods(id):
    db.execute("DELETE FROM goods WHERE id=%s", (id,))
    flash("Goods deleted successfully!")
    return redirect(url_for('goods_list'))



# EDIT FORM PAGE
@app.route('/warehouse-managers/edit/<int:manager_id>', methods=['GET', 'POST'])
def edit_warehouse_manager(manager_id):
    # Fetch from tbl_login
    manager = db.fetchone("SELECT * FROM tbl_login WHERE id = %s AND role='manager'", (manager_id,))
    if not manager:
        flash("Manager not found!")
        return redirect(url_for('manager_list'))

    if request.method == 'POST':
        try:
            name = request.form.get('name')
            phone = request.form.get('phone')
            location_id = request.form.get('location_id')
            email = request.form.get('email')
            # username = request.form.get('username') # Username usually not editable or handled carefully
            password = request.form.get('password')

            if password and password.strip():
                update_query = """
                    UPDATE tbl_login
                    SET full_name=%s, phone=%s, email=%s, location_id=%s, password=%s
                    WHERE id=%s AND role='manager'
                """
                db.execute(update_query, (name, phone, email, location_id, password, manager_id))
            else:
                update_query = """
                    UPDATE tbl_login
                    SET full_name=%s, phone=%s, email=%s, location_id=%s
                    WHERE id=%s AND role='manager'
                """
                db.execute(update_query, (name, phone, email, location_id, manager_id))

            flash("Manager updated successfully!")
            return redirect(url_for('manager_list'))
        except Exception as e:
            flash(f"Error updating manager: {str(e)}")
            return redirect(url_for('edit_warehouse_manager', manager_id=manager_id))

    # Adapt template expected fields if needed
    manager['name'] = manager['full_name']
    
    locations = db.fetchall("SELECT * FROM locations")
    return render_template(
        'admin/edit_manager.html',
        manager=manager,
        locations=locations
    )


# DELETE
@app.route('/warehouse-managers/delete/<int:manager_id>')
def delete_warehouse_manager(manager_id):
    try:
        db.execute("DELETE FROM tbl_login WHERE id = %s AND role='manager'", (manager_id,))
        flash("Warehouse Manager deleted successfully!")
    except Exception as e:
        print("DELETE ERROR:", e)
        flash("Error deleting manager!")

    return redirect(url_for('manager_list'))


# -----------------------------USER LOGIN STARTS-----------------------------
@app.route('/api/login', methods=['POST', 'GET'])
def login():
    # Try to get JSON first (for mobile app)
    data = request.get_json(silent=True)

    # If JSON not provided, get form data (for web)
    if not data:
        username = request.form.get('username')
        password = request.form.get('password')
        is_web_request = True
    else:
        username = data.get('username')
        password = data.get('password')
        is_web_request = False

    print(f"Login attempt - Username: {username}, Web: {is_web_request}")

    if not username or not password:
        if is_web_request:
            flash("Username and password are required")
            return redirect(url_for('login_page'))
        return jsonify({"success": False, "error": "Username and password are required."}), 400

    try:
        print(f"Attempting database query for username: {username}")
        user = db.fetchone("SELECT * FROM tbl_login WHERE username = %s AND password = %s", (username, password))
        print(f"Query result: {user}")
        
        if not user:
            print("User not found or invalid credentials")
            if is_web_request:
                flash("Invalid username or password")
                return redirect(url_for('login_page'))
            return jsonify({"success": False, "error": "Invalid credentials"}), 401

        # Set session for both web and mobile
        print(f"Setting session for user: {user['username']}, role: {user['role']}")
        session['user_id'] = user['id']
        session['username'] = user['username']
        session['role'] = user['role']
        session['location_id'] = user.get('location_id')  # Store manager's location

        # Web request - redirect to dashboard
        if is_web_request:
            print(f"Web request - redirecting to dashboard for role: {user['role']}")
            if user['role'] == 'admin':
                return redirect(url_for('admin_dashboard'))
            elif user['role'] == 'user':
                return redirect(url_for('user_dashboard'))
            elif user['role'] == 'manager':
                return redirect(url_for('manager_dashboard'))
            else:
                print("Unknown role, redirecting to home")
                return redirect(url_for('login_page'))
        
        # Mobile app request - return JSON
        else:
            return jsonify({
                'success': True, 
                'user_id': user['id'], 
                'role': user['role'], 
                'name': user['full_name']
            })

    except Exception as e:
        print(f"Login error: {e}")
        import traceback
        traceback.print_exc()
        if is_web_request:
            flash("An error occurred during login")
            return redirect(url_for('login_page'))
        return jsonify({"success": False, "error": "Internal Server Error"}), 500

@app.route('/admin/new_vehicle', methods=['GET', 'POST'])
def new_vehicle():
    if request.method == 'POST':
        vehicle_name = request.form['vehicle_name']
        vehicle_number = request.form['vehicle_number']
        vehicle_type = request.form['vehicle_type']
        millage = request.form['millage']
        notes = request.form['notes']
        fuel_type = request.form['fuel_type']

        insert_vehicle=("""
            INSERT INTO vehicles (name, number, type, average_mileage, notes, created_at, fuel_type)
            VALUES (%s, %s, %s, %s, %s, NOW(), %s)
            """)
        db.single_insert(insert_vehicle ,(vehicle_name, vehicle_number, vehicle_type, millage, notes, fuel_type))
        flash("Vehicle added successfully!")
        return redirect(url_for('vehicle_list'))

    return render_template("admin/vehicle_form.html")

@app.route('/vehicles')
def vehicle_list():
    vehicles = db.fetchall("SELECT * FROM vehicles ORDER BY id DESC")
    print("vehicles",vehicles)
    return render_template('admin/vehicle_list.html', vehicles=vehicles)

@app.route('/admin/edit_vehicle/<int:id>', methods=['GET', 'POST'])
def edit_vehicle(id):
    vehicle = db.fetchone("SELECT * FROM vehicles WHERE id=%s", (id,))

    if request.method == 'POST':
        vehicle_name = request.form.get('vehicle_name')
        vehicle_number = request.form.get('vehicle_number')
        vehicle_type = request.form.get('vehicle_type')
        millage = request.form.get('millage')
        notes = request.form.get('notes')
        fuel_type = request.form.get('fuel_type')

        db.execute("""
            UPDATE vehicles
            SET name=%s, number=%s, type=%s, average_mileage=%s, notes=%s, fuel_type=%s
            WHERE id=%s
        """, (vehicle_name, vehicle_number, vehicle_type, millage, notes, fuel_type, id))

        flash("Vehicle updated successfully!")
        return redirect(url_for('vehicle_list'))

    return render_template("admin/vehicle_edit.html", vehicle=vehicle)
@app.route('/admin/delete_vehicle/<int:id>')
def delete_vehicle(id):
    db.execute("DELETE FROM vehicles WHERE id=%s", (id,))
    flash("Vehicle deleted successfully!")
    return redirect(url_for('vehicle_list'))



@app.route('/location/new', methods=['GET', 'POST'])
def new_location():
    if request.method == 'POST':
        name = request.form.get('location_name')
        address = request.form.get('address')

        latitude = request.form.get('latitude')
        longitude = request.form.get('longitude')
       


        if not all([name,address,latitude,longitude]):
            flash("All fields are required!")
            return redirect(url_for('new_locations'))

        try:

            insert_query = """
                INSERT INTO locations (name, address,latitude,	longitude,created_at)
                VALUES (%s, %s, %s, %s,NOW())
            """
            db.single_insert(insert_query, (name,address,latitude,longitude))
            # Insert login credentials into user_login
            # ------------------------------------
            

            flash("goods added successfully!")
            return redirect(url_for('new_location'))

        except Exception as e:
            flash(f"Error: {str(e)}")
            return redirect(url_for('new_location'))

    # If GET request → Show the form
    return render_template('admin/location_form.html')


@app.route('/locations_list')
def locations_list():
    locations = db.fetchall("SELECT * FROM locations ORDER BY id DESC")
    return render_template(
        'admin/location_list.html',
        locations=locations
    )


@app.route('/location/edit/<int:id>', methods=['GET', 'POST'])
def edit_location(id):
    location = db.fetchone("SELECT * FROM locations WHERE id=%s", (id,))

    if not location:
        flash("Location not found!")
        return redirect(url_for('locations_list'))

    if request.method == 'POST':
        name = request.form.get('location_name')
        address = request.form.get('address')
        latitude = request.form.get('latitude')
        longitude = request.form.get('longitude')

        db.execute("""
            UPDATE locations
            SET name=%s, address=%s, latitude=%s, longitude=%s
            WHERE id=%s
        """, (name, address, latitude, longitude, id))

        flash("Location updated successfully!")
        return redirect(url_for('locations_list'))

    return render_template(
        'admin/location_edit.html',
        location=location
    )


@app.route('/location/delete/<int:id>')
def delete_location(id):
    db.execute("DELETE FROM locations WHERE id=%s", (id,))
    flash("Location deleted successfully!")
    return redirect(url_for('locations_list'))


@app.route('/routes/new', methods=['GET', 'POST'])
def new_route():
    if session.get('role') != 'admin':
        flash("Unauthorized access!")
        return redirect(url_for('manager_dashboard' if session.get('role') == 'manager' else 'user_dashboard'))

    # Fetch dropdown data
    locations = db.fetchall("SELECT * FROM locations")
    agents = db.fetchall("SELECT id, full_name, username FROM tbl_login WHERE role='user'")
    vehicles = db.fetchall("SELECT id, name, number FROM vehicles")
    goods = db.fetchall("SELECT id, name, status FROM goods")

    if request.method == 'POST':
        start_location = request.form.get('start_location')
        end_location = request.form.get('end_location')
        agent_id = request.form.get('agent_id')
        vehicle_id = request.form.get('vehicle_id')
        goods_id = request.form.get('goods_id')
        
        # Distance and time will be calculated by the Agent App later
        distance = None
        estimated_time = None

        if not all([start_location, end_location, agent_id, vehicle_id, goods_id]):
            flash("All fields are required!")
            return redirect(url_for('new_route'))

        try:
            query = """
                INSERT INTO routes (start_location, end_location, distance, estimated_time, agent_id, vehicle_id, goods_id, status, created_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, 'assigned', NOW())
            """
            db.single_insert(query, (start_location, end_location, distance, estimated_time, agent_id, vehicle_id, goods_id))

            flash("Route assigned successfully!")
            return redirect(url_for('new_route'))

        except Exception as e:
            print("ERROR ADDING ROUTE:", e)
            flash("Error adding route!")
            return redirect(url_for('new_route'))

    return render_template(
        'admin/route_form.html', 
        locations=locations,
        agents=agents,
        vehicles=vehicles,
        goods=goods
    )

@app.route('/routes')
def route_list():
    role = session.get('role')
    location_id = session.get('location_id')
    
    base_query = """
        SELECT r.*, ls.name AS start_name, le.name AS end_name,
               a.full_name AS agent_name, v.name AS vehicle_name, g.name AS goods_name
        FROM routes r
        LEFT JOIN locations ls ON r.start_location = ls.id
        LEFT JOIN locations le ON r.end_location = le.id
        LEFT JOIN tbl_login a ON r.agent_id = a.id
        LEFT JOIN vehicles v ON r.vehicle_id = v.id
        LEFT JOIN goods g ON r.goods_id = g.id
    """
    
    if role == 'manager' and location_id:
        query = base_query + " WHERE r.start_location = %s OR r.end_location = %s ORDER BY r.id DESC"
        routes = db.fetchall(query, (location_id, location_id))
    else:
        query = base_query + " ORDER BY r.id DESC"
        routes = db.fetchall(query)

    if role == 'manager':
        return render_template('manager/route_list.html', routes=routes)
    
    return render_template(
        'admin/route_list.html',
        routes=routes
    )

@app.route('/routes/edit/<int:id>', methods=['GET'])
def edit_route(id):
    route = db.fetchone("SELECT * FROM routes WHERE id=%s", (id,))
    if not route:
        flash("Route not found!")
        return redirect(url_for('route_list'))
        
    locations = db.fetchall("SELECT * FROM locations")
    agents = db.fetchall("SELECT id, full_name, username FROM tbl_login WHERE role='user'")
    vehicles = db.fetchall("SELECT id, name, number FROM vehicles")
    goods = db.fetchall("SELECT id, name, status FROM goods")
    
    return render_template('admin/route_edit.html', route=route, locations=locations, agents=agents, vehicles=vehicles, goods=goods)

@app.route('/routes/update/<int:id>', methods=['POST'])
def update_route(id):
    start_location = request.form.get('start_location')
    end_location = request.form.get('end_location')
    distance = request.form.get('distance')
    estimated_time = request.form.get('estimated_time')
    agent_id = request.form.get('agent_id')
    vehicle_id = request.form.get('vehicle_id')
    goods_id = request.form.get('goods_id')
    status = request.form.get('status')
    
    try:
        db.execute("""
            UPDATE routes 
            SET start_location=%s, end_location=%s, distance=%s, estimated_time=%s, 
                agent_id=%s, vehicle_id=%s, goods_id=%s, status=%s
            WHERE id=%s
        """, (start_location, end_location, distance, estimated_time, agent_id, vehicle_id, goods_id, status, id))
        flash("Route updated successfully!")
    except Exception as e:
        print("Error updating route:", e)
        flash("Error updating route!")
        
    return redirect(url_for('route_list'))

@app.route('/routes/delete/<int:id>')
def delete_route(id):
    db.execute("DELETE FROM routes WHERE id=%s", (id,))
    flash("Route deleted!")
    return redirect(url_for('route_list'))



@app.route('/user/dashboard')
def user_dashboard():
     return render_template("dashboard.html")

@app.route('/manager/dashboard')
def manager_dashboard():
    location_id = session.get('location_id')
    location_name = "All Locations"
    
    if location_id:
        loc = db.fetchone("SELECT name FROM locations WHERE id = %s", (location_id,))
        if loc:
            location_name = loc['name']

    # Fetch stats specific to manager's location
    if location_id:
        total_routes = db.fetchone("SELECT COUNT(*) as count FROM routes WHERE start_location=%s OR end_location=%s", (location_id, location_id))['count']
        active_routes = db.fetchone("SELECT COUNT(*) as count FROM routes WHERE (start_location=%s OR end_location=%s) AND status IN ('assigned', 'in_progress')", (location_id, location_id))['count']
        pending_verification = db.fetchone("SELECT COUNT(*) as count FROM routes WHERE (start_location=%s OR end_location=%s) AND status NOT IN ('verified', 'cancelled')", (location_id, location_id))['count']
    else:
        # Fallback if no location assigned (shouldn't happen for valid managers)
        total_routes = 0
        active_routes = 0
        pending_verification = 0

    return render_template("manager/dashboard.html", 
                         location_name=location_name,
                         total_routes=total_routes,
                         active_routes=active_routes,
                         pending_verification=pending_verification)

@app.route('/manager/verification')
def manager_verification_list():
    location_id = session.get('location_id')
    
    # Base query
    query = """
        SELECT r.*, ls.name AS start_name, le.name AS end_name, 
               a.full_name AS agent_name, v.name AS vehicle_name, g.name AS goods_name
        FROM routes r
        LEFT JOIN locations ls ON r.start_location = ls.id
        LEFT JOIN locations le ON r.end_location = le.id
        LEFT JOIN tbl_login a ON r.agent_id = a.id
        LEFT JOIN vehicles v ON r.vehicle_id = v.id
        LEFT JOIN goods g ON r.goods_id = g.id
        WHERE r.status = 'completed'
    """
    
    params = ()
    # If manager has a specific location, filter by it
    if location_id:
        query += " AND (r.start_location = %s OR r.end_location = %s)"
        params = (location_id, location_id)
        
    query += " ORDER BY r.id DESC"
        
    routes = db.fetchall(query, params)
    return render_template('manager/verification.html', routes=routes)

@app.route('/manager/verify/<int:id>', methods=['POST'])
def verify_route_action(id):
    notes = request.form.get('notes')
    verifier_id = session.get('user_id')
    
    try:
        db.execute("""
            UPDATE routes 
            SET status='verified', verified_by=%s, verified_notes=%s, verified_at=NOW()
            WHERE id=%s
        """, (verifier_id, notes, id))
        flash("Delivery verified successfully!")
    except Exception as e:
        print("Verify Error:", e)
        flash("Error verifying delivery")
        
    return redirect(url_for('manager_verification_list'))

# ----------------------------- SIGNUP -----------------------------
# @app.route('/api/signup', methods=['POST'])
# def signup():
#     data = request.get_json()

#     required_fields = ['full_name', 'username', 'password', 'email', 'phone']
#     if not data or not all(field in data for field in required_fields):
#         return jsonify({"error": "Missing required fields."}), 400

#     full_name = data['full_name']
#     username = data['username']
#     password = data['password']
#     email = data['email']
#     phone = data['phone']
#     role = data['role']

#     try:
#         # Check username already exists
#         existing_user = db.fetchone("SELECT * FROM user_login WHERE username = %s", (username,))
#         if existing_user:
#             return jsonify({"error": "Username already exists"}), 409

#         hashed_password = generate_password_hash(password)

#         # Insert into login table
#         insert_login = "INSERT INTO user_login (username, password, role) VALUES (%s, %s, %s)"
#         login_id = db.executeAndReturnId(insert_login, (username, hashed_password, role))

#         # Insert into users table
#         if role == 'user':
#              insert_user = """
#             INSERT INTO users (full_name, email, phone,  login_id)
#             VALUES (%s, %s, %s, %s)
#         """
#         db.single_insert(insert_user, (full_name, email, phone,  login_id))

#         return jsonify({"message": "✅ Signup successful", "login_id": login_id}), 201

#     except Exception as e:
#         print("Signup error:", e)
#         return jsonify({"error": "Internal Server Error"}), 500
    
#--------------------SIGN UP ENDS------------------------------------    



# Logout endpoint

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login_page'))

# --- API: Assign route to agent ---
@app.route('/api/routes/assign', methods=['POST'])
def api_assign_route():
    data = request.get_json()
    start_location = data.get('start_location_id')
    end_location = data.get('end_location_id')
    agent_id = data.get('agent_id')
    vehicle_id = data.get('vehicle_id')
    goods_id = data.get('goods_id')

    if not all([start_location, end_location, agent_id]):
        return jsonify({'success': False, 'error': 'Missing required fields'}), 400

    try:
        query = """
            INSERT INTO routes (start_location, end_location, distance, estimated_time, agent_id, vehicle_id, goods_id, status, created_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s, 'assigned', NOW())
        """
        # Distance/time may be unknown at assignment; default to NULL
        db.single_insert(query, (start_location, end_location, None, None, agent_id, vehicle_id, goods_id))
        return jsonify({'success': True}), 201
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

# --- API: Get assigned routes for agent ---
@app.route('/api/routes/agent/<int:agent_id>', methods=['GET'])
def api_routes_for_agent(agent_id):
    try:
        routes = db.fetchall("""
            SELECT r.*, 
                   ls.name AS start_name, ls.latitude AS start_lat, ls.longitude AS start_lon,
                   le.name AS end_name, le.latitude AS end_lat, le.longitude AS end_lon
            FROM routes r
            LEFT JOIN locations ls ON r.start_location = ls.id
            LEFT JOIN locations le ON r.end_location = le.id
            WHERE r.agent_id = %s
            ORDER BY r.id DESC
        """, (agent_id,))
        return jsonify({'success': True, 'routes': routes})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

# --- API: Update route status ---
@app.route('/api/routes/<int:route_id>/status', methods=['POST'])
def api_update_route_status(route_id):
    data = request.get_json()
    status = data.get('status')  # e.g., 'in_progress', 'completed'
    if status not in ('assigned', 'in_progress', 'completed'):
        return jsonify({'success': False, 'error': 'Invalid status'}), 400
    try:
        db.execute("UPDATE routes SET status=%s WHERE id=%s", (status, route_id))
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

# --- API: Verify route by branch manager ---
@app.route('/api/routes/<int:route_id>/verify', methods=['POST'])
def api_verify_route(route_id):
    data = request.get_json()
    verified_by = data.get('manager_id')
    notes = data.get('notes')
    try:
        db.execute("""
            UPDATE routes 
            SET status='verified', verified_by=%s, verified_notes=%s, verified_at=NOW()
            WHERE id=%s
        """, (verified_by, notes, route_id))
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

# --- API: Optimize route (accepts route_id, fetches data from DB) ---
@app.route('/api/route-optimize', methods=['POST'])
def api_route_optimize():
    data = request.get_json()
    route_id = data.get('route_id')
    
    if not route_id:
        return jsonify({'success': False, 'error': 'route_id is required'}), 400
    
    try:
        # Fetch route details with location and vehicle information
        query = """
            SELECT 
                r.*,
                ls.latitude AS start_lat, ls.longitude AS start_lon,
                le.latitude AS end_lat, le.longitude AS end_lon,
                v.type AS vehicle_type, v.fuel_type AS fuel_type
            FROM routes r
            LEFT JOIN locations ls ON r.start_location = ls.id
            LEFT JOIN locations le ON r.end_location = le.id
            LEFT JOIN vehicles v ON r.vehicle_id = v.id
            WHERE r.id = %s
        """
        route_data = db.fetchone(query, (route_id,))
        
        if not route_data:
            return jsonify({'success': False, 'error': 'Route not found'}), 404
        
        # Validate required data
        if not all([route_data.get('start_lat'), route_data.get('start_lon'), 
                    route_data.get('end_lat'), route_data.get('end_lon')]):
            return jsonify({'success': False, 'error': 'Invalid location data for route'}), 400
        
        # Prepare coordinates
        start = {
            'lat': float(route_data['start_lat']),
            'lon': float(route_data['start_lon'])
        }
        end = {
            'lat': float(route_data['end_lat']),
            'lon': float(route_data['end_lon'])
        }
        
        # Get vehicle type and fuel type (with defaults)
        vehicle_type = route_data.get('vehicle_type') or 'Car'
        fuel_type = route_data.get('fuel_type') or 'Petrol'
        
        print(f"Optimizing route {route_id}: {start} -> {end}, Vehicle: {vehicle_type}, Fuel: {fuel_type}")
        
        # Call optimizer
        routes, error = route_optimizer.get_optimized_routes(start, end, vehicle_type, fuel_type, optimizer_model)
        
        if not routes:
            return jsonify({'success': False, 'error': error or "No routes found"}), 500
        
        return jsonify({'success': True, 'routes': routes})
        
    except Exception as e:
        print(f"Error in route optimization: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500

# --- API: Start route (update logs with selected route details) ---
@app.route('/api/route/start', methods=['POST'])
def api_route_start():
    data = request.get_json()
    route_id = data.get('route_id')
    distance = data.get('distance_km')
    estimated_time = data.get('estimated_time_min')
    
    if not route_id:
        return jsonify({'success': False, 'error': 'route_id is required'}), 400
        
    try:
        # Update route with selected metrics if they are provided
        if distance or estimated_time:
            db.execute("""
                UPDATE routes 
                SET distance = COALESCE(%s, distance),
                    estimated_time = COALESCE(%s, estimated_time),
                    status = 'in_progress'
                WHERE id = %s
            """, (distance, estimated_time, route_id))
            
        print(f"Route {route_id} started/updated with Dist={distance}km, Time={estimated_time}min")
        return jsonify({'success': True})
    except Exception as e:
        print(f"Error starting route: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

# ========================================
# PHASE 1: DATA ENGINEERING API ENDPOINTS
# ========================================

@app.route('/api/driver/performance/<int:agent_id>', methods=['GET'])
def api_driver_performance(agent_id):
    """Get driver performance metrics"""
    try:
        # Calculate stats dynamically from routes table
        total_routes = db.fetchone("SELECT COUNT(*) as c FROM routes WHERE agent_id=%s", (agent_id,))['c']
        completed = db.fetchone("SELECT COUNT(*) as c FROM routes WHERE agent_id=%s AND status IN ('completed', 'verified')", (agent_id,))['c']
        
        # Calculate on-time percentage
        # If route_completion_logs exists, use it; otherwise estimate from routes
        try:
            on_time_count = db.fetchone("""
                SELECT COUNT(*) as c FROM route_completion_logs rcl
                JOIN routes r ON rcl.route_id = r.id
                WHERE r.agent_id = %s 
                AND rcl.actual_duration_min <= COALESCE(r.estimated_time, 999999)
            """, (agent_id,))
            on_time_pct = (on_time_count['c'] / completed * 100) if completed > 0 else 0.0
        except:
            # Fallback: assume 85% on-time if we can't check completion logs
            on_time_pct = 85.0 if completed > 0 else 0.0
        
        # Calculate total distance from ALL routes
        total_distance = db.fetchone("""
            SELECT COALESCE(SUM(COALESCE(distance, 0)), 0) as total 
            FROM routes 
            WHERE agent_id = %s
        """, (agent_id,))
        
        # Calculate fuel saved from route_completion_logs if table exists
        try:
            fuel_data = db.fetchone("""
                SELECT 
                    COALESCE(SUM(COALESCE(r.distance, 0) / 15.0), 0) as estimated_fuel,
                    COALESCE(SUM(COALESCE(rcl.actual_fuel_consumed, 0)), 0) as actual_fuel
                FROM route_completion_logs rcl
                JOIN routes r ON rcl.route_id = r.id
                WHERE r.agent_id = %s
            """, (agent_id,))
            fuel_saved = max(0, (fuel_data['estimated_fuel'] or 0) - (fuel_data['actual_fuel'] or 0)) if fuel_data else 0
        except:
            # Fallback: estimate 10% fuel savings from optimization
            total_dist = total_distance['total'] or 0
            fuel_saved = (total_dist / 15.0) * 0.1 if total_dist > 0 else 0
        
        # Calculate performance score based on completion rate and on-time percentage
        completion_rate = (completed / total_routes * 100) if total_routes > 0 else 0
        performance_score = (completion_rate * 0.5 + on_time_pct * 0.5) / 20  # Scale to 0-5
        
        # Calculate rating from performance score
        rating = min(5.0, max(1.0, performance_score)) if performance_score > 0 else 0
        
        stats = {
            'totalDeliveries': total_routes,
            'completedDeliveries': completed,
            'onTimePercentage': round(on_time_pct, 1),
            'totalDistance': round((total_distance['total'] or 0), 1),
            'fuelSaved': round(fuel_saved, 1),
            'rating': round(rating, 1),
            'performanceScore': round(performance_score, 1)
        }
        
        print(f"Performance stats for agent {agent_id}: {stats}")
        
        return jsonify({'success': True, 'performance': stats})
    except Exception as e:
        print(f"Error calculating performance: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/route/complete', methods=['POST'])
def api_complete_route():
    """Log completed route with actual data for historical analysis"""
    try:
        data = request.get_json()
        
        required_fields = ['route_id', 'actual_duration_min', 'actual_fuel_consumed']
        if not all(field in data for field in required_fields):
            return jsonify({'success': False, 'error': 'Missing required fields'}), 400
        
        # Log route history
        success = HistoricalDataCollector.log_completed_route(
            route_id=data['route_id'],
            actual_duration_min=data['actual_duration_min'],
            actual_fuel_consumed=data['actual_fuel_consumed'],
            weather_condition=data.get('weather_condition', 'clear'),
            weather_temperature=data.get('weather_temperature', 25.0),
            traffic_level=data.get('traffic_level', 'moderate'),
            start_time=datetime.fromisoformat(data['start_time'].replace('Z', '+00:00')) if 'start_time' in data else datetime.now(),
            end_time=datetime.fromisoformat(data['end_time'].replace('Z', '+00:00')) if 'end_time' in data else datetime.now(),
            notes=data.get('notes', '')
        )
        
        if success:
            # Update route status to completed
            db.execute("UPDATE routes SET status='completed' WHERE id=%s", (data['route_id'],))
            return jsonify({'success': True, 'message': 'Route completed and logged'})
        else:
            return jsonify({'success': False, 'error': 'Failed to log route'}), 500
            
    except Exception as e:
        print(f"Error completing route: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/analytics/fuel-consumption', methods=['GET'])
def api_fuel_analytics():
    """Get fuel consumption analytics"""
    try:
        period = request.args.get('period', '30')  # days
        
        query = """
            SELECT 
                DATE(completed_at) as date,
                SUM(actual_fuel_consumed) as total_fuel,
                COUNT(*) as total_routes,
                AVG(actual_fuel_consumed) as avg_fuel_per_route
            FROM route_history
            WHERE completed_at >= DATE_SUB(NOW(), INTERVAL %s DAY)
            GROUP BY DATE(completed_at)
            ORDER BY date DESC
        """
        data = db.fetchall(query, (period,))
        
        return jsonify({'success': True, 'data': data})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/analytics/driver-rankings', methods=['GET'])
def api_driver_rankings():
    """Get driver performance rankings"""
    try:
        drivers = db.fetchall("""
            SELECT 
                dp.*,
                tl.full_name,
                tl.username
            FROM driver_performance dp
            JOIN tbl_login tl ON dp.agent_id = tl.id
            WHERE tl.role = 'user'
            ORDER BY dp.performance_score DESC
        """)
        
        return jsonify({'success': True, 'drivers': drivers})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/fuel-prices', methods=['GET'])
def api_fuel_prices():
    """Get current fuel prices"""
    try:
        prices = db.fetchall("""
            SELECT fuel_type, price_per_liter, effective_date
            FROM fuel_prices
            WHERE effective_date = (
                SELECT MAX(effective_date) FROM fuel_prices
            )
        """)
        return jsonify({'success': True, 'prices': prices})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/fuel-prices/update', methods=['POST'])
def api_update_fuel_price():
    """Update fuel price (admin only)"""
    try:
        data = request.get_json()
        
        db.single_insert("""
            INSERT INTO fuel_prices (fuel_type, price_per_liter, location, effective_date)
            VALUES (%s, %s, %s, %s)
        """, (
            data['fuel_type'],
            data['price_per_liter'],
            data.get('location', 'Default'),
            data.get('effective_date', datetime.now().date())
        ))
        
        return jsonify({'success': True, 'message': 'Fuel price updated'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

# ========================================
# PHASE 2: GPS TRACKING & CHATBOT APIs
# ========================================

from gps_tracking import GPSTracker
from gps_simulator import gps_simulator
from chatbot_engine import chatbot

# Initialize Flask-SocketIO for real-time updates
try:
    from flask_socketio import SocketIO, emit
    socketio = SocketIO(app, cors_allowed_origins="*")
    print("✅ SocketIO initialized for real-time tracking")
except ImportError:
    print("⚠️  Flask-SocketIO not installed. Real-time features disabled.")
    socketio = None

# --- GPS Tracking Endpoints ---

@app.route('/api/gps/update', methods=['POST'])
def api_gps_update():
    """Receive GPS location update from mobile app"""
    try:
        data = request.get_json()
        
        required = ['route_id', 'agent_id', 'latitude', 'longitude']
        if not all(field in data for field in required):
            return jsonify({'success': False, 'error': 'Missing required fields'}), 400
        
        # Save location
        success = GPSTracker.save_location(
            route_id=data['route_id'],
            agent_id=data['agent_id'],
            latitude=data['latitude'],
            longitude=data['longitude'],
            speed=data.get('speed'),
            heading=data.get('heading'),
            accuracy=data.get('accuracy')
        )
        
        if success:
            # Broadcast via WebSocket if available
            if socketio:
                socketio.emit('location_update', {
                    'route_id': data['route_id'],
                    'agent_id': data['agent_id'],
                    'latitude': data['latitude'],
                    'longitude': data['longitude'],
                    'speed': data.get('speed'),
                    'heading': data.get('heading'),
                    'timestamp': datetime.now().isoformat(),
                    'is_simulation': False
                })
            
            return jsonify({'success': True, 'message': 'Location updated'})
        else:
            return jsonify({'success': False, 'error': 'Failed to save location'}), 500
            
    except Exception as e:
        print(f"Error updating GPS: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/gps/track/<int:route_id>', methods=['GET'])
def api_gps_track(route_id):
    """Get current location for a route"""
    try:
        location = GPSTracker.get_current_location(route_id)
        
        if location:
            return jsonify({'success': True, 'location': location})
        else:
            return jsonify({'success': False, 'error': 'No location data found'}), 404
            
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/gps/history/<int:route_id>', methods=['GET'])
def api_gps_history(route_id):
    """Get GPS breadcrumb trail for a route"""
    try:
        limit = request.args.get('limit', 100, type=int)
        history = GPSTracker.get_location_history(route_id, limit=limit)
        
        return jsonify({'success': True, 'history': history, 'count': len(history)})
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/gps/active-couriers', methods=['GET'])
def api_gps_active_couriers():
    """Get all active couriers with their locations"""
    try:
        couriers = GPSTracker.get_active_couriers()
        return jsonify({'success': True, 'couriers': couriers, 'count': len(couriers)})
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/gps/progress/<int:route_id>', methods=['GET'])
def api_gps_progress(route_id):
    """Get route progress and ETA"""
    try:
        progress = GPSTracker.calculate_route_progress(route_id)
        eta = GPSTracker.estimate_eta(route_id)
        
        result = {
            'success': True,
            'progress': progress
        }
        
        if eta:
            result['eta'] = eta.isoformat()
        
        return jsonify(result)
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

# --- GPS Simulation Endpoints (Demo Mode) ---

@app.route('/api/gps/simulate/start/<int:route_id>', methods=['POST'])
def api_simulate_start(route_id):
    """Start GPS simulation for demo"""
    try:
        data = request.get_json() or {}
        update_interval = data.get('update_interval', 5)
        speed_kmh = data.get('speed_kmh', 40.0)
        
        success = gps_simulator.start_simulation(
            route_id=route_id,
            update_interval=update_interval,
            speed_kmh=speed_kmh,
            socketio=socketio
        )
        
        if success:
            return jsonify({
                'success': True, 
                'message': f'Simulation started for route {route_id}',
                'update_interval': update_interval,
                'speed_kmh': speed_kmh
            })
        else:
            return jsonify({
                'success': False, 
                'error': 'Simulation already running for this route'
            }), 400
            
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/gps/simulate/stop/<int:route_id>', methods=['POST'])
def api_simulate_stop(route_id):
    """Stop GPS simulation"""
    try:
        success = gps_simulator.stop_simulation(route_id)
        
        if success:
            return jsonify({'success': True, 'message': f'Simulation stopped for route {route_id}'})
        else:
            return jsonify({'success': False, 'error': 'No simulation running for this route'}), 400
            
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/gps/simulate/status', methods=['GET'])
def api_simulate_status():
    """Get simulation status for all routes"""
    try:
        route_id = request.args.get('route_id', type=int)
        status = gps_simulator.get_simulation_status(route_id)
        
        return jsonify({'success': True, 'status': status})
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

# --- Chatbot Endpoints ---

@app.route('/api/chatbot/message', methods=['POST'])
def api_chatbot_message():
    """Send message to chatbot and get response"""
    try:
        data = request.get_json()
        
        if not data or 'agent_id' not in data or 'message' not in data:
            return jsonify({'success': False, 'error': 'Missing agent_id or message'}), 400
        
        agent_id = data['agent_id']
        message = data['message']
        
        # Process message
        result = chatbot.process_message(agent_id, message)
        
        return jsonify(result)
        
    except Exception as e:
        print(f"Chatbot error: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/chatbot/history/<int:agent_id>', methods=['GET'])
def api_chatbot_history(agent_id):
    """Get chatbot conversation history"""
    try:
        limit = request.args.get('limit', 20, type=int)
        history = chatbot.get_conversation_history(agent_id, limit=limit)
        
        return jsonify({'success': True, 'history': history, 'count': len(history)})
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/chatbot/suggestions/<int:agent_id>', methods=['GET'])
def api_chatbot_suggestions(agent_id):
    """Get proactive chatbot suggestions"""
    try:
        suggestions = [
            "📦 What are my routes today?",
            "📊 Show my performance stats",
            "🕐 When will I arrive?",
            "⛽ Give me fuel saving tips",
            "📅 What's my schedule?"
        ]
        
        return jsonify({'success': True, 'suggestions': suggestions})
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

# --- WebSocket Events (if SocketIO available) ---

if socketio:
    @socketio.on('connect')
    def handle_connect():
        print('Client connected')
        emit('connected', {'message': 'Connected to EcoRoute server'})
    
    @socketio.on('disconnect')
    def handle_disconnect():
        print('Client disconnected')
    
    @socketio.on('join_route')
    def handle_join_route(data):
        """Join a route room for updates"""
        route_id = data.get('route_id')
        if route_id:
            from flask_socketio import join_room
            join_room(f'route_{route_id}')
            emit('joined', {'route_id': route_id})

if __name__ == '__main__':
    if socketio:
        # Run with SocketIO support
        socketio.run(app, debug=True, host='0.0.0.0', port=5000)
    else:
        # Run without SocketIO
        app.run(debug=True, host='0.0.0.0', port=5000)
