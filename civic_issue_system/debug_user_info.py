import sqlite3

def check_user_assembly():
    """Check user assembly in database"""
    try:
        conn = sqlite3.connect('users.db')
        c = conn.cursor()
        
        # Get all users and their assemblies
        c.execute("SELECT id, name, email, role, assembly FROM users")
        users = c.fetchall()
        
        print("Users in database:")
        for user in users:
            user_id, name, email, role, assembly = user
            print(f"  ID: {user_id}, Name: {name}, Role: {role}, Assembly: {assembly}")
        
        conn.close()
        
    except Exception as e:
        print(f"Error checking database: {e}")

if __name__ == "__main__":
    check_user_assembly()
