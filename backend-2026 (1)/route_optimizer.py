import pandas as pd
import requests
import json
import numpy as np
import joblib
import traceback
import time
from typing import List, Dict

# API Keys
import os

OPENWEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY")


# Mappings and Constants
VEHICLE_TYPES = ['Car', 'Truck', 'Motorcycle']
FUEL_TYPES = ['Petrol', 'Diesel', 'Electric']
VEHICLE_ENCODING = {typ: idx for idx, typ in enumerate(VEHICLE_TYPES)}
FUEL_ENCODING = {typ: idx for idx, typ in enumerate(FUEL_TYPES)}

VEHICLE_DEFAULTS = {
    'Car': {'mileage': 15.0, 'fuel_capacity': 50.0},
    'Truck': {'mileage': 10.0, 'fuel_capacity': 100.0},
    'Motorcycle': {'mileage': 30.0, 'fuel_capacity': 20.0}
}

FUEL_DEFAULTS = {
    'Petrol': 200.0,
    'Diesel': 250.0,
    'Electric': 0.0
}

# Mapping Dictionaries
WAYTYPE_MAPPING = {
    0: 'Unknown', 1: 'State Road', 2: 'Road', 3: 'Street', 4: 'Path',
    5: 'Track', 6: 'Cycleway', 7: 'Footway', 8: 'Steps', 9: 'Ferry', 10: 'Construction'
}
WAYCATEGORY_MAPPING = {
    0: 'No category', 1: 'Highway', 2: 'Tollways', 4: 'Steps', 8: 'Ferry', 16: 'Ford'
}
SURFACE_MAPPING = {
    0: 'Unknown', 1: 'Paved', 2: 'Unpaved', 3: 'Asphalt', 4: 'Concrete', 5: 'Cobblestone',
    6: 'Metal', 7: 'Wood', 8: 'Compacted Gravel', 9: 'Fine Gravel', 10: 'Gravel',
    11: 'Dirt', 12: 'Ground', 13: 'Ice', 14: 'Paving Stones', 15: 'Sand',
    16: 'Woodchips', 17: 'Grass', 18: 'Grass Paver'
}
MAPPINGS = {
    'waytype': WAYTYPE_MAPPING,
    'waycategory': WAYCATEGORY_MAPPING,
    'surface': SURFACE_MAPPING
}

# Scores
ROAD_SCORES = {
    'Highway': 0.1, 'State Road': 0.2, 'Road': 0.3, 'Street': 0.2,
    'Cycleway': 0.5, 'Path': 0.7, 'Track': 0.8, 'Footway': 0.9, 'Steps': 1.0,
    'Ferry': 0.6, 'Construction': 0.9, 'Unknown': 0.5, 'No category': 0.5,
    'Tollways': 0.15, 'Ford': 0.8
}
SURFACE_SCORES = {
    'Paved': 0.1, 'Asphalt': 0.1, 'Concrete': 0.15, 'Cobblestone': 0.4,
    'Compacted Gravel': 0.3, 'Fine Gravel': 0.4, 'Gravel': 0.5,
    'Dirt': 0.7, 'Ground': 0.8, 'Sand': 0.9, 'Grass': 0.9, 'Wood': 0.6,
    'Metal': 0.3, 'Ice': 1.0, 'Woodchips': 0.8, 'Grass Paver': 0.7,
    'Unpaved': 0.6, 'Unknown': 0.5
}
WEATHER_CATEGORIES = {
    'normal': 0.1, 'cloudy': 0.4, 'windy': 0.55, 'rainy': 0.8, 'snowy': 1.0
}

ROUTE_PROFILES = {
    'fastest': {'name': 'Fastest Route', 'preference': 'fastest', 'description': 'Optimized for shortest travel time', 'color': '#28a745'},
    'shortest': {'name': 'Shortest Route', 'preference': 'shortest', 'description': 'Optimized for shortest distance', 'color': '#ffc107'},
    'recommended': {'name': 'Recommended Route', 'preference': 'recommended', 'description': 'Balanced route option', 'color': '#0d6efd'}
}

# Helper Functions
def decode_polyline_3d(encoded):
    index = 0
    lat = 0
    lng = 0
    elev = 0
    coordinates = []
    while index < len(encoded):
        for coord_type in range(3):
            shift = 0
            result = 0
            while True:
                byte = ord(encoded[index]) - 63
                index += 1
                result |= (byte & 0x1f) << shift
                shift += 5
                if not byte >= 0x20:
                    break
            delta = (result >> 1) if (result & 1) == 0 else -(result >> 1)
            if coord_type == 0:
                lat += delta
            elif coord_type == 1:
                lng += delta
            else:
                elev += delta
        coordinates.append([lat / 1e5, lng / 1e5, elev / 1000])
    return coordinates

