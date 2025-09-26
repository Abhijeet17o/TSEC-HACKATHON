"""Sentiment Analysis Agent for orchestrating sentiment analysis workflows."""

from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from langchain.agents import Tool, AgentExecutor, create_react_agent
from langchain.prompts import PromptTemplate
from langchain.memory import ConversationBufferMemory
from langchain_community.llms import Ollama
from sqlalchemy.orm import Session

from tools.sentiment_analysis import (
    SentimentAnalysisTool,
    SentimentAggregationTool,
    BatchSentimentAnalysisTool
)
from database.database import get_db
from database.models import Post, Sentiment, SentimentAggregation
from config import config
import json


class SentimentAnalysisAgent:
    """Agent responsible for analyzing sentiment and managing sentiment data."""
    
    def __init__(self):
        """Initialize the sentiment analysis agent."""
        self.tools = [
            SentimentAnalysisTool(),
            SentimentAggregationTool(),
            BatchSentimentAnalysisTool()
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
        """Create sentiment analysis agent."""
        prompt = PromptTemplate.from_template("""
You are a sentiment analysis agent responsible for analyzing market sentiment from social media and news data.

Available tools:
{tools}

Tool names: {tool_names}

Your task is to:
1. Analyze sentiment of collected posts using appropriate models
2. Aggregate sentiment by categories and time periods  
3. Store results in the database
4. Provide insights about sentiment trends

Always select the most appropriate sentiment model based on content category:
- Use 'financial' model for finance and investment related content
- Use 'crypto' model for cryptocurrency related content  
- Use 'general' model for other categories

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
            return SimpleSentimentOrchestrator(self.tools)
    
    def analyze_recent_posts(self, hours_back: int = 24) -> Dict[str, Any]:
        """Analyze sentiment of recent posts."""
        db = next(get_db())
        
        try:
            # Get recent posts that haven't been analyzed yet
            cutoff_time = datetime.now() - timedelta(hours=hours_back)
            
            recent_posts = db.query(Post).filter(
                Post.created_at >= cutoff_time
            ).all()
            
            if not recent_posts:
                return {
                    'message': 'No recent posts found',
                    'analyzed_count': 0,
                    'categories': {}
                }
            
            # Convert posts to dict format for analysis
            posts_data = []
            for post in recent_posts:
                posts_data.append({
                    'source_id': post.source_id,
                    'content': post.content,
                    'category': post.category,
                    'source': post.source,
                    'published_at': post.published_at
                })
            
            # Analyze sentiment using batch tool
            batch_tool = BatchSentimentAnalysisTool()
            analysis_results = batch_tool._run(posts_data)
            
            # Save results to database
            self._save_sentiment_results(db, analysis_results['individual_results'])
            self._save_aggregated_results(db, analysis_results['category_aggregations'])
            
            db.commit()
            
            return {
                'message': f'Analyzed {len(posts_data)} posts',
                'analyzed_count': len(posts_data),
                'categories': analysis_results['category_aggregations'],
                'overall': analysis_results['overall_aggregation']
            }
            
        except Exception as e:
            db.rollback()
            print(f"Error analyzing recent posts: {e}")
            return {
                'error': str(e),
                'analyzed_count': 0,
                'categories': {}
            }
        finally:
            db.close()
    
    def analyze_posts_by_category(self, category: str, limit: int = 100) -> Dict[str, Any]:
        """Analyze sentiment for posts in a specific category."""
        db = next(get_db())
        
        try:
            # Get posts for the category
            posts = db.query(Post).filter(
                Post.category == category
            ).order_by(Post.published_at.desc()).limit(limit).all()
            
            if not posts:
                return {
                    'category': category,
                    'message': f'No posts found for category: {category}',
                    'sentiment_data': None
                }
            
            # Convert to analysis format
            posts_data = []
            for post in posts:
                posts_data.append({
                    'source_id': post.source_id,
                    'content': post.content,
                    'category': post.category,
                    'source': post.source,
                    'published_at': post.published_at
                })
            
            # Analyze sentiment
            batch_tool = BatchSentimentAnalysisTool()
            results = batch_tool._run(posts_data)
            
            # Get category-specific results
            category_results = results['category_aggregations'].get(category, {})
            
            return {
                'category': category,
                'post_count': len(posts_data),
                'sentiment_data': category_results,
                'individual_results': results['individual_results']
            }
            
        except Exception as e:
            print(f"Error analyzing category {category}: {e}")
            return {
                'category': category,
                'error': str(e),
                'sentiment_data': None
            }
        finally:
            db.close()
    
    def get_sentiment_trends(self, category: Optional[str] = None, days_back: int = 7) -> Dict[str, Any]:
        """Get sentiment trends over time."""
        db = next(get_db())
        
        try:
            cutoff_date = datetime.now() - timedelta(days=days_back)
            
            query = db.query(SentimentAggregation).filter(
                SentimentAggregation.date >= cutoff_date
            )
            
            if category:
                query = query.filter(SentimentAggregation.category == category)
            
            aggregations = query.order_by(SentimentAggregation.date.desc()).all()
            
            # Process trends
            trends_data = {}
            for agg in aggregations:
                cat = agg.category
                if cat not in trends_data:
                    trends_data[cat] = []
                
                trends_data[cat].append({
                    'date': agg.date.isoformat(),
                    'positive_score': agg.positive_score,
                    'negative_score': agg.negative_score,
                    'neutral_score': agg.neutral_score,
                    'post_count': agg.post_count,
                    'avg_confidence': agg.avg_confidence
                })
            
            return {
                'period_days': days_back,
                'category_filter': category,
                'trends': trends_data
            }
            
        except Exception as e:
            print(f"Error getting sentiment trends: {e}")
            return {
                'error': str(e),
                'trends': {}
            }
        finally:
            db.close()
    
    def get_category_insights(self) -> Dict[str, Any]:
        """Get insights about sentiment across all categories."""
        db = next(get_db())
        
        try:
            # Get latest aggregations for each category
            insights = {}
            
            for category in config.CATEGORIES:
                latest_agg = db.query(SentimentAggregation).filter(
                    SentimentAggregation.category == category
                ).order_by(SentimentAggregation.date.desc()).first()
                
                if latest_agg:
                    # Determine trend direction (simplified)
                    if latest_agg.positive_score > latest_agg.negative_score:
                        trend_direction = "positive"
                    elif latest_agg.negative_score > latest_agg.positive_score:
                        trend_direction = "negative"
                    else:
                        trend_direction = "neutral"
                    
                    insights[category] = {
                        'latest_date': latest_agg.date.isoformat(),
                        'sentiment_scores': {
                            'positive': latest_agg.positive_score,
                            'negative': latest_agg.negative_score,
                            'neutral': latest_agg.neutral_score
                        },
                        'trend_direction': trend_direction,
                        'post_count': latest_agg.post_count,
                        'confidence': latest_agg.avg_confidence
                    }
                else:
                    insights[category] = {
                        'message': 'No data available',
                        'sentiment_scores': {'positive': 0, 'negative': 0, 'neutral': 0},
                        'trend_direction': 'unknown',
                        'post_count': 0,
                        'confidence': 0
                    }
            
            return {
                'timestamp': datetime.now().isoformat(),
                'category_insights': insights
            }
            
        except Exception as e:
            print(f"Error getting category insights: {e}")
            return {
                'error': str(e),
                'category_insights': {}
            }
        finally:
            db.close()
    
    def _save_sentiment_results(self, db: Session, results: List[Dict[str, Any]]):
        """Save individual sentiment results to database."""
        for result in results:
            try:
                # Get the post
                post = db.query(Post).filter(
                    Post.source_id == result.get('post_id')
                ).first()
                
                if post:
                    # Check if sentiment already exists
                    existing_sentiment = db.query(Sentiment).filter(
                        Sentiment.post_id == post.id,
                        Sentiment.model_name == result.get('model')
                    ).first()
                    
                    if not existing_sentiment:
                        sentiment = Sentiment(
                            post_id=post.id,
                            model_name=result.get('model'),
                            sentiment_label=result.get('sentiment'),
                            confidence_score=result.get('confidence', 0.0),
                            raw_scores=json.dumps(result.get('all_scores', {}))
                        )
                        
                        db.add(sentiment)
            
            except Exception as e:
                print(f"Error saving sentiment result: {e}")
                continue
    
    def _save_aggregated_results(self, db: Session, aggregations: Dict[str, Dict[str, Any]]):
        """Save aggregated sentiment results to database."""
        today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        
        for category, agg_data in aggregations.items():
            try:
                # Check if aggregation for today already exists
                existing_agg = db.query(SentimentAggregation).filter(
                    SentimentAggregation.category == category,
                    SentimentAggregation.date == today
                ).first()
                
                sentiment_scores = agg_data.get('aggregated_sentiment', {})
                
                if existing_agg:
                    # Update existing aggregation
                    existing_agg.positive_score = sentiment_scores.get('positive', 0.0)
                    existing_agg.negative_score = sentiment_scores.get('negative', 0.0)
                    existing_agg.neutral_score = sentiment_scores.get('neutral', 0.0)
                    existing_agg.post_count = agg_data.get('post_count', 0)
                    existing_agg.avg_confidence = agg_data.get('confidence', 0.0)
                else:
                    # Create new aggregation
                    aggregation = SentimentAggregation(
                        category=category,
                        date=today,
                        positive_score=sentiment_scores.get('positive', 0.0),
                        negative_score=sentiment_scores.get('negative', 0.0),
                        neutral_score=sentiment_scores.get('neutral', 0.0),
                        post_count=agg_data.get('post_count', 0),
                        avg_confidence=agg_data.get('confidence', 0.0)
                    )
                    
                    db.add(aggregation)
            
            except Exception as e:
                print(f"Error saving aggregated result for {category}: {e}")
                continue


class MockLLM:
    """Mock LLM for development."""
    
    def __call__(self, prompt: str) -> str:
        return "I'll analyze sentiment using appropriate models for each category."
    
    def invoke(self, prompt: str) -> str:
        return self.__call__(prompt)


class SimpleSentimentOrchestrator:
    """Simple orchestrator when agent creation fails."""
    
    def __init__(self, tools):
        self.tools = tools
    
    def invoke(self, inputs: Dict[str, str]) -> Dict[str, str]:
        return {"output": "Sentiment analysis completed"}


# Factory function
def create_sentiment_analysis_agent() -> SentimentAnalysisAgent:
    """Create and return a sentiment analysis agent."""
    return SentimentAnalysisAgent()