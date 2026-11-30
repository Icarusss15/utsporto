import os
import sqlite3
from flask import g

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(BASE_DIR, "database.db")

def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db

def init_db():
    db = sqlite3.connect(DATABASE)
    db.executescript("""
    CREATE TABLE IF NOT EXISTS admins (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS profile (
        id INTEGER PRIMARY KEY CHECK(id=1),
        name TEXT NOT NULL DEFAULT 'Nama Kamu',
        headline TEXT DEFAULT 'Creative Portfolio',
        location TEXT DEFAULT '',
        email TEXT DEFAULT '',
        phone TEXT DEFAULT '',
        instagram TEXT DEFAULT '',
        linkedin TEXT DEFAULT '',
        about TEXT DEFAULT 'Tulis cerita singkat tentang dirimu di sini.',
        bio TEXT DEFAULT 'Selamat datang di portofolio saya.',
        photo TEXT DEFAULT ''
    );
    CREATE TABLE IF NOT EXISTS skills (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        level TEXT DEFAULT ''
    );
    CREATE TABLE IF NOT EXISTS projects (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        category TEXT DEFAULT '',
        description TEXT DEFAULT '',
        url TEXT DEFAULT '',
        image TEXT DEFAULT ''
    );
    CREATE TABLE IF NOT EXISTS experiences (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        role TEXT NOT NULL,
        organization TEXT DEFAULT '',
        period TEXT DEFAULT '',
        description TEXT DEFAULT ''
    );
    INSERT OR IGNORE INTO profile (id) VALUES (1);
    """)
    db.commit()
    db.close()
