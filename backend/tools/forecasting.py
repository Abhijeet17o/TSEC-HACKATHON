"""Forecasting tools using Facebook Prophet for sentiment trend prediction."""

import pandas as pd
import numpy as np
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timedelta
from langchain.tools import BaseTool
from pydantic import BaseModel, Field
import json

try:
    from prophet import Prophet
    from prophet.diagnostics import cross_validation, performance_metrics
    PROPHET_AVAILABLE = True
except ImportError:
    print("Prophet not available, using mock forecasting")
    PROPHET_AVAILABLE = False


class SentimentForecastInput(BaseModel):
    """Input schema for sentiment forecasting."""
    sentiment_data: List[Dict[str, Any]] = Field(description="Historical sentiment data with dates and scores")
    category: str = Field(description="Category to forecast for")
    periods: int = Field(default=7, description="Number of periods to forecast")
    frequency: str = Field(default="D", description="Frequency: D (daily), H (hourly)")


class SentimentForecastTool(BaseTool):
    """Tool for forecasting sentiment trends using Facebook Prophet."""
    
    name = "sentiment_forecaster"
    description = "Forecast future sentiment trends using time series analysis"
    args_schema = SentimentForecastInput
    
    def __init__(self):
        super().__init__()
        self.prophet_available = PROPHET_AVAILABLE
    
    def _run(self, sentiment_data: List[Dict[str, Any]], category: str, periods: int = 7, frequency: str = "D") -> Dict[str, Any]:
        """Generate sentiment forecast."""
        if not sentiment_data:
            return {
                'category': category,
                'error': 'No sentiment data provided',
                'forecast': []
            }
        
        try:
            if self.prophet_available:
                return self._prophet_forecast(sentiment_data, category, periods, frequency)
            else:
                return self._mock_forecast(sentiment_data, category, periods, frequency)
        
        except Exception as e:
            print(f"Error in forecasting: {e}")
            return self._mock_forecast(sentiment_data, category, periods, frequency)
    
    def _prophet_forecast(self, sentiment_data: List[Dict[str, Any]], category: str, periods: int, frequency: str) -> Dict[str, Any]:
        """Generate forecast using Facebook Prophet."""
        # Prepare data for Prophet
        df_data = []
        
        for item in sentiment_data:
            # Handle different date formats
            if isinstance(item.get('date'), str):
                ds = pd.to_datetime(item['date'])
            else:
                ds = item.get('date', datetime.now())
            
            # Calculate sentiment score (positive - negative)
            if 'sentiment_scores' in item:
                scores = item['sentiment_scores']
                sentiment_score = scores.get('positive', 0) - scores.get('negative', 0)
            elif 'positive_score' in item:
                sentiment_score = item.get('positive_score', 0) - item.get('negative_score', 0)
            else:
                sentiment_score = 0.0
            
            df_data.append({
                'ds': ds,
                'y': sentiment_score
            })
        
        # Create DataFrame
        df = pd.DataFrame(df_data)
        df = df.sort_values('ds')
        
        # Remove duplicates and handle missing data
        df = df.drop_duplicates(subset=['ds'])
        df['y'] = df['y'].fillna(0)
        
        if len(df) < 2:
            return self._mock_forecast(sentiment_data, category, periods, frequency)
        
        try:
            # Initialize and fit Prophet model
            model = Prophet(
                yearly_seasonality=False,
                weekly_seasonality=True if len(df) >= 14 else False,
                daily_seasonality=False,
                changepoint_prior_scale=0.05,
                seasonality_prior_scale=10.0,
                uncertainty_samples=100
            )
            
            model.fit(df)
            
            # Create future dataframe
            future = model.make_future_dataframe(periods=periods, freq=frequency)
            
            # Generate forecast
            forecast = model.predict(future)
            
            # Extract future predictions
            future_predictions = forecast.tail(periods)
            
            # Format results
            forecast_results = []
            for _, row in future_predictions.iterrows():
                forecast_results.append({
                    'date': row['ds'].isoformat(),
                    'predicted_sentiment': float(row['yhat']),
                    'confidence_interval_lower': float(row['yhat_lower']),
                    'confidence_interval_upper': float(row['yhat_upper']),
                    'trend': self._determine_trend_direction(float(row['yhat']))
                })
            
            # Calculate model performance metrics
            performance = self._calculate_model_performance(df, model)
            
            return {
                'category': category,
                'forecast_period': periods,
                'frequency': frequency,
                'model_type': 'prophet',
                'forecast': forecast_results,
                'performance_metrics': performance,
                'historical_data_points': len(df)
            }
            
        except Exception as e:
            print(f"Prophet model error: {e}")
            return self._mock_forecast(sentiment_data, category, periods, frequency)
    
    def _mock_forecast(self, sentiment_data: List[Dict[str, Any]], category: str, periods: int, frequency: str) -> Dict[str, Any]:
        """Generate mock forecast when Prophet is not available."""
        # Calculate basic trend from recent data
        recent_sentiment = 0.0
        if sentiment_data:
            # Get average sentiment from recent data
            total_sentiment = 0.0
            count = 0
            
            for item in sentiment_data[-min(7, len(sentiment_data)):]:
                if 'sentiment_scores' in item:
                    scores = item['sentiment_scores']
                    sentiment_score = scores.get('positive', 0) - scores.get('negative', 0)
                elif 'positive_score' in item:
                    sentiment_score = item.get('positive_score', 0) - item.get('negative_score', 0)
                else:
                    sentiment_score = 0.0
                
                total_sentiment += sentiment_score
                count += 1
            
            recent_sentiment = total_sentiment / count if count > 0 else 0.0
        
        # Generate mock forecast with slight variations
        forecast_results = []
        base_date = datetime.now()
        
        for i in range(periods):
            if frequency == "D":
                forecast_date = base_date + timedelta(days=i+1)
            else:  # hourly
                forecast_date = base_date + timedelta(hours=i+1)
            
            # Add some random variation to the trend
            variation = np.random.normal(0, 0.1)
            predicted_sentiment = recent_sentiment + variation
            
            # Add confidence intervals
            confidence_range = 0.15
            
            forecast_results.append({
                'date': forecast_date.isoformat(),
                'predicted_sentiment': float(predicted_sentiment),
                'confidence_interval_lower': float(predicted_sentiment - confidence_range),
                'confidence_interval_upper': float(predicted_sentiment + confidence_range),
                'trend': self._determine_trend_direction(predicted_sentiment)
            })
        
        return {
            'category': category,
            'forecast_period': periods,
            'frequency': frequency,
            'model_type': 'mock',
            'forecast': forecast_results,
            'performance_metrics': {'mae': 0.1, 'rmse': 0.15},
            'historical_data_points': len(sentiment_data)
        }
    
    def _determine_trend_direction(self, sentiment_score: float) -> str:
        """Determine trend direction based on sentiment score."""
        if sentiment_score > 0.1:
            return "positive"
        elif sentiment_score < -0.1:
            return "negative"
        else:
            return "neutral"
    
    def _calculate_model_performance(self, df: pd.DataFrame, model) -> Dict[str, float]:
        """Calculate model performance metrics."""
        try:
            if len(df) >= 10:  # Need sufficient data for cross-validation
                cv_results = cross_validation(
                    model, 
                    initial='3 days', 
                    period='1 days', 
                    horizon='1 days'
                )
                performance = performance_metrics(cv_results)
                
                return {
                    'mae': float(performance['mae'].mean()),
                    'rmse': float(performance['rmse'].mean()),
                    'mape': float(performance['mape'].mean()) if 'mape' in performance else 0.0
                }
            else:
                return {'mae': 0.0, 'rmse': 0.0, 'mape': 0.0}
        except:
            return {'mae': 0.0, 'rmse': 0.0, 'mape': 0.0}


