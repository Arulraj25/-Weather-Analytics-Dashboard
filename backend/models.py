from database import get_db_connection
from datetime import datetime, timedelta

class WeatherData:
    @staticmethod
    def save_weather_data(city, country, temperature, description, feels_like=None, humidity=None, pressure=None, wind_speed=None, icon=None):
        conn = get_db_connection()
        try:
            with conn.cursor() as cursor:
                sql = '''
                    INSERT INTO weather_data 
                    (city, country, temperature, feels_like, description, humidity, pressure, wind_speed, icon)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                '''
                cursor.execute(sql, (city, country, temperature, feels_like, description, humidity, pressure, wind_speed, icon))
            conn.commit()
        except Exception as e:
            print(f"Error saving weather data: {e}")
        finally:
            conn.close()

    @staticmethod
    def get_search_history(limit=10):
        conn = get_db_connection()
        try:
            with conn.cursor() as cursor:
                sql = '''
                    SELECT DISTINCT city, country, MAX(searched_at) as last_searched
                    FROM weather_data 
                    GROUP BY city, country
                    ORDER BY last_searched DESC 
                    LIMIT %s
                '''
                cursor.execute(sql, (limit,))
                return cursor.fetchall()
        except Exception as e:
            print(f"Error fetching search history: {e}")
            return []
        finally:
            conn.close()

    @staticmethod
    def get_city_history(city, days=7):
        """Get historical data for a specific city"""
        conn = get_db_connection()
        try:
            with conn.cursor() as cursor:
                sql = '''
                    SELECT 
                        DATE(searched_at) as date,
                        AVG(temperature) as avg_temperature,
                        MAX(temperature) as max_temperature,
                        MIN(temperature) as min_temperature,
                        AVG(humidity) as avg_humidity,
                        AVG(pressure) as avg_pressure,
                        AVG(wind_speed) as avg_wind_speed,
                        COUNT(*) as readings
                    FROM weather_data 
                    WHERE city = %s 
                    AND searched_at >= DATE_SUB(NOW(), INTERVAL %s DAY)
                    GROUP BY DATE(searched_at)
                    ORDER BY date ASC
                '''
                cursor.execute(sql, (city, days))
                return cursor.fetchall()
        except Exception as e:
            print(f"Error fetching city history: {e}")
            return []
        finally:
            conn.close()

    @staticmethod
    def get_city_stats(city):
        """Get statistics for a specific city"""
        conn = get_db_connection()
        try:
            with conn.cursor() as cursor:
                sql = '''
                    SELECT 
                        COUNT(*) as total_searches,
                        AVG(temperature) as avg_temperature,
                        MAX(temperature) as max_temperature,
                        MIN(temperature) as min_temperature,
                        AVG(humidity) as avg_humidity,
                        AVG(pressure) as avg_pressure,
                        MAX(searched_at) as last_searched
                    FROM weather_data 
                    WHERE city = %s
                '''
                cursor.execute(sql, (city,))
                return cursor.fetchone()
        except Exception as e:
            print(f"Error fetching city stats: {e}")
            return None
        finally:
            conn.close()

    @staticmethod
    def get_global_stats(days=30):
        """Get global statistics"""
        conn = get_db_connection()
        try:
            with conn.cursor() as cursor:
                # Most searched cities
                cursor.execute('''
                    SELECT city, COUNT(*) as search_count
                    FROM weather_data 
                    WHERE searched_at >= DATE_SUB(NOW(), INTERVAL %s DAY)
                    GROUP BY city 
                    ORDER BY search_count DESC 
                    LIMIT 10
                ''', (days,))
                popular_cities = cursor.fetchall()

                # Weather conditions distribution
                cursor.execute('''
                    SELECT description, COUNT(*) as count
                    FROM weather_data 
                    WHERE searched_at >= DATE_SUB(NOW(), INTERVAL %s DAY)
                    GROUP BY description 
                    ORDER BY count DESC
                    LIMIT 10
                ''', (days,))
                conditions = cursor.fetchall()

                # Overall statistics
                cursor.execute('''
                    SELECT 
                        COUNT(DISTINCT city) as total_cities,
                        COUNT(*) as total_searches,
                        AVG(temperature) as global_avg_temp,
                        MAX(temperature) as global_max_temp,
                        MIN(temperature) as global_min_temp
                    FROM weather_data 
                    WHERE searched_at >= DATE_SUB(NOW(), INTERVAL %s DAY)
                ''', (days,))
                stats = cursor.fetchone()

                return {
                    'popular_cities': popular_cities,
                    'weather_conditions': conditions,
                    'global_stats': stats
                }
        except Exception as e:
            print(f"Error fetching global stats: {e}")
            return {}
        finally:
            conn.close()