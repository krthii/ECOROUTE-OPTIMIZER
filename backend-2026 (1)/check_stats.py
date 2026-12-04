from config import Database
import pymysql

def check_stats(agent_id):
    try:
        db = Database()
        conn = db.connect()
        cursor = conn.cursor(pymysql.cursors.DictCursor)
        
        print(f"Checking stats for agent {agent_id}...")
        
        # Check routes
        cursor.execute("SELECT id, status, distance, estimated_time FROM routes WHERE agent_id=%s", (agent_id,))
        routes = cursor.fetchall()
        print(f"Routes found: {len(routes)}")
        for r in routes:
            print(f"  Route {r['id']}: Status={r['status']}, Dist={r['distance']}, Est={r['estimated_time']}")
            
        # Check total distance query
        cursor.execute("SELECT COALESCE(SUM(COALESCE(distance, 0)), 0) as total FROM routes WHERE agent_id=%s", (agent_id,))
        total_dist = cursor.fetchone()
        print(f"Total Distance Query Result: {total_dist}")
        
        conn.close()
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    check_stats(2)
