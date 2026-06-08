"""
CivicAI — AI-Powered Civic Issue Reporting & Prioritization System
=================================================================
A Python + Data Science project that:
  • Lets citizens report civic issues (potholes, power cuts, garbage, etc.)
  • Uses NLP to auto-classify issue categories
  • Scores and prioritizes issues using a multi-factor algorithm
  • Provides analytics: trends, heatmaps, category breakdowns
  • Exposes a simple REST API via Flask
"""

import json, os, random
from datetime import datetime, timedelta
from flask import Flask, request, jsonify, render_template_string, session, redirect, url_for, send_from_directory
import sqlite3
import requests
from werkzeug.utils import secure_filename
from data_store import DataStore
from analyzer import IssueAnalyzer

app = Flask(__name__)
app.config["IMAGE_UPLOADS"] = "images"
app.config["ALLOWED_IMAGE_EXTENSIONS"] = ["JPEG", "JPG", "PNG", "GIF"]
app.config["MAX_IMAGE_FILESIZE"] = 0.5 * 1024 * 1024
app.secret_key = 'civicai_secret_key_2024'  # Change in production

db = DataStore("issues.json")
ai = IssueAnalyzer()

# District and Legislative Assembly Data - All 31 Districts of Karnataka
DISTRICTS = {
    "Bagalkot": [
        "Bagalkot", "Badami", "Bilagi", "Hungund", "Jamkhandi", "Mudhol", "Terdal"
    ],
    "Ballari": [
        "Ballari City", "Ballari Rural", "Sandur", "Kampli", "Siruguppa",
        "Kudligi", "Hospet", "Hagaribommanahalli", "Kottur", "Kurugodu"
    ],
    "Belagavi": [
        "Belagavi Uttar", "Belagavi Dakshin", "Belagavi Rural", "Athani",
        "Kagwad", "Gokak", "Raybag", "Bailhongal", "Khanapur", "Saundatti Yellamma"
    ],
    "Bengaluru Rural": [
        "Anekal", "Hoskote", "Devanahalli", "Nelamangala", "Doddaballapur",
        "Yelahanka Rural", "Channapatna", "Ramanagara", "Magadi", "Kanakapura"
    ],
    "Bengaluru Urban": [
        "Bangalore South", "Bangalore Central", "Bangalore North", 
        "Chickpet", "Shivajinagar", "Gandhinagar", "Rajajinagar", "Mahalakshmi Layout",
        "Padmanabhanagar", "Basavanagudi", "Vijayanagar", "Govindarajanagar",
        "Chamarajpet", "Dasarahalli", "Yelahanka", "K R Puram", "Bommanahalli",
        "BTM Layout", "Jayanagar", "Koramangala", "Whitefield", "Electronic City"
    ],
    "Bidar": [
        "Bidar", "Bhalki", "Humnabad", "Basavakalyan", "Aurad", "Chitgoppa", "Kamalnagar"
    ],
    "Chamarajanagar": [
        "Chamarajanagar", "Kollegal", "Hanur", "Gundlupet", "Yelandur", "Chinnada Nagalli"
    ],
    "Chikballapur": [
        "Chikballapur", "Bagepalli", "Gauribidanur", "Gudibanda", "Shidlaghatta", "Mulbagal"
    ],
    "Chikkamagaluru": [
        "Chikkamagaluru", "Kadur", "Tarikere", "Sringeri", "Narasimharajapura", "Mudigere"
    ],
    "Chitradurga": [
        "Chitradurga", "Hiriyur", "Hosadurga", "Molakalmuru", "Challakere", "Sira", "Nagamangala"
    ],
    "Dakshina Kannada": [
        "Mangaluru City North", "Mangaluru City South", "Mangaluru Rural",
        "Bantwal", "Puttur", "Sullia", "Moodbidri", "Ullal", "Surathkal"
    ],
    "Davangere": [
        "Davangere North", "Davangere South", "Jagalur", "Harihara", "Honnali", "Channagiri"
    ],
    "Dharwad": [
        "Hubballi-Dharwad Central", "Hubballi-Dharwad North", "Hubballi-Dharwad West",
        "Navalgund", "Nargund", "Kundgol", "Dharwad Rural", "Hubballi Rural"
    ],
    "Gadag": [
        "Gadag", "Ron", "Shirahatti", "Nargund", "Mundargi", "Lakshmeshwar"
    ],
    "Gulbarga": [
        "Kalaburagi Uttar", "Kalaburagi Dakshin", "Kalaburagi Rural", "Aland",
        "Jewargi", "Chincholi", "Sedam", "Shahapur", "Yadgir", "Wadi"
    ],
    "Hassan": [
        "Hassan", "Arkalgud", "Sakleshpur", "Belur", "Channarayapatna", "Holalkere", "Arsikere"
    ],
    "Haveri": [
        "Haveri", "Ranebennur", "Byadgi", "Shiggaon", "Shirahatti", "Hangal", "Kundgol", "Savanur"
    ],
    "Kodagu": [
        "Virajpet", "Madikeri", "Somwarpet"
    ],
    "Kolar": [
        "Kolar", "Bangarapet", "Srinivaspur", "Malur", "Mulbagal", "Kolar Gold Fields"
    ],
    "Koppal": [
        "Koppal", "Gangavati", "Kushtagi", "Yelburga", "Kanakagiri", "Sindhanur"
    ],
    "Mandya": [
        "Mandya", "Maddur", "Malavalli", "Srirangapatna", "Nagamangala", "Krishnarajpet", "Pandavapura"
    ],
    "Mysuru": [
        "Mysore", "Chamundeshwari", "Krishnaraja", "Narasimharaja", 
        "Varuna", "T Narasipura", "Hunsur", "Piriyapatna", "K R Nagar", "Periyapatna"
    ],
    "Raichur": [
        "Raichur", "Devadurga", "Manvi", "Lingasugur", "Sindhanur", "Maski", "Sirwar"
    ],
    "Ramanagara": [
        "Ramanagara", "Channapatna", "Kanakapura", "Magadi", "Harohalli"
    ],
    "Shivamogga": [
        "Shivamogga City", "Shivamogga Rural", "Bhadravati", "Shikaripura",
        "Soraba", "Tirthahalli", "Nagara", "Thirthahalli", "Koppa", "Mundagod"
    ],
    "Tumakuru": [
        "Tumakuru City", "Tumakuru Rural", "Kunigal", "Sira", "Gubbi", "Koratagere", "Pavagada", "Madhugiri"
    ],
    "Udupi": [
        "Udupi", "Kaup", "Karkala", "Byndoor", "Kundapura"
    ],
    "Uttara Kannada": [
        "Karwar", "Ankola", "Kumta", "Honnavar", "Bhatkal", "Yellapur", "Sirsi", "Siddapur", "Mundgod"
    ],
    "Vijayanagara": [
        "Hospet", "Kampli", "Hagaribommanahalli", "Kottur", "Kurugodu", "Siruguppa", "Ballari Rural", "Ballari City"
    ],
    "Vijayapura": [
        "Vijayapura City", "Vijayapura Rural", "Basavana Bagevadi", "Muddebihal",
        "Sindagi", "Devar Hippargi", "Kolhar", "Nidagundi", "Babaleshwar", "Tikota"
    ],
    "Yadgir": [
        "Yadgir", "Shahapur", "Wadi", "Jewargi", "Surpur", "Gurmitkal"
    ]
}

