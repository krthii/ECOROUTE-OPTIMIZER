"""
EcoRoute Optimizer - Data Engineering Module
Phase 1: Feature Engineering and Data Processing
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Tuple
from config import Database

db = Database()


class FeatureEngineering:
    """Feature engineering for route optimization ML models"""
    
    @staticmethod
    def calculate_average_speed_per_terrain(route_history: pd.DataFrame) -> Dict[str, float]:
        """
        Calculate average speed for different terrain types
        
        Args:
            route_history: DataFrame with columns [terrain_type, distance_km, actual_duration_min]
            
        Returns:
            Dictionary mapping terrain type to average speed (km/h)
        """
        if route_history.empty:
            return {}
        
        route_history['speed_kmh'] = (
            route_history['distance_km'] / (route_history['actual_duration_min'] / 60)
        )
        
        terrain_speeds = route_history.groupby('terrain_type')['speed_kmh'].mean().to_dict()
        return terrain_speeds
    
    @staticmethod
    def calculate_fuel_consumption_rate(
        vehicle_id: int, 
        distance_km: float, 
        fuel_consumed: float,
        terrain_factor: float = 1.0,
        load_weight: float = 0.0,
        max_capacity: float = 1000.0
    ) -> float:
        """
        Calculate fuel consumption rate with adjustments
        
        Args:
            vehicle_id: Vehicle identifier
            distance_km: Distance traveled
            fuel_consumed: Actual fuel consumed (liters)
            terrain_factor: Terrain difficulty multiplier (1.0 = flat)
            load_weight: Current load weight (kg)
            max_capacity: Maximum vehicle capacity (kg)
            
        Returns:
            Fuel consumption rate (liters per km)
        """
        if distance_km == 0:
            return 0.0
        
        # Base consumption rate
        base_rate = fuel_consumed / distance_km
        
        # Load factor: increases consumption with heavier loads
        load_factor = 1 + (load_weight / max_capacity) * 0.15
        
        # Adjusted rate
        adjusted_rate = base_rate * terrain_factor * load_factor
        
        return round(adjusted_rate, 4)
    
    @staticmethod
    def calculate_driver_performance_score(agent_id: int) -> float:
        """
        Calculate comprehensive driver performance score (0-100)
        
        Factors:
        - On-time delivery rate (40%)
        - Fuel efficiency (30%)
        - Route adherence (20%)
        - Customer feedback (10%)
        
        Args:
            agent_id: Driver/agent identifier
            
        Returns:
            Performance score (0-100)
        """
        try:
            # Fetch driver stats
            stats = db.fetchone("""
                SELECT 
                    total_deliveries,
                    on_time_deliveries,
                    avg_fuel_efficiency,
                    total_distance_km,
                    total_fuel_consumed
                FROM driver_performance
                WHERE agent_id = %s
            """, (agent_id,))
            
            if not stats or stats['total_deliveries'] == 0:
                return 50.0  # Default score for new drivers
            
            # On-time rate (40 points)
            on_time_rate = (stats['on_time_deliveries'] / stats['total_deliveries']) * 40
            
            # Fuel efficiency (30 points)
            # Compare against baseline of 0.08 L/km
            baseline_efficiency = 0.08
            actual_efficiency = stats['total_fuel_consumed'] / stats['total_distance_km'] if stats['total_distance_km'] > 0 else baseline_efficiency
            efficiency_score = max(0, (1 - (actual_efficiency - baseline_efficiency) / baseline_efficiency) * 30)
            
            # Route adherence (20 points) - placeholder for now
            route_adherence_score = 15.0  # Will be calculated from GPS tracking
            
            # Customer feedback (10 points) - placeholder
            customer_score = 8.0  # Will be from feedback system
            
            total_score = on_time_rate + efficiency_score + route_adherence_score + customer_score
            
            return round(min(100, max(0, total_score)), 2)
            
        except Exception as e:
            print(f"Error calculating performance score: {e}")
            return 50.0
    
    @staticmethod
    def calculate_time_of_day_factor(hour: int) -> float:
        """
        Calculate traffic multiplier based on time of day
        
        Args:
            hour: Hour of day (0-23)
            
        Returns:
            Traffic factor (1.0 = normal, >1.0 = slower)
        """
        # Rush hours: 7-10 AM and 5-8 PM
        if 7 <= hour <= 10 or 17 <= hour <= 20:
            return 1.4  # 40% slower
        # Mid-day
        elif 11 <= hour <= 16:
            return 1.1  # 10% slower
        # Night/early morning
        else:
            return 0.9  # 10% faster
    
    @staticmethod
    def calculate_weather_impact_score(
        weather_condition: str,
        wind_speed: float,
        precipitation: float,
        visibility: float
    ) -> float:
        """
        Calculate weather impact on delivery (0-1, higher = worse)
        
        Args:
            weather_condition: Description (e.g., 'clear', 'rain', 'snow')
            wind_speed: Wind speed in km/h
            precipitation: Precipitation in mm
            visibility: Visibility in km
            
        Returns:
            Weather impact score (0 = no impact, 1 = severe impact)
        """
        score = 0.0
        
        # Base condition score
        condition_scores = {
            'clear': 0.0,
            'cloudy': 0.1,
            'fog': 0.3,
            'rain': 0.4,
            'heavy rain': 0.7,
            'snow': 0.8,
            'storm': 1.0
        }
        score += condition_scores.get(weather_condition.lower(), 0.2)
        
        # Wind impact
        if wind_speed > 50:
            score += 0.3
        elif wind_speed > 30:
            score += 0.15
        
        # Precipitation impact
        if precipitation > 10:
            score += 0.2
        elif precipitation > 5:
            score += 0.1
        
        # Visibility impact
        if visibility < 1:
            score += 0.3
        elif visibility < 5:
            score += 0.15
        
        return min(1.0, score)
    
    @staticmethod
    def calculate_terrain_difficulty(elevation_gain: float, distance_km: float) -> float:
        """
        Calculate terrain difficulty factor
        
        Args:
            elevation_gain: Total elevation gain in meters
            distance_km: Total distance in km
            
        Returns:
            Terrain difficulty factor (1.0 = flat, >1.0 = hilly)
        """
        if distance_km == 0:
            return 1.0
        
        # Elevation gain per km
        gain_per_km = elevation_gain / distance_km
        
        if gain_per_km < 10:
            return 1.0  # Flat
        elif gain_per_km < 30:
            return 1.15  # Gentle hills
        elif gain_per_km < 60:
            return 1.3  # Moderate hills
        else:
            return 1.5  # Steep/mountainous


class DataPreprocessing:
    """Data cleaning and preprocessing utilities"""
    
    @staticmethod
    def clean_route_data(df: pd.DataFrame) -> pd.DataFrame:
        """
        Clean and validate route data
        
        Args:
            df: Raw route data
            
        Returns:
            Cleaned DataFrame
        """
        # Remove duplicates
        df = df.drop_duplicates()
        
        # Handle missing values
        numeric_columns = df.select_dtypes(include=[np.number]).columns
        df[numeric_columns] = df[numeric_columns].fillna(df[numeric_columns].median())
        
        # Remove outliers (IQR method)
        for col in ['actual_duration_min', 'actual_fuel_consumed']:
            if col in df.columns:
                Q1 = df[col].quantile(0.25)
                Q3 = df[col].quantile(0.75)
                IQR = Q3 - Q1
                df = df[(df[col] >= Q1 - 1.5 * IQR) & (df[col] <= Q3 + 1.5 * IQR)]
        
        return df
    
    @staticmethod
    def normalize_features(df: pd.DataFrame, columns: List[str]) -> pd.DataFrame:
        """
        Normalize numerical features to 0-1 range
        
        Args:
            df: DataFrame
            columns: List of columns to normalize
            
        Returns:
            DataFrame with normalized columns
        """
        for col in columns:
            if col in df.columns:
                min_val = df[col].min()
                max_val = df[col].max()
                if max_val > min_val:
                    df[f'{col}_normalized'] = (df[col] - min_val) / (max_val - min_val)
        
        return df
    
    @staticmethod
    def encode_categorical(df: pd.DataFrame, columns: List[str]) -> pd.DataFrame:
        """
        One-hot encode categorical variables
        
        Args:
            df: DataFrame
            columns: List of categorical columns
            
        Returns:
            DataFrame with encoded columns
        """
        return pd.get_dummies(df, columns=columns, drop_first=True)


class HistoricalDataCollector:
    """Collect and store historical route data for model training"""
    
    @staticmethod
    def log_completed_route(
        route_id: int,
        actual_duration_min: int,
        actual_fuel_consumed: float,
        weather_condition: str,
        weather_temperature: float,
        traffic_level: str,
        start_time: datetime,
        end_time: datetime,
        notes: str = ""
    ) -> bool:
        """
        Log completed route data for historical analysis
        
        Returns:
            True if successful, False otherwise
        """
        try:
            query = """
                INSERT INTO route_history 
                (route_id, actual_duration_min, actual_fuel_consumed, 
                 weather_condition, weather_temperature, traffic_level, 
                 start_time, end_time, notes)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            db.single_insert(query, (
                route_id, actual_duration_min, actual_fuel_consumed,
                weather_condition, weather_temperature, traffic_level,
                start_time, end_time, notes
            ))
            
            # Update driver performance
            HistoricalDataCollector.update_driver_performance(route_id)
            
            return True
        except Exception as e:
            print(f"Error logging route history: {e}")
            return False
    
    @staticmethod
    def update_driver_performance(route_id: int):
        """Update driver performance metrics after route completion"""
        try:
            # Get route and history data
            route = db.fetchone("SELECT agent_id, distance FROM routes WHERE id = %s", (route_id,))
            history = db.fetchone("SELECT actual_fuel_consumed FROM route_history WHERE route_id = %s ORDER BY id DESC LIMIT 1", (route_id,))
            
            if not route:
                return
            
            agent_id = route['agent_id']
            distance = float(route['distance']) if route['distance'] else 0
            fuel = history['actual_fuel_consumed'] if history else 0
            
            # Update performance stats
            db.execute("""
                UPDATE driver_performance
                SET total_deliveries = total_deliveries + 1,
                    completed_deliveries = completed_deliveries + 1,
                    total_distance_km = total_distance_km + %s,
                    total_fuel_consumed = total_fuel_consumed + %s,
                    avg_fuel_efficiency = total_fuel_consumed / NULLIF(total_distance_km, 0)
                WHERE agent_id = %s
            """, (distance, fuel, agent_id))
            
            # Recalculate performance score
            score = FeatureEngineering.calculate_driver_performance_score(agent_id)
            db.execute("""
                UPDATE driver_performance
                SET performance_score = %s
                WHERE agent_id = %s
            """, (score, agent_id))
            
        except Exception as e:
            print(f"Error updating driver performance: {e}")
    
    @staticmethod
    def get_training_data(limit: int = 1000) -> pd.DataFrame:
        """
        Fetch historical data for model training
        
        Args:
            limit: Maximum number of records to fetch
            
        Returns:
            DataFrame with training data
        """
        try:
            query = """
                SELECT 
                    rh.*,
                    r.distance,
                    r.estimated_time,
                    v.type as vehicle_type,
                    v.fuel_type,
                    vs.avg_fuel_consumption_per_km,
                    dp.performance_score
                FROM route_history rh
                JOIN routes r ON rh.route_id = r.id
                LEFT JOIN vehicles v ON r.vehicle_id = v.id
                LEFT JOIN vehicle_specs vs ON v.id = vs.vehicle_id
                LEFT JOIN driver_performance dp ON r.agent_id = dp.agent_id
                WHERE rh.actual_duration_min IS NOT NULL
                ORDER BY rh.completed_at DESC
                LIMIT %s
            """
            data = db.fetchall(query, (limit,))
            return pd.DataFrame(data)
        except Exception as e:
            print(f"Error fetching training data: {e}")
            return pd.DataFrame()


# Utility functions
def get_current_fuel_price(fuel_type: str) -> float:
    """Get current fuel price per liter"""
    try:
        result = db.fetchone("""
            SELECT price_per_liter 
            FROM fuel_prices 
            WHERE fuel_type = %s 
            ORDER BY effective_date DESC 
            LIMIT 1
        """, (fuel_type,))
        return float(result['price_per_liter']) if result else 100.0
    except:
        return 100.0


if __name__ == "__main__":
    # Test feature engineering
    print("Testing Feature Engineering Module...")
    
    # Test driver performance score
    score = FeatureEngineering.calculate_driver_performance_score(2)
    print(f"Driver Performance Score: {score}")
    
    # Test time of day factor
    morning_rush = FeatureEngineering.calculate_time_of_day_factor(8)
    print(f"Morning Rush Hour Factor: {morning_rush}")
    
    # Test weather impact
    weather_score = FeatureEngineering.calculate_weather_impact_score('rain', 25, 5, 8)
    print(f"Weather Impact Score: {weather_score}")
    
    print("\n✅ Data Engineering Module Ready!")
