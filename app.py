from flask import Flask, render_template, request, redirect, url_for, session, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
import os
from datetime import datetime
from functools import wraps

app = Flask(__name__)
app.secret_key = "ganti-dengan-kunci-rahasia-anda"  # Ganti dengan string acak yang aman

DB_NAME = "database.db"


# ---------- DATABASE ----------
def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS transaksi (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            tanggal TEXT NOT NULL,
            keterangan TEXT NOT NULL,
            kategori TEXT NOT NULL,
            jenis TEXT NOT NULL,      -- 'pemasukan' atau 'pengeluaran'
            jumlah REAL NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    # Buat akun default admin/admin123 jika belum ada
    cur.execute("SELECT * FROM users WHERE username = ?", ("admin",))
    if not cur.fetchone():
        hashed = generate_password_hash("admin123")
        cur.execute("INSERT INTO users (username, password) VALUES (?, ?)", ("admin", hashed))

    conn.commit()
    conn.close()


# ---------- AUTH DECORATOR ----------
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


# ---------- ROUTES: AUTH ----------
@app.route("/", methods=["GET"])
def index():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")

        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        conn.close()

        if user and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            return redirect(url_for("dashboard"))
        else:
            return render_template("login.html", error="Username atau password salah!")

    return render_template("login.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")

        if not username or not password:
            return render_template("register.html", error="Semua field wajib diisi!")

        conn = get_db()
        existing = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        if existing:
            conn.close()
            return render_template("register.html", error="Username sudah digunakan!")

        hashed = generate_password_hash(password)
        conn.execute("INSERT INTO users (username, password) VALUES (?, ?)", (username, hashed))
        conn.commit()
        conn.close()
        return redirect(url_for("login"))

    return render_template("register.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# ---------- ROUTES: DASHBOARD ----------
@app.route("/dashboard")
@login_required
def dashboard():
    return render_template("dashboard.html", username=session.get("username"))


# ---------- API: TRANSAKSI (dipanggil oleh JavaScript) ----------
@app.route("/api/transaksi", methods=["GET"])
@login_required
def get_transaksi():
    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM transaksi WHERE user_id = ? ORDER BY tanggal DESC, id DESC",
        (session["user_id"],)
    ).fetchall()
    conn.close()

    data = [dict(row) for row in rows]

    total_masuk = sum(t["jumlah"] for t in data if t["jenis"] == "pemasukan")
    total_keluar = sum(t["jumlah"] for t in data if t["jenis"] == "pengeluaran")
    saldo = total_masuk - total_keluar

    return jsonify({
        "transaksi": data,
        "ringkasan": {
            "total_pemasukan": total_masuk,
            "total_pengeluaran": total_keluar,
            "saldo": saldo
        }
    })


@app.route("/api/transaksi", methods=["POST"])
@login_required
def tambah_transaksi():
    data = request.get_json()

    tanggal = data.get("tanggal") or datetime.now().strftime("%Y-%m-%d")
    keterangan = data.get("keterangan")
    kategori = data.get("kategori")
    jenis = data.get("jenis")
    jumlah = data.get("jumlah")

    if not all([keterangan, kategori, jenis, jumlah]):
        return jsonify({"error": "Semua field wajib diisi"}), 400

    conn = get_db()
    conn.execute(
        "INSERT INTO transaksi (user_id, tanggal, keterangan, kategori, jenis, jumlah) VALUES (?, ?, ?, ?, ?, ?)",
        (session["user_id"], tanggal, keterangan, kategori, jenis, float(jumlah))
    )
    conn.commit()
    conn.close()

    return jsonify({"success": True}), 201


@app.route("/api/transaksi/<int:id>", methods=["DELETE"])
@login_required
def hapus_transaksi(id):
    conn = get_db()
    conn.execute(
        "DELETE FROM transaksi WHERE id = ? AND user_id = ?",
        (id, session["user_id"])
    )
    conn.commit()
    conn.close()
    return jsonify({"success": True})


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