def haversine(coord1, coord2):
    R = 6371
    lat1, lon1 = np.radians([coord1[0], coord1[1]])
    lat2, lon2 = np.radians([coord2[0], coord2[1]])
    dlat, dlon = lat2 - lat1, lon2 - lon1
    a = np.sin(dlat/2)**2 + np.cos(lat1) * np.cos(lat2) * np.sin(dlon/2)**2
    c = 2 * np.arctan2(np.sqrt(a), np.sqrt(1-a))
    return R * c

def get_weather_category(desc: str, wind_speed: float) -> str:
    desc_lower = desc.lower()
    if any(word in desc_lower for word in ['clear', 'sunny', 'fair']):
        return 'normal'
    elif any(word in desc_lower for word in ['cloud', 'overcast', '霧']):
        return 'cloudy'
    elif wind_speed > 10:
        return 'windy'
    elif any(word in desc_lower for word in ['rain', 'drizzle', 'shower']):
        return 'rainy'
    elif any(word in desc_lower for word in ['snow', 'sleet']):
        return 'snowy'
    else:
        return 'normal'

def compute_weighted_score(summary: List[Dict], score_map: Dict, mapping_key: str = None) -> float:
    if not summary:
        return 0.5
    total_distance = sum(item['distance'] for item in summary)
    if total_distance == 0:
        return 0.5
    weighted_sum = 0
    for item in summary:
        val_name = MAPPINGS.get(mapping_key, {}).get(item['value'], 'Unknown')
        score = score_map.get(val_name, 0.5)
        weighted_sum += score * item['distance']
    return weighted_sum / total_distance if total_distance > 0 else 0.5

def get_terrain_score(elevation_gain_km: float, total_distance_km: float) -> float:
    if total_distance_km == 0:
        return 0.0
    gain_pct = elevation_gain_km / total_distance_km
    if gain_pct < 0.01:
        return 0.1
    elif gain_pct < 0.05:
        return 0.4
    else:
        return 0.8

def identify_risky_segments(all_points, waytype_summary, surface_summary, threshold=0.6):
    risky_areas = []
    risky_markers = []
    try:
        if waytype_summary:
            for item in waytype_summary:
                val_name = WAYTYPE_MAPPING.get(item['value'], 'Unknown')
                score = ROAD_SCORES.get(val_name, 0.5)
                if score >= threshold and 'segments' in item:
                    for segment in item['segments']:
                        start_idx, end_idx = segment[0], segment[1]
                        if start_idx < len(all_points) and end_idx < len(all_points):
                            segment_coords = [[pt[0], pt[1]] for pt in all_points[start_idx:end_idx+1]]
                            risky_areas.append({'coordinates': segment_coords, 'type': 'road', 'risk_score': score, 'description': f'{val_name} (Road Risk)'})
                            mid_idx = (start_idx + end_idx) // 2
                            risky_markers.append({'coordinates': [all_points[mid_idx][0], all_points[mid_idx][1]], 'type': 'road', 'risk_score': score, 'description': f'{val_name} Segment'})
        if surface_summary:
            for item in surface_summary:
                val_name = SURFACE_MAPPING.get(item['value'], 'Unknown')
                score = SURFACE_SCORES.get(val_name, 0.5)
                if score >= threshold and 'segments' in item:
                    for segment in item['segments']:
                        start_idx, end_idx = segment[0], segment[1]
                        if start_idx < len(all_points) and end_idx < len(all_points):
                            segment_coords = [[pt[0], pt[1]] for pt in all_points[start_idx:end_idx+1]]
                            risky_areas.append({'coordinates': segment_coords, 'type': 'surface', 'risk_score': score, 'description': f'{val_name} (Surface Risk)'})
                            mid_idx = (start_idx + end_idx) // 2
                            risky_markers.append({'coordinates': [all_points[mid_idx][0], all_points[mid_idx][1]], 'type': 'surface', 'risk_score': score, 'description': f'{val_name} Surface'})
    except Exception as e:
        print(f"Error identifying risky segments: {e}")
    return risky_areas, risky_markers

