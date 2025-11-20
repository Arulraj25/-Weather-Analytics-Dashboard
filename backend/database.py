import pymysql
import time
import logging
from config import Config

logger = logging.getLogger(__name__)

def get_db_connection():
    """Get database connection with retry logic"""
    max_retries = 10
    for attempt in range(max_retries):
        try:
            logger.info(f"🔗 Attempting database connection (attempt {attempt + 1}/{max_retries})...")
            conn = pymysql.connect(
                host=Config.MYSQL_HOST,
                user=Config.MYSQL_USER,
                password=Config.MYSQL_PASSWORD,
                database=Config.MYSQL_DB,
                port=Config.MYSQL_PORT,
                cursorclass=pymysql.cursors.DictCursor,
                connect_timeout=30,
                read_timeout=30,
                write_timeout=30
            )
            logger.info("✅ Database connection established successfully!")
            return conn
        except pymysql.Error as e:
            logger.error(f"❌ Database connection failed (attempt {attempt + 1}/{max_retries}): {e}")
            if attempt < max_retries - 1:
                wait_time = (attempt + 1) * 5
                logger.info(f"🔄 Retrying in {wait_time} seconds...")
                time.sleep(wait_time)
            else:
                logger.error("💥 Maximum database connection retries reached")
                raise e

def init_db():
    """Initialize database tables"""
    conn = None
    try:
        conn = get_db_connection()
        with conn.cursor() as cursor:
            # Test connection first
            cursor.execute("SELECT 1")
            logger.info("✅ Database connection test passed")
            
            # Create weather_data table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS weather_data (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    city VARCHAR(100) NOT NULL,
                    country VARCHAR(10),
                    temperature FLOAT NOT NULL,
                    feels_like FLOAT,
                    description VARCHAR(100) NOT NULL,
                    humidity INT,
                    pressure INT,
                    wind_speed FLOAT,
                    icon VARCHAR(10),
                    searched_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            logger.info("✅ Weather data table created/verified")
            
            # Create indexes if they don't exist
            indexes = [
                ('idx_city', 'CREATE INDEX idx_city ON weather_data(city)'),
                ('idx_searched_at', 'CREATE INDEX idx_searched_at ON weather_data(searched_at)'),
                ('idx_city_searched', 'CREATE INDEX idx_city_searched ON weather_data(city, searched_at)')
            ]
            
            for index_name, create_sql in indexes:
                cursor.execute('''
                    SELECT COUNT(1) IndexIsThere 
                    FROM INFORMATION_SCHEMA.STATISTICS 
                    WHERE table_schema=DATABASE() 
                    AND table_name='weather_data' 
                    AND index_name=%s
                ''', (index_name,))
                if not cursor.fetchone()['IndexIsThere']:
                    cursor.execute(create_sql)
                    logger.info(f"✅ Created {index_name} index")
            
        conn.commit()
        logger.info("✅ Database initialized successfully!")
        
    except Exception as e:
        logger.error(f"❌ Error initializing database: {e}")
        raise e
    finally:
        if conn:
            conn.close()