# Grama Panchayat Data for each assembly
GRAMA_PANCHAYATS = {
    "Bangalore South": [
        "Jayanagar GP", "Basavanagudi GP", "Gandhinagar GP", "Chickpet GP", "Shivajinagar GP"
    ],
    "Bangalore Central": [
        "Shanthinagara GP", "Seshadripuram GP", "Malleshwaram GP", "Vijayanagar GP", "Rajajinagar GP"
    ],
    "Bangalore North": [
        "Yelahanka GP", "K R Puram GP", "Bommanahalli GP", "Hesaraghatta GP", "Dasarahalli GP"
    ],
    "Mysore": [
        "Mysore City GP", "Vijayanagar GP", "Nazarbad GP", "Lashkar Mohalla GP", "Chamundipuram GP"
    ],
    "Chamundeshwari": [
        "Hootagalli GP", "Bannimantap GP", "Kukkarahalli GP", "Srirampura GP", "Vijayanagar GP"
    ],
    "Krishnaraja": [
        "Krishnaraja GP", "Mandi GP", "Bannimantap GP", "Nazarbad GP", "Ittigegud GP"
    ],
    "Narasimharaja": [
        "Narasimharaja GP", "Udayagiri GP", "Vijayanagar GP", "J.P. Nagar GP", "Saraswathipuram GP"
    ],
    "Hubballi-Dharwad Central": [
        "Hubballi Central GP", "Dharwad Central GP", "Navanagar GP", "Keshwapur GP", "Vidyanagar GP"
    ],
    "Hubballi-Dharwad North": [
        "Hubballi North GP", "Dharwad North GP", "Amargol GP", "Gokul Road GP", "Unkal GP"
    ],
    "Hubballi-Dharwad West": [
        "Hubballi West GP", "Dharwad West GP", "Kusugal GP", "Garag GP", "Mannikatti GP"
    ],
    "Belagavi Uttar": [
        "Belagavi North GP", "Shahapur GP", "Khanapur GP", "Kakati GP", "Bailhongal GP"
    ],
    "Belagavi Dakshin": [
        "Belagavi South GP", "Gokak GP", "Raybag GP", "Athani GP", "Kagwad GP"
    ],
    "Kalaburagi Uttar": [
        "Kalaburagi North GP", "Jewargi GP", "Chincholi GP", "Sedam GP", "Shahapur GP"
    ],
    "Kalaburagi Dakshin": [
        "Kalaburagi South GP", "Aland GP", "Wadi GP", "Yadgir GP", "Gurmitkal GP"
    ],
    "Mangaluru City North": [
        "Mangaluru North GP", "Surathkal GP", "Mulky GP", "Kavoor GP", "Bajpe GP"
    ],
    "Mangaluru City South": [
        "Mangaluru South GP", "Ullal GP", "Konaje GP", "Derebail GP", "Kulshekar GP"
    ],
    "Mangaluru Rural": [
        "Bantwal GP", "Puttur GP", "Sullia GP", "Moodbidri GP", "Vittla GP"
    ],
    "Ballari City": [
        "Ballari City GP", "Cantonment GP", "Kuntegaddi GP", "Gandhinagar GP", "Vijayanagara GP"
    ],
    "Ballari Rural": [
        "Ballari Rural GP", "Sandur GP", "Kampli GP", "Siruguppa GP", "Kudligi GP"
    ],
    "Vijayapura City": [
        "Vijayapura City GP", "Cantonment GP", "Tikota GP", "Babaleshwar GP", "Kolhar GP"
    ],
    "Vijayapura Rural": [
        "Vijayapura Rural GP", "Basavana Bagevadi GP", "Muddebihal GP", "Sindagi GP", "Devar Hippargi GP"
    ],
    "Shivamogga City": [
        "Shivamogga City GP", "Bhadravati GP", "Narasimharajapura GP", "Shikaripura GP", "Soraba GP"
    ],
    "Shivamogga Rural": [
        "Shivamogga Rural GP", "Tirthahalli GP", "Nagara GP", "Koppa GP", "Mundagod GP"
    ],
    "Soraba": [
        "Agasanahalli", "Andige", "Bennuru", "Bharangi", "Biluvani", "Chandragutti", "Chitturu", "Duguru", "Dyavanahalli", "Ennekoppa", "Gendla", "Gudavi", "Hanchi", "Harishi", "Hechhe", "Heggodu", "Hosabale", "Huruli", "Induvalli", "Jade", "Katuvalli", "Kuppagadde", "Mavali", "Mudidoddikoppa", "Mutuguppe", "Nisarani", "Nyarshi", "Shakunavalli", "Shigga", "Talagadde", "Tatturu", "Tavanandi", "Thelagunda", "Udri", "Ulavi"
    ],
    "Tumakuru City": [
        "Tumakuru City GP", "Tumakuru North GP", "Tumakuru South GP", "Kyathsandra GP", "Gubbi GP"
    ],
    "Tumakuru Rural": [
        "Tumakuru Rural GP", "Kunigal GP", "Sira GP", "Koratagere GP", "Pavagada GP"
    ],
    "Mandya": [
        "Mandya City GP", "Maddur GP", "Malavalli GP", "Srirangapatna GP", "Nagamangala GP"
    ],
    "Channapatna": [
        "Channapatna GP", "Ramanagara GP", "Kanakapura GP", "Magadi GP", "Harohalli GP"
    ],
    "Kolar": [
        "Kolar City GP", "Bangarapet GP", "Srinivaspur GP", "Malur GP", "Mulbagal GP"
    ],
    "Bidar": [
        "Bidar City GP", "Bhalki GP", "Humnabad GP", "Basavakalyan GP", "Aurad GP"
    ],
    "Raichur": [
        "Raichur City GP", "Devadurga GP", "Manvi GP", "Lingasugur GP", "Sindhanur GP"
    ],
    "Default": [
        "Gram Panchayat 1", "Gram Panchayat 2", "Gram Panchayat 3", "Gram Panchayat 4", "Gram Panchayat 5"
    ]
}

# --- AUTHENTICATION SETUP ---
DB_PATH = "users.db"

