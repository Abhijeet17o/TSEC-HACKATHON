"""Forecasting Agent for generating sentiment trend predictions."""

from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from langchain.agents import Tool, AgentExecutor, create_react_agent
from langchain.prompts import PromptTemplate
from langchain_community.llms import Ollama
from sqlalchemy.orm import Session
import pandas as pd

from tools.forecasting import (
    SentimentForecastTool,
    MultipleCategoryForecastTool,
    TrendAnalysisTool
)
from database.database import get_db
from database.models import SentimentAggregation, Forecast
from config import config
import json


class ForecastingAgent:
    """Agent responsible for generating sentiment forecasts and trend analysis."""
    
    def __init__(self):
        """Initialize the forecasting agent."""
        self.tools = [
            SentimentForecastTool(),
            MultipleCategoryForecastTool(),
            TrendAnalysisTool()
        ]
        
        # Initialize LLM
        self.llm = self._create_llm()
        
        # Create agent
        self.agent = self._create_agent()
    
    def _create_llm(self):
        """Create LLM for agent orchestration."""
        try:
            return Ollama(model="llama2", temperature=0.1)
        except:
            return MockLLM()
    
    def _create_agent(self):
        """Create forecasting agent."""
        prompt = PromptTemplate.from_template("""
You are a forecasting agent responsible for predicting sentiment trends and market movements.

Available tools:
{tools}

Tool names: {tool_names}

Your task is to:
1. Analyze historical sentiment data to identify patterns
2. Generate forecasts for sentiment trends using time series models
3. Provide trend analysis and market insights
4. Store forecast results for future reference

Consider these factors when forecasting:
- Seasonal patterns in sentiment
- Recent trend changes
- Volatility and uncertainty
- Category-specific behaviors

Query: {input}

Thought: {agent_scratchpad}
""")
        
        try:
            agent = create_react_agent(
                llm=self.llm,
                tools=self.tools,
                prompt=prompt
            )
            
            return AgentExecutor(
                agent=agent,
                tools=self.tools,
                verbose=True,
                max_iterations=8,
                handle_parsing_errors=True
            )
        except:
            return SimpleForecastOrchestrator(self.tools)
    
    def generate_category_forecasts(self, days_back: int = 14, forecast_days: int = 7) -> Dict[str, Any]:
        """Generate forecasts for all categories."""
        db = next(get_db())
        
        try:
            # Get historical data for all categories
            cutoff_date = datetime.now() - timedelta(days=days_back)
            
            historical_data = {}
            
            for category in config.CATEGORIES:
                aggregations = db.query(SentimentAggregation).filter(
                    SentimentAggregation.category == category,
                    SentimentAggregation.date >= cutoff_date
                ).order_by(SentimentAggregation.date.asc()).all()
                
                category_data = []
                for agg in aggregations:
                    category_data.append({
                        'date': agg.date,
                        'positive_score': agg.positive_score,
                        'negative_score': agg.negative_score,
                        'neutral_score': agg.neutral_score,
                        'post_count': agg.post_count
                    })
                
                historical_data[category] = category_data
            
            # Generate forecasts using multi-category tool
            multi_forecast_tool = MultipleCategoryForecastTool()
            forecast_results = multi_forecast_tool._run(
                categories_data=historical_data,
                periods=forecast_days,
                frequency="D"
            )
            
            # Save forecasts to database
            self._save_forecasts_to_db(db, forecast_results)
            
            db.commit()
            
            return {
                'success': True,
                'forecasts': forecast_results,
                'historical_days': days_back,
                'forecast_days': forecast_days
            }
            
        except Exception as e:
            db.rollback()
            print(f"Error generating category forecasts: {e}")
            return {
                'success': False,
                'error': str(e),
                'forecasts': {}
            }
        finally:
            db.close()
    
    def generate_single_category_forecast(self, category: str, days_back: int = 14, forecast_days: int = 7) -> Dict[str, Any]:
        """Generate forecast for a single category."""
        db = next(get_db())
        
        try:
            # Get historical data for the category
            cutoff_date = datetime.now() - timedelta(days=days_back)
            
            aggregations = db.query(SentimentAggregation).filter(
                SentimentAggregation.category == category,
                SentimentAggregation.date >= cutoff_date
            ).order_by(SentimentAggregation.date.asc()).all()
            
            if not aggregations:
                return {
                    'success': False,
                    'error': f'No historical data found for category: {category}',
                    'forecast': None
                }
            
            # Prepare data for forecasting
            historical_data = []
            for agg in aggregations:
                historical_data.append({
                    'date': agg.date,
                    'positive_score': agg.positive_score,
                    'negative_score': agg.negative_score,
                    'neutral_score': agg.neutral_score,
                    'post_count': agg.post_count
                })
            
            # Generate forecast
            forecast_tool = SentimentForecastTool()
            forecast_result = forecast_tool._run(
                sentiment_data=historical_data,
                category=category,
                periods=forecast_days,
                frequency="D"
            )
            
            # Analyze trends
            trend_tool = TrendAnalysisTool()
            trend_analysis = trend_tool._run(
                forecast_data=forecast_result,
                historical_data=historical_data
            )
            
            # Save forecast to database
            self._save_single_forecast_to_db(db, category, forecast_result)
            
            db.commit()
            
            return {
                'success': True,
                'category': category,
                'forecast': forecast_result,
                'trend_analysis': trend_analysis,
                'historical_data_points': len(historical_data)
            }
            
        except Exception as e:
            db.rollback()
            print(f"Error generating forecast for {category}: {e}")
            return {
                'success': False,
                'error': str(e),
                'forecast': None
            }
        finally:
            db.close()
    
    def get_latest_forecasts(self, category: Optional[str] = None) -> Dict[str, Any]:
        """Get the most recent forecasts from database."""
        db = next(get_db())
        
        try:
            query = db.query(Forecast)
            
            if category:
                query = query.filter(Forecast.category == category)
            
            # Get forecasts from the last week
            cutoff_date = datetime.now() - timedelta(days=7)
            recent_forecasts = query.filter(
                Forecast.created_at >= cutoff_date
            ).order_by(Forecast.created_at.desc()).all()
            
            # Group by category
            forecasts_by_category = {}
            
            for forecast in recent_forecasts:
                cat = forecast.category
                if cat not in forecasts_by_category:
                    forecasts_by_category[cat] = []
                
                forecasts_by_category[cat].append({
                    'forecast_date': forecast.forecast_date.isoformat(),
                    'predicted_sentiment': forecast.predicted_sentiment,
                    'confidence_interval_lower': forecast.confidence_interval_lower,
                    'confidence_interval_upper': forecast.confidence_interval_upper,
                    'created_at': forecast.created_at.isoformat()
                })
            
            return {
                'success': True,
                'forecasts_by_category': forecasts_by_category,
                'total_forecasts': len(recent_forecasts)
            }
            
        except Exception as e:
            print(f"Error getting latest forecasts: {e}")
            return {
                'success': False,
                'error': str(e),
                'forecasts_by_category': {}
            }
        finally:
            db.close()
    
    def analyze_forecast_accuracy(self, category: str, days_back: int = 7) -> Dict[str, Any]:
        """Analyze the accuracy of past forecasts."""
        db = next(get_db())
        
        try:
            # Get historical forecasts
            cutoff_date = datetime.now() - timedelta(days=days_back)
            
            forecasts = db.query(Forecast).filter(
                Forecast.category == category,
                Forecast.forecast_date >= cutoff_date,
                Forecast.forecast_date <= datetime.now()
            ).all()
            
            if not forecasts:
                return {
                    'success': False,
                    'message': f'No historical forecasts found for {category}',
                    'accuracy_metrics': {}
                }
            
            # Get actual sentiment data for comparison
            actual_data = {}
            for forecast in forecasts:
                date_key = forecast.forecast_date.date()
                
                actual_agg = db.query(SentimentAggregation).filter(
                    SentimentAggregation.category == category,
                    SentimentAggregation.date == date_key
                ).first()
                
                if actual_agg:
                    actual_sentiment = actual_agg.positive_score - actual_agg.negative_score
                    actual_data[date_key] = {
                        'actual_sentiment': actual_sentiment,
                        'predicted_sentiment': forecast.predicted_sentiment
                    }
            
            # Calculate accuracy metrics
            if actual_data:
                predictions = [data['predicted_sentiment'] for data in actual_data.values()]
                actuals = [data['actual_sentiment'] for data in actual_data.values()]
                
                # Mean Absolute Error
                mae = sum(abs(p - a) for p, a in zip(predictions, actuals)) / len(predictions)
                
                # Root Mean Square Error
                rmse = (sum((p - a) ** 2 for p, a in zip(predictions, actuals)) / len(predictions)) ** 0.5
                
                accuracy_metrics = {
                    'mae': round(mae, 4),
                    'rmse': round(rmse, 4),
                    'data_points': len(actual_data),
                    'category': category
                }
            else:
                accuracy_metrics = {
                    'mae': None,
                    'rmse': None,
                    'data_points': 0,
                    'message': 'No matching actual data found'
                }
            
            return {
                'success': True,
                'accuracy_metrics': accuracy_metrics,
                'forecast_count': len(forecasts)
            }
            
        except Exception as e:
            print(f"Error analyzing forecast accuracy: {e}")
            return {
                'success': False,
                'error': str(e),
                'accuracy_metrics': {}
            }
        finally:
            db.close()
    
    def _save_forecasts_to_db(self, db: Session, forecast_results: Dict[str, Any]):
        """Save multiple category forecasts to database."""
        categories_forecasts = forecast_results.get('categories', {})
        
        for category, category_forecast in categories_forecasts.items():
            if 'forecast' in category_forecast and category_forecast['forecast']:
                self._save_single_forecast_to_db(db, category, category_forecast)
    
    def _save_single_forecast_to_db(self, db: Session, category: str, forecast_result: Dict[str, Any]):
        """Save single category forecast to database."""
        forecast_points = forecast_result.get('forecast', [])
        model_params = {
            'model_type': forecast_result.get('model_type', 'unknown'),
            'performance_metrics': forecast_result.get('performance_metrics', {}),
            'historical_data_points': forecast_result.get('historical_data_points', 0)
        }
        
        for point in forecast_points:
            try:
                forecast_date = datetime.fromisoformat(point['date'].replace('Z', '+00:00'))
                
                # Check if forecast already exists
                existing_forecast = db.query(Forecast).filter(
                    Forecast.category == category,
                    Forecast.forecast_date == forecast_date
                ).first()
                
                if not existing_forecast:
                    forecast = Forecast(
                        category=category,
                        forecast_date=forecast_date,
                        predicted_sentiment=point['predicted_sentiment'],
                        confidence_interval_lower=point.get('confidence_interval_lower'),
                        confidence_interval_upper=point.get('confidence_interval_upper'),
                        model_params=json.dumps(model_params)
                    )
                    
                    db.add(forecast)
                    
            except Exception as e:
                print(f"Error saving forecast point: {e}")
                continue


class MockLLM:
    """Mock LLM for development."""
    
    def __call__(self, prompt: str) -> str:
        return "I'll generate forecasts using time series analysis and trend prediction."
    
    def invoke(self, prompt: str) -> str:
        return self.__call__(prompt)


class SimpleForecastOrchestrator:
    """Simple orchestrator when agent creation fails."""
    
    def __init__(self, tools):
        self.tools = tools
    
    def invoke(self, inputs: Dict[str, str]) -> Dict[str, str]:
        return {"output": "Forecasting completed"}


# Factory function
def create_forecasting_agent() -> ForecastingAgent:
    """Create and return a forecasting agent."""
    return ForecastingAgent()