import React, { useState, useEffect } from 'react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, BarChart, Bar, PieChart, Pie, Cell } from 'recharts';
import { TrendingUp, TrendingDown, Minus, RefreshCw, AlertTriangle } from 'lucide-react';
import { apiService } from '../utils/api';
import toast from 'react-hot-toast';

const Insights = () => {
  const [loading, setLoading] = useState(false);
  const [data, setData] = useState(null);
  const [selectedCategory, setSelectedCategory] = useState(null);
  const [timeRange, setTimeRange] = useState(7);

  const categories = ['technology', 'finance', 'crypto', 'politics', 'healthcare', 'entertainment', 'sports'];
  
  const COLORS = ['#22c55e', '#f59e0b', '#ef4444', '#3b82f6', '#8b5cf6', '#f97316', '#06b6d4'];

  useEffect(() => {
    fetchInsights();
  }, [selectedCategory, timeRange]);

  const fetchInsights = async () => {
    setLoading(true);
    try {
      const response = await apiService.getInsights(selectedCategory, timeRange);
      setData(response.data);
    } catch (error) {
      toast.error('Failed to fetch insights');
      console.error('Error fetching insights:', error);
    } finally {
      setLoading(false);
    }
  };

  const getSentimentIcon = (trend) => {
    switch (trend) {
      case 'positive':
        return <TrendingUp className="w-5 h-5 text-success-500" />;
      case 'negative':
        return <TrendingDown className="w-5 h-5 text-danger-500" />;
      default:
        return <Minus className="w-5 h-5 text-gray-500" />;
    }
  };

  const getSentimentClass = (sentiment) => {
    if (sentiment === 'positive') return 'sentiment-positive';
    if (sentiment === 'negative') return 'sentiment-negative';
    return 'sentiment-neutral';
  };

  const prepareTrendData = () => {
    if (!data?.sentiment_trends?.trends) return [];
    
    const trends = data.sentiment_trends.trends;
    const allDates = new Set();
    
    // Collect all unique dates
    Object.values(trends).forEach(categoryTrends => {
      categoryTrends.forEach(point => allDates.add(point.date.split('T')[0]));
    });
    
    return Array.from(allDates).sort().map(date => {
      const dataPoint = { date };
      Object.entries(trends).forEach(([category, categoryTrends]) => {
        const point = categoryTrends.find(p => p.date.startsWith(date));
        if (point) {
          dataPoint[category] = (point.positive_score - point.negative_score) * 100;
        }
      });
      return dataPoint;
    });
  };

  const prepareCategoryData = () => {
    if (!data?.category_insights?.category_insights) return [];
    
    return Object.entries(data.category_insights.category_insights).map(([category, insight]) => ({
      category: category.charAt(0).toUpperCase() + category.slice(1),
      sentiment: (insight.sentiment_scores.positive - insight.sentiment_scores.negative) * 100,
      posts: insight.post_count,
      confidence: insight.confidence * 100
    }));
  };

  const preparePieData = () => {
    if (!data?.category_insights?.category_insights) return [];
    
    return Object.entries(data.category_insights.category_insights).map(([category, insight]) => ({
      name: category.charAt(0).toUpperCase() + category.slice(1),
      value: insight.post_count,
      sentiment: insight.trend_direction
    }));
  };

  const prepareForecastData = () => {
    if (!data?.forecasts?.categories) return [];
    
    const forecastData = [];
    Object.entries(data.forecasts.categories).forEach(([category, forecast]) => {
      if (forecast.forecast) {
        forecast.forecast.forEach(point => {
          forecastData.push({
            date: point.date.split('T')[0],
            category,
            predicted: point.predicted_sentiment * 100,
            lower: point.confidence_interval_lower * 100,
            upper: point.confidence_interval_upper * 100
          });
        });
      }
    });
    
    return forecastData;
  };

  if (loading && !data) {
    return (
      <div className="flex items-center justify-center h-64">
        <RefreshCw className="w-8 h-8 animate-spin text-primary-600" />
        <span className="ml-2 text-gray-600">Loading insights...</span>
      </div>
    );
  }

  if (data?.error || !data?.success) {
    return (
      <div className="card">
        <div className="flex items-center space-x-2 text-danger-600">
          <AlertTriangle className="w-5 h-5" />
          <span>Failed to load insights: {data?.error || 'Unknown error'}</span>
        </div>
      </div>
    );
  }

  const trendData = prepareTrendData();
  const categoryData = prepareCategoryData();
  const pieData = preparePieData();
  const forecastData = prepareForecastData();

  return (
    <div className="space-y-6">
      {/* Header and Controls */}
      <div className="flex justify-between items-center">
        <div>
          <h2 className="text-2xl font-bold text-gray-900">Market Sentiment Insights</h2>
          <p className="text-gray-600">Real-time sentiment analysis and forecasting</p>
        </div>
        
        <div className="flex space-x-4">
          <select
            value={selectedCategory || ''}
            onChange={(e) => setSelectedCategory(e.target.value || null)}
            className="border border-gray-300 rounded-lg px-3 py-2"
          >
            <option value="">All Categories</option>
            {categories.map(cat => (
              <option key={cat} value={cat}>
                {cat.charAt(0).toUpperCase() + cat.slice(1)}
              </option>
            ))}
          </select>
          
          <select
            value={timeRange}
            onChange={(e) => setTimeRange(Number(e.target.value))}
            className="border border-gray-300 rounded-lg px-3 py-2"
          >
            <option value={1}>1 Day</option>
            <option value={7}>7 Days</option>
            <option value={30}>30 Days</option>
          </select>
          
          <button
            onClick={fetchInsights}
            disabled={loading}
            className="btn-primary flex items-center space-x-2"
          >
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
            <span>Refresh</span>
          </button>
        </div>
      </div>

      {/* Key Metrics */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        {categoryData.slice(0, 4).map((item, index) => (
          <div key={item.category} className="card">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-gray-600">{item.category}</p>
                <p className="text-2xl font-bold text-gray-900">
                  {item.sentiment > 0 ? '+' : ''}{item.sentiment.toFixed(1)}%
                </p>
                <p className="text-sm text-gray-500">{item.posts} posts</p>
              </div>
              <div className="flex flex-col items-end">
                {getSentimentIcon(item.sentiment > 10 ? 'positive' : item.sentiment < -10 ? 'negative' : 'neutral')}
                <span className="text-xs text-gray-500 mt-1">
                  {item.confidence.toFixed(0)}% confidence
                </span>
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Charts Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Sentiment Trends */}
        <div className="card">
          <h3 className="text-lg font-semibold mb-4">Sentiment Trends</h3>
          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={trendData}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="date" />
              <YAxis />
              <Tooltip 
                formatter={(value) => [`${value?.toFixed(1)}%`, 'Sentiment']}
                labelFormatter={(date) => `Date: ${date}`}
              />
              <Legend />
              {categories.map((category, index) => (
                <Line
                  key={category}
                  type="monotone"
                  dataKey={category}
                  stroke={COLORS[index % COLORS.length]}
                  strokeWidth={2}
                  dot={{ r: 4 }}
                  connectNulls={false}
                />
              ))}
            </LineChart>
          </ResponsiveContainer>
        </div>

        {/* Category Comparison */}
        <div className="card">
          <h3 className="text-lg font-semibold mb-4">Category Sentiment</h3>
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={categoryData}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="category" />
              <YAxis />
              <Tooltip formatter={(value) => `${value?.toFixed(1)}%`} />
              <Bar dataKey="sentiment" fill="#3b82f6" />
            </BarChart>
          </ResponsiveContainer>
        </div>

        {/* Post Volume Distribution */}
        <div className="card">
          <h3 className="text-lg font-semibold mb-4">Post Volume by Category</h3>
          <ResponsiveContainer width="100%" height={300}>
            <PieChart>
              <Pie
                data={pieData}
                cx="50%"
                cy="50%"
                labelLine={false}
                label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}
                outerRadius={80}
                fill="#8884d8"
                dataKey="value"
              >
                {pieData.map((entry, index) => (
                  <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                ))}
              </Pie>
              <Tooltip />
            </PieChart>
          </ResponsiveContainer>
        </div>

        {/* Forecast Preview */}
        <div className="card">
          <h3 className="text-lg font-semibold mb-4">Sentiment Forecast</h3>
          {forecastData.length > 0 ? (
            <ResponsiveContainer width="100%" height={300}>
              <LineChart data={forecastData}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="date" />
                <YAxis />
                <Tooltip formatter={(value) => `${value?.toFixed(1)}%`} />
                <Legend />
                <Line
                  type="monotone"
                  dataKey="predicted"
                  stroke="#22c55e"
                  strokeWidth={2}
                  strokeDasharray="5 5"
                  name="Predicted Sentiment"
                />
              </LineChart>
            </ResponsiveContainer>
          ) : (
            <div className="flex items-center justify-center h-64 text-gray-500">
              <div className="text-center">
                <AlertTriangle className="w-8 h-8 mx-auto mb-2" />
                <p>No forecast data available</p>
                <p className="text-sm">Generate forecasts to see predictions</p>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Data Actions */}
      <div className="card">
        <h3 className="text-lg font-semibold mb-4">Data Management</h3>
        <div className="flex flex-wrap gap-4">
          <button
            onClick={() => {
              apiService.triggerDataCollection().then(() => {
                toast.success('Data collection triggered');
                setTimeout(fetchInsights, 3000);
              }).catch(() => toast.error('Failed to trigger data collection'));
            }}
            className="btn-secondary"
          >
            Collect New Data
          </button>
          <button
            onClick={() => {
              apiService.triggerSentimentAnalysis().then(() => {
                toast.success('Sentiment analysis triggered');
                setTimeout(fetchInsights, 3000);
              }).catch(() => toast.error('Failed to trigger sentiment analysis'));
            }}
            className="btn-secondary"
          >
            Analyze Sentiment
          </button>
          <button
            onClick={() => {
              apiService.triggerForecastGeneration().then(() => {
                toast.success('Forecast generation triggered');
                setTimeout(fetchInsights, 5000);
              }).catch(() => toast.error('Failed to trigger forecast generation'));
            }}
            className="btn-secondary"
          >
            Generate Forecasts
          </button>
        </div>
      </div>
    </div>
  );
};

export default Insights;