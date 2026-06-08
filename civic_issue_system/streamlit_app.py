import streamlit as st
from streamlit_auth import register_user, authenticate_user, get_user_by_email, register_mla, register_admin
from analyzer import IssueAnalyzer
from data_store import DataStore
import pandas as pd
import plotly.express as px
from datetime import datetime, timedelta
import random

# --- SESSION STATE ---
if 'is_logged_in' not in st.session_state:
    st.session_state['is_logged_in'] = False
    st.session_state['user_id'] = None
    st.session_state['user_role'] = None
    st.session_state['user_name'] = None

# --- LOGIN PAGE ---
def login_page():
    st.title('CivicAI Login')
    st.write('Please sign in to continue.')
    email = st.text_input('Email or Mobile')
    password = st.text_input('Password', type='password')
    col1, col2, col3, col4 = st.columns(4)
    login_clicked = col1.button('Sign In')
    register_clicked = col2.button('Register Now')
    mla_clicked = col3.button('MLA Login')
    admin_clicked = col4.button('Admin Login')
    msg = ''
    if login_clicked:
        user = authenticate_user(email, password)
        if user:
            st.session_state['is_logged_in'] = True
            st.session_state['user_id'] = user['id']
            st.session_state['user_role'] = user['role']
            st.session_state['user_name'] = user['name']
            st.success('Login successful')
            st.experimental_rerun()
        else:
            st.error('Invalid credentials')
    if register_clicked:
        st.session_state['show_register'] = True
        st.experimental_rerun()
    if mla_clicked:
        st.session_state['show_mla'] = True
        st.experimental_rerun()
    if admin_clicked:
        st.session_state['show_admin'] = True
        st.experimental_rerun()

# --- REGISTER PAGE ---
def register_page():
    st.title('Register New User')
    name = st.text_input('Name')
    email = st.text_input('Email')
    password = st.text_input('Password', type='password')
    if st.button('Register'):
        err = register_user(name, email, password)
        if err:
            st.error(err)
        else:
            st.success('Registration successful! Please login.')
            st.session_state['show_register'] = False
            st.experimental_rerun()
    if st.button('Back to Login'):
        st.session_state['show_register'] = False
        st.experimental_rerun()

# --- LOGOUT ---
def logout():
    st.session_state['is_logged_in'] = False
    st.session_state['user_id'] = None
    st.session_state['user_role'] = None
    st.session_state['user_name'] = None
    st.experimental_rerun()

# --- MAIN APP WRAPPER ---
def main_app():
    st.sidebar.write(f"Logged in as: {st.session_state['user_name']} ({st.session_state['user_role']})")
    if st.sidebar.button('Logout'):
        logout()
    
    # Initialize components
    db = DataStore("issues.json")
    ai = IssueAnalyzer()
    
    # Role-based navigation
    if st.session_state['user_role'] == 'admin':
        admin_dashboard(db, ai)
    elif st.session_state['user_role'] == 'mla':
        mla_dashboard(db, ai)
    else:
        user_dashboard(db, ai)

# --- DASHBOARD FUNCTIONS ---
def user_dashboard(db, ai):
    st.title("🏛️ CivicAI - Citizen Dashboard")
    
    # Navigation
    page = st.sidebar.selectbox("Navigate", ["Report Issue", "My Issues", "Analytics"])
    
    if page == "Report Issue":
        st.header("📝 Report New Issue")
        with st.form("report_form"):
            title = st.text_input("Issue Title*")
            description = st.text_area("Description*", height=100)
            location = st.text_input("Location")
            ward = st.selectbox("Ward", [f"Ward {i}" for i in range(1, 11)], index=0)
            
            if st.form_submit_button("Submit Issue"):
                if title and description:
                    # AI processing
                    category = ai.classify(title + " " + description)
                    priority_score = ai.priority_score(title, description, category, ward)
                    priority_label = ai.priority_label(priority_score)
                    estimated_days = ai.estimated_resolution(category, priority_score)
                    sentiment = ai.sentiment(description)
                    
                    issue = {
                        "id": db.next_id(),
                        "title": title,
                        "description": description,
                        "location": location,
                        "ward": ward,
                        "reported_by": st.session_state['user_name'],
                        "category": category,
                        "priority_score": priority_score,
                        "priority_label": priority_label,
                        "estimated_days": estimated_days,
                        "sentiment": sentiment,
                        "status": "Open",
                        "upvotes": 0,
                        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
                        "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
                    }
                    db.add(issue)
                    st.success("Issue reported successfully!")
                    st.balloons()
                else:
                    st.error("Title and description are required!")
    
    elif page == "My Issues":
        st.header("📋 My Reported Issues")
        issues = [i for i in db.all() if i.get("reported_by") == st.session_state['user_name']]
        
        if issues:
            for issue in issues:
                with st.expander(f"{issue['title']} - {issue['status']}"):
                    col1, col2 = st.columns(2)
                    with col1:
                        st.write(f"**Category:** {issue['category']}")
                        st.write(f"**Priority:** {issue['priority_label']} ({issue['priority_score']})")
                        st.write(f"**Ward:** {issue['ward']}")
                    with col2:
                        st.write(f"**Status:** {issue['status']}")
                        st.write(f"**Created:** {issue['created_at']}")
                        st.write(f"**Upvotes:** {issue['upvotes']}")
                    st.write(f"**Description:** {issue['description']}")
        else:
            st.info("No issues reported yet.")
    
    elif page == "Analytics":
        st.header("📊 Analytics")
        show_analytics(db)