def generate_route_analysis(route, all_routes, vehicle_type, fuel_type):
    analysis = {'summary': '', 'safety_analysis': '', 'time_analysis': '', 'terrain_analysis': '', 'recommendation': '', 'comparison': {}}
    time_diff = 0
    if len(all_routes) > 1:
        best_time = min(r['adjusted_eta_min'] for r in all_routes if r['adjusted_eta_min'])
        time_diff = route['adjusted_eta_min'] - best_time
    
    safety_factors = []
    if route['road_score'] > 0.6: safety_factors.append(f"Road ({route['road_score']:.2f})")
    if route['surface_score'] > 0.6: safety_factors.append(f"Surface ({route['surface_score']:.2f})")
    if route['terrain_score'] > 0.6: safety_factors.append(f"Terrain ({route['terrain_score']:.2f})")
    safety_analysis = "Good safety profile" if not safety_factors else f"Caution: {', '.join(safety_factors)}"
    
    time_analysis = "Fastest route" if time_diff <= 0 else f"{time_diff:.0f} min slower"
    terrain_analysis = "High elevation gain" if route['elevation_gain_km'] > 0.5 else "Moderate terrain"
    recommendation = "✅ RECOMMENDED" if route['is_recommended'] else "Alternative"
    
    analysis['summary'] = f"{route['route_name']}: {route['total_distance_km']} km, {route['adjusted_eta_min']} min"
    analysis['safety_analysis'] = safety_analysis
    analysis['time_analysis'] = time_analysis
    analysis['terrain_analysis'] = terrain_analysis
    analysis['recommendation'] = recommendation
    return analysis

def get_route_from_api(start_coord, end_coord, route_type):
    try:
        params = {
            'coordinates': [[start_coord['lon'], start_coord['lat']], [end_coord['lon'], end_coord['lat']]],
            'extra_info': ['waytype', 'waycategory', 'surface'],
            'attributes': ['avgspeed'],
            'elevation': True,
            'preference': ROUTE_PROFILES.get(route_type, {}).get('preference', 'recommended')
        }
        response = requests.post(
            'https://api.openrouteservice.org/v2/directions/driving-car',
            headers={'Authorization': API_KEYS['openrouteservice'], 'Content-Type': 'application/json'},
            json=params, timeout=30
        )
        if response.status_code != 200:
            print(f"ORS error {route_type}: {response.text}")
            return None
        return response.json().get('routes', [])[0]
    except Exception as e:
        print(f"Error fetching {route_type}: {e}")
        return None

def process_route(route_data, vehicle_type, fuel_type, weather_score, model, route_type):
    try:
        route = route_data
        total_distance_km = route['summary']['distance'] / 1000
        estimated_time_min = route['summary']['duration'] / 60
        all_points = decode_polyline_3d(route['geometry'])
        
        elevation_gain_km = 0
        elevations = [p[2] for p in all_points]
        for j in range(1, len(all_points)):
            d = all_points[j][2] - all_points[j-1][2]
            if d > 0: elevation_gain_km += d / 1000
        avg_elev = np.mean(elevations) if elevations else 0

        waytype_summary = route.get('extras', {}).get('waytype', {}).get('summary', [])
        surface_summary = route.get('extras', {}).get('surface', {}).get('summary', [])
        road_score = compute_weighted_score(waytype_summary, ROAD_SCORES, 'waytype')
        surface_score = compute_weighted_score(surface_summary, SURFACE_SCORES, 'surface')
        terrain_score = get_terrain_score(elevation_gain_km, total_distance_km)
        risky_areas, risky_markers = identify_risky_segments(all_points, waytype_summary, surface_summary)

        # ML Prediction
        vehicle_encoded = VEHICLE_ENCODING.get(vehicle_type, 0)
        fuel_encoded = FUEL_ENCODING.get(fuel_type, 0)
        mileage = VEHICLE_DEFAULTS.get(vehicle_type, {}).get('mileage', 15.0)
        fuel_capacity = VEHICLE_DEFAULTS.get(vehicle_type, {}).get('fuel_capacity', 50.0)
        carbon_emission = FUEL_DEFAULTS.get(fuel_type, 150.0)
        
        X_pred = pd.DataFrame({
            'total_distance_km': [total_distance_km], 'mileage': [mileage], 'fuel_capacity': [fuel_capacity],
            'carbon_emission_g_per_km': [carbon_emission], 'resting_time_min': [0.0], 'total_incidents': [0.0],
            'weather_score': [weather_score], 'road_score': [road_score], 'surface_score': [surface_score],
            'terrain_score': [terrain_score], 'average_elevation_m': [avg_elev],
            'vehicle_type_encoded': [vehicle_encoded], 'fuel_type_encoded': [fuel_encoded]
        })
        
        adjusted_eta_min = estimated_time_min
        if model:
            try:
                adjusted_eta_min = float(model.predict(X_pred)[0])
            except:
                pass
        
        return {
            'route_type': route_type,
            'route_name': ROUTE_PROFILES[route_type]['name'],
            'route_description': ROUTE_PROFILES[route_type]['description'],
            'route_color': ROUTE_PROFILES[route_type]['color'],
            'route_coordinates': [[pt[0], pt[1]] for pt in all_points],
            'total_distance_km': round(total_distance_km, 2),
            'estimated_time_min': round(estimated_time_min, 0),
            'adjusted_eta_min': round(adjusted_eta_min, 0),
            'elevation_gain_km': round(elevation_gain_km, 2),
            'road_score': round(road_score, 2),
            'surface_score': round(surface_score, 2),
            'terrain_score': round(terrain_score, 2),
            'weather_score': round(weather_score, 2),
            'risky_areas': risky_areas,
            'risky_markers': risky_markers,
            'is_recommended': False 
        }
    except Exception as e:
        print(f"Error process_route: {e}")
        traceback.print_exc()
        return None