def init_auth_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT NOT NULL UNIQUE,
        password TEXT DEFAULT NULL,
        role TEXT NOT NULL DEFAULT 'user',
        image_path TEXT DEFAULT NULL,
        google_id TEXT DEFAULT NULL,
        google_picture TEXT DEFAULT NULL,
        auth_provider TEXT DEFAULT 'email',
        district TEXT DEFAULT NULL,
        assembly TEXT DEFAULT NULL
    )''')
    conn.commit()
    
    # Add new columns if they don't exist (for existing databases)
    c.execute("PRAGMA table_info(users)")
    columns = [column[1] for column in c.fetchall()]
    
    if 'image_path' not in columns:
        c.execute("ALTER TABLE users ADD COLUMN image_path TEXT DEFAULT NULL")
        conn.commit()
    
    if 'google_id' not in columns:
        c.execute("ALTER TABLE users ADD COLUMN google_id TEXT DEFAULT NULL")
        conn.commit()
        
    if 'google_picture' not in columns:
        c.execute("ALTER TABLE users ADD COLUMN google_picture TEXT DEFAULT NULL")
        conn.commit()
        
    if 'district' not in columns:
        c.execute("ALTER TABLE users ADD COLUMN district TEXT DEFAULT NULL")
        conn.commit()
        
    if 'assembly' not in columns:
        c.execute("ALTER TABLE users ADD COLUMN assembly TEXT DEFAULT NULL")
        conn.commit()
        
    # Create votes table for tracking user likes/dislikes
    c.execute('''CREATE TABLE IF NOT EXISTS votes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        issue_id INTEGER NOT NULL,
        vote_type TEXT NOT NULL CHECK(vote_type IN ('like', 'dislike')),
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(user_id, issue_id)
    )''')
    
    if 'auth_provider' not in columns:
        c.execute("ALTER TABLE users ADD COLUMN auth_provider TEXT DEFAULT 'email'")
        conn.commit()
    
    # Create predefined MLA user if not exists
    c.execute("SELECT id FROM users WHERE email='mlasoraba'")
    if not c.fetchone():
        c.execute("INSERT INTO users (name, email, password, role, image_path, auth_provider) VALUES (?, ?, ?, ?, ?, ?)", 
                 ("Madhu Bangarappa", "mlasoraba", "mla@soraba", 'mla', 'mlasorabaimage.jpg', 'email'))
        conn.commit()
    
    conn.close()

init_auth_db()

def register_user(name, email, password=None, role='user', image_path=None, google_id=None, google_picture=None, auth_provider='email', district=None, assembly=None):
    try:
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute("INSERT INTO users (name, email, password, role, image_path, google_id, google_picture, auth_provider, district, assembly) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", 
                 (name, email, password, role, image_path, google_id, google_picture, auth_provider, district, assembly))
        conn.commit()
        conn.close()
        return None
    except sqlite3.IntegrityError:
        return "Email already registered"

def allowed_image(filename):
    if not "." in filename:
        return False
    ext = filename.rsplit(".", 1)[1]
    if ext.upper() in app.config["ALLOWED_IMAGE_EXTENSIONS"]:
        return True
    else:
        return False

def handle_image_upload(image_file):
    if image_file and allowed_image(image_file.filename):
        filename = secure_filename(image_file.filename)
        # Add timestamp to make filename unique
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{timestamp}_{filename}"
        
        # Create uploads directory if it doesn't exist
        if not os.path.exists(app.config["IMAGE_UPLOADS"]):
            os.makedirs(app.config["IMAGE_UPLOADS"])
        
        image_path = os.path.join(app.config["IMAGE_UPLOADS"], filename)
        image_file.save(image_path)
        return filename
    return None

def handle_issue_image_upload(image_file):
    """Handle image uploads for issues"""
    if image_file and allowed_image(image_file.filename):
        filename = secure_filename(image_file.filename)
        # Add timestamp and issue prefix to make filename unique
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"issue_{timestamp}_{filename}"
        
        # Create issue images directory if it doesn't exist
        issue_images_dir = "issue_images"
        if not os.path.exists(issue_images_dir):
            os.makedirs(issue_images_dir)
        
        image_path = os.path.join(issue_images_dir, filename)
        image_file.save(image_path)
        return filename
    return None

def authenticate_user(email, password=None):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    if password:
        c.execute("SELECT id, name, email, role, image_path, google_picture, auth_provider, district, assembly FROM users WHERE email=? AND password=?", (email, password))
    else:
        c.execute("SELECT id, name, email, role, image_path, google_picture, auth_provider, district, assembly FROM users WHERE email=?", (email,))
    row = c.fetchone()
    conn.close()
    if row:
        return {"id": row[0], "name": row[1], "email": row[2], "role": row[3], "image_path": row[4], "google_picture": row[5], "auth_provider": row[6], "district": row[7], "assembly": row[8]}
    return None

def login_required(f):
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login_page'))
        return f(*args, **kwargs)
    return decorated_function

def role_required(required_role):
    def decorator(f):
        from functools import wraps
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'user_role' not in session or session['user_role'] != required_role:
                return jsonify({"error": "Access denied"}), 403
            return f(*args, **kwargs)
        return decorated_function
    return decorator


# ─── HTML UI (single-file for simplicity) ────────────────────────────────────
UI = open("ui.html", encoding="utf-8").read()

# ─── MLA DASHBOARD UI ──────────────────────────────────────────────────────
MLA_UI = '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8"/>
    <meta name="viewport" content="width=device-width,initial-scale=1"/>
    <title>CivicAI — MLA Dashboard - {{ user_name }}</title>
    <link href="https://fonts.googleapis.com/css2?family=Fraunces:wght@400;600;700;900&family=Outfit:wght@300;400;500;600&display=swap" rel="stylesheet"/>
    <style>
        *,*::before,*::after{box-sizing:border-box;margin:0;padding:0}
        :root{
          --bg:#f5f0e8;--bg2:#ede7d9;--bg3:#e2d9c8;
          --ink:#1c1a15;--ink2:#4a4535;--muted:#8c8470;
          --accent:#d4501a;--accent2:#e8722a;
          --green:#2d7a4f;--blue:#1a5fa8;--amber:#c48a00;
          --red:#b91c1c;--purple:#6b3fa0;
          --card:#ffffff;--border:#d6cfc0;
          --shadow:0 2px 12px rgba(28,26,21,.08);
        }
        html,body{min-height:100vh;font-family:'Outfit',sans-serif;background:var(--bg);color:var(--ink)}
        
        /* Navigation */
        nav{background:var(--ink);padding:0 2.5rem;display:flex;align-items:center;
            justify-content:space-between;height:60px;position:sticky;top:0;z-index:100}
        .nav-brand{font-family:'Fraunces',serif;font-size:1.3rem;font-weight:900;color:#fff;
          display:flex;align-items:center;gap:10px;letter-spacing:.5px}
        .nav-brand span{color:var(--accent2)}
        .nav-right{font-size:.72rem;color:rgba(255,255,255,.4);font-family:monospace;white-space:nowrap}
        
        /* Layout */
        .dashboard{max-width:1400px;margin:0 auto;padding:2rem}
        .dashboard-header{display:flex;align-items:center;gap:2rem;margin-bottom:2rem}
        .mla-profile{display:flex;align-items:center;gap:1.5rem}
        .mla-image{width:80px;height:80px;border-radius:50%;object-fit:cover;border:3px solid var(--amber)}
        .mla-info h1{font-family:'Fraunces',serif;font-size:1.8rem;font-weight:900;color:var(--ink);margin-bottom:0.25rem}
        .mla-info p{color:var(--muted);font-size:0.9rem}
        
        /* Stats Grid */
        .stats-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:1.5rem;margin-bottom:2rem}
        .stat-card{background:var(--card);border:1px solid var(--border);border-radius:14px;padding:1.5rem;box-shadow:var(--shadow)}
        .stat-value{font-family:'Fraunces',serif;font-size:2.5rem;font-weight:700;color:var(--amber);margin-bottom:0.5rem}
        .stat-label{font-size:0.8rem;color:var(--muted);text-transform:uppercase;letter-spacing:1px}
        
        /* Top Issues */
        .top-issues{background:var(--card);border:1px solid var(--border);border-radius:14px;padding:1.5rem;box-shadow:var(--shadow)}
        .top-issues h2{font-family:'Fraunces',serif;font-size:1.5rem;font-weight:700;color:var(--ink);margin-bottom:1.5rem}
        .issue-list{display:flex;flex-direction:column;gap:1rem}
        .issue-item{background:var(--bg);border:1px solid var(--border);border-radius:8px;padding:1rem;display:flex;align-items:center;gap:1rem}
        .priority-badge{background:var(--red);color:white;padding:0.25rem 0.5rem;border-radius:4px;font-size:0.7rem;font-weight:600}
        .priority-high{background:var(--amber)}
        .priority-medium{background:var(--blue)}
        .priority-low{background:var(--green)}
        .issue-content{flex:1}
        .issue-title{font-weight:600;color:var(--ink);margin-bottom:0.25rem}
        .issue-meta{font-size:0.8rem;color:var(--muted)}
        .issue-actions{display:flex;gap:0.5rem}
        .btn-small{padding:0.25rem 0.75rem;font-size:0.75rem;border:none;border-radius:4px;cursor:pointer}
        .btn-update{background:var(--blue);color:white}
        .btn-view{background:var(--bg2);color:var(--ink)}
        
        /* Logout Button */
        .logout-btn{background:var(--red);color:white;border:none;border-radius:4px;padding:0.5rem 1rem;cursor:pointer;font-size:0.8rem}
        .logout-btn:hover{background:#991b1b}
        
        @media (max-width:768px){
            .dashboard{padding:1rem}
            .dashboard-header{flex-direction:column;align-items:flex-start}
            .stats-grid{grid-template-columns:1fr}
        }
    </style>
</head>
<body>
    <nav>
        <div class="nav-brand">Civic<span>AI</span></div>
        <div class="nav-right">
            <span>{{ user_name }} (MLA)</span>
            <button onclick="logout()" class="logout-btn" style="margin-left:1rem">Logout</button>
        </div>
    </nav>

    <div class="dashboard">
        <div class="dashboard-header">
            <div class="mla-profile">
                <img src="https://via.placeholder.com/80x80/amber/white?text=MB" alt="Madhu Bangarappa" class="mla-image" id="mlaImage">
                <div class="mla-info">
                    <h1>{{ user_name }}</h1>
                    <p>Member of Legislative Assembly • Soraba Constituency</p>
                </div>
            </div>
        </div>

        <div class="stats-grid">
            <div class="stat-card">
                <div class="stat-value">{{ total_issues }}</div>
                <div class="stat-label">Total Issues Reported</div>
            </div>
            <div class="stat-card">
                <div class="stat-value">{{ open_count }}</div>
                <div class="stat-label">Open Issues</div>
            </div>
            <div class="stat-card">
                <div class="stat-value">{{ in_progress_count }}</div>
                <div class="stat-label">In Progress</div>
            </div>
            <div class="stat-card">
                <div class="stat-value">{{ resolved_count }}</div>
                <div class="stat-label">Resolved</div>
            </div>
        </div>

        <div class="top-issues">
            <h2>🔴 Top 10 Priority Issues Requiring Attention</h2>
            <div class="issue-list">
                {% for issue in top_priority_issues %}
                <div class="issue-item">
                    <div class="priority-badge priority-{{ 'high' if issue.priority_score >= 70 else 'medium' if issue.priority_score >= 40 else 'low' }}">
                        {{ issue.priority_score }}
                    </div>
                    <div class="issue-content">
                        <div class="issue-title">{{ issue.title }}</div>
                        <div class="issue-meta">
                            📍 {{ issue.location }} • {{ issue.ward }} • {{ issue.category }}
                        </div>
                    </div>
                    <div class="issue-actions">
                        <button class="btn-small btn-update" onclick="updateIssueStatus({{ issue.id }}, 'In Progress')">Start Work</button>
                        <button class="btn-small btn-view" onclick="viewIssue({{ issue.id }})">View</button>
                    </div>
                </div>
                {% endfor %}
            </div>
        </div>
    </div>

    <script>
        // Try to load actual MLA image if it exists
        document.addEventListener('DOMContentLoaded', function() {
            const img = document.getElementById('mlaImage');
            const testImg = new Image();
            testImg.onload = function() {
                img.src = '/mlasorabaimage.jpg';
            };
            testImg.onerror = function() {
                // Keep placeholder image
            };
            testImg.src = '/mlasorabaimage.jpg';
        });
        
        function logout() {
            if (confirm('Are you sure you want to logout?')) {
                window.location.href = '/logout';
            }
        }
        
        function updateIssueStatus(issueId, status) {
            fetch(`/api/issues/${issueId}/status`, {
                method: 'PATCH',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ status: status })
            })
            .then(response => response.json())
            .then(data => {
                alert(`Issue ${issueId} status updated to ${status}`);
                location.reload();
            })
            .catch(error => {
                alert('Error updating issue status');
            });
        }
        
        function viewIssue(issueId) {
            // This could open a modal or navigate to issue details
            alert(`Viewing issue ${issueId} - Details page can be implemented here`);
        }
    </script>
</body>
</html>
'''


# ─── AUTHENTICATION ROUTES ────────────────────────────────────────────────────
@app.route("/")
def index():
    if 'user_id' not in session:
        return redirect(url_for('login_page'))
    
    # Redirect MLA users to separate dashboard
    if session.get('user_role') == 'mla':
        return redirect(url_for('mla_dashboard'))
    
    return render_template_string(UI)