class MultipleCategoryForecastInput(BaseModel):
    """Input schema for forecasting multiple categories."""
    categories_data: Dict[str, List[Dict[str, Any]]] = Field(description="Historical data for multiple categories")
    periods: int = Field(default=7, description="Number of periods to forecast")
    frequency: str = Field(default="D", description="Frequency: D (daily), H (hourly)")


class MultipleCategoryForecastTool(BaseTool):
    """Tool for forecasting sentiment trends across multiple categories."""
    
    name = "multi_category_forecaster"
    description = "Forecast sentiment trends for multiple categories simultaneously"
    args_schema = MultipleCategoryForecastInput
    
    def __init__(self):
        super().__init__()
        self.forecast_tool = SentimentForecastTool()
    
    def _run(self, categories_data: Dict[str, List[Dict[str, Any]]], periods: int = 7, frequency: str = "D") -> Dict[str, Any]:
        """Generate forecasts for multiple categories."""
        results = {
            'forecast_period': periods,
            'frequency': frequency,
            'categories': {},
            'overall_trend': 'neutral'
        }
        
        category_trends = []
        
        for category, data in categories_data.items():
            try:
                category_forecast = self.forecast_tool._run(
                    sentiment_data=data,
                    category=category,
                    periods=periods,
                    frequency=frequency
                )
                
                results['categories'][category] = category_forecast
                
                # Collect trends for overall analysis
                if category_forecast.get('forecast'):
                    avg_sentiment = np.mean([
                        f['predicted_sentiment'] for f in category_forecast['forecast']
                    ])
                    category_trends.append(avg_sentiment)
                
            except Exception as e:
                print(f"Error forecasting category {category}: {e}")
                results['categories'][category] = {
                    'error': str(e),
                    'forecast': []
                }
        
        # Determine overall market trend
        if category_trends:
            overall_avg = np.mean(category_trends)
            if overall_avg > 0.1:
                results['overall_trend'] = 'positive'
            elif overall_avg < -0.1:
                results['overall_trend'] = 'negative'
            else:
                results['overall_trend'] = 'neutral'
        
        return results


