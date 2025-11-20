CREATE DATABASE IF NOT EXISTS weather_app;
USE weather_app;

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
);

CREATE INDEX idx_city ON weather_data(city);
CREATE INDEX idx_searched_at ON weather_data(searched_at);
CREATE INDEX idx_city_searched ON weather_data(city, searched_at);

