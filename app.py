# app.py
from flask import Flask, render_template, request, redirect, url_for, session, flash
from database import init_db, get_hotels, add_hotel, delete_hotel, update_hotel, get_hotel
from scraping_advanced import scrape_trivago_headless

app = Flask(__name__)
app.secret_key = "change_me_to_a_random_secret_key"

# Inicializa BD
init_db()

# Credenciales admin (simple)
ADMIN_USER = "admin"
ADMIN_PASS = "123"   # cámbialo en producción

def require_login(func):
    def wrapper(*args, **kwargs):
        if not session.get("admin"):
            flash("Debes iniciar sesión como admin", "warning")
            return redirect(url_for("login"))
        return func(*args, **kwargs)
    wrapper.__name__ = func.__name__
    return wrapper

@app.route("/")
def index():
    q = request.args.get("q", "")
    maxprice = request.args.get("maxprice", "")
    min_rating = request.args.get("min_rating", "")
    hotels = get_hotels(search=q, maxprice=maxprice, min_rating=min_rating)
    return render_template("index.html", hotels=hotels, q=q, maxprice=maxprice, min_rating=min_rating)

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = request.form.get("username")
        pw = request.form.get("password")
        if user == ADMIN_USER and pw == ADMIN_PASS:
            session["admin"] = True
            flash("Has iniciado sesión", "success")
            return redirect(url_for("admin"))
        flash("Credenciales incorrectas", "danger")
        return render_template("login.html")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    flash("Sesión cerrada", "info")
    return redirect(url_for("index"))

@app.route("/admin")
@require_login
def admin():
    hotels = get_hotels(limit=1000)
    return render_template("admin.html", hotels=hotels)

@app.route("/admin/add", methods=["POST"])
@require_login
def admin_add():
    nombre = request.form.get("name")
    precio = request.form.get("price")
    rating = request.form.get("rating")
    imagen = request.form.get("imagen")
    website = request.form.get("website")
    try:
        precio_f = float(precio) if precio else None
    except:
        precio_f = None
    try:
        rating_f = float(rating) if rating else None
    except:
        rating_f = None
    add_hotel(nombre, precio_f, rating_f, imagen, website)
    flash("Hotel añadido", "success")
    return redirect(url_for("admin"))

@app.route("/admin/delete/<int:hotel_id>", methods=["POST"])
@require_login
def admin_delete(hotel_id):
    delete_hotel(hotel_id)
    flash("Hotel eliminado", "info")
    return redirect(url_for("admin"))

@app.route("/admin/edit/<int:hotel_id>", methods=["GET", "POST"])
@require_login
def admin_edit(hotel_id):
    if request.method == "GET":
        hotel = get_hotel(hotel_id)
        if not hotel:
            flash("Hotel no encontrado", "warning")
            return redirect(url_for("admin"))
        return render_template("edit.html", hotel=hotel)
    # POST
    nombre = request.form.get("name")
    precio = request.form.get("price")
    rating = request.form.get("rating")
    imagen = request.form.get("imagen")
    website = request.form.get("website")
    try:
        precio_f = float(precio) if precio else None
    except:
        precio_f = None
    try:
        rating_f = float(rating) if rating else None
    except:
        rating_f = None
    update_hotel(hotel_id, nombre, precio_f, rating_f, imagen, website)
    flash("Hotel actualizado", "success")
    return redirect(url_for("admin"))

@app.route("/admin/scrape")
@require_login
def admin_scrape():
    flash("Iniciando scraping (puede tardar unos segundos).", "info")
    # Cambia el destino si quieres
    hotels = scrape_trivago_headless(limit=40, destination="Kathmandu")
    if hotels:
        flash(f"Scrape completado: {len(hotels)} hoteles añadidos.", "success")
    else:
        flash("No se añadieron hoteles (revisa logs y selectores).", "warning")
    return redirect(url_for("admin"))

if __name__ == "__main__":
    app.run(debug=True)