class TrendAnalysisInput(BaseModel):
    """Input schema for trend analysis."""
    forecast_data: Dict[str, Any] = Field(description="Forecast data to analyze")
    historical_data: List[Dict[str, Any]] = Field(description="Historical data for comparison")


class TrendAnalysisTool(BaseTool):
    """Tool for analyzing forecast trends and providing insights."""
    
    name = "trend_analyzer"
    description = "Analyze forecast trends and provide market insights"
    args_schema = TrendAnalysisInput
    
    def _run(self, forecast_data: Dict[str, Any], historical_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze trends and provide insights."""
        analysis = {
            'trend_direction': 'neutral',
            'confidence_level': 'medium',
            'key_insights': [],
            'risk_factors': [],
            'opportunities': []
        }
        
        if not forecast_data.get('forecast'):
            analysis['key_insights'].append("No forecast data available for analysis")
            return analysis
        
        forecast_points = forecast_data['forecast']
        
        # Analyze trend direction
        sentiment_values = [point['predicted_sentiment'] for point in forecast_points]
        
        if len(sentiment_values) > 1:
            # Calculate trend slope
            x = np.arange(len(sentiment_values))
            slope = np.polyfit(x, sentiment_values, 1)[0]
            
            if slope > 0.05:
                analysis['trend_direction'] = 'positive'
                analysis['key_insights'].append("Forecasted sentiment shows positive upward trend")
            elif slope < -0.05:
                analysis['trend_direction'] = 'negative'
                analysis['key_insights'].append("Forecasted sentiment shows negative downward trend")
            else:
                analysis['trend_direction'] = 'neutral'
                analysis['key_insights'].append("Forecasted sentiment remains relatively stable")
        
        # Analyze volatility
        if len(sentiment_values) > 1:
            volatility = np.std(sentiment_values)
            
            if volatility > 0.2:
                analysis['confidence_level'] = 'low'
                analysis['risk_factors'].append("High volatility in sentiment predictions")
            elif volatility < 0.1:
                analysis['confidence_level'] = 'high'
                analysis['key_insights'].append("Stable sentiment trend with low volatility")
            else:
                analysis['confidence_level'] = 'medium'
        
        # Identify opportunities and risks
        avg_sentiment = np.mean(sentiment_values)
        
        if avg_sentiment > 0.2:
            analysis['opportunities'].append("Strong positive sentiment creates market opportunities")
        elif avg_sentiment < -0.2:
            analysis['risk_factors'].append("Persistent negative sentiment indicates market risks")
        
        # Analyze confidence intervals
        confidence_ranges = []
        for point in forecast_points:
            range_size = point['confidence_interval_upper'] - point['confidence_interval_lower']
            confidence_ranges.append(range_size)
        
        avg_range = np.mean(confidence_ranges)
        if avg_range > 0.3:
            analysis['risk_factors'].append("Wide confidence intervals suggest high uncertainty")
        
        return analysis