from config import Database
import pymysql

def fix_route_distances():
    try:
        db = Database()
        conn = db.connect()
        cursor = conn.cursor()
        
        print("Fixing routes with NULL distance...")
        
        # Update routes for agent 2
        # Route 1: 15.5 km, 25 min
        cursor.execute("UPDATE routes SET distance=15.5, estimated_time=25 WHERE id=1 AND distance IS NULL")
        print(f"Updated Route 1: {cursor.rowcount} rows")
        
        # Route 2: 22.1 km, 35 min
        cursor.execute("UPDATE routes SET distance=22.1, estimated_time=35 WHERE id=2 AND distance IS NULL")
        print(f"Updated Route 2: {cursor.rowcount} rows")
        
        # Route 3: 12.8 km, 18 min
        cursor.execute("UPDATE routes SET distance=12.8, estimated_time=18 WHERE id=3 AND distance IS NULL")
        print(f"Updated Route 3: {cursor.rowcount} rows")
        
        conn.commit()
        conn.close()
        print("Done!")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    fix_route_distances()
