# streamlit_auth.py
# Handles authentication and user management for CivicAI Streamlit integration

import sqlite3
import streamlit as st
from typing import Optional

DB_PATH = "users.db"

# --- DB SETUP ---
def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT NOT NULL UNIQUE,
        password TEXT NOT NULL,
        role TEXT NOT NULL DEFAULT 'user'
    )''')
    conn.commit()
    conn.close()

def register_user(name: str, email: str, password: str, role: str = 'user') -> Optional[str]:
    try:
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute("INSERT INTO users (name, email, password, role) VALUES (?, ?, ?, ?)", (name, email, password, role))
        conn.commit()
        conn.close()
        return None
    except sqlite3.IntegrityError:
        return "User already exists"

def register_mla(name: str, email: str, password: str) -> Optional[str]:
    return register_user(name, email, password, 'mla')

def register_admin(name: str, email: str, password: str) -> Optional[str]:
    return register_user(name, email, password, 'admin')

def authenticate_user(email: str, password: str) -> Optional[dict]:
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT id, name, email, role FROM users WHERE email=? AND password=?", (email, password))
    row = c.fetchone()
    conn.close()
    if row:
        return {"id": row[0], "name": row[1], "email": row[2], "role": row[3]}
    return None

def get_user_by_email(email: str) -> Optional[dict]:
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT id, name, email, role FROM users WHERE email=?", (email,))
    row = c.fetchone()
    conn.close()
    if row:
        return {"id": row[0], "name": row[1], "email": row[2], "role": row[3]}
    return None

init_db()
