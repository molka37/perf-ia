"""
ShopAPI v1 : VERSION DE RÉFÉRENCE (optimisée) d'une petite API e-commerce.
Système sous test du projet perf-ia (sujet 11).

Lancement (depuis ce dossier) :
  python -m uvicorn main:app --port 8001

Chaque requête SQL subit une petite latence simulée (DB_LATENCY_MS), comme si la base
était sur un autre serveur. Cette latence est identique dans la v1 et la v2.
"""
import os
import random
import sqlite3
import tempfile
import threading
import time
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel

VERSION = "v1"
DB_LATENCY_MS = float(os.getenv("DB_LATENCY_MS", "2"))
# Un fichier de base par processus : deux instances ne se gênent jamais
DB_PATH = Path(os.getenv("DB_PATH", Path(tempfile.gettempdir()) / f"shopapi_{VERSION}_{os.getpid()}.db"))

app = FastAPI(title=f"ShopAPI {VERSION}", version=VERSION)


# --------------------------------------------------------------------------- #
# Base de données (SQLite) + latence réseau simulée
# --------------------------------------------------------------------------- #
CATEGORIES = ["Informatique", "Téléphonie", "Maison", "Sport", "Livres",
              "Jeux", "Mode", "Beauté"]


def _connect():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(seed: int = 42):
    """Crée une base de démonstration déterministe (mêmes données dans toutes les versions)."""
    if DB_PATH.exists():
        DB_PATH.unlink()
    rnd = random.Random(seed)
    conn = _connect()
    c = conn.cursor()
    c.executescript("""
        CREATE TABLE users(id INTEGER PRIMARY KEY, name TEXT, email TEXT, city TEXT);
        CREATE TABLE products(id INTEGER PRIMARY KEY, name TEXT, category TEXT,
                              price REAL, stock INTEGER);
        CREATE TABLE orders(id INTEGER PRIMARY KEY, user_id INTEGER, created_at TEXT,
                            status TEXT);
        CREATE TABLE order_items(id INTEGER PRIMARY KEY, order_id INTEGER,
                                 product_id INTEGER, quantity INTEGER, unit_price REAL);
        CREATE INDEX idx_orders_user ON orders(user_id);
        CREATE INDEX idx_items_order ON order_items(order_id);
        CREATE INDEX idx_products_name ON products(name);
    """)
    cities = ["Tunis", "Sfax", "Sousse", "Nabeul", "Bizerte", "Monastir"]
    c.executemany("INSERT INTO users VALUES(?,?,?,?)",
                  [(i, f"Client {i}", f"client{i}@mail.tn", rnd.choice(cities))
                   for i in range(1, 201)])
    c.executemany("INSERT INTO products VALUES(?,?,?,?,?)",
                  [(i, f"Produit {i:04d}", rnd.choice(CATEGORIES),
                    round(rnd.uniform(5, 2500), 2), rnd.randint(0, 500))
                   for i in range(1, 2001)])
    order_id, item_id = 1, 1
    orders, items = [], []
    for user in range(1, 201):
        for _ in range(rnd.randint(15, 30)):
            orders.append((order_id, user, f"2026-{rnd.randint(1, 10):02d}-"
                           f"{rnd.randint(1, 28):02d}", rnd.choice(["payée", "livrée", "en cours"])))
            for _ in range(rnd.randint(1, 4)):
                items.append((item_id, order_id, rnd.randint(1, 2000),
                              rnd.randint(1, 3), round(rnd.uniform(5, 2500), 2)))
                item_id += 1
            order_id += 1
    c.executemany("INSERT INTO orders VALUES(?,?,?,?)", orders)
    c.executemany("INSERT INTO order_items VALUES(?,?,?,?,?)", items)
    conn.commit()
    conn.close()


_local = threading.local()


def db():
    if not hasattr(_local, "conn"):
        _local.conn = _connect()
    return _local.conn


def query(sql: str, params=()):
    """Exécute une requête SQL en ajoutant la latence réseau simulée."""
    time.sleep(max(0.0, random.gauss(DB_LATENCY_MS, DB_LATENCY_MS * 0.2)) / 1000)
    return [dict(r) for r in db().execute(sql, params).fetchall()]


@app.on_event("startup")
def _startup():
    init_db()

# Cache mémoire des fiches produit
_product_cache: dict[int, dict] = {}
_cache_lock = threading.Lock()


# --------------------------------------------------------------------------- #
# Endpoints
# --------------------------------------------------------------------------- #
@app.get("/health")
def health():
    return {"status": "ok", "version": VERSION}


@app.get("/categories")
def categories():
    return query("SELECT category, COUNT(*) AS n FROM products GROUP BY category")


@app.get("/search")
def search(q: str = "Produit 01"):
    # Recherche par préfixe (indexée)
    return query("SELECT id, name, price FROM products WHERE name >= ? AND name < ? LIMIT 20",
                 (q, q + "\uffff"))


class CheckoutRequest(BaseModel):
    user_id: int
    product_id: int
    quantity: int = 1


@app.get("/products")
def list_products(page: int = 1, size: int = 20):
    rows = query("SELECT id, name, category, price FROM products ORDER BY id LIMIT ? OFFSET ?",
                 (size, (page - 1) * size))
    return {"page": page, "items": rows}


@app.get("/products/{product_id}")
def get_product(product_id: int):
    with _cache_lock:
        if product_id in _product_cache:
            return _product_cache[product_id]
    rows = query("SELECT * FROM products WHERE id = ?", (product_id,))
    if not rows:
        raise HTTPException(404, "Produit introuvable")
    product = rows[0]
    product["related"] = query(
        "SELECT id, name FROM products WHERE category = ? AND id != ? LIMIT 5",
        (product["category"], product_id))
    product["avis"] = query(
        "SELECT COUNT(*) AS nb_commandes FROM order_items WHERE product_id = ?", (product_id,))[0]
    with _cache_lock:
        _product_cache[product_id] = product
    return product


@app.get("/users/{user_id}")
def get_user(user_id: int):
    time.sleep(0.04) #pour tester le ci
    rows = query("SELECT * FROM users WHERE id = ?", (user_id,))
    if not rows:
        raise HTTPException(404, "Utilisateur introuvable")
    return rows[0]


@app.get("/orders/{user_id}")
def get_orders(user_id: int):
    # Une seule requête avec jointure
    rows = query("""
        SELECT o.id AS order_id, o.created_at, o.status,
               i.product_id, i.quantity, i.unit_price
        FROM orders o JOIN order_items i ON i.order_id = o.id
        WHERE o.user_id = ? ORDER BY o.id""", (user_id,))
    orders: dict[int, dict] = {}
    for r in rows:
        o = orders.setdefault(r["order_id"], {"id": r["order_id"], "created_at": r["created_at"],
                                              "status": r["status"], "items": []})
        o["items"].append({k: r[k] for k in ("product_id", "quantity", "unit_price")})
    return list(orders.values())


@app.post("/checkout")
def checkout(req: CheckoutRequest):
    product = query("SELECT id, price, stock FROM products WHERE id = ?", (req.product_id,))
    if not product:
        raise HTTPException(404, "Produit introuvable")
    time.sleep(max(0.0, random.gauss(0.015, 0.003)))   # appel au service de paiement
    total = round(product[0]["price"] * req.quantity, 2)
    return {"status": "confirmed", "total": total, "version": VERSION}
