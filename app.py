import os
import sqlite3
import random
from flask import Flask, render_template, request, jsonify, session, redirect, url_for

app = Flask(__name__)
app.secret_key = "hyperlocal_secret_key_12345"
DATABASE = os.path.join(os.path.abspath(os.path.dirname(__file__)), "database.db")

def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        
        # Create Users Table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT UNIQUE NOT NULL,
            address TEXT NOT NULL,
            role TEXT DEFAULT 'CUSTOMER' -- CUSTOMER, DELIVERY
        );
        """)
        
        # Create Shops Table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS shops (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            shop_name TEXT NOT NULL,
            category TEXT UNIQUE NOT NULL, -- KIRANA, CAKE, VEGGIES, ELECTRONICS
            commission_pct REAL DEFAULT 5.0
        );
        """)
        
        # Create Products Table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            shop_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            price REAL NOT NULL,
            is_available BOOLEAN DEFAULT 1,
            FOREIGN KEY (shop_id) REFERENCES shops(id)
        );
        """)
        
        # Create Orders Table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER NOT NULL,
            shop_id INTEGER NOT NULL,
            delivery_boy_id INTEGER,
            total_amount REAL NOT NULL,
            delivery_address TEXT NOT NULL,
            status TEXT DEFAULT 'PENDING', -- PENDING, ACCEPTED, READY, OUT_FOR_DELIVERY, DELIVERED
            pickup_otp TEXT,
            delivery_otp TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (customer_id) REFERENCES users(id),
            FOREIGN KEY (shop_id) REFERENCES shops(id),
            FOREIGN KEY (delivery_boy_id) REFERENCES users(id)
        );
        """)
        
        # Create Order Items Table (helper table to store items within an order)
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS order_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            product_name TEXT NOT NULL,
            price REAL NOT NULL,
            quantity INTEGER NOT NULL,
            FOREIGN KEY (order_id) REFERENCES orders(id),
            FOREIGN KEY (product_id) REFERENCES products(id)
        );
        """)
        
        conn.commit()

def seed_db():
    init_db()
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        
        # Check if already seeded
        cursor.execute("SELECT COUNT(*) FROM shops")
        if cursor.fetchone()[0] > 0:
            return # Already seeded
            
        # Seed Users (Customers & Delivery Boys)
        customers = [
            ("Ramesh Kumar", "9876543210", "Flat 402, Sunshine Heights, Sector 15"),
            ("Priya Sharma", "8765432109", "House No. 12, Green Avenue, Sector 12"),
            ("Amit Patel", "7654321098", "Block C-3, Royal Residency, Sector 21")
        ]
        for name, phone, address in customers:
            cursor.execute("INSERT OR IGNORE INTO users (name, phone, address, role) VALUES (?, ?, ?, 'CUSTOMER')", (name, phone, address))
            
        delivery_boys = [
            ("Vikram Singh (Rider 1)", "9999911111", "Rider Hub 1"),
            ("Sunil Yadav (Rider 2)", "9999922222", "Rider Hub 2")
        ]
        for name, phone, address in delivery_boys:
            cursor.execute("INSERT OR IGNORE INTO users (name, phone, address, role) VALUES (?, ?, ?, 'DELIVERY')", (name, phone, address))
            
        # Seed Shops (Exclusive Vendor per category)
        shops = [
            ("Gupta General Store", "KIRANA", 5.0),
            ("Delight Bakery", "CAKE", 8.0),
            ("Fresh Farm Greens", "VEGGIES", 4.0),
            ("Apex Tech Hub", "ELECTRONICS", 6.0)
        ]
        for shop_name, category, commission in shops:
            cursor.execute("INSERT OR IGNORE INTO shops (shop_name, category, commission_pct) VALUES (?, ?, ?)", (shop_name, category, commission))
            
        # Seed Products for Gupta General Store (KIRANA)
        cursor.execute("SELECT id FROM shops WHERE category='KIRANA'")
        kirana_id = cursor.fetchone()[0]
        kirana_products = [
            ("Aashirvaad Shudh Chakki Atta 5kg", 260.00),
            ("Fortune Mustard Oil 1L", 175.00),
            ("Tata Salt 1kg", 28.00),
            ("Amul Butter 100g", 56.00),
            ("Maggi Masala Noodles 12-Pack", 168.00),
            ("Surf Excel Easy Wash 1kg", 140.00)
        ]
        for name, price in kirana_products:
            cursor.execute("INSERT INTO products (shop_id, name, price, is_available) VALUES (?, ?, ?, 1)", (kirana_id, name, price))

        # Seed Products for Delight Bakery (CAKE)
        cursor.execute("SELECT id FROM shops WHERE category='CAKE'")
        cake_id = cursor.fetchone()[0]
        cake_products = [
            ("Chocolate Truffle Cake 500g", 450.00),
            ("Red Velvet Cake 500g", 550.00),
            ("Pineapple Pastry", 60.00),
            ("Vanilla Muffin (Pack of 4)", 120.00),
            ("Garlic Bread Toast", 80.00)
        ]
        for name, price in cake_products:
            cursor.execute("INSERT INTO products (shop_id, name, price, is_available) VALUES (?, ?, ?, 1)", (cake_id, name, price))

        # Seed Products for Fresh Farm Greens (VEGGIES)
        cursor.execute("SELECT id FROM shops WHERE category='VEGGIES'")
        veggies_id = cursor.fetchone()[0]
        veggies_products = [
            ("Fresh Potato 1kg", 30.00),
            ("Onion Premium 1kg", 45.00),
            ("Tomato Hybrid 1kg", 40.00),
            ("Fresh Coriander Bundle", 15.00),
            ("Green Chilli 250g", 25.00),
            ("Cauliflower 1pc", 35.00)
        ]
        for name, price in veggies_products:
            cursor.execute("INSERT INTO products (shop_id, name, price, is_available) VALUES (?, ?, ?, 1)", (veggies_id, name, price))

        # Seed Products for Apex Tech Hub (ELECTRONICS)
        cursor.execute("SELECT id FROM shops WHERE category='ELECTRONICS'")
        electronics_id = cursor.fetchone()[0]
        electronics_products = [
            ("BoAt Bassheads Earphones Wired", 399.00),
            ("Syska 9W LED Bulb", 99.00),
            ("Mi Power Bank 10000mAh", 1199.00),
            ("SanDisk 64GB Pen Drive USB 3.0", 549.00),
            ("Type C Charging Cable 1.5m", 199.00)
        ]
        for name, price in electronics_products:
            cursor.execute("INSERT INTO products (shop_id, name, price, is_available) VALUES (?, ?, ?, 1)", (electronics_id, name, price))

        conn.commit()

# --- ROUTES ---

@app.before_request
def before_request():
    # Make sure DB is initialized and seeded before handling request
    if not os.path.exists(DATABASE):
        seed_db()

@app.route("/")
def home():
    # Get active session user
    user_id = session.get("user_id")
    user_name = session.get("user_name")
    user_role = session.get("user_role", "CUSTOMER")
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM shops")
    all_shops = cursor.fetchall()
    
    # Check for categories list
    categories = []
    for shop in all_shops:
        categories.append({
            "id": shop["id"],
            "shop_name": shop["shop_name"],
            "category": shop["category"]
        })
        
    return render_template("index.html", categories=categories, user_id=user_id, user_name=user_name, user_role=user_role)

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        role = request.form.get("role")
        phone = request.form.get("phone")
        
        conn = get_db()
        cursor = conn.cursor()
        
        if role == "CUSTOMER":
            cursor.execute("SELECT * FROM users WHERE phone=? AND role='CUSTOMER'", (phone,))
            user = cursor.fetchone()
            if user:
                session["user_id"] = user["id"]
                session["user_name"] = user["name"]
                session["user_role"] = "CUSTOMER"
                return redirect(url_for("home"))
            else:
                # Signup auto
                name = request.form.get("name", "New Customer")
                address = request.form.get("address", "Local Area Address")
                if phone:
                    cursor.execute("INSERT INTO users (name, phone, address, role) VALUES (?, ?, ?, 'CUSTOMER')", (name, phone, address))
                    conn.commit()
                    cursor.execute("SELECT * FROM users WHERE phone=?", (phone,))
                    user = cursor.fetchone()
                    session["user_id"] = user["id"]
                    session["user_name"] = user["name"]
                    session["user_role"] = "CUSTOMER"
                    return redirect(url_for("home"))
        elif role == "DELIVERY":
            cursor.execute("SELECT * FROM users WHERE phone=? AND role='DELIVERY'", (phone,))
            user = cursor.fetchone()
            if user:
                session["user_id"] = user["id"]
                session["user_name"] = user["name"]
                session["user_role"] = "DELIVERY"
                return redirect(url_for("delivery_dashboard"))
            else:
                # Create a delivery partner if not exist for ease of testing
                name = request.form.get("name", "New Delivery Partner")
                if phone:
                    cursor.execute("INSERT INTO users (name, phone, address, role) VALUES (?, ?, ?, 'DELIVERY')", (name, phone, "Hub Address"))
                    conn.commit()
                    cursor.execute("SELECT * FROM users WHERE phone=?", (phone,))
                    user = cursor.fetchone()
                    session["user_id"] = user["id"]
                    session["user_name"] = user["name"]
                    session["user_role"] = "DELIVERY"
                    return redirect(url_for("delivery_dashboard"))
        elif role == "VENDOR":
            shop_id = request.form.get("shop_id")
            if shop_id:
                cursor.execute("SELECT * FROM shops WHERE id=?", (shop_id,))
                shop = cursor.fetchone()
                if shop:
                    session["user_id"] = shop["id"] # shop id as vendor id for simplicity
                    session["user_name"] = shop["shop_name"]
                    session["user_role"] = "VENDOR"
                    session["vendor_shop_id"] = shop["id"]
                    return redirect(url_for("vendor_dashboard"))
        elif role == "ADMIN":
            # Simple password mock
            password = request.form.get("password")
            if password == "admin123":
                session["user_id"] = 9999
                session["user_name"] = "Super Admin"
                session["user_role"] = "ADMIN"
                return redirect(url_for("admin_dashboard"))
                
    # GET list of shops for vendor dropdown log-in option
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM shops")
    all_shops = cursor.fetchall()
    return render_template("login.html", shops=all_shops)

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

# --- CUSTOMER SHOPPING FLOW ---

@app.route("/shop/<category>")
def shop_view(category):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM shops WHERE category=?", (category.upper(),))
    shop = cursor.fetchone()
    
    if not shop:
        return "Shop Category Not Found", 404
        
    cursor.execute("SELECT * FROM products WHERE shop_id=? AND is_available=1", (shop["id"],))
    products = cursor.fetchall()
    
    # Get active session user
    user_id = session.get("user_id")
    user_name = session.get("user_name")
    user_role = session.get("user_role")
    
    # If customer not logged in, we let them browse but we will prompt login on checkout
    customer = None
    if user_id and user_role == "CUSTOMER":
        cursor.execute("SELECT * FROM users WHERE id=?", (user_id,))
        customer = cursor.fetchone()
        
    return render_template("shop.html", shop=shop, products=products, customer=customer)

@app.route("/api/order/place", methods=["POST"])
def place_order():
    data = request.get_json()
    if not data:
        return jsonify({"success": False, "message": "Invalid request data"}), 400
        
    user_id = session.get("user_id")
    user_role = session.get("user_role")
    
    # Check if user logged in
    if not user_id or user_role != "CUSTOMER":
        return jsonify({"success": False, "message": "Customer login required to place order"}), 401
        
    shop_id = data.get("shop_id")
    items = data.get("items") # list of dicts with product_id, quantity
    delivery_address = data.get("address")
    
    if not shop_id or not items or not delivery_address:
        return jsonify({"success": False, "message": "Missing required order fields"}), 400
        
    conn = get_db()
    cursor = conn.cursor()
    
    # Calculate total and verify prices
    total_amount = 0.0
    verified_items = []
    
    for item in items:
        prod_id = item.get("product_id")
        qty = int(item.get("quantity", 0))
        if qty <= 0:
            continue
            
        cursor.execute("SELECT * FROM products WHERE id=? AND shop_id=?", (prod_id, shop_id))
        product = cursor.fetchone()
        if not product or not product["is_available"]:
            return jsonify({"success": False, "message": f"Product {prod_id} not available"}), 400
            
        price = product["price"]
        item_total = price * qty
        total_amount += item_total
        verified_items.append({
            "product_id": prod_id,
            "name": product["name"],
            "price": price,
            "quantity": qty
        })
        
    if not verified_items:
        return jsonify({"success": False, "message": "No valid products in cart"}), 400
        
    # Generate 4-digit OTPs
    pickup_otp = f"{random.randint(1000, 9999)}"
    delivery_otp = f"{random.randint(1000, 9999)}"
    
    # Create Order
    cursor.execute("""
    INSERT INTO orders (customer_id, shop_id, total_amount, delivery_address, status, pickup_otp, delivery_otp)
    VALUES (?, ?, ?, ?, 'PENDING', ?, ?)
    """, (user_id, shop_id, total_amount, delivery_address, pickup_otp, delivery_otp))
    
    order_id = cursor.lastrowid
    
    # Create Order Items
    for item in verified_items:
        cursor.execute("""
        INSERT INTO order_items (order_id, product_id, product_name, price, quantity)
        VALUES (?, ?, ?, ?, ?)
        """, (order_id, item["product_id"], item["name"], item["price"], item["quantity"]))
        
    conn.commit()
    
    return jsonify({
        "success": True, 
        "order_id": order_id, 
        "message": "Order placed successfully!"
    })

@app.route("/track/<int:order_id>")
def track_order(order_id):
    user_id = session.get("user_id")
    user_role = session.get("user_role")
    
    if not user_id or user_role != "CUSTOMER":
        return redirect(url_for("login"))
        
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
    SELECT o.*, s.shop_name, s.category 
    FROM orders o 
    JOIN shops s ON o.shop_id = s.id 
    WHERE o.id=? AND o.customer_id=?
    """, (order_id, user_id))
    order = cursor.fetchone()
    
    if not order:
        return "Order not found or access denied", 404
        
    cursor.execute("SELECT * FROM order_items WHERE order_id=?", (order_id,))
    items = cursor.fetchall()
    
    return render_template("track.html", order=order, items=items)

