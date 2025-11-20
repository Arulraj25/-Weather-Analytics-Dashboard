from flask import Flask, request, jsonify
from flask_cors import CORS
import requests
import time
import socket
import sys
import threading
from config import Config
from database import init_db, get_db_connection
from models import WeatherData

app = Flask(__name__)
CORS(app)

# Enable more detailed logging
import logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

def test_internet_connection():
    """Test if we can resolve external domains"""
    try:
        socket.gethostbyname('api.openweathermap.org')
        logger.info("✅ Internet connection test passed")
        return True
    except socket.gaierror as e:
        logger.warning(f"⚠️ Internet connection test failed: {e}")
        return False

def test_database_connection():
    """Test database connection"""
    try:
        conn = get_db_connection()
        conn.close()
        logger.info("✅ Database connection test passed")
        return True
    except Exception as e:
        logger.error(f"❌ Database connection test failed: {e}")
        return False

def initialize_app():
    """Initialize the application with retry logic"""
    max_retries = 15
    database_initialized = False
    
    for attempt in range(max_retries):
        try:
            logger.info(f"🚀 Starting Enhanced Weather App Backend... (Attempt {attempt + 1}/{max_retries})")
            
            # Try to initialize database
            if not database_initialized:
                try:
                    init_db()
                    database_initialized = True
                    logger.info("✅ Database initialized successfully!")
                except Exception as e:
                    logger.warning(f"⚠️ Database initialization failed (attempt {attempt + 1}): {e}")
                    if attempt < max_retries - 1:
                        wait_time = (attempt + 1) * 5
                        logger.info(f"🔄 Retrying database initialization in {wait_time} seconds...")
                        time.sleep(wait_time)
                        continue
                    else:
                        logger.error("💥 Maximum database initialization retries reached. Starting with limited functionality.")
            
            # Test internet connection (non-blocking)
            internet_available = test_internet_connection()
            if not internet_available:
                logger.warning("⚠️ Internet connection not available. Weather data fetching will not work.")
            
            logger.info("✅ All systems ready (or ready enough)!")
            return True
                
        except Exception as e:
            logger.error(f"❌ Initialization failed (attempt {attempt + 1}): {e}")
            if attempt < max_retries - 1:
                wait_time = (attempt + 1) * 3
                logger.info(f"🔄 Retrying in {wait_time} seconds...")
                time.sleep(wait_time)
            else:
                logger.error("💥 Maximum retries reached. Starting anyway...")
                return False
    return True

# Initialize the application in background
def init_in_background():
    """Initialize app in background thread"""
    logger.info("🔧 Starting background initialization...")
    initialize_app()

# Start initialization immediately in background thread
background_thread = threading.Thread(target=init_in_background)
background_thread.daemon = True
background_thread.start()