@app.route("/login")
def login_page():
    return '''
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8"/>
        <meta name="viewport" content="width=device-width,initial-scale=1"/>
        <title>CivicAI — Login</title>
        <link href="https://fonts.googleapis.com/css2?family=Fraunces:wght@400;600;700;900&family=Outfit:wght@300;400;500;600&display=swap" rel="stylesheet"/>
        <style>
            *,*::before,*::after{box-sizing:border-box;margin:0;padding:0}
            :root{
              --bg:#f5f0e8;--bg2:#ede7d9;--bg3:#e2d9c8;
              --ink:#1c1a15;--ink2:#4a4535;--muted:#8c8470;
              --accent:#d4501a;--accent2:#e8722a;
              --green:#2d7a4f;--blue:#1a5fa8;--amber:#c48a00;
              --red:#b91c1c;--purple:#6b3fa0;
              --card:#ffffff;--border:#d6cfc0;
              --shadow:0 2px 12px rgba(28,26,21,.08);
            }
            html,body{min-height:100vh;font-family:'Outfit',sans-serif;background:var(--bg);color:var(--ink)}
            body { display: flex; align-items: center; justify-content: center; padding: 2rem; }
            
            .login-container {
                background: var(--card);
                border: 1px solid var(--border);
                border-radius: 14px;
                padding: 2.5rem;
                box-shadow: var(--shadow);
                width: 100%;
                max-width: 480px;
            }
            
            .login-header {
                text-align: center;
                margin-bottom: 2rem;
            }
            
            .login-header h1 {
                font-family: 'Fraunces', serif;
                font-size: 2rem;
                font-weight: 900;
                color: var(--ink);
                margin-bottom: 0.5rem;
                line-height: 1.2;
            }
            
            .login-header h1 span {
                color: var(--accent2);
            }
            
            .login-header p {
                color: var(--muted);
                font-size: 0.9rem;
                line-height: 1.6;
            }
            
            .form-group { margin-bottom: 1.5rem; }
            
            .form-group label {
                display: block;
                font-size: 0.72rem;
                font-weight: 600;
                letter-spacing: 1.2px;
                text-transform: uppercase;
                color: var(--ink2);
                margin-bottom: 0.45rem;
            }
            
            .form-group input {
                width: 100%;
                background: var(--bg);
                border: 1px solid var(--border);
                border-radius: 8px;
                padding: 0.75rem 1rem;
                font-family: 'Outfit', sans-serif;
                font-size: 0.9rem;
                color: var(--ink);
                transition: all 0.2s ease;
            }
            
            .form-group input:focus {
                outline: none;
                border-color: var(--accent2);
                box-shadow: 0 0 0 3px rgba(212, 80, 26, 0.1);
            }
            
            .btn {
                background: var(--accent);
                color: white;
                border: none;
                border-radius: 8px;
                padding: 0.75rem 1.5rem;
                font-family: 'Outfit', sans-serif;
                font-size: 0.9rem;
                font-weight: 600;
                cursor: pointer;
                transition: all 0.2s ease;
                text-decoration: none;
                display: inline-block;
                text-align: center;
            }
            
            .btn:hover {
                background: var(--accent2);
                transform: translateY(-1px);
                box-shadow: 0 4px 12px rgba(212, 80, 26, 0.2);
            }
            
            .btn-primary {
                background: var(--accent);
                color: white;
                width: 100%;
                margin-bottom: 1.5rem;
            }
            
            .btn-primary:hover {
                background: var(--accent2);
            }
            
            .btn-secondary {
                background: var(--bg2);
                color: var(--ink);
                margin-right: 0.5rem;
                margin-bottom: 0.5rem;
            }
            
            .btn-secondary:hover {
                background: var(--bg3);
                color: var(--ink);
            }
            
            .button-group {
                display: flex;
                flex-wrap: wrap;
                gap: 0.5rem;
                margin-top: 1.5rem;
                padding-top: 1.5rem;
                border-top: 1px solid var(--border);
            }
            
            .divider {
                text-align: center;
                margin: 1.5rem 0;
                position: relative;
            }
            
            .divider::before {
                content: '';
                position: absolute;
                top: 50%;
                left: 0;
                right: 0;
                height: 1px;
                background: var(--border);
            }
            
            .divider span {
                background: var(--card);
                padding: 0 1rem;
                color: var(--muted);
                font-size: 0.8rem;
                font-weight: 500;
                position: relative;
            }
            
            @media (max-width: 640px) {
                body { padding: 1rem; }
                .login-container { padding: 2rem 1.5rem; }
                .button-group { flex-direction: column; }
                .btn-secondary { width: 100%; margin-right: 0; }
            }
        </style>
    </head>
    <body>
        <div class="login-container">
            <div class="login-header">
                <h1>Civic<span>AI</span></h1>
                <p>AI-Powered Civic Issue Reporting & Prioritization System</p>
            </div>
            
            <form method="post" action="/auth/login">
                <div class="form-group">
                    <label for="email">Email or Mobile</label>
                    <input type="text" id="email" name="email" required placeholder="Enter your email or mobile number">
                </div>
                <div class="form-group">
                    <label for="password">Password</label>
                    <input type="password" id="password" name="password" required placeholder="Enter your password">
                </div>
                <button type="submit" class="btn btn-primary">Sign In</button>
            </form>
            
            <div class="divider">
                <span>New to CivicAI?</span>
            </div>
            
            <div class="button-group">
                <a href="/register" class="btn btn-secondary">Register Now</a>
                <a href="/mla-login" class="btn btn-secondary">MLA Login</a>
                <a href="/register/admin" class="btn btn-secondary">Admin Login</a>
            </div>
        </div>
    </body>
    </html>
    '''

@app.route("/register")
def register_page():
    return '''
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8"/>
        <meta name="viewport" content="width=device-width,initial-scale=1"/>
        <title>CivicAI — Register</title>
        <link href="https://fonts.googleapis.com/css2?family=Fraunces:wght@400;600;700;900&family=Outfit:wght@300;400;500;600&display=swap" rel="stylesheet"/>
        <style>
            *,*::before,*::after{box-sizing:border-box;margin:0;padding:0}
            :root{
              --bg:#f5f0e8;--bg2:#ede7d9;--bg3:#e2d9c8;
              --ink:#1c1a15;--ink2:#4a4535;--muted:#8c8470;
              --accent:#d4501a;--accent2:#e8722a;
              --green:#2d7a4f;--blue:#1a5fa8;--amber:#c48a00;
              --red:#b91c1c;--purple:#6b3fa0;
              --card:#ffffff;--border:#d6cfc0;
              --shadow:0 2px 12px rgba(28,26,21,.08);
            }
            html,body{min-height:100vh;font-family:'Outfit',sans-serif;background:var(--bg);color:var(--ink)}
            body { display: flex; align-items: center; justify-content: center; padding: 2rem; }
            
            .register-container {
                background: var(--card);
                border: 1px solid var(--border);
                border-radius: 14px;
                padding: 2.5rem;
                box-shadow: var(--shadow);
                width: 100%;
                max-width: 480px;
            }
            
            .register-header {
                text-align: center;
                margin-bottom: 2rem;
            }
            
            .register-header h1 {
                font-family: 'Fraunces', serif;
                font-size: 2rem;
                font-weight: 900;
                color: var(--ink);
                margin-bottom: 0.5rem;
                line-height: 1.2;
            }
            
            .register-header h1 span {
                color: var(--accent2);
            }
            
            .register-header p {
                color: var(--muted);
                font-size: 0.9rem;
                line-height: 1.6;
            }
            
            .form-group { margin-bottom: 1.5rem; }
            
            .form-group label {
                display: block;
                font-size: 0.72rem;
                font-weight: 600;
                letter-spacing: 1.2px;
                text-transform: uppercase;
                color: var(--ink2);
                margin-bottom: 0.45rem;
            }
            
            .form-group input {
                width: 100%;
                background: var(--bg);
                border: 1px solid var(--border);
                border-radius: 8px;
                padding: 0.75rem 1rem;
                font-family: 'Outfit', sans-serif;
                font-size: 0.9rem;
                color: var(--ink);
                transition: all 0.2s ease;
            }
            
            .form-group input:focus {
                outline: none;
                border-color: var(--accent2);
                box-shadow: 0 0 0 3px rgba(212, 80, 26, 0.1);
            }
            
            .btn {
                background: var(--green);
                color: white;
                border: none;
                border-radius: 8px;
                padding: 0.75rem 1.5rem;
                font-family: 'Outfit', sans-serif;
                font-size: 0.9rem;
                font-weight: 600;
                cursor: pointer;
                transition: all 0.2s ease;
                text-decoration: none;
                display: inline-block;
                text-align: center;
            }
            
            .btn:hover {
                background: #236340;
                transform: translateY(-1px);
                box-shadow: 0 4px 12px rgba(45, 122, 79, 0.2);
            }
            
            .btn-primary {
                background: var(--green);
                color: white;
                width: 100%;
                margin-bottom: 1.5rem;
            }
            
            .btn-primary:hover {
                background: #236340;
            }
            
            .btn-secondary {
                background: var(--bg2);
                color: var(--ink);
                width: 100%;
            }
            
            .btn-secondary:hover {
                background: var(--bg3);
                color: var(--ink);
            }
            
            .back-link {
                text-align: center;
                margin-top: 1.5rem;
            }
            
            @media (max-width: 640px) {
                body { padding: 1rem; }
                .register-container { padding: 2rem 1.5rem; }
            }
        </style>
    </head>
    <body>
        <div class="register-container">
            <div class="register-header">
                <h1>Civic<span>AI</span></h1>
                <p>Create your citizen account to report civic issues</p>
            </div>
            
            <form method="post" action="/auth/register" enctype="multipart/form-data">
                <div class="form-group">
                    <label for="name">Full Name</label>
                    <input type="text" id="name" name="name" required placeholder="Enter your full name">
                </div>
                <div class="form-group">
                    <label for="email">Email Address</label>
                    <input type="text" id="email" name="email" required placeholder="Enter your email address">
                </div>
                <div class="form-group">
                    <label for="password">Password</label>
                    <input type="password" id="password" name="password" required placeholder="Create a secure password">
                </div>
                <div class="form-group">
                    <label for="district">District</label>
                    <select id="district" name="district" required onchange="updateAssemblies()" style="width: 100%; background: var(--bg); border: 1px solid var(--border); border-radius: 8px; padding: 0.75rem 1rem; font-family: 'Outfit', sans-serif; font-size: 0.9rem; color: var(--ink);">
                        <option value="">Select your district</option>
                    </select>
                </div>
                <div class="form-group">
                    <label for="assembly">Legislative Assembly</label>
                    <select id="assembly" name="assembly" required disabled style="width: 100%; background: var(--bg); border: 1px solid var(--border); border-radius: 8px; padding: 0.75rem 1rem; font-family: 'Outfit', sans-serif; font-size: 0.9rem; color: var(--ink);">
                        <option value="">Select district first</option>
                    </select>
                </div>
                <div class="form-group">
                    <label for="image">Profile Image (Optional)</label>
                    <input type="file" id="image" name="image" accept="image/*" style="width: 100%; background: var(--bg); border: 1px solid var(--border); border-radius: 8px; padding: 0.75rem 1rem; font-family: 'Outfit', sans-serif; font-size: 0.9rem; color: var(--ink);">
                    <small style="color: var(--muted); font-size: 0.7rem; margin-top: 0.25rem; display: block;">Upload a profile picture (JPEG, JPG, PNG, GIF - Max 500KB)</small>
                </div>
                <button type="submit" class="btn btn-primary">Register Account</button>
            </form>
            
            <div class="back-link">
                <a href="/login" class="btn btn-secondary">← Back to Login</a>
            </div>
        </div>
        
        <script>
            // Load districts on page load
            async function loadDistricts() {
                try {
                    const response = await fetch('/api/districts');
                    const districts = await response.json();
                    const districtSelect = document.getElementById('district');
                    
                    districts.forEach(district => {
                        const option = document.createElement('option');
                        option.value = district;
                        option.textContent = district;
                        districtSelect.appendChild(option);
                    });
                } catch (error) {
                    console.error('Error loading districts:', error);
                }
            }
            
            // Update assemblies based on selected district
            async function updateAssemblies() {
                const districtSelect = document.getElementById('district');
                const assemblySelect = document.getElementById('assembly');
                const selectedDistrict = districtSelect.value;
                
                // Clear current assemblies
                assemblySelect.innerHTML = '<option value="">Loading assemblies...</option>';
                assemblySelect.disabled = true;
                
                if (selectedDistrict) {
                    try {
                        const response = await fetch(`/api/assemblies/${encodeURIComponent(selectedDistrict)}`);
                        const assemblies = await response.json();
                        
                        assemblySelect.innerHTML = '<option value="">Select your assembly</option>';
                        assemblies.forEach(assembly => {
                            const option = document.createElement('option');
                            option.value = assembly;
                            option.textContent = assembly;
                            assemblySelect.appendChild(option);
                        });
                        
                        assemblySelect.disabled = false;
                    } catch (error) {
                        console.error('Error loading assemblies:', error);
                        assemblySelect.innerHTML = '<option value="">Error loading assemblies</option>';
                    }
                } else {
                    assemblySelect.innerHTML = '<option value="">Select district first</option>';
                    assemblySelect.disabled = true;
                }
            }
            
            // Initialize on page load
            document.addEventListener('DOMContentLoaded', loadDistricts);
        </script>
    </body>
    </html>
    '''

