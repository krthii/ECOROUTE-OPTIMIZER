from config import Database
import pymysql

def dump_users():
    try:
        db = Database()
        conn = db.connect()
        cursor = conn.cursor(pymysql.cursors.DictCursor)
        
        print("Dumping all users...")
        
        cursor.execute("SELECT id, username, role FROM tbl_login")
        users = cursor.fetchall()
        print(f"Users found: {len(users)}")
        
        for u in users:
            print(f"  User {u['id']}: {u['username']} (Role: {u['role']})")
            
            # Count routes for this user just in case
            cursor.execute("SELECT COUNT(*) as c FROM routes WHERE agent_id=%s", (u['id'],))
            count = cursor.fetchone()['c']
            if count > 0:
                print(f"    -> HAS {count} ROUTES!")
                    
        conn.close()
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    dump_users()
