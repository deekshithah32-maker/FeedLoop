from flask import Flask, render_template, request, redirect, url_for, session, flash, g
import sqlite3
import os
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "database.db")

UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploads")

app = Flask(__name__)
app.secret_key = "feedloop_secret_key"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

ADMIN_USER = "admin"
ADMIN_PASS = "admin123"


def get_db():
    db = getattr(g, "_database", None)
    if db is None:
        db = g._database = sqlite3.connect(DB_PATH)
        db.row_factory = sqlite3.Row
    return db


def init_db():

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    # Restaurant Users
    c.execute("""
    CREATE TABLE IF NOT EXISTS restaurant(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE,
        password TEXT,
        name TEXT,
        contact TEXT,
        address TEXT
    )
    """)

    # NGO Users
    c.execute("""
    CREATE TABLE IF NOT EXISTS ngo(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE,
        password TEXT,
        name TEXT,
        contact TEXT,
        address TEXT
    )
    """)

    # Food Table
    c.execute("""
    CREATE TABLE IF NOT EXISTS food(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        restaurant TEXT,
        food_name TEXT,
        quantity TEXT,
        category TEXT,
        expiry TEXT,
        location TEXT,
        description TEXT,
        image TEXT,
        status TEXT DEFAULT 'Available'
    )
    """)

    # Claims
    c.execute("""
    CREATE TABLE IF NOT EXISTS claims(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        food_id INTEGER,
        ngo TEXT,
        status TEXT DEFAULT 'Pending'
    )
    """)

    conn.commit()
    conn.close()


with app.app_context():
    init_db()


@app.teardown_appcontext
def close_connection(exception):

    db = getattr(g, "_database", None)

    if db is not None:
        db.close()
# ---------------- HOME ---------------- #

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/about")
def about():
    return render_template("about.html")


@app.route("/contact", methods=["GET", "POST"])
def contact():

    if request.method == "POST":

        flash("Thank you for contacting FeedLoop!", "success")

        return redirect(url_for("contact"))

    return render_template("contact.html")


# ---------------- REGISTER RESTAURANT ---------------- #

@app.route("/restaurant/register", methods=["GET", "POST"])
def restaurant_register():

    if request.method == "POST":

        username = request.form["username"]
        password = generate_password_hash(request.form["password"])
        name = request.form["name"]
        contact = request.form["contact"]
        address = request.form["address"]

        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()

        try:

            c.execute("""
            INSERT INTO restaurant
            (username,password,name,contact,address)

            VALUES(?,?,?,?,?)
            """,

            (username,password,name,contact,address))

            conn.commit()

            flash("Restaurant Registered Successfully","success")

            return redirect(url_for("index"))

        except sqlite3.IntegrityError:

            flash("Username already exists","danger")

        finally:

            conn.close()

    return render_template("restaurant_register.html")


# ---------------- REGISTER NGO ---------------- #

@app.route("/ngo/register", methods=["GET","POST"])
def ngo_register():

    if request.method=="POST":

        username=request.form["username"]

        password=generate_password_hash(
            request.form["password"]
        )

        name=request.form["name"]

        contact=request.form["contact"]

        address=request.form["address"]

        conn=sqlite3.connect(DB_PATH)

        c=conn.cursor()

        try:

            c.execute("""

            INSERT INTO ngo

            (username,password,name,contact,address)

            VALUES(?,?,?,?,?)

            """,

            (username,password,name,contact,address))

            conn.commit()

            flash("NGO Registered Successfully","success")

            return redirect(url_for("index"))

        except sqlite3.IntegrityError:

            flash("Username already exists","danger")

        finally:

            conn.close()

    return render_template("ngo_register.html")


# ---------------- LOGIN ---------------- #

@app.route("/login", methods=["GET","POST"])
def login():

    user_type = request.form["type"]

    username = request.form["username"]

    password = request.form["password"]

    # ---------- ADMIN ---------- #

    if user_type == "admin":

        if username == ADMIN_USER and password == ADMIN_PASS:

            session["role"] = "admin"

            session["username"] = username

            return redirect(url_for("admin_dashboard"))

        flash("Invalid Admin Login","danger")

        return redirect(url_for("index"))


    # ---------- RESTAURANT ---------- #

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    c = conn.cursor()

    if user_type == "restaurant":

        c.execute(
            "SELECT * FROM restaurant WHERE username=?",
            (username,)
        )

        user = c.fetchone()

        if user and check_password_hash(user["password"], password):

            session["role"] = "restaurant"

            session["username"] = user["username"]

            session["display_name"] = user["name"]

            conn.close()

            return redirect(url_for("restaurant_dashboard"))

        conn.close()

        flash("Invalid Restaurant Login","danger")

        return redirect(url_for("index"))


    # ---------- NGO ---------- #

    if user_type == "ngo":

        c.execute(
            "SELECT * FROM ngo WHERE username=?",
            (username,)
        )

        user = c.fetchone()

        if user and check_password_hash(user["password"], password):

            session["role"]="ngo"

            session["username"]=user["username"]

            session["display_name"]=user["name"]

            conn.close()

            return redirect(url_for("ngo_dashboard"))

        conn.close()

        flash("Invalid NGO Login","danger")

        return redirect(url_for("index"))

    conn.close()

    flash("Login Failed","danger")

    return redirect(url_for("index"))


