from config import Database
import pymysql

def check_all_stats():
    try:
        db = Database()
        conn = db.connect()
        cursor = conn.cursor(pymysql.cursors.DictCursor)
        
        print("Checking all users and routes...")
        
        # Get all agents
        cursor.execute("SELECT id, username, full_name, role FROM tbl_login WHERE role='agent'")
        agents = cursor.fetchall()
        print(f"Agents found: {len(agents)}")
        
        for agent in agents:
            print(f"\nAgent {agent['id']} ({agent['username']}):")
            
            # Count routes
            cursor.execute("SELECT COUNT(*) as c FROM routes WHERE agent_id=%s", (agent['id'],))
            count = cursor.fetchone()['c']
            print(f"  Total Routes: {count}")
            
            if count > 0:
                cursor.execute("SELECT id, status, distance FROM routes WHERE agent_id=%s", (agent['id'],))
                routes = cursor.fetchall()
                for r in routes:
                    print(f"    Route {r['id']}: Status={r['status']}, Dist={r['distance']}")
            
            # Check completed routes count
            cursor.execute("SELECT COUNT(*) as c FROM routes WHERE agent_id=%s AND status IN ('completed', 'verified')", (agent['id'],))
            completed = cursor.fetchone()['c']
            print(f"  Completed Routes: {completed}")
                    
        conn.close()
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    check_all_stats()
