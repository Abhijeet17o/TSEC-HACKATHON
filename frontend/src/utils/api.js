import axios from 'axios';

// Create axios instance with base configuration
const api = axios.create({
  baseURL: process.env.REACT_APP_API_URL || 'http://localhost:8000',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor
api.interceptors.request.use(
  (config) => {
    console.log(`Making ${config.method.toUpperCase()} request to ${config.url}`);
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// Response interceptor
api.interceptors.response.use(
  (response) => {
    return response;
  },
  (error) => {
    console.error('API Error:', error.response?.data || error.message);
    return Promise.reject(error);
  }
);

// API functions
export const apiService = {
  // Health check
  healthCheck: () => api.get('/api/health'),

  // Insights endpoints
  getInsights: (category = null, daysBack = 7) => 
    api.get('/api/insights', { params: { category, days_back: daysBack } }),

  // Chat endpoints  
  sendChatMessage: (message, sessionId = null) =>
    api.post('/api/chat', { message, session_id: sessionId }),

  getChatHistory: (sessionId, limit = 20) =>
    api.get(`/api/chat-history/${sessionId}`, { params: { limit } }),

  // Daily digest endpoints
  getDailyDigest: (date = null, daysBack = 7) =>
    api.get('/api/daily-digest', { params: { date, days_back: daysBack } }),

  // Manual trigger endpoints (for development)
  triggerDataCollection: (categories = null) =>
    api.post('/api/collect-data', { categories }),

  triggerSentimentAnalysis: (hoursBack = 24) =>
    api.post('/api/analyze-sentiment', { hours_back: hoursBack }),

  triggerForecastGeneration: (category = null) =>
    api.post('/api/generate-forecasts', { category }),

  triggerDigestGeneration: (date = null) =>
    api.post('/api/generate-digest', { date }),
};

export default api;