def mla_dashboard(db, ai):
    st.title("🏛️ CivicAI - MLA Dashboard")
    
    # Navigation
    page = st.sidebar.selectbox("Navigate", ["Regional Issues", "Analytics", "Update Status"])
    
    if page == "Regional Issues":
        st.header("📍 Issues in Your Region")
        ward = st.selectbox("Select Ward", [f"Ward {i}" for i in range(1, 11)], index=0)
        
        issues = [i for i in db.all() if i["ward"] == ward]
        
        if issues:
            for issue in sorted(issues, key=lambda x: x["priority_score"], reverse=True):
                with st.expander(f"{issue['title']} - {issue['priority_label']}"):
                    col1, col2 = st.columns(2)
                    with col1:
                        st.write(f"**Reported by:** {issue['reported_by']}")
                        st.write(f"**Category:** {issue['category']}")
                        st.write(f"**Priority:** {issue['priority_score']}")
                    with col2:
                        st.write(f"**Status:** {issue['status']}")
                        st.write(f"**Created:** {issue['created_at']}")
                        st.write(f"**Upvotes:** {issue['upvotes']}")
                    st.write(f"**Description:** {issue['description']}")
        else:
            st.info(f"No issues reported in {ward}")
    
    elif page == "Analytics":
        st.header("📊 Regional Analytics")
        show_analytics(db)
    
    elif page == "Update Status":
        st.header("✏️ Update Issue Status")
        issues = db.all()
        if issues:
            issue_titles = [f"{i['id']}: {i['title']}" for i in issues]
            selected = st.selectbox("Select Issue", issue_titles)
            issue_id = int(selected.split(":")[0])
            
            issue = next((i for i in issues if i["id"] == issue_id), None)
            if issue:
                st.write(f"**Current Status:** {issue['status']}")
                new_status = st.selectbox("New Status", ["Open", "In Progress", "Resolved", "Rejected"])
                
                if st.button("Update Status"):
                    issue["status"] = new_status
                    issue["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M")
                    db.update(issue)
                    st.success("Status updated successfully!")

def admin_dashboard(db, ai):
    st.title("🏛️ CivicAI - Admin Dashboard")
    
    # Navigation
    page = st.sidebar.selectbox("Navigate", ["All Issues", "Analytics", "Manage Issues", "Seed Data"])
    
    if page == "All Issues":
        st.header("📋 All Issues")
        issues = db.all()
        
        # Filters
        col1, col2, col3 = st.columns(3)
        with col1:
            category_filter = st.selectbox("Filter by Category", ["All"] + list(set(i["category"] for i in issues)))
        with col2:
            status_filter = st.selectbox("Filter by Status", ["All"] + list(set(i["status"] for i in issues)))
        with col3:
            sort_by = st.selectbox("Sort by", ["Priority", "Date", "Upvotes"])
        
        # Apply filters
        filtered_issues = issues
        if category_filter != "All":
            filtered_issues = [i for i in filtered_issues if i["category"] == category_filter]
        if status_filter != "All":
            filtered_issues = [i for i in filtered_issues if i["status"] == status_filter]
        
        # Sort
        if sort_by == "Priority":
            filtered_issues = sorted(filtered_issues, key=lambda x: x["priority_score"], reverse=True)
        elif sort_by == "Date":
            filtered_issues = sorted(filtered_issues, key=lambda x: x["created_at"], reverse=True)
        elif sort_by == "Upvotes":
            filtered_issues = sorted(filtered_issues, key=lambda x: x["upvotes"], reverse=True)
        
        # Display issues
        for issue in filtered_issues:
            with st.expander(f"{issue['title']} - {issue['priority_label']}"):
                col1, col2 = st.columns(2)
                with col1:
                    st.write(f"**ID:** {issue['id']}")
                    st.write(f"**Reported by:** {issue['reported_by']}")
                    st.write(f"**Category:** {issue['category']}")
                    st.write(f"**Priority:** {issue['priority_score']}")
                with col2:
                    st.write(f"**Status:** {issue['status']}")
                    st.write(f"**Ward:** {issue['ward']}")
                    st.write(f"**Created:** {issue['created_at']}")
                    st.write(f"**Upvotes:** {issue['upvotes']}")
                st.write(f"**Description:** {issue['description']}")
                
                # Admin actions
                col1, col2 = st.columns(2)
                with col1:
                    if st.button(f"Upvote #{issue['id']}"):
                        issue["upvotes"] += 1
                        issue["priority_score"] = min(100, issue["priority_score"] + 2)
                        issue["priority_label"] = ai.priority_label(issue["priority_score"])
                        issue["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M")
                        db.update(issue)
                        st.success("Upvoted!")
                        st.experimental_rerun()
    
    elif page == "Analytics":
        st.header("📊 System Analytics")
        show_analytics(db)
    
    elif page == "Manage Issues":
        st.header("⚙️ Manage Issues")
        issues = db.all()
        if issues:
            issue_titles = [f"{i['id']}: {i['title']}" for i in issues]
            selected = st.selectbox("Select Issue", issue_titles)
            issue_id = int(selected.split(":")[0])
            
            issue = next((i for i in issues if i["id"] == issue_id), None)
            if issue:
                st.write(f"**Current Status:** {issue['status']}")
                new_status = st.selectbox("New Status", ["Open", "In Progress", "Resolved", "Rejected"])
                
                if st.button("Update Status"):
                    issue["status"] = new_status
                    issue["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M")
                    db.update(issue)
                    st.success("Status updated successfully!")
    
    elif page == "Seed Data":
        st.header("🌱 Seed Sample Data")
        if st.button("Generate Sample Issues"):
            seed_sample_data(db, ai)
            st.success("Sample data generated!")