# ---------------- LOGOUT ---------------- #

@app.route("/logout")
def logout():

    session.clear()

    flash("Logged Out Successfully","success")

    return redirect(url_for("index"))
# ===========================
# RESTAURANT DASHBOARD
# ===========================

@app.route("/restaurant")
def restaurant_dashboard():

    if session.get("role") != "restaurant":
        return redirect(url_for("index"))

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()

    c.execute("""
        SELECT *
        FROM food
        WHERE restaurant=?
        ORDER BY id DESC
    """, (session["display_name"],))

    foods = c.fetchall()

    conn.close()

    return render_template(
        "restaurant_dashboard.html",
        foods=foods,
        name=session["display_name"]
    )


# ===========================
# DONATE FOOD
# ===========================

@app.route("/add_food", methods=["GET", "POST"])
def add_food():

    if session.get("role") != "restaurant":
        return redirect(url_for("index"))

    if request.method == "POST":

        food_name = request.form["food_name"]
        quantity = request.form["quantity"]
        category = request.form["category"]
        expiry = request.form["expiry"]
        location = request.form["location"]
        description = request.form["description"]

        image_name = ""

        image = request.files.get("image")

        if image and image.filename != "":

            filename = secure_filename(image.filename)

            image.save(
                os.path.join(
                    app.config["UPLOAD_FOLDER"],
                    filename
                )
            )

            image_name = filename

        conn = sqlite3.connect(DB_PATH)

        c = conn.cursor()

        c.execute("""

        INSERT INTO food

        (
        restaurant,
        food_name,
        quantity,
        category,
        expiry,
        location,
        description,
        image
        )

        VALUES(?,?,?,?,?,?,?,?)

        """,

        (

        session["display_name"],
        food_name,
        quantity,
        category,
        expiry,
        location,
        description,
        image_name

        ))

        conn.commit()

        conn.close()

        flash("Food Added Successfully","success")

        return redirect(url_for("restaurant_dashboard"))

    return render_template("add_food.html")


# ===========================
# EDIT FOOD
# ===========================

@app.route("/edit_food/<int:id>", methods=["GET","POST"])
def edit_food(id):

    if session.get("role") != "restaurant":
        return redirect(url_for("index"))

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    c = conn.cursor()

    if request.method == "POST":

        c.execute("""

        UPDATE food

        SET

        food_name=?,
        quantity=?,
        category=?,
        expiry=?,
        location=?,
        description=?

        WHERE id=?

        """,

        (

        request.form["food_name"],
        request.form["quantity"],
        request.form["category"],
        request.form["expiry"],
        request.form["location"],
        request.form["description"],
        id

        ))

        conn.commit()

        conn.close()

        flash("Donation Updated","success")

        return redirect(url_for("restaurant_dashboard"))

    c.execute("SELECT * FROM food WHERE id=?", (id,))
    food = c.fetchone()

    conn.close()

    return render_template(
        "edit_food.html",
        food=food
    )


# ===========================
# DELETE FOOD
# ===========================

@app.route("/delete_food/<int:id>")
def delete_food(id):

    if session.get("role") != "restaurant":
        return redirect(url_for("index"))

    conn = sqlite3.connect(DB_PATH)

    c = conn.cursor()

    c.execute(
        "DELETE FROM food WHERE id=?",
        (id,)
    )

    conn.commit()

    conn.close()

    flash("Donation Deleted","success")

    return redirect(url_for("restaurant_dashboard"))


# ===========================
# DONATION HISTORY
# ===========================

@app.route("/my_donations")
def my_donations():

    if session.get("role") != "restaurant":
        return redirect(url_for("index"))

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    c = conn.cursor()

    c.execute("""

    SELECT *

    FROM food

    WHERE restaurant=?

    ORDER BY id DESC

    """,

    (session["display_name"],))

    donations = c.fetchall()

    conn.close()

    return render_template(
        "my_donations.html",
        donations=donations
    )
# ===========================
# NGO DASHBOARD
# ===========================

@app.route("/ngo")
def ngo_dashboard():

    if session.get("role") != "ngo":
        return redirect(url_for("index"))

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()

    c.execute("""
        SELECT *
        FROM food
        WHERE status='Available'
        ORDER BY id DESC
    """)

    foods = c.fetchall()

    conn.close()

    return render_template(
        "ngo_dashboard.html",
        foods=foods,
        name=session["display_name"]
    )


# ===========================
# FOOD DETAILS
# ===========================

@app.route("/food/<int:id>")
def food_details(id):

    if session.get("role") != "ngo":
        return redirect(url_for("index"))

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    c = conn.cursor()

    c.execute(
        "SELECT * FROM food WHERE id=?",
        (id,)
    )

    food = c.fetchone()

    conn.close()

    return render_template(
        "food_details.html",
        food=food
    )


