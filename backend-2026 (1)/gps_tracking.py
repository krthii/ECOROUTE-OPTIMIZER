"""
EcoRoute Optimizer - GPS Tracking Module
Handles real-time GPS location tracking and processing
"""

from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
from config import Database
import math

db = Database()


class GPSTracker:
    """GPS tracking and geofencing functionality"""
    
    @staticmethod
    def save_location(
        route_id: int,
        agent_id: int,
        latitude: float,
        longitude: float,
        speed: Optional[float] = None,
        heading: Optional[float] = None,
        accuracy: Optional[float] = None
    ) -> bool:
        """
        Save GPS location to database
        
        Returns:
            True if successful, False otherwise
        """
        try:
            db.single_insert("""
                INSERT INTO location_tracking 
                (route_id, agent_id, latitude, longitude, speed, heading, accuracy, timestamp)
                VALUES (%s, %s, %s, %s, %s, %s, %s, NOW())
            """, (route_id, agent_id, latitude, longitude, speed, heading, accuracy))
            
            return True
        except Exception as e:
            print(f"Error saving GPS location: {e}")
            return False
    
    @staticmethod
    def get_current_location(route_id: int) -> Optional[dict]:
        """
        Get the most recent GPS location for a route
        
        Returns:
            Dictionary with location data or None
        """
        try:
            location = db.fetchone("""
                SELECT * FROM location_tracking
                WHERE route_id = %s
                ORDER BY timestamp DESC
                LIMIT 1
            """, (route_id,))
            
            return location
        except Exception as e:
            print(f"Error fetching current location: {e}")
            return None
    
    @staticmethod
    def get_location_history(
        route_id: int, 
        limit: int = 100,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None
    ) -> List[dict]:
        """
        Get GPS breadcrumb trail for a route
        
        Args:
            route_id: Route ID
            limit: Maximum number of points to return
            start_time: Optional start time filter
            end_time: Optional end time filter
            
        Returns:
            List of location dictionaries
        """
        try:
            query = """
                SELECT * FROM location_tracking
                WHERE route_id = %s
            """
            params = [route_id]
            
            if start_time:
                query += " AND timestamp >= %s"
                params.append(start_time)
            
            if end_time:
                query += " AND timestamp <= %s"
                params.append(end_time)
            
            query += " ORDER BY timestamp ASC LIMIT %s"
            params.append(limit)
            
            locations = db.fetchall(query, tuple(params))
            return locations
        except Exception as e:
            print(f"Error fetching location history: {e}")
            return []
    
    @staticmethod
    def get_active_couriers() -> List[dict]:
        """
        Get all active couriers with their latest locations
        
        Returns:
            List of dictionaries with courier and location data
        """
        try:
            couriers = db.fetchall("""
                SELECT 
                    r.id AS route_id,
                    r.agent_id,
                    a.full_name AS agent_name,
                    r.status,
                    lt.latitude,
                    lt.longitude,
                    lt.speed,
                    lt.heading,
                    lt.timestamp AS last_update,
                    ls.name AS start_location,
                    le.name AS end_location,
                    ls.latitude AS start_lat,
                    ls.longitude AS start_lon,
                    r.start_location AS start_location_id,
                    r.end_location AS end_location_id,
                    v.name AS vehicle_name,
                    v.type AS vehicle_type
                FROM routes r
                JOIN tbl_login a ON r.agent_id = a.id
                LEFT JOIN locations ls ON r.start_location = ls.id
                LEFT JOIN locations le ON r.end_location = le.id
                LEFT JOIN vehicles v ON r.vehicle_id = v.id
                LEFT JOIN LATERAL (
                    SELECT * FROM location_tracking
                    WHERE route_id = r.id
                    ORDER BY timestamp DESC
                    LIMIT 1
                ) lt ON TRUE
                WHERE r.status IN ('in_progress', 'assigned')
                ORDER BY lt.timestamp DESC
            """)
            
            return couriers
        except Exception as e:
            print(f"Error fetching active couriers: {e}")
            # Fallback query for databases that don't support LATERAL
            try:
                couriers = db.fetchall("""
                    SELECT DISTINCT
                        r.id AS route_id,
                        r.agent_id,
                        a.full_name AS agent_name,
                        r.status,
                        ls.name AS start_location,
                        le.name AS end_location,
                        ls.latitude AS start_lat,
                        ls.longitude AS start_lon,
                        r.start_location AS start_location_id,
                        r.end_location AS end_location_id,
                        v.name AS vehicle_name,
                        v.type AS vehicle_type
                    FROM routes r
                    JOIN tbl_login a ON r.agent_id = a.id
                    LEFT JOIN locations ls ON r.start_location = ls.id
                    LEFT JOIN locations le ON r.end_location = le.id
                    LEFT JOIN vehicles v ON r.vehicle_id = v.id
                    WHERE r.status IN ('in_progress', 'assigned')
                """)
                
                # Fetch latest location for each courier
                for courier in couriers:
                    location = GPSTracker.get_current_location(courier['route_id'])
                    if location:
                        courier.update({
                            'latitude': location['latitude'],
                            'longitude': location['longitude'],
                            'speed': location['speed'],
                            'heading': location['heading'],
                            'last_update': location['timestamp']
                        })
                
                return couriers
            except Exception as e2:
                print(f"Error in fallback query: {e2}")
                return []
    
    @staticmethod
    def calculate_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """
        Calculate distance between two coordinates using Haversine formula
        
        Returns:
            Distance in kilometers
        """
        R = 6371  # Earth's radius in km
        
        lat1_rad = math.radians(lat1)
        lat2_rad = math.radians(lat2)
        delta_lat = math.radians(lat2 - lat1)
        delta_lon = math.radians(lon2 - lon1)
        
        a = (math.sin(delta_lat / 2) ** 2 + 
             math.cos(lat1_rad) * math.cos(lat2_rad) * 
             math.sin(delta_lon / 2) ** 2)
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        
        return R * c
    
    @staticmethod
    def check_geofence(
        latitude: float,
        longitude: float,
        center_lat: float,
        center_lon: float,
        radius_km: float
    ) -> bool:
        """
        Check if a point is within a circular geofence
        
        Args:
            latitude: Point latitude
            longitude: Point longitude
            center_lat: Geofence center latitude
            center_lon: Geofence center longitude
            radius_km: Geofence radius in kilometers
            
        Returns:
            True if point is inside geofence, False otherwise
        """
        distance = GPSTracker.calculate_distance(
            latitude, longitude, center_lat, center_lon
        )
        return distance <= radius_km
    
    @staticmethod
    def calculate_route_progress(route_id: int) -> dict:
        """
        Calculate route completion progress
        
        Returns:
            Dictionary with progress metrics
        """
        try:
            # Get route details
            route = db.fetchone("""
                SELECT 
                    r.*,
                    ls.latitude AS start_lat, ls.longitude AS start_lon,
                    le.latitude AS end_lat, le.longitude AS end_lon
                FROM routes r
                LEFT JOIN locations ls ON r.start_location = ls.id
                LEFT JOIN locations le ON r.end_location = le.id
                WHERE r.id = %s
            """, (route_id,))
            
            if not route:
                return {'error': 'Route not found'}
            
            # Get current location
            current = GPSTracker.get_current_location(route_id)
            
            if not current:
                return {
                    'progress': 0.0,
                    'distance_covered': 0.0,
                    'distance_remaining': 0.0,
                    'total_distance': 0.0
                }
            
            # Calculate distances
            total_distance = GPSTracker.calculate_distance(
                float(route['start_lat']), float(route['start_lon']),
                float(route['end_lat']), float(route['end_lon'])
            )
            
            distance_covered = GPSTracker.calculate_distance(
                float(route['start_lat']), float(route['start_lon']),
                float(current['latitude']), float(current['longitude'])
            )
            
            distance_remaining = GPSTracker.calculate_distance(
                float(current['latitude']), float(current['longitude']),
                float(route['end_lat']), float(route['end_lon'])
            )
            
            progress = (distance_covered / total_distance * 100) if total_distance > 0 else 0
            
            return {
                'progress': round(progress, 2),
                'distance_covered': round(distance_covered, 2),
                'distance_remaining': round(distance_remaining, 2),
                'total_distance': round(total_distance, 2),
                'current_location': {
                    'latitude': current['latitude'],
                    'longitude': current['longitude'],
                    'timestamp': current['timestamp']
                }
            }
            
        except Exception as e:
            print(f"Error calculating route progress: {e}")
            return {'error': str(e)}
    
    @staticmethod
    def estimate_eta(route_id: int, average_speed_kmh: float = 40.0) -> Optional[datetime]:
        """
        Estimate arrival time based on current location and average speed
        
        Args:
            route_id: Route ID
            average_speed_kmh: Average speed in km/h
            
        Returns:
            Estimated arrival datetime or None
        """
        try:
            progress = GPSTracker.calculate_route_progress(route_id)
            
            if 'error' in progress or progress['distance_remaining'] == 0:
                return None
            
            # Calculate time remaining in hours
            time_remaining_hours = progress['distance_remaining'] / average_speed_kmh
            
            # Add to current time
            eta = datetime.now() + timedelta(hours=time_remaining_hours)
            
            return eta
            
        except Exception as e:
            print(f"Error estimating ETA: {e}")
            return None


if __name__ == "__main__":
    # Test GPS tracking functions
    print("Testing GPS Tracker...")
    
    # Test distance calculation
    distance = GPSTracker.calculate_distance(
        12.9716, 77.5946,  # Bangalore
        13.0827, 80.2707   # Chennai
    )
    print(f"Distance Bangalore to Chennai: {distance:.2f} km")
    
    # Test geofencing
    in_fence = GPSTracker.check_geofence(
        12.9716, 77.5946,  # Point
        12.9716, 77.5946,  # Center (same point)
        1.0  # 1 km radius
    )
    print(f"Point in geofence: {in_fence}")
    
    print("\n✅ GPS Tracker Ready!")