def show_analytics(db):
    issues = db.all()
    if not issues:
        st.info("No data available for analytics")
        return
    
    # Summary stats
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Total Issues", len(issues))
    with col2:
        open_issues = len([i for i in issues if i["status"] == "Open"])
        st.metric("Open Issues", open_issues)
    with col3:
        resolved_issues = len([i for i in issues if i["status"] == "Resolved"])
        st.metric("Resolved", resolved_issues)
    with col4:
        avg_priority = round(sum(i["priority_score"] for i in issues) / len(issues), 1)
        st.metric("Avg Priority", avg_priority)
    
    # Charts
    col1, col2 = st.columns(2)
    
    with col1:
        # Category distribution
        categories = {}
        for issue in issues:
            categories[issue["category"]] = categories.get(issue["category"], 0) + 1
        
        fig = px.pie(values=list(categories.values()), names=list(categories.keys()), title="Issues by Category")
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        # Status distribution
        statuses = {}
        for issue in issues:
            statuses[issue["status"]] = statuses.get(issue["status"], 0) + 1
        
        fig = px.bar(x=list(statuses.keys()), y=list(statuses.values()), title="Issues by Status")
        st.plotly_chart(fig, use_container_width=True)

def seed_sample_data(db, ai):
    samples = [
        ("Pothole on MG Road", "Large pothole near bus stop causing accidents", "MG Road", "Ward 3"),
        ("Street light not working", "5 lights have been out for 2 weeks near school zone", "Gandhi Nagar", "Ward 1"),
        ("Garbage pile near market", "Uncollected garbage for 10 days, smell unbearable", "City Market", "Ward 2"),
        ("Water pipe leakage", "Main water pipe burst on 5th cross, road flooded", "HSR Layout", "Ward 5"),
        ("Broken footpath", "Footpath tiles broken and dangerous for elderly", "Koramangala", "Ward 4"),
    ]
    
    for title, desc, loc, ward in samples:
        cat = ai.classify(title + " " + desc)
        score = ai.priority_score(title, desc, cat, ward)
        days_ago = random.randint(0, 6)
        created = (datetime.now() - timedelta(days=days_ago)).strftime("%Y-%m-%d %H:%M")
        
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

# --- MLA/ADMIN REGISTER PAGES ---
def mla_register_page():
    st.title('MLA Registration')
    name = st.text_input('Name')
    email = st.text_input('Email')
    password = st.text_input('Password', type='password')
    if st.button('Register as MLA'):
        err = register_mla(name, email, password)
        if err:
            st.error(err)
        else:
            st.success('MLA registration successful! Please login.')
            st.session_state['show_mla'] = False
            st.experimental_rerun()
    if st.button('Back to Login'):
        st.session_state['show_mla'] = False
        st.experimental_rerun()

def admin_register_page():
    st.title('Admin Registration')
    name = st.text_input('Name')
    email = st.text_input('Email')
    password = st.text_input('Password', type='password')
    if st.button('Register as Admin'):
        err = register_admin(name, email, password)
        if err:
            st.error(err)
        else:
            st.success('Admin registration successful! Please login.')
            st.session_state['show_admin'] = False
            st.experimental_rerun()
    if st.button('Back to Login'):
        st.session_state['show_admin'] = False
        st.experimental_rerun()

# --- PAGE ROUTING ---
if 'show_register' not in st.session_state:
    st.session_state['show_register'] = False
if 'show_mla' not in st.session_state:
    st.session_state['show_mla'] = False
if 'show_admin' not in st.session_state:
    st.session_state['show_admin'] = False

if not st.session_state['is_logged_in']:
    if st.session_state['show_register']:
        register_page()
    elif st.session_state['show_mla']:
        mla_register_page()
    elif st.session_state['show_admin']:
        admin_register_page()
    else:
        login_page()
else:
    main_app()