# ===========================
# CLAIM FOOD
# ===========================

@app.route("/claim_food/<int:id>")
def claim_food(id):

    if session.get("role") != "ngo":
        return redirect(url_for("index"))

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    # Save claim
    c.execute("""
        INSERT INTO claims(food_id, ngo, status)
        VALUES(?,?,?)
    """,
    (
        id,
        session["display_name"],
        "Claimed"
    ))

    # Update food status
    c.execute("""
        UPDATE food
        SET status='Claimed'
        WHERE id=?
    """,
    (id,)
    )

    conn.commit()
    conn.close()

    flash("Food Claimed Successfully","success")

    return redirect(url_for("ngo_dashboard"))


# ===========================
# CLAIM HISTORY
# ===========================

@app.route("/claim_history")
def claim_history():

    if session.get("role") != "ngo":
        return redirect(url_for("index"))

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    c = conn.cursor()

    c.execute("""

        SELECT
            claims.id,
            claims.status,
            food.food_name,
            food.quantity,
            food.restaurant,
            food.location,
            food.expiry

        FROM claims

        INNER JOIN food

        ON claims.food_id = food.id

        WHERE claims.ngo=?

        ORDER BY claims.id DESC

    """,

    (session["display_name"],))

    claims = c.fetchall()

    conn.close()

    return render_template(
        "claim_history.html",
        claims=claims
    )


# ===========================
# SEARCH FOOD
# ===========================

@app.route("/search")
def search_food():

    if session.get("role") != "ngo":
        return redirect(url_for("index"))

    keyword = request.args.get("q","")

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    c = conn.cursor()

    c.execute("""

        SELECT *

        FROM food

        WHERE
        status='Available'

        AND

        (
            food_name LIKE ?
            OR category LIKE ?
            OR location LIKE ?
        )

    """,

    (

    "%" + keyword + "%",
    "%" + keyword + "%",
    "%" + keyword + "%"

    ))

    foods = c.fetchall()

    conn.close()

    return render_template(
        "ngo_dashboard.html",
        foods=foods,
        name=session["display_name"]
    )
    
# ===========================
# ADMIN DASHBOARD
# ===========================

@app.route("/admin")
def admin_dashboard():

    if session.get("role") != "admin":
        return redirect(url_for("index"))

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()

    c.execute("SELECT * FROM restaurant")
    restaurants = c.fetchall()

    c.execute("SELECT * FROM ngo")
    ngos = c.fetchall()

    c.execute("SELECT * FROM food")
    foods = c.fetchall()

    c.execute("SELECT * FROM claims")
    claims = c.fetchall()

    total_restaurants = len(restaurants)
    total_ngos = len(ngos)
    total_food = len(foods)
    total_claims = len(claims)

    conn.close()

    return render_template(
        "admin_dashboard.html",
        restaurants=restaurants,
        ngos=ngos,
        foods=foods,
        claims=claims,
        total_restaurants=total_restaurants,
        total_ngos=total_ngos,
        total_food=total_food,
        total_claims=total_claims
    )


# ===========================
# DELETE RESTAURANT
# ===========================

@app.route("/delete_restaurant/<int:id>")
def delete_restaurant(id):

    if session.get("role") != "admin":
        return redirect(url_for("index"))

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    c.execute("DELETE FROM restaurant WHERE id=?", (id,))

    conn.commit()
    conn.close()

    flash("Restaurant Deleted Successfully", "success")

    return redirect(url_for("admin_dashboard"))


# ===========================
# DELETE NGO
# ===========================

@app.route("/delete_ngo/<int:id>")
def delete_ngo(id):

    if session.get("role") != "admin":
        return redirect(url_for("index"))

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    c.execute("DELETE FROM ngo WHERE id=?", (id,))

    conn.commit()
    conn.close()

    flash("NGO Deleted Successfully", "success")

    return redirect(url_for("admin_dashboard"))


# ===========================
# DELETE FOOD
# ===========================

@app.route("/admin/delete_food/<int:id>")
def admin_delete_food(id):

    if session.get("role") != "admin":
        return redirect(url_for("index"))

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    c.execute("DELETE FROM food WHERE id=?", (id,))

    conn.commit()
    conn.close()

    flash("Food Donation Deleted", "success")

    return redirect(url_for("admin_dashboard"))


# ===========================
# REPORT PAGE
# ===========================

@app.route("/reports")
def reports():

    if session.get("role") != "admin":
        return redirect(url_for("index"))

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()

    c.execute("""
        SELECT restaurant,
               COUNT(*) as total
        FROM food
        GROUP BY restaurant
    """)

    report = c.fetchall()

    conn.close()

    return render_template(
        "reports.html",
        report=report
    )


# ===========================
# ERROR HANDLERS
# ===========================

@app.errorhandler(404)
def page_not_found(error):
    return render_template("404.html"), 404


@app.errorhandler(500)
def server_error(error):
    return render_template("500.html"), 500


# ===========================
# RUN APPLICATION
# ===========================

if __name__ == "__main__":

    app.run(
        host="0.0.0.0",
        port=5000,
        debug=True
    )