@app.route("/mla-login")
def mla_login_page():
    return '''
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8"/>
        <meta name="viewport" content="width=device-width,initial-scale=1"/>
        <title>CivicAI — MLA Login</title>
        <link href="https://fonts.googleapis.com/css2?family=Fraunces:wght@400;600;700;900&family=Outfit:wght@300;400;500;600&display=swap" rel="stylesheet"/>
        <style>
            *,*::before,*::after{box-sizing:border-box;margin:0;padding:0}
            :root{
              --bg:#f5f0e8;--bg2:#ede7d9;--bg3:#e2d9c8;
              --ink:#1c1a15;--ink2:#4a4535;--muted:#8c8470;
              --accent:#d4501a;--accent2:#e8722a;
              --green:#2d7a4f;--blue:#1a5fa8;--amber:#c48a00;
              --red:#b91c1c;--purple:#6b3fa0;
              --card:#ffffff;--border:#d6cfc0;
              --shadow:0 2px 12px rgba(28,26,21,.08);
            }
            html,body{min-height:100vh;font-family:'Outfit',sans-serif;background:var(--bg);color:var(--ink)}
            body { display: flex; align-items: center; justify-content: center; padding: 2rem; }
            
            .login-container {
                background: var(--card);
                border: 1px solid var(--border);
                border-radius: 14px;
                padding: 2.5rem;
                box-shadow: var(--shadow);
                width: 100%;
                max-width: 480px;
            }
            
            .login-header {
                text-align: center;
                margin-bottom: 2rem;
            }
            
            .login-header h1 {
                font-family: 'Fraunces', serif;
                font-size: 2rem;
                font-weight: 900;
                color: var(--ink);
                margin-bottom: 0.5rem;
                line-height: 1.2;
            }
            
            .login-header h1 span {
                color: var(--accent2);
            }
            
            .login-header p {
                color: var(--muted);
                font-size: 0.9rem;
                line-height: 1.6;
            }
            
            .mla-info {
                background: var(--bg2);
                border-left: 4px solid var(--amber);
                padding: 1rem;
                margin-bottom: 1.5rem;
                border-radius: 0 8px 8px 0;
            }
            
            .mla-info h3 {
                font-family: 'Fraunces', serif;
                font-size: 1.1rem;
                color: var(--amber);
                margin-bottom: 0.5rem;
            }
            
            .mla-info p {
                font-size: 0.8rem;
                color: var(--ink2);
                line-height: 1.5;
            }
            
            .form-group { margin-bottom: 1.5rem; }
            
            .form-group label {
                display: block;
                font-size: 0.72rem;
                font-weight: 600;
                letter-spacing: 1.2px;
                text-transform: uppercase;
                color: var(--ink2);
                margin-bottom: 0.45rem;
            }
            
            .form-group input {
                width: 100%;
                background: var(--bg);
                border: 1px solid var(--border);
                border-radius: 8px;
                padding: 0.75rem 1rem;
                font-family: 'Outfit', sans-serif;
                font-size: 0.9rem;
                color: var(--ink);
                transition: all 0.2s ease;
            }
            
            .form-group input:focus {
                outline: none;
                border-color: var(--accent2);
                box-shadow: 0 0 0 3px rgba(212, 80, 26, 0.1);
            }
            
            .btn {
                background: var(--amber);
                color: white;
                border: none;
                border-radius: 8px;
                padding: 0.75rem 1.5rem;
                font-family: 'Outfit', sans-serif;
                font-size: 0.9rem;
                font-weight: 600;
                cursor: pointer;
                transition: all 0.2s ease;
                text-decoration: none;
                display: inline-block;
                text-align: center;
            }
            
            .btn:hover {
                background: #a67500;
                transform: translateY(-1px);
                box-shadow: 0 4px 12px rgba(196, 138, 0, 0.2);
            }
            
            .btn-primary {
                background: var(--amber);
                color: white;
                width: 100%;
                margin-bottom: 1.5rem;
            }
            
            .btn-primary:hover {
                background: #a67500;
            }
            
            .btn-secondary {
                background: var(--bg2);
                color: var(--ink);
                width: 100%;
            }
            
            .btn-secondary:hover {
                background: var(--bg3);
                color: var(--ink);
            }
            
            .back-link {
                text-align: center;
                margin-top: 1.5rem;
            }
            
            @media (max-width: 640px) {
                body { padding: 1rem; }
                .login-container { padding: 2rem 1.5rem; }
            }
        </style>
    </head>
    <body>
        <div class="login-container">
            <div class="login-header">
                <h1>Civic<span>AI</span></h1>
                <p>MLA Portal - Soraba Constituency</p>
            </div>
            
            <div class="mla-info">
                <h3>🏛️ Welcome, Honorable MLA</h3>
                <p>Access your constituency dashboard to view and manage civic issues reported by citizens.</p>
            </div>
            
            <form method="post" action="/auth/login">
                <div class="form-group">
                    <label for="email">MLA Login ID</label>
                    <input type="text" id="email" name="email" required placeholder="mlasoraba" value="mlasoraba">
                </div>
                <div class="form-group">
                    <label for="password">Password</label>
                    <input type="password" id="password" name="password" required placeholder="Enter your MLA password">
                </div>
                <button type="submit" class="btn btn-primary">Access MLA Dashboard</button>
            </form>
            
            <div class="back-link">
                <a href="/login" class="btn btn-secondary">← Back to Main Login</a>
            </div>
        </div>
    </body>
    </html>
    '''