def get_weather_data(city, max_retries=3):
    """Fetch weather data from OpenWeatherMap API with retry logic"""
    for attempt in range(max_retries):
        try:
            logger.info(f"🌤️ Fetching weather data for: {city} (Attempt {attempt + 1}/{max_retries})")
            
            if not Config.WEATHER_API_KEY:
                error_msg = 'Weather API key not configured'
                logger.error(f"❌ {error_msg}")
                return {'error': error_msg}

            url = "http://api.openweathermap.org/data/2.5/weather"
            params = {
                'q': city,
                'appid': Config.WEATHER_API_KEY,
                'units': 'metric'
            }
            
            response = requests.get(url, params=params, timeout=15)
            logger.debug(f"API Response status: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                logger.debug(f"API Response data: {data}")
                
                weather_info = {
                    'city': data.get('name', 'Unknown'),
                    'country': data.get('sys', {}).get('country', 'Unknown'),
                    'temperature': data.get('main', {}).get('temp', 0),
                    'feels_like': data.get('main', {}).get('feels_like', 0),
                    'description': data.get('weather', [{}])[0].get('description', 'No description'),
                    'humidity': data.get('main', {}).get('humidity', 0),
                    'pressure': data.get('main', {}).get('pressure', 0),
                    'wind_speed': data.get('wind', {}).get('speed', 0),
                    'icon': data.get('weather', [{}])[0].get('icon', ''),
                    'visibility': data.get('visibility', 0) / 1000 if data.get('visibility') else 0,
                    'cloudiness': data.get('clouds', {}).get('all', 0)
                }
                
                # Save to database
                try:
                    WeatherData.save_weather_data(
                        city=weather_info['city'],
                        country=weather_info['country'],
                        temperature=weather_info['temperature'],
                        feels_like=weather_info['feels_like'],
                        description=weather_info['description'],
                        humidity=weather_info['humidity'],
                        pressure=weather_info['pressure'],
                        wind_speed=weather_info['wind_speed'],
                        icon=weather_info['icon']
                    )
                    logger.info(f"✅ Weather data saved for {weather_info['city']}, {weather_info['country']}")
                except Exception as e:
                    logger.warning(f"⚠️ Could not save to database: {e}")
                
                logger.info(f"✅ Weather data retrieved for {weather_info['city']}, {weather_info['country']}")
                return weather_info
            else:
                error_msg = f"City '{city}' not found (HTTP {response.status_code})"
                logger.error(f"❌ {error_msg}")
                if response.status_code == 401:
                    return {'error': 'Invalid API key. Please check your OpenWeatherMap API key.'}
                elif response.status_code == 404:
                    return {'error': f"City '{city}' not found. Please check the city name."}
                else:
                    return {'error': error_msg}
                
        except requests.exceptions.Timeout:
            if attempt < max_retries - 1:
                logger.warning(f"⚠️ Request timeout, retrying... (Attempt {attempt + 1}/{max_retries})")
                time.sleep(2)
                continue
            else:
                return {'error': 'Request timeout. Please try again.'}
                
        except requests.exceptions.ConnectionError as e:
            if attempt < max_retries - 1:
                logger.warning(f"⚠️ Connection error: {e}, retrying... (Attempt {attempt + 1}/{max_retries})")
                time.sleep(2)
                continue
            else:
                return {'error': 'Network connection error. Please check your internet connection.'}
                
        except Exception as e:
            logger.error(f"❌ Unexpected error: {e}")
            if attempt < max_retries - 1:
                logger.warning(f"⚠️ Error: {e}, retrying... (Attempt {attempt + 1}/{max_retries})")
                time.sleep(2)
                continue
            else:
                return {'error': f'Unexpected error: {str(e)}'}
    
    return {'error': 'Failed to fetch weather data after multiple attempts'}

@app.route('/api/weather', methods=['GET'])
def get_weather():
    city = request.args.get('city')
    logger.info(f"🌤️ Weather request for city: {city}")
    
    if not city:
        logger.warning("❌ City parameter missing")
        return jsonify({'error': 'City parameter is required'}), 400
    
    try:
        weather_data = get_weather_data(city)
        logger.info(f"📤 Sending weather data for {city}")
        
        if 'error' in weather_data:
            logger.warning(f"❌ Error in weather data: {weather_data['error']}")
            return jsonify(weather_data), 404
        
        return jsonify(weather_data)
    except Exception as e:
        logger.error(f"❌ Unexpected error in /api/weather: {e}")
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/api/weather/advanced/<city>', methods=['GET'])
def get_advanced_weather(city):
    """Get advanced weather data with history and analytics"""
    logger.info(f"📊 Advanced weather request for city: {city}")
    
    try:
        # Get current weather
        current_weather = get_weather_data(city)
        
        if 'error' in current_weather:
            return jsonify(current_weather), 404
        
        # Get historical data
        days = request.args.get('days', 7, type=int)
        history = WeatherData.get_city_history(city, days)
        
        # Get city statistics
        stats = WeatherData.get_city_stats(city)
        
        response = {
            'current': current_weather,
            'history': history,
            'stats': stats
        }
        
        return jsonify(response)
    except Exception as e:
        logger.error(f"❌ Error in advanced weather: {e}")
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/api/history', methods=['GET'])
def get_history():
    limit = request.args.get('limit', 10, type=int)
    logger.info(f"📜 History request with limit: {limit}")
    try:
        history = WeatherData.get_search_history(limit)
        return jsonify(history)
    except Exception as e:
        logger.error(f"❌ Error getting history: {e}")
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/api/analytics/city/<city>', methods=['GET'])
def get_city_analytics(city):
    """Get analytics data for a specific city"""
    days = request.args.get('days', 30, type=int)
    logger.info(f"📈 City analytics request for {city}, days: {days}")
    try:
        history = WeatherData.get_city_history(city, days)
        stats = WeatherData.get_city_stats(city)
        
        return jsonify({
            'history': history,
            'stats': stats
        })
    except Exception as e:
        logger.error(f"❌ Error in city analytics: {e}")
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/api/analytics/global', methods=['GET'])
def get_global_analytics():
    """Get global analytics data"""
    days = request.args.get('days', 30, type=int)
    logger.info(f"🌍 Global analytics request, days: {days}")
    try:
        analytics = WeatherData.get_global_stats(days)
        return jsonify(analytics)
    except Exception as e:
        logger.error(f"❌ Error in global analytics: {e}")
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/api/health', methods=['GET'])
def health_check():
    logger.info("❤️ Health check request")
    try:
        db_status = 'connected' if test_database_connection() else 'disconnected'
        internet_status = test_internet_connection()
        
        response_data = {
            'status': 'healthy', 
            'message': 'Enhanced Weather API is running',
            'database': db_status,
            'internet': 'connected' if internet_status else 'disconnected',
            'version': '2.0.0'
        }
        
        return jsonify(response_data)
    except Exception as e:
        logger.error(f"❌ Health check failed: {e}")
        return jsonify({
            'status': 'degraded',
            'message': 'Service is running but some components may be unavailable',
            'database': 'error',
            'internet': 'error',
            'version': '2.0.0'
        }), 200

@app.route('/')
def home():
    return jsonify({
        'message': 'Weather App API',
        'endpoints': {
            'weather': '/api/weather?city=London',
            'advanced_weather': '/api/weather/advanced/London',
            'history': '/api/history',
            'analytics': '/api/analytics/global',
            'health': '/api/health'
        }
    })

@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Endpoint not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({'error': 'Internal server error'}), 500

@app.route('/api/weather', methods=['GET'])
def get_weather():
    city = request.args.get('city')
    if not city:
        return jsonify({'error': 'City parameter is required'}), 400
    
    weather_data = get_weather_data(city)
    if 'error' in weather_data:
        return jsonify(weather_data), 404
    
    return jsonify(weather_data)

@app.route('/api/weather/advanced/<city>', methods=['GET'])
def get_advanced_weather(city):
    current_weather = get_weather_data(city)
    if 'error' in current_weather:
        return jsonify(current_weather), 404
    
    days = request.args.get('days', 7, type=int)
    history = WeatherData.get_city_history(city, days)
    stats = WeatherData.get_city_stats(city)
    
    return jsonify({
        'current': current_weather,
        'history': history,
        'stats': stats
    })

@app.route('/api/history', methods=['GET'])
def get_history():
    limit = request.args.get('limit', 10, type=int)
    history = WeatherData.get_search_history(limit)
    return jsonify(history)

@app.route('/api/analytics/global', methods=['GET'])
def get_global_analytics():
    days = request.args.get('days', 30, type=int)
    analytics = WeatherData.get_global_stats(days)
    return jsonify(analytics)

@app.route('/api/health', methods=['GET'])
def health_check():
    try:
        from database import get_db_connection
        conn = get_db_connection()
        conn.close()
        db_status = 'connected'
        internet_status = test_internet_connection()
    except Exception as e:
        db_status = f'error: {str(e)}'
        internet_status = False
    
    return jsonify({
        'status': 'healthy', 
        'message': 'Enhanced Weather API is running',
        'database': db_status,
        'internet': 'connected' if internet_status else 'disconnected',
        'version': '2.0.0'
    })

@app.route('/')
def home():
    return jsonify({
        'message': 'Weather App API',
        'endpoints': {
            'weather': '/api/weather?city=London',
            'advanced_weather': '/api/weather/advanced/London',
            'history': '/api/history',
            'analytics': '/api/analytics/global',
            'health': '/api/health'
        }
    })

if __name__ == '__main__':
    logger.info(f"📍 Backend running on: http://0.0.0.0:5000")
    logger.info(f"📍 API Health check: http://localhost:5000/api/health")
    app.run(host='0.0.0.0', port=5000, debug=False)