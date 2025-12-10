# database.py
import sqlite3
from typing import List, Tuple, Optional

DB_PATH = "database.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("""
    CREATE TABLE IF NOT EXISTS hoteles (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nombre TEXT NOT NULL,
        precio REAL,
        rating REAL,
        imagen TEXT,
        website TEXT,
        creado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)
    conn.commit()
    conn.close()

def get_connection():
    return sqlite3.connect(DB_PATH)

def add_hotel(nombre: str, precio: float = None, rating: float = None, imagen: str = None, website: str = None):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO hoteles (nombre, precio, rating, imagen, website) VALUES (?, ?, ?, ?, ?)",
        (nombre, precio, rating, imagen, website)
    )
    conn.commit()
    conn.close()

def update_hotel(hotel_id: int, nombre: str, precio: float, rating: float, imagen: str, website: str):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        UPDATE hoteles
        SET nombre = ?, precio = ?, rating = ?, imagen = ?, website = ?
        WHERE id = ?
    """, (nombre, precio, rating, imagen, website, hotel_id))
    conn.commit()
    conn.close()

def delete_hotel(hotel_id: int):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM hoteles WHERE id = ?", (hotel_id,))
    conn.commit()
    conn.close()

def get_hotel(hotel_id: int) -> Optional[Tuple]:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT id, nombre, precio, rating, imagen, website FROM hoteles WHERE id = ?", (hotel_id,))
    row = cur.fetchone()
    conn.close()
    return row

def get_hotels(search: str = "", maxprice: float = None, min_rating: float = None, limit: int = 200) -> List[Tuple]:
    conn = get_connection()
    cur = conn.cursor()
    query = "SELECT id, nombre, precio, rating, imagen, website FROM hoteles WHERE 1=1"
    params = []
    if search:
        query += " AND nombre LIKE ?"
        params.append(f"%{search}%")
    if maxprice is not None and maxprice != "":
        try:
            mp = float(maxprice)
            query += " AND (precio IS NOT NULL AND precio <= ?)"
            params.append(mp)
        except:
            pass
    if min_rating is not None and min_rating != "":
        try:
            mr = float(min_rating)
            query += " AND (rating IS NOT NULL AND rating >= ?)"
            params.append(mr)
        except:
            pass
    query += " ORDER BY creado_en DESC LIMIT ?"
    params.append(limit)
    cur.execute(query, tuple(params))
    rows = cur.fetchall()
    conn.close()
    return rows

def bulk_insert_hotels(hotels: List[dict]):
    """Espera lista de dicts con keys: nombre, precio, rating, imagen, website"""
    conn = get_connection()
    cur = conn.cursor()
    for h in hotels:
        try:
            cur.execute(
                "INSERT INTO hoteles (nombre, precio, rating, imagen, website) VALUES (?, ?, ?, ?, ?)",
                (h.get("nombre"), h.get("precio"), h.get("rating"), h.get("imagen"), h.get("website"))
            )
        except Exception as e:
            # ignora duplicados o errores puntuales
            print("DB insert error:", e)
    conn.commit()
    conn.close()