@app.route("/api/order/status/<int:order_id>")
def get_order_status(order_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT status, delivery_otp FROM orders WHERE id=?", (order_id,))
    order = cursor.fetchone()
    if not order:
        return jsonify({"success": False, "message": "Order not found"}), 404
        
    return jsonify({
        "success": True, 
        "status": order["status"],
        "delivery_otp": order["delivery_otp"] # Customer needs to see their delivery OTP
    })

# --- VENDOR PANELS & API ---

@app.route("/vendor")
def vendor_dashboard():
    vendor_shop_id = session.get("vendor_shop_id")
    user_role = session.get("user_role")
    
    if not vendor_shop_id or user_role != "VENDOR":
        return redirect(url_for("login"))
        
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM shops WHERE id=?", (vendor_shop_id,))
    shop = cursor.fetchone()
    
    cursor.execute("SELECT * FROM products WHERE shop_id=?", (vendor_shop_id,))
    products = cursor.fetchall()
    
    return render_template("vendor.html", shop=shop, products=products)

@app.route("/api/vendor/orders")
def vendor_get_orders():
    vendor_shop_id = session.get("vendor_shop_id")
    if not vendor_shop_id:
        return jsonify({"success": False, "message": "Unauthorized"}), 401
        
    conn = get_db()
    cursor = conn.cursor()
    
    # Get active orders (not DELIVERED yet)
    cursor.execute("""
    SELECT o.*, u.name as customer_name, u.phone as customer_phone
    FROM orders o
    JOIN users u ON o.customer_id = u.id
    WHERE o.shop_id=? AND o.status != 'DELIVERED'
    ORDER BY o.id DESC
    """, (vendor_shop_id,))
    orders = cursor.fetchall()
    
    orders_list = []
    for order in orders:
        cursor.execute("SELECT * FROM order_items WHERE order_id=?", (order["id"],))
        items = cursor.fetchall()
        items_list = [{
            "product_name": item["product_name"],
            "price": item["price"],
            "quantity": item["quantity"]
        } for item in items]
        
        orders_list.append({
            "id": order["id"],
            "customer_name": order["customer_name"],
            "customer_phone": order["customer_phone"],
            "delivery_address": order["delivery_address"],
            "total_amount": order["total_amount"],
            "status": order["status"],
            "pickup_otp": order["pickup_otp"],
            "created_at": order["created_at"],
            "items": items_list
        })
        
    return jsonify({"success": True, "orders": orders_list})

@app.route("/api/vendor/order/update", methods=["POST"])
def vendor_update_order():
    vendor_shop_id = session.get("vendor_shop_id")
    if not vendor_shop_id:
        return jsonify({"success": False, "message": "Unauthorized"}), 401
        
    data = request.get_json()
    order_id = data.get("order_id")
    action = data.get("action") # accept, ready
    
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM orders WHERE id=? AND shop_id=?", (order_id, vendor_shop_id))
    order = cursor.fetchone()
    if not order:
        return jsonify({"success": False, "message": "Order not found"}), 404
        
    new_status = None
    if action == "accept" and order["status"] == "PENDING":
        new_status = "ACCEPTED"
    elif action == "ready" and order["status"] == "ACCEPTED":
        new_status = "READY"
        
    if new_status:
        cursor.execute("UPDATE orders SET status=? WHERE id=?", (new_status, order_id))
        conn.commit()
        return jsonify({"success": True, "new_status": new_status})
    else:
        return jsonify({"success": False, "message": "Invalid state transition"}), 400

@app.route("/api/vendor/product/toggle", methods=["POST"])
def vendor_toggle_product():
    vendor_shop_id = session.get("vendor_shop_id")
    if not vendor_shop_id:
        return jsonify({"success": False, "message": "Unauthorized"}), 401
        
    data = request.get_json()
    product_id = data.get("product_id")
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM products WHERE id=? AND shop_id=?", (product_id, vendor_shop_id))
    product = cursor.fetchone()
    if not product:
        return jsonify({"success": False, "message": "Product not found"}), 404
        
    new_availability = 0 if product["is_available"] else 1
    cursor.execute("UPDATE products SET is_available=? WHERE id=?", (new_availability, product_id))
    conn.commit()
    
    return jsonify({"success": True, "is_available": bool(new_availability)})

# --- DELIVERY BOY PANELS & API ---

@app.route("/delivery")
def delivery_dashboard():
    user_id = session.get("user_id")
    user_role = session.get("user_role")
    
    if not user_id or user_role != "DELIVERY":
        return redirect(url_for("login"))
        
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE id=?", (user_id,))
    driver = cursor.fetchone()
    
    return render_template("delivery.html", driver=driver)

@app.route("/api/delivery/jobs")
def delivery_get_jobs():
    user_id = session.get("user_id")
    user_role = session.get("user_role")
    if not user_id or user_role != "DELIVERY":
        return jsonify({"success": False, "message": "Unauthorized"}), 401
        
    conn = get_db()
    cursor = conn.cursor()
    
    # 1. Available Jobs: status = 'READY' and no delivery_boy assigned
    cursor.execute("""
    SELECT o.*, s.shop_name, s.category as shop_category
    FROM orders o
    JOIN shops s ON o.shop_id = s.id
    WHERE o.status = 'READY' AND o.delivery_boy_id IS NULL
    ORDER BY o.id ASC
    """)
    available_jobs = cursor.fetchall()
    
    # 2. My Active Jobs: assigned to me and status is not DELIVERED
    cursor.execute("""
    SELECT o.*, s.shop_name, s.category as shop_category, u.name as customer_name, u.phone as customer_phone
    FROM orders o
    JOIN shops s ON o.shop_id = s.id
    JOIN users u ON o.customer_id = u.id
    WHERE o.delivery_boy_id=? AND o.status != 'DELIVERED'
    """, (user_id,))
    my_jobs = cursor.fetchall()
    
    def process_order_items(order_row):
        cursor.execute("SELECT * FROM order_items WHERE order_id=?", (order_row["id"],))
        items = cursor.fetchall()
        return [{
            "product_name": item["product_name"],
            "quantity": item["quantity"]
        } for item in items]
        
    available_list = []
    for job in available_jobs:
        available_list.append({
            "id": job["id"],
            "shop_name": job["shop_name"],
            "shop_category": job["shop_category"],
            "delivery_address": job["delivery_address"],
            "total_amount": job["total_amount"],
            "status": job["status"],
            "created_at": job["created_at"],
            "items": process_order_items(job)
        })
        
    my_list = []
    for job in my_jobs:
        my_list.append({
            "id": job["id"],
            "shop_name": job["shop_name"],
            "shop_category": job["shop_category"],
            "customer_name": job["customer_name"],
            "customer_phone": job["customer_phone"],
            "delivery_address": job["delivery_address"],
            "total_amount": job["total_amount"],
            "status": job["status"],
            "created_at": job["created_at"],
            "items": process_order_items(job)
        })
        
    return jsonify({
        "success": True,
        "available_jobs": available_list,
        "my_jobs": my_list
    })

@app.route("/api/delivery/claim", methods=["POST"])
def delivery_claim_job():
    user_id = session.get("user_id")
    user_role = session.get("user_role")
    if not user_id or user_role != "DELIVERY":
        return jsonify({"success": False, "message": "Unauthorized"}), 401
        
    data = request.get_json()
    order_id = data.get("order_id")
    
    conn = get_db()
    cursor = conn.cursor()
    
    # Atomically lock and claim job if it's still READY and has no rider
    # (SQLite doesn't support SELECT FOR UPDATE directly in same way, but a single update statement with WHERE is atomic)
    cursor.execute("""
    UPDATE orders 
    SET delivery_boy_id=? 
    WHERE id=? AND status='READY' AND delivery_boy_id IS NULL
    """, (user_id, order_id))
    
    conn.commit()
    
    if cursor.rowcount > 0:
        return jsonify({"success": True, "message": "Job claimed successfully!"})
    else:
        return jsonify({"success": False, "message": "Job is no longer available or has already been claimed."}), 400

@app.route("/api/delivery/verify-pickup", methods=["POST"])
def delivery_verify_pickup():
    user_id = session.get("user_id")
    user_role = session.get("user_role")
    if not user_id or user_role != "DELIVERY":
        return jsonify({"success": False, "message": "Unauthorized"}), 401
        
    data = request.get_json()
    order_id = data.get("order_id")
    pickup_otp = data.get("pickup_otp")
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM orders WHERE id=? AND delivery_boy_id=?", (order_id, user_id))
    order = cursor.fetchone()
    
    if not order:
        return jsonify({"success": False, "message": "Order not found"}), 404
        
    if order["status"] != "READY":
        return jsonify({"success": False, "message": "Order is not ready for pickup"}), 400
        
    if order["pickup_otp"] == str(pickup_otp).strip():
        cursor.execute("UPDATE orders SET status='OUT_FOR_DELIVERY' WHERE id=?", (order_id,))
        conn.commit()
        return jsonify({"success": True, "message": "Pickup verified! Out for delivery now."})
    else:
        return jsonify({"success": False, "message": "Incorrect Pickup OTP"}), 400

@app.route("/api/delivery/verify-delivery", methods=["POST"])
def delivery_verify_delivery():
    user_id = session.get("user_id")
    user_role = session.get("user_role")
    if not user_id or user_role != "DELIVERY":
        return jsonify({"success": False, "message": "Unauthorized"}), 401
        
    data = request.get_json()
    order_id = data.get("order_id")
    delivery_otp = data.get("delivery_otp")
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM orders WHERE id=? AND delivery_boy_id=?", (order_id, user_id))
    order = cursor.fetchone()
    
    if not order:
        return jsonify({"success": False, "message": "Order not found"}), 404
        
    if order["status"] != "OUT_FOR_DELIVERY":
        return jsonify({"success": False, "message": "Order status is not out for delivery"}), 400
        
    if order["delivery_otp"] == str(delivery_otp).strip():
        cursor.execute("UPDATE orders SET status='DELIVERED' WHERE id=?", (order_id,))
        conn.commit()
        return jsonify({"success": True, "message": "Delivery verified! Order closed."})
    else:
        return jsonify({"success": False, "message": "Incorrect Delivery OTP"}), 400

# --- ADMIN PANEL ---

@app.route("/admin")
def admin_dashboard():
    user_role = session.get("user_role")
    if user_role != "ADMIN":
        return redirect(url_for("login"))
        
    conn = get_db()
    cursor = conn.cursor()
    
    # General metrics
    cursor.execute("SELECT COUNT(*) FROM orders")
    total_orders = cursor.fetchone()[0]
    
    cursor.execute("SELECT SUM(total_amount) FROM orders WHERE status='DELIVERED'")
    completed_sales = cursor.fetchone()[0] or 0.0
    
    cursor.execute("""
    SELECT SUM(o.total_amount * s.commission_pct / 100.0)
    FROM orders o
    JOIN shops s ON o.shop_id = s.id
    WHERE o.status='DELIVERED'
    """)
    total_commissions = cursor.fetchone()[0] or 0.0
    
    # Vendor rankings / sales
    cursor.execute("""
    SELECT s.shop_name, s.category, s.commission_pct,
           COUNT(o.id) as total_vendor_orders,
           SUM(CASE WHEN o.status='DELIVERED' THEN o.total_amount ELSE 0 END) as vendor_sales,
           SUM(CASE WHEN o.status='DELIVERED' THEN o.total_amount * s.commission_pct / 100.0 ELSE 0 END) as vendor_commissions
    FROM shops s
    LEFT JOIN orders o ON s.id = o.shop_id
    GROUP BY s.id
    """)
    vendor_metrics = cursor.fetchall()
    
    # Recent orders
    cursor.execute("""
    SELECT o.*, s.shop_name, u.name as customer_name
    FROM orders o
    JOIN shops s ON o.shop_id = s.id
    JOIN users u ON o.customer_id = u.id
    ORDER BY o.id DESC LIMIT 10
    """)
    recent_orders = cursor.fetchall()
    
    return render_template("admin.html", 
                           total_orders=total_orders, 
                           completed_sales=completed_sales, 
                           total_commissions=total_commissions,
                           vendor_metrics=vendor_metrics,
                           recent_orders=recent_orders)

if __name__ == "__main__":
    seed_db()
    app.run(debug=True, port=5000)
