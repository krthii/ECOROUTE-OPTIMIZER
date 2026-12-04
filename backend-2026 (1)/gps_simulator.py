"""
EcoRoute Optimizer - GPS Simulator Module
Automatically generates realistic GPS coordinates for demo purposes
"""

import math
import time
import threading
from datetime import datetime
from typing import Dict, List, Tuple, Optional
from config import Database

db = Database()


class GPSSimulator:
    """Simulates GPS tracking for demo purposes"""
    
    def __init__(self):
        self.active_simulations: Dict[int, threading.Thread] = {}
        self.simulation_states: Dict[int, dict] = {}
        self.stop_flags: Dict[int, threading.Event] = {}
    
    def interpolate_coordinates(
        self, 
        start_lat: float, 
        start_lon: float, 
        end_lat: float, 
        end_lon: float, 
        progress: float
    ) -> Tuple[float, float]:
        """
        Interpolate coordinates between start and end points
        
        Args:
            start_lat: Starting latitude
            start_lon: Starting longitude
            end_lat: Ending latitude
            end_lon: Ending longitude
            progress: Progress ratio (0.0 to 1.0)
            
        Returns:
            Tuple of (latitude, longitude)
        """
        lat = start_lat + (end_lat - start_lat) * progress
        lon = start_lon + (end_lon - start_lon) * progress
        
        # Add slight random variation to simulate realistic movement
        import random
        variation = 0.0001  # ~11 meters
        lat += random.uniform(-variation, variation)
        lon += random.uniform(-variation, variation)
        
        return round(lat, 8), round(lon, 8)
    
    def calculate_distance(
        self, 
        lat1: float, 
        lon1: float, 
        lat2: float, 
        lon2: float
    ) -> float:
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
    
    def calculate_heading(
        self, 
        lat1: float, 
        lon1: float, 
        lat2: float, 
        lon2: float
    ) -> float:
        """
        Calculate heading/bearing between two points
        
        Returns:
            Heading in degrees (0-360)
        """
        lat1_rad = math.radians(lat1)
        lat2_rad = math.radians(lat2)
        delta_lon = math.radians(lon2 - lon1)
        
        x = math.sin(delta_lon) * math.cos(lat2_rad)
        y = (math.cos(lat1_rad) * math.sin(lat2_rad) - 
             math.sin(lat1_rad) * math.cos(lat2_rad) * math.cos(delta_lon))
        
        heading = math.degrees(math.atan2(x, y))
        return (heading + 360) % 360
    
    def simulate_route(
        self, 
        route_id: int, 
        update_interval: int = 5,
        speed_kmh: float = 40.0,
        socketio=None
    ):
        """
        Simulate GPS tracking for a route
        
        Args:
            route_id: Route ID to simulate
            update_interval: Seconds between updates
            speed_kmh: Simulated vehicle speed in km/h
            socketio: SocketIO instance for broadcasting updates
        """
        try:
            # Fetch route details
            route = db.fetchone("""
                SELECT 
                    r.*,
                    ls.latitude AS start_lat, ls.longitude AS start_lon,
                    le.latitude AS end_lat, le.longitude AS end_lon,
                    a.id AS agent_id
                FROM routes r
                LEFT JOIN locations ls ON r.start_location = ls.id
                LEFT JOIN locations le ON r.end_location = le.id
                LEFT JOIN tbl_login a ON r.agent_id = a.id
                WHERE r.id = %s
            """, (route_id,))
            
            if not route:
                print(f"Route {route_id} not found")
                return
            
            start_lat = float(route['start_lat'])
            start_lon = float(route['start_lon'])
            end_lat = float(route['end_lat'])
            end_lon = float(route['end_lon'])
            agent_id = route['agent_id']
            
            # Calculate total distance
            total_distance = self.calculate_distance(start_lat, start_lon, end_lat, end_lon)
            
            # Calculate total time based on speed
            total_time_hours = total_distance / speed_kmh
            total_steps = int((total_time_hours * 3600) / update_interval)
            
            if total_steps == 0:
                total_steps = 10  # Minimum steps
            
            print(f"🚗 Starting GPS simulation for route {route_id}")
            print(f"   Distance: {total_distance:.2f} km, Steps: {total_steps}, Speed: {speed_kmh} km/h")
            
            # Initialize simulation state
            self.simulation_states[route_id] = {
                'route_id': route_id,
                'agent_id': agent_id,
                'current_step': 0,
                'total_steps': total_steps,
                'start_time': datetime.now(),
                'status': 'running'
            }
            
            # Create stop flag
            stop_flag = threading.Event()
            self.stop_flags[route_id] = stop_flag
            
            # Update route status to in_progress
            db.execute("UPDATE routes SET status='in_progress' WHERE id=%s", (route_id,))
            
            # Simulate movement
            for step in range(total_steps + 1):
                if stop_flag.is_set():
                    print(f"⏹️  Simulation stopped for route {route_id}")
                    break
                
                progress = step / total_steps
                current_lat, current_lon = self.interpolate_coordinates(
                    start_lat, start_lon, end_lat, end_lon, progress
                )
                
                # Calculate heading
                if step < total_steps:
                    next_progress = (step + 1) / total_steps
                    next_lat, next_lon = self.interpolate_coordinates(
                        start_lat, start_lon, end_lat, end_lon, next_progress
                    )
                    heading = self.calculate_heading(current_lat, current_lon, next_lat, next_lon)
                else:
                    heading = 0.0
                
                # Save to database
                db.single_insert("""
                    INSERT INTO location_tracking 
                    (route_id, agent_id, latitude, longitude, speed, heading, accuracy, timestamp)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, NOW())
                """, (route_id, agent_id, current_lat, current_lon, speed_kmh, heading, 5.0))
                
                # Update simulation state
                self.simulation_states[route_id]['current_step'] = step
                self.simulation_states[route_id]['current_lat'] = current_lat
                self.simulation_states[route_id]['current_lon'] = current_lon
                self.simulation_states[route_id]['progress'] = progress * 100
                
                # Broadcast via WebSocket if available
                if socketio:
                    socketio.emit('location_update', {
                        'route_id': route_id,
                        'agent_id': agent_id,
                        'latitude': current_lat,
                        'longitude': current_lon,
                        'speed': speed_kmh,
                        'heading': heading,
                        'progress': progress * 100,
                        'timestamp': datetime.now().isoformat(),
                        'is_simulation': True
                    })
                
                print(f"📍 Route {route_id}: Step {step}/{total_steps} ({progress*100:.1f}%) - {current_lat:.6f}, {current_lon:.6f}")
                
                # Wait before next update
                if step < total_steps:
                    time.sleep(update_interval)
            
            # Mark route as completed
            if not stop_flag.is_set():
                db.execute("UPDATE routes SET status='completed' WHERE id=%s", (route_id,))
                self.simulation_states[route_id]['status'] = 'completed'
                
                if socketio:
                    socketio.emit('route_completed', {
                        'route_id': route_id,
                        'agent_id': agent_id,
                        'timestamp': datetime.now().isoformat()
                    })
                
                print(f"✅ Simulation completed for route {route_id}")
            else:
                self.simulation_states[route_id]['status'] = 'stopped'
            
            # Cleanup
            if route_id in self.active_simulations:
                del self.active_simulations[route_id]
            if route_id in self.stop_flags:
                del self.stop_flags[route_id]
                
        except Exception as e:
            print(f"❌ Error in GPS simulation for route {route_id}: {e}")
            import traceback
            traceback.print_exc()
            
            if route_id in self.simulation_states:
                self.simulation_states[route_id]['status'] = 'error'
                self.simulation_states[route_id]['error'] = str(e)
    
    def start_simulation(
        self, 
        route_id: int, 
        update_interval: int = 5,
        speed_kmh: float = 40.0,
        socketio=None
    ) -> bool:
        """
        Start GPS simulation for a route in a background thread
        
        Returns:
            True if started successfully, False if already running
        """
        if route_id in self.active_simulations:
            print(f"⚠️  Simulation already running for route {route_id}")
            return False
        
        thread = threading.Thread(
            target=self.simulate_route,
            args=(route_id, update_interval, speed_kmh, socketio),
            daemon=True
        )
        thread.start()
        self.active_simulations[route_id] = thread
        
        return True
    
    def stop_simulation(self, route_id: int) -> bool:
        """
        Stop GPS simulation for a route
        
        Returns:
            True if stopped successfully, False if not running
        """
        if route_id not in self.stop_flags:
            print(f"⚠️  No simulation running for route {route_id}")
            return False
        
        self.stop_flags[route_id].set()
        return True
    
    def get_simulation_status(self, route_id: Optional[int] = None) -> dict:
        """
        Get status of simulations
        
        Args:
            route_id: Specific route ID, or None for all simulations
            
        Returns:
            Dictionary with simulation status
        """
        if route_id:
            return self.simulation_states.get(route_id, {'status': 'not_running'})
        else:
            return {
                'active_simulations': list(self.active_simulations.keys()),
                'states': self.simulation_states
            }
    
    def stop_all_simulations(self):
        """Stop all running simulations"""
        for route_id in list(self.stop_flags.keys()):
            self.stop_simulation(route_id)


# Global simulator instance
gps_simulator = GPSSimulator()


if __name__ == "__main__":
    # Test the simulator
    print("Testing GPS Simulator...")
    
    # Test interpolation
    lat, lon = gps_simulator.interpolate_coordinates(
        12.9716, 77.5946,  # Bangalore
        13.0827, 80.2707,  # Chennai
        0.5  # Midpoint
    )
    print(f"Midpoint: {lat}, {lon}")
    
    # Test distance calculation
    distance = gps_simulator.calculate_distance(
        12.9716, 77.5946,  # Bangalore
        13.0827, 80.2707   # Chennai
    )
    print(f"Distance: {distance:.2f} km")
    
    print("\n✅ GPS Simulator Ready!")
