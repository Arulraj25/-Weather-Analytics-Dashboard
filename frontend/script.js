class WeatherApp {
    constructor() {
        this.apiBaseUrl = '/api';
        this.currentCity = '';
        this.charts = {};
        this.init();
    }

    init() {
        this.bindEvents();
        this.loadSearchHistory();
        this.loadGlobalAnalytics();
        this.testBackendConnection();
    }

    async testBackendConnection() {
        try {
            console.log('🔍 Testing backend connection...');
            const response = await fetch(`${this.apiBaseUrl}/health`);
            if (!response.ok) {
                throw new Error(`HTTP ${response.status}`);
            }
            const data = await response.json();
            console.log('✅ Backend connection successful:', data);
            
            if (data.database !== 'connected') {
                this.showWarning('Database connection issue. Some features may not work properly.');
            }
            
            if (data.internet !== 'connected') {
                this.showWarning('Internet connection issue. Weather data may not be available.');
            }
        } catch (error) {
            console.error('❌ Backend connection failed:', error);
            this.showError('Backend server is not responding. Please check if the backend is running.');
        }
    }

    bindEvents() {
        const searchBtn = document.getElementById('searchBtn');
        const analyticsBtn = document.getElementById('analyticsBtn');
        const cityInput = document.getElementById('cityInput');
        const timeRange = document.getElementById('timeRange');

        searchBtn.addEventListener('click', () => this.searchWeather());
        analyticsBtn.addEventListener('click', () => this.showAnalytics());
        cityInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') {
                this.searchWeather();
            }
        });
        timeRange.addEventListener('change', () => this.updateCharts());

        cityInput.addEventListener('input', () => {
            this.hideError();
            this.hideWarning();
        });
    }

    async searchWeather() {
        const city = document.getElementById('cityInput').value.trim();
        
        if (!city) {
            this.showError('Please enter a city name');
            return;
        }

        this.currentCity = city;
        this.showLoading(true);
        this.hideError();
        this.hideWarning();

        try {
            console.log(`🔍 Searching weather for: ${city}`);
            const response = await fetch(`${this.apiBaseUrl}/weather?city=${encodeURIComponent(city)}`);
            
            if (!response.ok) {
                const errorData = await response.json().catch(() => ({ error: `HTTP ${response.status}` }));
                throw new Error(errorData.error || `HTTP ${response.status}: Failed to fetch weather data`);
            }
            
            const data = await response.json();
            console.log('📦 Received data:', data);

            if (data.error) {
                throw new Error(data.error);
            }

            this.displayWeather(data);
            this.displayBasicAnalytics(data);
            this.addToHistory(city);
            
        } catch (error) {
            console.error('❌ Search error:', error);
            this.showError(error.message);
        } finally {
            this.showLoading(false);
        }
    }

    displayWeather(data) {
        const weatherCard = document.getElementById('weatherCard');
        const iconCode = data.icon;
        const iconUrl = `https://openweathermap.org/img/wn/${iconCode}@2x.png`;

        // Safely set all values with fallbacks
        document.getElementById('cityName').textContent = `${data.city || 'Unknown'}, ${data.country || 'Unknown'}`;
        document.getElementById('tempValue').textContent = Math.round(data.temperature || 0);
        document.getElementById('feelsLike').textContent = `${Math.round(data.feels_like || 0)}°C`;
        document.getElementById('humidity').textContent = `${data.humidity || 0}%`;
        document.getElementById('windSpeed').textContent = `${data.wind_speed || 0} m/s`;
        document.getElementById('pressure').textContent = `${data.pressure || 0} hPa`;
        document.getElementById('visibility').textContent = `${(data.visibility || 0).toFixed(1)} km`;
        document.getElementById('cloudiness').textContent = `${data.cloudiness || 0}%`;
        document.getElementById('weatherDesc').textContent = data.description || 'No description';
        document.getElementById('weatherIcon').src = iconUrl;
        document.getElementById('weatherIcon').alt = data.description || 'Weather icon';

        weatherCard.classList.remove('hidden');
        weatherCard.scrollIntoView({ behavior: 'smooth', block: 'nearest' });

        // Load advanced data in background
        this.loadAdvancedData(data.city);
    }

    async loadAdvancedData(city) {
        try {
            const advancedData = await this.searchAdvancedWeather(city);
            this.displayAnalytics(advancedData);
        } catch (error) {
            console.log('⚠️ Could not load advanced analytics, showing basic data only');
        }
    }

    async searchAdvancedWeather(city) {
        try {
            console.log(`📊 Fetching advanced data for: ${city}`);
            const response = await fetch(`${this.apiBaseUrl}/weather/advanced/${encodeURIComponent(city)}`);
            
            if (!response.ok) {
                const errorData = await response.json().catch(() => ({ error: `HTTP ${response.status}` }));
                throw new Error(errorData.error || 'Failed to fetch advanced weather data');
            }
            
            return await response.json();
        } catch (error) {
            console.error('❌ Advanced search error:', error);
            throw error;
        }
    }

    displayBasicAnalytics(data) {
        // Show basic analytics section even without historical data
        const analyticsSection = document.getElementById('analyticsSection');
        analyticsSection.classList.remove('hidden');
        
        // Create simple stats if no advanced data
        const statsGrid = document.getElementById('statsGrid');
        statsGrid.innerHTML = `
            <div class="stat-card">
                <div class="stat-value">${Math.round(data.temperature || 0)}°C</div>
                <div class="stat-label">Current Temp</div>
            </div>
            <div class="stat-card">
                <div class="stat-value">${data.humidity || 0}%</div>
                <div class="stat-label">Humidity</div>
            </div>
            <div class="stat-card">
                <div class="stat-value">${data.pressure || 0}</div>
                <div class="stat-label">Pressure</div>
            </div>
            <div class="stat-card">
                <div class="stat-value">Now</div>
                <div class="stat-label">Last Updated</div>
            </div>
        `;
    }

    displayAnalytics(data) {
        if (!data.history || data.history.length === 0) {
            console.log('No historical data available for charts');
            return;
        }

        this.initTemperatureChart(data.history);
        this.initHumidityPressureChart(data.history);
        this.displayStats(data.stats);
    }

    initTemperatureChart(history) {
        const ctx = document.getElementById('temperatureChart');
        if (!ctx) {
            console.error('Temperature chart canvas not found');
            return;
        }

        const chartContext = ctx.getContext('2d');
        
        // Destroy existing chart
        if (this.charts.temperature) {
            this.charts.temperature.destroy();
        }

        try {
            const labels = history.map(item => {
                const date = new Date(item.date);
                return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
            });

            const avgTemps = history.map(item => item.avg_temperature || 0);

            this.charts.temperature = new Chart(chartContext, {
                type: 'line',
                data: {
                    labels: labels,
                    datasets: [
                        {
                            label: 'Temperature (°C)',
                            data: avgTemps,
                            borderColor: '#667eea',
                            backgroundColor: 'rgba(102, 126, 234, 0.1)',
                            borderWidth: 2,
                            fill: true,
                            tension: 0.4
                        }
                    ]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        title: {
                            display: true,
                            text: 'Temperature Trend'
                        }
                    },
                    scales: {
                        y: {
                            beginAtZero: false
                        }
                    }
                }
            });
        } catch (error) {
            console.error('Error creating temperature chart:', error);
            this.showWarning('Charts temporarily unavailable. Displaying data in tables instead.');
            this.displayChartDataAsTable('temperatureChart', history, 'Temperature Trend', 'avg_temperature', '°C');
        }
    }

    initHumidityPressureChart(history) {
        const ctx = document.getElementById('humidityPressureChart');
        if (!ctx) {
            console.error('Humidity pressure chart canvas not found');
            return;
        }

        const chartContext = ctx.getContext('2d');
        
        if (this.charts.humidityPressure) {
            this.charts.humidityPressure.destroy();
        }

        try {
            const labels = history.map(item => {
                const date = new Date(item.date);
                return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
            });

            const humidityData = history.map(item => item.avg_humidity || 0);

            this.charts.humidityPressure = new Chart(chartContext, {
                type: 'bar',
                data: {
                    labels: labels,
                    datasets: [
                        {
                            label: 'Humidity (%)',
                            data: humidityData,
                            backgroundColor: 'rgba(52, 152, 219, 0.7)'
                        }
                    ]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        title: {
                            display: true,
                            text: 'Humidity Trend'
                        }
                    },
                    scales: {
                        y: {
                            beginAtZero: true,
                            max: 100
                        }
                    }
                }
            });
        } catch (error) {
            console.error('Error creating humidity chart:', error);
            this.displayChartDataAsTable('humidityPressureChart', history, 'Humidity Trend', 'avg_humidity', '%');
        }
    }

    // Fallback method to display chart data as table
    displayChartDataAsTable(canvasId, data, title, valueKey, unit) {
        const canvas = document.getElementById(canvasId);
        if (!canvas) return;

        const container = canvas.parentElement;
        container.innerHTML = `
            <h4>${title}</h4>
            <div class="data-table">
                <table style="width: 100%; border-collapse: collapse;">
                    <thead>
                        <tr>
                            <th style="border: 1px solid #ddd; padding: 8px; text-align: left;">Date</th>
                            <th style="border: 1px solid #ddd; padding: 8px; text-align: left;">Value</th>
                        </tr>
                    </thead>
                    <tbody>
                        ${data.map(item => `
                            <tr>
                                <td style="border: 1px solid #ddd; padding: 8px;">${new Date(item.date).toLocaleDateString()}</td>
                                <td style="border: 1px solid #ddd; padding: 8px;">${Math.round(item[valueKey] || 0)}${unit}</td>
                            </tr>
                        `).join('')}
                    </tbody>
                </table>
            </div>
        `;
    }

    displayStats(stats) {
        const statsGrid = document.getElementById('statsGrid');
        
        if (!stats) {
            return;
        }

        statsGrid.innerHTML = `
            <div class="stat-card">
                <div class="stat-value">${stats.total_searches || 1}</div>
                <div class="stat-label">Total Searches</div>
            </div>
            <div class="stat-card">
                <div class="stat-value">${stats.avg_temperature ? Math.round(stats.avg_temperature) + '°C' : 'N/A'}</div>
                <div class="stat-label">Avg Temperature</div>
            </div>
            <div class="stat-card">
                <div class="stat-value">${stats.avg_humidity ? Math.round(stats.avg_humidity) + '%' : 'N/A'}</div>
                <div class="stat-label">Avg Humidity</div>
            </div>
            <div class="stat-card">
                <div class="stat-value">${stats.last_searched ? new Date(stats.last_searched).toLocaleDateString() : 'Now'}</div>
                <div class="stat-label">Last Searched</div>
            </div>
        `;
    }

    async loadGlobalAnalytics() {
        try {
            const response = await fetch(`${this.apiBaseUrl}/analytics/global`);
            if (!response.ok) {
                throw new Error(`HTTP ${response.status}`);
            }
            const data = await response.json();
            this.displayGlobalAnalytics(data);
        } catch (error) {
            console.error('Failed to load global analytics:', error);
        }
    }

    displayGlobalAnalytics(data) {
        const dashboardGrid = document.getElementById('dashboardGrid');
        
        if (!data || Object.keys(data).length === 0) {
            dashboardGrid.innerHTML = '<p>Search for cities to see global analytics</p>';
            return;
        }

        let html = '';

        if (data.popular_cities && data.popular_cities.length > 0) {
            html += `
                <div class="dashboard-card">
                    <h4>🏙️ Popular Cities</h4>
                    <ul class="popular-cities">
                        ${data.popular_cities.slice(0, 5).map(city => `
                            <li>
                                <span>${city.city}</span>
                                <span>${city.search_count} searches</span>
                            </li>
                        `).join('')}
                    </ul>
                </div>
            `;
        }

        if (data.weather_conditions && data.weather_conditions.length > 0) {
            html += `
                <div class="dashboard-card">
                    <h4>🌈 Weather Conditions</h4>
                    <ul class="popular-cities">
                        ${data.weather_conditions.slice(0, 5).map(condition => `
                            <li>
                                <span>${condition.description}</span>
                                <span>${condition.count} times</span>
                            </li>
                        `).join('')}
                    </ul>
                </div>
            `;
        }

        dashboardGrid.innerHTML = html || '<p>No analytics data available yet</p>';
    }

    updateCharts() {
        if (this.currentCity) {
            const days = document.getElementById('timeRange').value;
            this.loadCityAnalytics(this.currentCity, days);
        }
    }

    async loadCityAnalytics(city, days) {
        try {
            const response = await fetch(`${this.apiBaseUrl}/analytics/city/${encodeURIComponent(city)}?days=${days}`);
            if (!response.ok) {
                throw new Error(`HTTP ${response.status}`);
            }
            const data = await response.json();

            if (data.history && data.history.length > 0) {
                this.initTemperatureChart(data.history);
                this.initHumidityPressureChart(data.history);
            }
        } catch (error) {
            console.error('Failed to update charts:', error);
        }
    }

    showAnalytics() {
        document.getElementById('globalAnalytics').scrollIntoView({ 
            behavior: 'smooth', 
            block: 'start' 
        });
    }

    async loadSearchHistory() {
        try {
            const response = await fetch(`${this.apiBaseUrl}/history`);
            if (!response.ok) {
                throw new Error(`HTTP ${response.status}`);
            }
            const history = await response.json();
            this.displayHistory(history);
        } catch (error) {
            console.error('Failed to load search history:', error);
        }
    }

    displayHistory(history) {
        const historyContainer = document.getElementById('searchHistory');
        historyContainer.innerHTML = '';

        if (!history || history.length === 0) {
            historyContainer.innerHTML = '<p style="color: #666; font-style: italic;">No recent searches</p>';
            return;
        }

        history.forEach(item => {
            const historyItem = document.createElement('div');
            historyItem.className = 'history-item';
            historyItem.textContent = item.city;
            historyItem.addEventListener('click', () => {
                document.getElementById('cityInput').value = item.city;
                this.searchWeather();
            });
            historyContainer.appendChild(historyItem);
        });
    }

    addToHistory(city) {
        this.loadSearchHistory();
    }

    showError(message) {
        const errorElement = document.getElementById('errorMessage');
        errorElement.textContent = message;
        errorElement.style.display = 'block';
    }

    hideError() {
        const errorElement = document.getElementById('errorMessage');
        errorElement.style.display = 'none';
    }

    showWarning(message) {
        // Create warning element if it doesn't exist
        let warningElement = document.getElementById('warningMessage');
        if (!warningElement) {
            const errorElement = document.getElementById('errorMessage');
            warningElement = document.createElement('div');
            warningElement.id = 'warningMessage';
            warningElement.className = 'warning-message';
            errorElement.parentNode.insertBefore(warningElement, errorElement.nextSibling);
        }
        
        warningElement.textContent = message;
        warningElement.style.display = 'block';
    }

    hideWarning() {
        const warningElement = document.getElementById('warningMessage');
        if (warningElement) {
            warningElement.style.display = 'none';
        }
    }

    showLoading(show) {
        const loadingElement = document.getElementById('loading');
        if (show) {
            loadingElement.classList.remove('hidden');
        } else {
            loadingElement.classList.add('hidden');
        }
    }
}

// Initialize the app when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    new WeatherApp();
});