@app.route("/register/admin")
def admin_register_page():
    return '''
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8"/>
        <meta name="viewport" content="width=device-width,initial-scale=1"/>
        <title>CivicAI — Admin Registration</title>
        <link href="https://fonts.googleapis.com/css2?family=Fraunces:wght@400;600;700;900&family=Outfit:wght@300;400;500;600&display=swap" rel="stylesheet"/>
        <style>
            *,*::before,*::after{box-sizing:border-box;margin:0;padding:0}
            :root{
              --bg:#f5f0e8;--bg2:#ede7d9;--bg3:#e2d9c8;
              --ink:#1c1a15;--ink2:#4a4535;--muted:#8c8470;
              --accent:#d4501a;--accent2:#e8722a;
              --green:#2d7a4f;--blue:#1a5fa8;--amber:#c48a00;
              --red:#b91c1c;--purple:#6b3fa0;
              --card:#ffffff;--border:#d6cfc0;
              --shadow:0 2px 12px rgba(28,26,21,.08);
            }
            html,body{min-height:100vh;font-family:'Outfit',sans-serif;background:var(--bg);color:var(--ink)}
            body { display: flex; align-items: center; justify-content: center; padding: 2rem; }
            
            .register-container {
                background: var(--card);
                border: 1px solid var(--border);
                border-radius: 14px;
                padding: 2.5rem;
                box-shadow: var(--shadow);
                width: 100%;
                max-width: 480px;
            }
            
            .register-header {
                text-align: center;
                margin-bottom: 2rem;
            }
            
            .register-header h1 {
                font-family: 'Fraunces', serif;
                font-size: 2rem;
                font-weight: 900;
                color: var(--ink);
                margin-bottom: 0.5rem;
                line-height: 1.2;
            }
            
            .register-header h1 span {
                color: var(--accent2);
            }
            
            .register-header p {
                color: var(--muted);
                font-size: 0.9rem;
                line-height: 1.6;
            }
            
            .form-group { margin-bottom: 1.5rem; }
            
            .form-group label {
                display: block;
                font-size: 0.72rem;
                font-weight: 600;
                letter-spacing: 1.2px;
                text-transform: uppercase;
                color: var(--ink2);
                margin-bottom: 0.45rem;
            }
            
            .form-group input {
                width: 100%;
                background: var(--bg);
                border: 1px solid var(--border);
                border-radius: 8px;
                padding: 0.75rem 1rem;
                font-family: 'Outfit', sans-serif;
                font-size: 0.9rem;
                color: var(--ink);
                transition: all 0.2s ease;
            }
            
            .form-group input:focus {
                outline: none;
                border-color: var(--accent2);
                box-shadow: 0 0 0 3px rgba(212, 80, 26, 0.1);
            }
            
            .btn {
                background: var(--purple);
                color: white;
                border: none;
                border-radius: 8px;
                padding: 0.75rem 1.5rem;
                font-family: 'Outfit', sans-serif;
                font-size: 0.9rem;
                font-weight: 600;
                cursor: pointer;
                transition: all 0.2s ease;
                text-decoration: none;
                display: inline-block;
                text-align: center;
            }
            
            .btn:hover {
                background: #5a3380;
                transform: translateY(-1px);
                box-shadow: 0 4px 12px rgba(107, 63, 160, 0.2);
            }
            
            .btn-primary {
                background: var(--purple);
                color: white;
                width: 100%;
                margin-bottom: 1.5rem;
            }
            
            .btn-primary:hover {
                background: #5a3380;
            }
            
            .btn-secondary {
                background: var(--bg2);
                color: var(--ink);
                width: 100%;
            }
            
            .btn-secondary:hover {
                background: var(--bg3);
                color: var(--ink);
            }
            
            .back-link {
                text-align: center;
                margin-top: 1.5rem;
            }
            
            @media (max-width: 640px) {
                body { padding: 1rem; }
                .register-container { padding: 2rem 1.5rem; }
            }
        </style>
    </head>
    <body>
        <div class="register-container">
            <div class="register-header">
                <h1>Civic<span>AI</span></h1>
                <p>Admin Registration - Full system access and management</p>
            </div>
            
            <form method="post" action="/auth/register/admin">
                <div class="form-group">
                    <label for="name">Full Name</label>
                    <input type="text" id="name" name="name" required placeholder="Enter your full name">
                </div>
                <div class="form-group">
                    <label for="email">Admin Email</label>
                    <input type="text" id="email" name="email" required placeholder="Enter your admin email address">
                </div>
                <div class="form-group">
                    <label for="password">Password</label>
                    <input type="password" id="password" name="password" required placeholder="Create a secure admin password">
                </div>
                <button type="submit" class="btn btn-primary">Register as Admin</button>
            </form>
            
            <div class="back-link">
                <a href="/login" class="btn btn-secondary">← Back to Login</a>
            </div>
        </div>
    </body>
    </html>
    '''

@app.route("/auth/login", methods=["POST"])
def auth_login():
    email = request.form.get("email")
    password = request.form.get("password")
    referer = request.headers.get('Referer', '')
    
    user = authenticate_user(email, password)
    if user:
        session['user_id'] = user['id']
        session['user_name'] = user['name']
        session['user_email'] = user['email']
        session['user_role'] = user['role']
        session['user_district'] = user.get('district', '')
        session['user_assembly'] = user.get('assembly', '')
        
        # Redirect based on user role
        if user['role'] == 'mla':
            return redirect(url_for('mla_dashboard'))
        else:
            return redirect(url_for('index'))
    else:
        # Determine which login page to return to based on referer
        if '/mla-login' in referer:
            back_url = '/mla-login'
            back_text = '← Back to MLA Login'
        else:
            back_url = '/login'
            back_text = '← Back to Login'
            
        return f'''
        <!DOCTYPE html>
        <html>
        <head>
            <title>Login Error</title>
            <style>
                body {{ font-family: Arial, sans-serif; max-width: 500px; margin: 50px auto; padding: 20px; }}
                .error {{ color: red; margin-bottom: 15px; }}
                .btn {{ background: #007bff; color: white; padding: 10px 15px; border: none; border-radius: 4px; cursor: pointer; text-decoration: none; display: inline-block; }}
            </style>
        </head>
        <body>
            <div class="error">Invalid email or password.</div>
            <a href="{back_url}" class="btn">{back_text}</a>
        </body>
        </html>
        '''

@app.route("/auth/register", methods=["POST"])
def auth_register():
    name = request.form.get("name")
    email = request.form.get("email")
    password = request.form.get("password")
    district = request.form.get("district")
    assembly = request.form.get("assembly")
    
    # Handle image upload
    image_filename = None
    if 'image' in request.files:
        image_file = request.files['image']
        image_filename = handle_image_upload(image_file)
    
    error = register_user(name, email, password, 'user', image_filename, district=district, assembly=assembly)
    if error:
        return f'''
        <!DOCTYPE html>
        <html>
        <head>
            <title>Registration Error</title>
            <style>
                body {{ font-family: Arial, sans-serif; max-width: 500px; margin: 50px auto; padding: 20px; }}
                .error {{ color: red; margin-bottom: 15px; }}
                .btn {{ background: #007bff; color: white; padding: 10px 15px; border: none; border-radius: 4px; cursor: pointer; text-decoration: none; display: inline-block; }}
            </style>
        </head>
        <body>
            <div class="error">{error}</div>
            <a href="/register" class="btn">Back to Register</a>
        </body>
        </html>
        '''
    else:
        return '''
        <!DOCTYPE html>
        <html>
        <head>
            <title>Registration Success</title>
            <style>
                body { font-family: Arial, sans-serif; max-width: 500px; margin: 50px auto; padding: 20px; }
                .success { color: green; margin-bottom: 15px; }
                .btn { background: #007bff; color: white; padding: 10px 15px; border: none; border-radius: 4px; cursor: pointer; text-decoration: none; display: inline-block; }
            </style>
        </head>
        <body>
            <div class="success">Registration successful! Please login.</div>
            <a href="/login" class="btn">Login</a>
        </body>
        </html>
        '''
@app.route("/auth/register/admin", methods=["POST"])
def auth_register_admin():
    name = request.form.get("name")
    email = request.form.get("email")
    password = request.form.get("password")
    
    error = register_user(name, email, password, 'admin')
    if error:
        return f'''
        <!DOCTYPE html>
        <html>
        <head>
            <title>Admin Registration Error</title>
            <style>
                body {{ font-family: Arial, sans-serif; max-width: 500px; margin: 50px auto; padding: 20px; }}
                .error {{ color: red; margin-bottom: 15px; }}
                .btn {{ background: #dc3545; color: white; padding: 10px 15px; border: none; border-radius: 4px; cursor: pointer; text-decoration: none; display: inline-block; }}
            </style>
        </head>
        <body>
            <div class="error">{error}</div>
            <a href="/register/admin" class="btn">← Back to Admin Register</a>
        </body>
        </html>
        '''
    else:
        return '''
        <!DOCTYPE html>
        <html>
        <head>
            <title>Admin Registration Success</title>
            <style>
                body { font-family: Arial, sans-serif; max-width: 500px; margin: 50px auto; padding: 20px; }
                .success { color: green; margin-bottom: 15px; }
                .btn { background: #007bff; color: white; padding: 10px 15px; border: none; border-radius: 4px; cursor: pointer; text-decoration: none; display: inline-block; }
            </style>
        </head>
        <body>
            <div class="success">Admin registration successful! Please login.</div>
            <a href="/login" class="btn">→ Login</a>
        </body>
        </html>
        '''

@app.route("/mlasorabaimage.jpg")
def serve_mla_image():
    return send_from_directory('.', 'mlasorabaimage.jpg')


@app.route("/user-images/<filename>")
def serve_user_image(filename):
    return send_from_directory(app.config["IMAGE_UPLOADS"], filename)

@app.route("/issue-images/<filename>")
def serve_issue_image(filename):
    return send_from_directory("issue_images", filename)

@app.route("/api/districts", methods=["GET"])
def get_districts():
    """Get list of all districts"""
    return jsonify(list(DISTRICTS.keys()))

@app.route("/api/assemblies/<district>", methods=["GET"])
def get_assemblies(district):
    """Get list of assemblies for a given district"""
    assemblies = DISTRICTS.get(district, [])
    return jsonify(assemblies)

@app.route("/api/grama-panchayats/<assembly>", methods=["GET"])
def get_grama_panchayats(assembly):
    """Get list of Grama Panchayats for a given assembly"""
    panchayats = GRAMA_PANCHAYATS.get(assembly, GRAMA_PANCHAYATS.get("Default", []))
    return jsonify(panchayats)

