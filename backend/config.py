import os

class Config:
    MYSQL_HOST = os.getenv('MYSQL_HOST', 'mysql')
    MYSQL_USER = os.getenv('MYSQL_USER', 'weather_user')
    MYSQL_PASSWORD = os.getenv('MYSQL_PASSWORD', 'weather_pass123')
    MYSQL_DB = os.getenv('MYSQL_DB', 'weather_app')
    MYSQL_PORT = int(os.getenv('MYSQL_PORT', 3306))
    WEATHER_API_KEY = os.getenv('WEATHER_API_KEY', 'be92fd920ca96046ac9e11b93f35c9ea')
    FLASK_ENV = os.getenv('FLASK_ENV', 'production')