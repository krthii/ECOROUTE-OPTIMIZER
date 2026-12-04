"""
EcoRoute Optimizer - AI Chatbot Engine
Intelligent assistant for delivery partners
"""

import json
import re
import os
import google.generativeai as genai
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
from config import Database

db = Database()


class ChatbotEngine:
    """AI-powered chatbot for delivery partners using Gemini RAG"""
    
    def __init__(self):
        # Configure Gemini
        try:
            genai.configure(api_key=db.GEMINI_API_KEY)
            self.model = genai.GenerativeModel('gemini-2.5-flash')
            self.has_gemini = True
        except Exception as e:
            print(f"⚠️ Gemini configuration failed: {e}")
            self.has_gemini = False

        # Load Knowledge Base
        self.knowledge_base = ""
        try:
            kb_path = os.path.join(os.path.dirname(__file__), 'knowledge_base.txt')
            if os.path.exists(kb_path):
                with open(kb_path, 'r', encoding='utf-8') as f:
                    self.knowledge_base = f.read()
            else:
                print("⚠️ Knowledge base file not found")
        except Exception as e:
            print(f"⚠️ Error loading knowledge base: {e}")

        self.intents = self.load_intents()  # Fallback intents
        self.context_store: Dict[int, dict] = {}  # agent_id -> context
    
    def load_intents(self) -> dict:
        """Load chatbot intents and responses"""
        return {
            'greeting': {
                'patterns': [
                    r'\b(hi|hello|hey|good morning|good afternoon|good evening)\b',
                ],
                'responses': [
                    "Hello! I'm your delivery assistant. How can I help you today?",
                    "Hi there! Ready to assist with your deliveries!",
                    "Hey! What can I help you with?"
                ]
            },
            'route_info': {
                'patterns': [
                    r'\b(route|delivery|assignment|task)\b.*\b(info|details|information)\b',
                    r'(what|which|show).*\b(route|delivery|assignment)\b',
                    r'\bmy (route|delivery|assignment)s?\b'
                ],
                'responses': [],
                'action': 'get_agent_routes'
            },
            'performance': {
                'patterns': [
                    r'\b(performance|score|rating|stats|statistics)\b',
                    r'how.*\b(doing|performing)\b',
                    r'\bmy (performance|score|rating)\b'
                ],
                'responses': [],
                'action': 'get_performance_stats'
            },
            'schedule': {
                'patterns': [
                    r'\b(schedule|timing|time|when)\b',
                    r'(what time|when).*\b(deliver|delivery|route)\b',
                    r'\btoday.*\b(schedule|routes)\b'
                ],
                'responses': [],
                'action': 'get_schedule'
            },
            'navigation': {
                'patterns': [
                    r'\b(navigate|navigation|directions|how to get)\b',
                    r'\b(route|way) to\b',
                    r'\bshow.*\b(map|directions)\b'
                ],
                'responses': [
                    "I can help with navigation! Please check the route map in your app for turn-by-turn directions.",
                    "Navigation is available in the route details screen. Tap on the map to see full directions."
                ]
            },
            'fuel_tips': {
                'patterns': [
                    r'\b(fuel|gas|petrol|diesel).*\b(save|efficiency|tips|consumption)\b',
                    r'\bsave.*\bfuel\b',
                    r'\bfuel.*\b(efficient|economy)\b'
                ],
                'responses': [
                    "💡 Fuel-saving tips:\n• Maintain steady speed\n• Avoid harsh braking\n• Keep tires properly inflated\n• Use AC sparingly\n• Plan routes to avoid traffic",
                    "To improve fuel efficiency:\n• Follow the optimized route\n• Avoid idling\n• Accelerate smoothly\n• Maintain your vehicle regularly"
                ]
            },
            'emergency': {
                'patterns': [
                    r'\b(emergency|urgent|help|problem|issue|accident)\b',
                    r'\b(stuck|breakdown|broken)\b',
                    r'\bneed.*\bhelp\b'
                ],
                'responses': [
                    "🚨 Emergency Support:\n• Call dispatch: [Emergency Number]\n• Your location is being tracked\n• Stay safe and wait for assistance",
                    "I've noted your emergency. Please contact dispatch immediately at [Emergency Number]. Your current location has been logged."
                ],
                'action': 'log_emergency'
            },
            'weather': {
                'patterns': [
                    r'\b(weather|rain|storm|forecast)\b',
                    r'\b(raining|sunny|cloudy)\b'
                ],
                'responses': [
                    "Weather conditions can affect your route. Drive safely and adjust your speed in adverse weather.",
                    "Please check the weather forecast in your app. Drive cautiously in bad weather conditions."
                ]
            },
            'eta': {
                'patterns': [
                    r'\b(eta|arrival|reach|arrive)\b',
                    r'(when|what time).*\b(arrive|reach|get there)\b',
                    r'\bhow long\b'
                ],
                'responses': [],
                'action': 'calculate_eta'
            },
            'thanks': {
                'patterns': [
                    r'\b(thank|thanks|thx|appreciate)\b',
                ],
                'responses': [
                    "You're welcome! Safe travels! 🚗",
                    "Happy to help! Drive safely!",
                    "Anytime! Have a great delivery!"
                ]
            },
            'goodbye': {
                'patterns': [
                    r'\b(bye|goodbye|see you|later)\b',
                ],
                'responses': [
                    "Goodbye! Drive safely! 👋",
                    "See you later! Safe deliveries!",
                    "Take care! Happy delivering!"
                ]
            }
        }
    
    def classify_intent(self, message: str) -> Tuple[str, float]:
        """
        Classify user message intent
        
        Returns:
            Tuple of (intent_name, confidence_score)
        """
        message_lower = message.lower()
        best_match = ('unknown', 0.0)
        
        for intent_name, intent_data in self.intents.items():
            for pattern in intent_data['patterns']:
                if re.search(pattern, message_lower):
                    # Simple confidence based on pattern match
                    confidence = 0.8 if len(pattern) > 20 else 0.7
                    if confidence > best_match[1]:
                        best_match = (intent_name, confidence)
        
        return best_match
    
    def extract_entities(self, message: str) -> dict:
        """Extract entities from message (route IDs, dates, etc.)"""
        entities = {}
        
        # Extract route ID
        route_match = re.search(r'\broute\s*#?(\d+)\b', message.lower())
        if route_match:
            entities['route_id'] = int(route_match.group(1))
        
        # Extract date references
        if re.search(r'\btoday\b', message.lower()):
            entities['date'] = datetime.now().date()
        elif re.search(r'\btomorrow\b', message.lower()):
            entities['date'] = (datetime.now() + timedelta(days=1)).date()
        
        return entities
    
    def get_agent_routes(self, agent_id: int) -> str:
        """Get agent's current routes"""
        try:
            routes = db.fetchall("""
                SELECT 
                    r.id,
                    r.status,
                    ls.name AS start_location,
                    le.name AS end_location,
                    r.distance,
                    r.estimated_time
                FROM routes r
                LEFT JOIN locations ls ON r.start_location = ls.id
                LEFT JOIN locations le ON r.end_location = le.id
                WHERE r.agent_id = %s
                AND r.status IN ('assigned', 'in_progress')
                ORDER BY r.created_at DESC
            """, (agent_id,))
            
            if not routes:
                return "You don't have any active routes right now. Check with dispatch for new assignments!"
            
            response = f"📦 You have {len(routes)} active route(s):\n\n"
            for route in routes:
                status_emoji = "🚗" if route['status'] == 'in_progress' else "📋"
                response += f"{status_emoji} Route #{route['id']}\n"
                response += f"   From: {route['start_location']}\n"
                response += f"   To: {route['end_location']}\n"
                if route['distance']:
                    response += f"   Distance: {route['distance']} km\n"
                response += f"   Status: {route['status'].replace('_', ' ').title()}\n\n"
            
            return response.strip()
            
        except Exception as e:
            print(f"Error fetching routes: {e}")
            return "Sorry, I couldn't fetch your routes right now. Please try again."
    
    def get_performance_stats(self, agent_id: int) -> str:
        """Get agent's performance statistics"""
        try:
            stats = db.fetchone("""
                SELECT * FROM driver_performance WHERE agent_id = %s
            """, (agent_id,))
            
            if not stats:
                return "No performance data available yet. Complete some deliveries to see your stats!"
            
            response = f"📊 Your Performance Stats:\n\n"
            response += f"✅ Total Deliveries: {stats['total_deliveries']}\n"
            response += f"⏰ On-Time Rate: {stats['on_time_percentage']:.1f}%\n"
            response += f"⭐ Performance Score: {stats['performance_score']:.1f}/100\n"
            
            if stats['avg_fuel_efficiency']:
                response += f"⛽ Avg Fuel Efficiency: {stats['avg_fuel_efficiency']:.3f} L/km\n"
            
            if stats['total_distance_km']:
                response += f"🛣️ Total Distance: {stats['total_distance_km']:.1f} km\n"
            
            # Add motivational message
            if stats['performance_score'] >= 90:
                response += "\n🌟 Excellent work! Keep it up!"
            elif stats['performance_score'] >= 75:
                response += "\n👍 Great job! You're doing well!"
            else:
                response += "\n💪 Keep improving! You've got this!"
            
            return response
            
        except Exception as e:
            print(f"Error fetching performance: {e}")
            return "Sorry, I couldn't fetch your performance stats right now."
    
    def get_schedule(self, agent_id: int) -> str:
        """Get agent's schedule for today"""
        try:
            routes = db.fetchall("""
                SELECT 
                    r.id,
                    r.status,
                    ls.name AS start_location,
                    le.name AS end_location,
                    r.created_at,
                    r.estimated_time
                FROM routes r
                LEFT JOIN locations ls ON r.start_location = ls.id
                LEFT JOIN locations le ON r.end_location = le.id
                WHERE r.agent_id = %s
                AND DATE(r.created_at) = CURDATE()
                ORDER BY r.created_at ASC
            """, (agent_id,))
            
            if not routes:
                return "📅 No routes scheduled for today. Enjoy your day off or check for new assignments!"
            
            response = f"📅 Today's Schedule ({len(routes)} route(s)):\n\n"
            for i, route in enumerate(routes, 1):
                time_str = route['created_at'].strftime('%I:%M %p') if route['created_at'] else 'TBD'
                status_emoji = "✅" if route['status'] == 'completed' else "⏳"
                
                response += f"{i}. {status_emoji} {time_str} - Route #{route['id']}\n"
                response += f"   {route['start_location']} → {route['end_location']}\n"
                if route['estimated_time']:
                    response += f"   Est. Time: {route['estimated_time']} min\n"
                response += "\n"
            
            return response.strip()
            
        except Exception as e:
            print(f"Error fetching schedule: {e}")
            return "Sorry, I couldn't fetch your schedule right now."
    
    def calculate_eta(self, agent_id: int) -> str:
        """Calculate ETA for current route"""
        try:
            # Get current in-progress route
            route = db.fetchone("""
                SELECT id FROM routes
                WHERE agent_id = %s AND status = 'in_progress'
                ORDER BY created_at DESC
                LIMIT 1
            """, (agent_id,))
            
            if not route:
                return "You don't have any route in progress right now."
            
            from gps_tracking import GPSTracker
            
            progress = GPSTracker.calculate_route_progress(route['id'])
            
            if 'error' in progress:
                return "Unable to calculate ETA. Please ensure GPS tracking is enabled."
            
            eta = GPSTracker.estimate_eta(route['id'])
            
            if eta:
                eta_str = eta.strftime('%I:%M %p')
                response = f"🕐 Estimated Arrival: {eta_str}\n\n"
                response += f"📍 Progress: {progress['progress']:.1f}%\n"
                response += f"🛣️ Distance Remaining: {progress['distance_remaining']:.1f} km"
                return response
            else:
                return "Unable to calculate ETA at this time."
                
        except Exception as e:
            print(f"Error calculating ETA: {e}")
            return "Sorry, I couldn't calculate ETA right now."
    
    def log_emergency(self, agent_id: int, message: str) -> None:
        """Log emergency request"""
        try:
            db.single_insert("""
                INSERT INTO chatbot_conversations 
                (agent_id, user_message, bot_response, intent, confidence, created_at)
                VALUES (%s, %s, %s, %s, %s, NOW())
            """, (agent_id, message, "EMERGENCY_LOGGED", "emergency", 1.0))
            
            print(f"🚨 EMERGENCY logged for agent {agent_id}: {message}")
        except Exception as e:
            print(f"Error logging emergency: {e}")
    
    def _get_routes_data(self, agent_id: int) -> List[dict]:
        """Fetch raw route data for context"""
        try:
            return db.fetchall("""
                SELECT r.id, r.status, ls.name AS start, le.name AS end, 
                       r.distance, r.estimated_time
                FROM routes r
                LEFT JOIN locations ls ON r.start_location = ls.id
                LEFT JOIN locations le ON r.end_location = le.id
                WHERE r.agent_id = %s AND r.status IN ('assigned', 'in_progress')
            """, (agent_id,))
        except: return []

    def _get_stats_data(self, agent_id: int) -> dict:
        """Fetch raw stats for context"""
        try:
            return db.fetchone("SELECT * FROM driver_performance WHERE agent_id = %s", (agent_id,)) or {}
        except: return {}

    def process_message(self, agent_id: int, message: str) -> dict:
        """Process message using Gemini RAG"""
        try:
            # 1. Gather Context
            routes = self._get_routes_data(agent_id)
            stats = self._get_stats_data(agent_id)
            
            # 2. Construct Prompt
            prompt = f"""
            You are an AI assistant for a delivery driver "EcoRoute Optimizer".
            Always answer in a helpful, concise, and motivating manner.
            
            CONTEXT DATA:
            - Active Routes: {json.dumps(routes, default=str)}
            - Performance Stats: {json.dumps(stats, default=str)}
            - General Policies (KB):
            {self.knowledge_base}
            
            USER MESSAGE: "{message}"
            
            INSTRUCTIONS:
            - If user asks about routes, use the 'Active Routes' data.
            - If user asks about performance, use 'Performance Stats'.
            - If user asks policy questions (safety, tires, etc), use 'General Policies'.
            - If the query is unrelated, politely decline or guide them back.
            - Keep responses short (under 50 words) unless detailed info is requested.
            - Format output as JSON with fields: 'response' (text), 'intent' (classification).
            """
            
            # 3. Call LLM
            if self.has_gemini:
                try:
                    result = self.model.generate_content(prompt)
                    response_json = json.loads(result.text.replace('```json', '').replace('```', ''))
                    response_text = response_json.get('response', "I'm having trouble processing that.")
                    intent = response_json.get('intent', 'general')
                    confidence = 0.95
                except Exception as e:
                    print(f"Gemini Error: {e}")
                    # Fallback to regex
                    intent, confidence = self.classify_intent(message)
                    response_text = "I'm having trouble connecting to AI. " + self.extract_fallback_response(intent, agent_id)
            else:
                 # Fallback if no Gemini
                intent, confidence = self.classify_intent(message)
                response_text = self.extract_fallback_response(intent, agent_id)

            # 4. Save & Return
            db.single_insert("""
                INSERT INTO chatbot_conversations 
                (agent_id, user_message, bot_response, intent, confidence, created_at)
                VALUES (%s, %s, %s, %s, %s, NOW())
            """, (agent_id, message, response_text, intent, confidence))
            
            return {
                'success': True,
                'response': response_text,
                'intent': intent,
                'confidence': confidence
            }
            
        except Exception as e:
            print(f"Error processing message: {e}")
            return {'success': False, 'response': "System error. Please try again.", 'error': str(e)}

    def extract_fallback_response(self, intent, agent_id):
        """Helper for fallback regex responses"""
        # (Simplified version of old logic or just valid hardcoded strings)
        if intent == 'route_info': return self.get_agent_routes(agent_id)
        if intent == 'performance': return self.get_performance_stats(agent_id)
        # ... map others ...
        return "I can't answer that right now (Offline Mode)."
    
    def get_conversation_history(self, agent_id: int, limit: int = 20) -> List[dict]:
        """Get conversation history for an agent"""
        try:
            history = db.fetchall("""
                SELECT * FROM chatbot_conversations
                WHERE agent_id = %s
                ORDER BY created_at DESC
                LIMIT %s
            """, (agent_id, limit))
            
            return list(reversed(history))  # Return in chronological order
        except Exception as e:
            print(f"Error fetching conversation history: {e}")
            return []


# Global chatbot instance
chatbot = ChatbotEngine()


if __name__ == "__main__":
    # Test the chatbot
    print("Testing Chatbot Engine with Gemini RAG...")
    
    # Test scenarios
    test_messages = [
        "Hi there!",
        "What are my routes for today?",  # Should use DB context
        "How do I save fuel?",           # Should use KB
        "My tire pressure is low",       # Should use KB
    ]
    
    # Mock agent_id 2 (Ammu) from dummy data
    agent_id = 2
    
    for msg in test_messages:
        print(f"\nUser: '{msg}'")
        response = chatbot.process_message(agent_id, msg)
        print(f"Bot: {response.get('response')}")
        print(f"Intent: {response.get('intent')} (conf: {response.get('confidence')})")
    
    print("\n✅ Chatbot Engine Test Complete!")