@app.route("/api/user/profile/<email>", methods=["GET"])
def get_user_profile(email):
    """Get user profile details by email"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT id, name, email, role, image_path FROM users WHERE email=?", (email,))
    row = c.fetchone()
    conn.close()
    
    if row:
        user_data = {
            "id": row[0],
            "name": row[1], 
            "email": row[2],
            "role": row[3],
            "image_path": row[4]
        }
        # Add image URL if image exists
        if row[4]:
            user_data["image_url"] = f"/user-images/{row[4]}"
        else:
            user_data["image_url"] = None
        return jsonify(user_data)
    else:
        return jsonify({"error": "User not found"}), 404

@app.route("/mla-dashboard")
def mla_dashboard():
    if 'user_id' not in session or session.get('user_role') != 'mla':
        return redirect(url_for('mla_login_page'))
    
    # Get MLA-specific data
    issues = db.all()
    open_issues = [i for i in issues if i.get("status") == "Open"]
    top_priority_issues = sorted(open_issues, key=lambda x: x.get("priority_score", 0), reverse=True)[:10]
    
    # Calculate regional statistics
    total_issues = len(issues)
    open_count = len(open_issues)
    resolved_count = len([i for i in issues if i.get("status") == "Resolved"])
    in_progress_count = len([i for i in issues if i.get("status") == "In Progress"])
    
    # Ward breakdown
    from collections import Counter
    ward_counts = Counter(i.get("ward", "Unknown") for i in issues)
    category_counts = Counter(i.get("category", "Unknown") for i in issues)
    
    return render_template_string(MLA_UI, 
        user_name=session.get('user_name', 'Madhu Bangarappa'),
        total_issues=total_issues,
        open_count=open_count,
        resolved_count=resolved_count,
        in_progress_count=in_progress_count,
        top_priority_issues=top_priority_issues,
        ward_counts=dict(ward_counts),
        category_counts=dict(category_counts)
    )

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for('login_page'))

# ─── API ROUTES ────────────────────────────────────────────────────────────────

@app.route("/api/user/info", methods=["GET"])
@login_required
def user_info():
    """Get current user information"""
    # Get user image info from database
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT image_path, google_picture, auth_provider FROM users WHERE id=?", (session.get('user_id'),))
    row = c.fetchone()
    conn.close()
    
    if row:
        image_path = row[0]
        google_picture = row[1]
        auth_provider = row[2]
        
        # Determine image URL based on provider
        if auth_provider == 'google' and google_picture:
            image_url = google_picture
        elif image_path:
            image_url = f"/user-images/{image_path}"
        else:
            image_url = None
    else:
        image_url = None
    
    return jsonify({
        "id": session.get('user_id'),
        "name": session.get('user_name'),
        "email": session.get('user_email'),
        "role": session.get('user_role'),
        "district": session.get('user_district'),
        "assembly": session.get('user_assembly'),
        "image_url": image_url,
        "auth_provider": session.get('auth_provider', 'email')
    })

@app.route("/api/report", methods=["POST"])
@login_required
def report_issue():
    """
    INPUT:  { title, description, location, ward, image_files }
    OUTPUT: { id, category, priority_score, priority_label, estimated_days, message }
    """
    # Handle both JSON and multipart form data
    if request.is_json:
        data = request.json or {}
        image_files = []
    else:
        data = request.form.to_dict()
        image_files = request.files.getlist('images')
    
    title       = data.get("title", "").strip()
    description = data.get("description", "").strip()
    location    = data.get("location", "").strip()
    grama_panchayat = data.get("grama_panchayat", "").strip()
    reported_by = session.get('user_name', 'Anonymous')
    
    if not title or not description:
        return jsonify({"error": "Title and description required"}), 400
    
    # Handle image uploads
    image_paths = []
    if image_files:
        for image_file in image_files:
            if image_file and allowed_image(image_file.filename):
                filename = handle_issue_image_upload(image_file)
                if filename:
                    image_paths.append(filename)
    
    # AI analysis
    category   = ai.classify(title + " " + description)
    priority   = ai.priority_score(title, description, category, grama_panchayat)
    sentiment  = ai.sentiment(description)
    days       = ai.estimated_resolution(category, priority)
    
    # Store issue
    issue = {
        "id": db.next_id(),
        "title": title,
        "description": description,
        "location": location,
        "grama_panchayat": grama_panchayat,
        "reported_by": reported_by,
        "assembly": session.get('user_assembly', ''),  # Add user's assembly
        "category": category,
        "priority_score": priority,
        "priority_label": ai.priority_label(priority),
        "estimated_days": days,
        "sentiment": sentiment,
        "status": "Open",
        "upvotes": 0,
        "images": image_paths,  # Store image paths
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
    }
    db.add(issue)
    return jsonify({**issue, "message": "Issue reported successfully!"})


@app.route("/api/issues", methods=["GET"])
@login_required
def list_issues():
    """
    Query params: category, status, ward, sort_by (priority/date/upvotes)
    OUTPUT: sorted list of issues
    Users see only their issues, MLAs see regional, Admins see all
    """
    """
    Query params: category, status, ward, sort_by (priority/date/upvotes)
    OUTPUT: sorted list of issues
    """
    issues    = db.all()
    user_role = session.get('user_role', 'user')
    user_name = session.get('user_name', '')
    
    # Role-based filtering
    user_assembly = session.get('user_assembly', '')
    
    if user_role == 'user':
        # Users see issues from their assembly (including their own) and issues without assembly (old issues)
        if user_assembly:
            issues = [i for i in issues if i.get("assembly") == user_assembly or not i.get("assembly")]
        else:
            # If user doesn't have assembly, show all issues (fallback)
            pass
    elif user_role == 'mla':
        # MLAs see issues from their assembly only
        if user_assembly:
            # Filter issues by assembly, include issues without assembly for backward compatibility
            issues = [i for i in issues if i.get("assembly") == user_assembly or not i.get("assembly")]
        else:
            # If MLA doesn't have assembly set, show all issues (fallback)
            pass
    
    category  = request.args.get("category")
    status    = request.args.get("status")
    ward      = request.args.get("ward")
    sort_by   = request.args.get("sort_by", "priority")

    if category:
        issues = [i for i in issues if i["category"] == category]
    if status:
        issues = [i for i in issues if i["status"] == status]
    if ward:
        issues = [i for i in issues if i["ward"] == ward]

    if sort_by == "priority":
        issues = sorted(issues, key=lambda x: x["priority_score"], reverse=True)
    elif sort_by == "date":
        issues = sorted(issues, key=lambda x: x["created_at"], reverse=True)
    elif sort_by == "upvotes":
        issues = sorted(issues, key=lambda x: x["upvotes"], reverse=True)

    return jsonify(issues)


@app.route("/api/issues/<int:issue_id>/vote", methods=["POST"])
@login_required
def vote(issue_id):
    """Vote on an issue — like or dislike (one vote per user)."""
    data = request.get_json()
    vote_type = data.get("vote_type")  # 'like' or 'dislike'
    
    if vote_type not in ['like', 'dislike']:
        return jsonify({"error": "Invalid vote type"}), 400
    
    issue = db.get(issue_id)
    if not issue:
        return jsonify({"error": "Issue not found"}), 404
    
    user_id = session.get('user_id')
    
    # Check if user has already voted
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT vote_type FROM votes WHERE user_id=? AND issue_id=?", (user_id, issue_id))
    existing_vote = c.fetchone()
    
    if existing_vote:
        # User is changing their vote
        old_vote_type = existing_vote[0]
        if old_vote_type == vote_type:
            # Remove vote if clicking same button
            c.execute("DELETE FROM votes WHERE user_id=? AND issue_id=?", (user_id, issue_id))
            if vote_type == 'like':
                issue["upvotes"] = max(0, issue.get("upvotes", 0) - 1)
            else:
                issue["downvotes"] = max(0, issue.get("downvotes", 0) - 1)
            action = "removed"
        else:
            # Change vote type
            c.execute("UPDATE votes SET vote_type=? WHERE user_id=? AND issue_id=?", (vote_type, user_id, issue_id))
            if old_vote_type == 'like':
                issue["upvotes"] = max(0, issue.get("upvotes", 0) - 1)
                issue["downvotes"] = issue.get("downvotes", 0) + 1
            else:
                issue["downvotes"] = max(0, issue.get("downvotes", 0) - 1)
                issue["upvotes"] = issue.get("upvotes", 0) + 1
            action = "changed"
    else:
        # New vote
        c.execute("INSERT INTO votes (user_id, issue_id, vote_type) VALUES (?, ?, ?)", (user_id, issue_id, vote_type))
        if vote_type == 'like':
            issue["upvotes"] = issue.get("upvotes", 0) + 1
        else:
            issue["downvotes"] = issue.get("downvotes", 0) + 1
        action = "added"
    
    conn.commit()
    conn.close()
    
    # Update priority based on likes vs dislikes
    total_votes = issue.get("upvotes", 0) + issue.get("downvotes", 0)
    if total_votes > 0:
        # Boost priority based on like ratio
        like_ratio = issue.get("upvotes", 0) / total_votes
        boost = int(like_ratio * 5)  # Max 5 points boost
        issue["priority_score"] = min(100, issue.get("priority_score", 50) + boost)
        issue["priority_label"] = ai.priority_label(issue["priority_score"])
    
    issue["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M")
    db.update(issue)
    
    return jsonify({
        "upvotes": issue.get("upvotes", 0),
        "downvotes": issue.get("downvotes", 0),
        "action": action,
        "priority_score": issue["priority_score"]
    })

@app.route("/admin/cleanup-users", methods=["POST"])
@login_required
def cleanup_users():
    """Delete all users except specified ones (admin only)"""
    user_role = session.get('user_role', 'user')
    if user_role != 'admin':
        return jsonify({"error": "Admin access required"}), 403

@app.route("/temp-cleanup-users", methods=["POST"])
def temp_cleanup_users():
    """Temporary route to delete all users except varun (no login required for cleanup)"""
    # Users to keep
    users_to_keep = ['varun', 'Madhu Bangarappa']  # varun + MLA
    
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    # Get all users before deletion
    c.execute("SELECT id, name, email, role FROM users")
    all_users = c.fetchall()
    
    # Delete users not in the keep list
    c.execute("DELETE FROM users WHERE name NOT IN (?) AND name NOT IN (?)", (users_to_keep[0], users_to_keep[1]))
    
    # Also delete their votes
    c.execute("DELETE FROM votes WHERE user_id NOT IN (SELECT id FROM users WHERE name IN (?, ?))", 
              (users_to_keep[0], users_to_keep[1]))
    
    deleted_count = conn.total_changes
    conn.commit()
    conn.close()
    
    return jsonify({
        "message": f"Deleted {deleted_count} user records",
        "kept_users": users_to_keep,
        "previous_users": [f"{row[1]} ({row[2]}) - {row[3]}" for row in all_users]
    })

# Keep old upvote endpoint for backward compatibility
@app.route("/api/issues/<int:issue_id>/upvote", methods=["POST"])
@login_required
def upvote(issue_id):
    """Legacy upvote endpoint - redirects to new vote system."""
    return vote(issue_id)


@app.route("/api/issues/<int:issue_id>/status", methods=["PATCH"])
@login_required
def update_status(issue_id):
    """
    INPUT:  { status: "Open" | "In Progress" | "Resolved" | "Rejected" }
    Admin and MLA only
    """
    user_role = session.get('user_role', 'user')
    if user_role not in ['admin', 'mla']:
        return jsonify({"error": "Access denied"}), 403
    
    issue = db.get(issue_id)
    if not issue:
        return jsonify({"error": "Issue not found"}), 404
    new_status = (request.json or {}).get("status")
    if new_status not in ("Open", "In Progress", "Resolved", "Rejected"):
        return jsonify({"error": "Invalid status"}), 400
    issue["status"] = new_status
    issue["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M")
    db.update(issue)
    return jsonify(issue)


@app.route("/api/analytics", methods=["GET"])
@login_required
def analytics():
    """
    OUTPUT: category_counts, status_counts, ward_counts,
            avg_priority, top_issues, trend (daily counts last 7 days)
    Role-based data access
    """
    """
    OUTPUT: category_counts, status_counts, ward_counts,
            avg_priority, top_issues, trend (daily counts last 7 days)
    """
    issues = db.all()
    user_role = session.get('user_role', 'user')
    user_name = session.get('user_name', '')
    
    # Role-based filtering for analytics (same as list_issues)
    user_assembly = session.get('user_assembly', '')
    
    if user_role == 'user':
        # Users see issues from their assembly (including their own) and issues without assembly (old issues)
        if user_assembly:
            issues = [i for i in issues if i.get("assembly") == user_assembly or not i.get("assembly")]
        else:
            # If user doesn't have assembly, show all issues (fallback)
            pass
    elif user_role == 'mla':
        # MLAs see issues from their assembly only
        if user_assembly:
            # Filter issues by assembly, include issues without assembly for backward compatibility
            issues = [i for i in issues if i.get("assembly") == user_assembly or not i.get("assembly")]
        else:
            # If MLA doesn't have assembly set, show all issues (fallback)
            pass
        grama_panchayat = request.args.get("grama_panchayat")
        if grama_panchayat:
            issues = [i for i in issues if i.get("grama_panchayat") == grama_panchayat]
    
    if not issues:
        return jsonify({"total": 0})

    from collections import Counter
    cats    = Counter(i["category"]       for i in issues)
    statuses= Counter(i["status"]         for i in issues)
    wards   = Counter(i.get("grama_panchayat", "Unknown") for i in issues)
    avg_pri = round(sum(i["priority_score"] for i in issues) / len(issues), 1)

    # trend: counts per day for last 7 days
    today = datetime.now().date()
    trend = {}
    for d in range(6, -1, -1):
        day = (today - timedelta(days=d)).strftime("%b %d")
        trend[day] = 0
    for i in issues:
        try:
            day = datetime.strptime(i["created_at"], "%Y-%m-%d %H:%M").strftime("%b %d")
            if day in trend:
                trend[day] += 1
        except Exception:
            pass

    top_issues = sorted(issues, key=lambda x: x["priority_score"], reverse=True)[:5]

    return jsonify({
        "total":           len(issues),
        "category_counts": dict(cats),
        "status_counts":   dict(statuses),
        "ward_counts":     dict(wards),
        "avg_priority":    avg_pri,
        "trend":           trend,
        "top_issues":      top_issues,
    })


@app.route("/api/issues/<int:issue_id>", methods=["GET"])
@login_required
def get_issue_details(issue_id):
    """Get detailed information about a specific issue"""
    issue = db.get(issue_id)
    if not issue:
        return jsonify({"error": "Issue not found"}), 404
    
    # Check if user has permission to view this issue
    user_role = session.get('user_role', 'user')
    user_assembly = session.get('user_assembly', '')
    
    if user_role == 'user':
        # Users can see issues from their assembly or issues without assembly
        if user_assembly and issue.get('assembly') and issue.get('assembly') != user_assembly:
            return jsonify({"error": "Access denied"}), 403
    elif user_role == 'mla':
        # MLAs can see issues from their assembly or issues without assembly
        if user_assembly and issue.get('assembly') and issue.get('assembly') != user_assembly:
            return jsonify({"error": "Access denied"}), 403
    
    return jsonify(issue)


@app.route("/api/seed", methods=["POST"])
@login_required
@role_required('admin')
def seed():
    """Seed 20 sample issues for demo purposes. Admin only."""
    samples = [
        ("Pothole on MG Road", "Large pothole near bus stop causing accidents", "MG Road", "Ward 3"),
        ("Street light not working", "5 lights have been out for 2 weeks near school zone", "Gandhi Nagar", "Ward 1"),
        ("Garbage pile near market", "Uncollected garbage for 10 days, smell unbearable", "City Market", "Ward 2"),
        ("Water pipe leakage", "Main water pipe burst on 5th cross, road flooded", "HSR Layout", "Ward 5"),
        ("Broken footpath", "Footpath tiles broken and dangerous for elderly", "Koramangala", "Ward 4"),
        ("Sewage overflow", "Sewage overflowing onto road for 3 days", "Indiranagar", "Ward 6"),
        ("Illegal construction", "Unauthorized building blocking drainage", "BTM Layout", "Ward 2"),
        ("Dog menace", "Stray dogs attacking pedestrians near park", "Jayanagar", "Ward 1"),
        ("Traffic signal broken", "Signal at main junction not working since Monday", "Silk Board", "Ward 7"),
        ("Tree blocking road", "Fallen tree blocking main road after storm", "Whitefield", "Ward 8"),
        ("Power cut daily", "Area facing 6-hour power cuts every day for a week", "Electronic City", "Ward 5"),
        ("Park encroachment", "Public park being illegally used for parking", "JP Nagar", "Ward 3"),
        ("Missing manhole cover", "Manhole cover missing on busy road, very dangerous", "Rajajinagar", "Ward 4"),
        ("Noise pollution factory", "Factory running machines all night violating norms", "Peenya", "Ward 9"),
        ("School road waterlogging", "Road in front of school floods every rain", "Malleswaram", "Ward 1"),
        ("Dumping in lake", "Construction waste being dumped in Bellandur lake", "Bellandur", "Ward 6"),
        ("Bus stop damaged", "Bus stop roof collapsed, no shelter for commuters", "Marathahalli", "Ward 7"),
        ("Road divider broken", "Divider on highway causing accidents at night", "Outer Ring Road", "Ward 8"),
        ("Water shortage", "No water supply for 3 days in entire area", "Yelahanka", "Ward 2"),
        ("Mosquito breeding", "Stagnant water in open plot causing dengue risk", "Hebbal", "Ward 3"),
    ]
    count = 0
    for i, (title, desc, loc, ward) in enumerate(samples):
        cat   = ai.classify(title + " " + desc)
        score = ai.priority_score(title, desc, cat, ward)
        # vary dates for trend chart
        days_ago = random.randint(0, 6)
        created  = (datetime.now() - timedelta(days=days_ago)).strftime("%Y-%m-%d %H:%M")
        issue = {
            "id": db.next_id(),
            "title": title, "description": desc,
            "location": loc, "ward": ward,
            "reported_by": random.choice(["Ravi", "Priya", "Ankit", "Meera", "Suresh", "Kavya"]),
            "category": cat, "priority_score": score,
            "priority_label": ai.priority_label(score),
            "estimated_days": ai.estimated_resolution(cat, score),
            "sentiment": ai.sentiment(desc),
            "status": random.choice(["Open", "Open", "Open", "In Progress", "Resolved"]),
            "upvotes": random.randint(0, 30),
            "created_at": created,
            "updated_at": created,
        }
        db.add(issue)
        count += 1
    return jsonify({"seeded": count, "message": f"Added {count} sample issues"})


if __name__ == "__main__":
    print("\n  CivicAI running -> http://127.0.0.1:5000")
    print("  POST /api/seed  to load sample data\n")
    app.run(debug=True, port=5000)