def get_optimized_routes(start_coord, end_coord, vehicle_type, fuel_type, model=None):
    """
    Main entry point.
    start_coord, end_coord: {'lat': float, 'lon': float}
    """
    try:
        # Ensure coordinates are dicts
        if not isinstance(start_coord, dict):
            start_coord = {'lat': start_coord.get('lat'), 'lon': start_coord.get('lon')}
        if not isinstance(end_coord, dict):
            end_coord = {'lat': end_coord.get('lat'), 'lon': end_coord.get('lon')}
            
        # 1. Weather
        weather_score = 0.5
        try:
            url = f'https://api.openweathermap.org/data/2.5/weather?lat={start_coord.get("lat")}&lon={start_coord.get("lon")}&appid={API_KEYS["openweathermap"]}&units=metric'
            r = requests.get(url, timeout=5)
            if r.status_code == 200:
                d = r.json()
                weather_score = WEATHER_CATEGORIES.get(get_weather_category(d['weather'][0]['description'], d.get('wind', {}).get('speed', 0)), 0.5)
        except Exception as weather_err:
            print(f"Weather API failed: {weather_err}, using default")

        # 2. Fetch & Process Routes
        processed_routes = []
        for route_type in ['fastest', 'shortest', 'recommended']:
            route_data = get_route_from_api(start_coord, end_coord, route_type)
            if route_data:
                info = process_route(route_data, vehicle_type, fuel_type, weather_score, model, route_type)
                if info: processed_routes.append(info)
            time.sleep(0.5)
        
        if not processed_routes:
            return None, "No routes found"

        # 3. Re-sort and relabel routes based on ACTUAL metrics (not API preference)
        
        # Find the actual fastest route (by time) - THIS IS THE RECOMMENDED ONE
        fastest_route = min(processed_routes, key=lambda x: x['adjusted_eta_min'])
        # Find the actual shortest route (by distance)
        shortest_route = min(processed_routes, key=lambda x: x['total_distance_km'])
        
        # Calculate composite score for reference
        for r in processed_routes:
            r['composite_score'] = (r['adjusted_eta_min'] * 0.3 + r['road_score'] * 25 + r['surface_score'] * 25 + r['terrain_score'] * 20)
        
        # Relabel routes based on actual characteristics
        for r in processed_routes:
            if r is fastest_route:
                r['route_name'] = 'Fastest Route'
                r['route_description'] = 'Optimized for shortest travel time'
                r['route_color'] = '#28a745'
                r['route_type'] = 'fastest'
                r['is_recommended'] = True  # Fastest is recommended
            elif r is shortest_route:
                r['route_name'] = 'Shortest Route'
                r['route_description'] = 'Optimized for shortest distance'
                r['route_color'] = '#ffc107'
                r['route_type'] = 'shortest'
                r['is_recommended'] = False
            else:
                r['route_name'] = 'Balanced Route'
                r['route_description'] = 'Alternative route option'
                r['route_color'] = '#17a2b8'
                r['route_type'] = 'balanced'
                r['is_recommended'] = False
            
            r['analysis'] = generate_route_analysis(r, processed_routes, vehicle_type, fuel_type)
        
        # Sort: Fastest (recommended) first, then Shortest, then others
        def sort_key(route):
            if route['route_type'] == 'fastest':
                return 0
            elif route['route_type'] == 'shortest':
                return 1
            else:
                return 2
        
        processed_routes.sort(key=sort_key)
            
        return processed_routes, None

    except Exception as e:
        traceback.print_exc()
        return None, str(e)
