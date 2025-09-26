"""Conversational Research Agent for market analysis and sentiment queries."""

import uuid
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from langchain.agents import Tool, AgentExecutor, create_react_agent
from langchain.prompts import PromptTemplate
from langchain.memory import ConversationBufferWindowMemory
from langchain.schema import BaseMessage, HumanMessage, AIMessage
from langchain_community.llms import Ollama
from langchain.tools import BaseTool
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from database.database import get_db
from database.models import Post, SentimentAggregation, Forecast, DailyDigest, ChatSession, ChatMessage
from config import config
import json


class MarketDataQueryInput(BaseModel):
    """Input schema for market data queries."""
    query: str = Field(description="Natural language query about market data")
    category: Optional[str] = Field(default=None, description="Specific category to focus on")
    time_range: Optional[str] = Field(default="7d", description="Time range: 1d, 7d, 30d")


class MarketDataQueryTool(BaseTool):
    """Tool for querying market sentiment and trend data."""
    
    name = "market_data_query"
    description = "Query market sentiment data, trends, and forecasts to answer user questions"
    args_schema = MarketDataQueryInput
    
    def _run(self, query: str, category: Optional[str] = None, time_range: str = "7d") -> Dict[str, Any]:
        """Query market data based on natural language input."""
        db = next(get_db())
        
        try:
            # Parse time range
            days_back = self._parse_time_range(time_range)
            cutoff_date = datetime.now() - timedelta(days=days_back)
            
            result = {
                'query': query,
                'category_filter': category,
                'time_range': time_range,
                'data': {}
            }
            
            # Determine what type of data to fetch based on query
            query_lower = query.lower()
            
            if any(word in query_lower for word in ['sentiment', 'feeling', 'mood', 'opinion']):
                result['data']['sentiment'] = self._get_sentiment_data(db, category, cutoff_date)
            
            if any(word in query_lower for word in ['forecast', 'predict', 'future', 'trend', 'will']):
                result['data']['forecasts'] = self._get_forecast_data(db, category, days_back)
            
            if any(word in query_lower for word in ['news', 'posts', 'activity', 'discussion']):
                result['data']['recent_posts'] = self._get_recent_posts(db, category, cutoff_date)
            
            if any(word in query_lower for word in ['summary', 'digest', 'overview']):
                result['data']['digest'] = self._get_digest_data(db, category, days_back)
            
            # If no specific data type detected, provide overview
            if not result['data']:
                result['data'] = self._get_overview_data(db, category, cutoff_date)
            
            return result
            
        except Exception as e:
            return {
                'query': query,
                'error': str(e),
                'data': {}
            }
        finally:
            db.close()
    
    def _parse_time_range(self, time_range: str) -> int:
        """Parse time range string to days."""
        range_map = {
            '1d': 1, '1day': 1, '1 day': 1,
            '7d': 7, '1w': 7, '1week': 7, '1 week': 7,
            '30d': 30, '1m': 30, '1month': 30, '1 month': 30
        }
        return range_map.get(time_range.lower(), 7)
    
    def _get_sentiment_data(self, db: Session, category: Optional[str], cutoff_date: datetime) -> Dict[str, Any]:
        """Get sentiment aggregation data."""
        query = db.query(SentimentAggregation).filter(
            SentimentAggregation.date >= cutoff_date
        )
        
        if category:
            query = query.filter(SentimentAggregation.category == category)
        
        aggregations = query.order_by(SentimentAggregation.date.desc()).all()
        
        sentiment_data = []
        for agg in aggregations:
            sentiment_data.append({
                'date': agg.date.isoformat(),
                'category': agg.category,
                'positive': agg.positive_score,
                'negative': agg.negative_score,
                'neutral': agg.neutral_score,
                'post_count': agg.post_count
            })
        
        return sentiment_data
    
    def _get_forecast_data(self, db: Session, category: Optional[str], days_back: int) -> Dict[str, Any]:
        """Get forecast data."""
        cutoff_date = datetime.now() - timedelta(days=days_back)
        
        query = db.query(Forecast).filter(
            Forecast.created_at >= cutoff_date
        )
        
        if category:
            query = query.filter(Forecast.category == category)
        
        forecasts = query.order_by(Forecast.forecast_date.asc()).all()
        
        forecast_data = []
        for forecast in forecasts:
            forecast_data.append({
                'forecast_date': forecast.forecast_date.isoformat(),
                'category': forecast.category,
                'predicted_sentiment': forecast.predicted_sentiment,
                'confidence_lower': forecast.confidence_interval_lower,
                'confidence_upper': forecast.confidence_interval_upper
            })
        
        return forecast_data
    
    def _get_recent_posts(self, db: Session, category: Optional[str], cutoff_date: datetime) -> Dict[str, Any]:
        """Get recent posts data."""
        query = db.query(Post).filter(
            Post.published_at >= cutoff_date
        )
        
        if category:
            query = query.filter(Post.category == category)
        
        posts = query.order_by(Post.published_at.desc()).limit(20).all()
        
        posts_data = []
        for post in posts:
            posts_data.append({
                'title': post.title,
                'content': post.content[:200] + "..." if len(post.content) > 200 else post.content,
                'source': post.source,
                'category': post.category,
                'published_at': post.published_at.isoformat()
            })
        
        return {
            'posts': posts_data,
            'total_count': len(posts_data)
        }
    
    def _get_digest_data(self, db: Session, category: Optional[str], days_back: int) -> Dict[str, Any]:
        """Get daily digest data."""
        cutoff_date = datetime.now() - timedelta(days=days_back)
        
        query = db.query(DailyDigest).filter(
            DailyDigest.date >= cutoff_date
        )
        
        if category:
            query = query.filter(DailyDigest.category == category)
        
        digests = query.order_by(DailyDigest.date.desc()).all()
        
        digest_data = []
        for digest in digests:
            digest_data.append({
                'date': digest.date.isoformat(),
                'category': digest.category,
                'summary': digest.summary,
                'sentiment_trend': digest.sentiment_trend
            })
        
        return digest_data
    
    def _get_overview_data(self, db: Session, category: Optional[str], cutoff_date: datetime) -> Dict[str, Any]:
        """Get overview of all available data."""
        return {
            'sentiment': self._get_sentiment_data(db, category, cutoff_date)[:5],
            'recent_posts': self._get_recent_posts(db, category, cutoff_date),
            'digest': self._get_digest_data(db, category, 3)
        }


class SentimentAnalysisQueryInput(BaseModel):
    """Input schema for sentiment analysis queries."""
    text: str = Field(description="Text to analyze sentiment for")
    context: Optional[str] = Field(default=None, description="Context or category for analysis")


class SentimentAnalysisQueryTool(BaseTool):
    """Tool for analyzing sentiment of user-provided text."""
    
    name = "sentiment_analysis_query"
    description = "Analyze sentiment of text provided by user in conversation"
    args_schema = SentimentAnalysisQueryInput
    
    def _run(self, text: str, context: Optional[str] = None) -> Dict[str, Any]:
        """Analyze sentiment of provided text."""
        try:
            # Import here to avoid circular imports
            from tools.sentiment_analysis import SentimentAnalysisTool
            
            # Determine appropriate model based on context
            if context and ('financial' in context.lower() or 'finance' in context.lower()):
                model = 'financial'
            elif context and 'crypto' in context.lower():
                model = 'crypto'
            else:
                model = 'general'
            
            sentiment_tool = SentimentAnalysisTool()
            results = sentiment_tool._run([text], model)
            
            if results:
                result = results[0]
                return {
                    'text': text[:100] + "..." if len(text) > 100 else text,
                    'sentiment': result['sentiment'],
                    'confidence': result['confidence'],
                    'model_used': result['model'],
                    'all_scores': result['all_scores']
                }
            else:
                return {'error': 'Could not analyze sentiment', 'text': text}
                
        except Exception as e:
            return {'error': str(e), 'text': text}


class ConversationalResearchAgent:
    """Agent for conversational market research and sentiment analysis."""
    
    def __init__(self):
        """Initialize the conversational research agent."""
        self.tools = [
            MarketDataQueryTool(),
            SentimentAnalysisQueryTool()
        ]
        
        # Initialize LLM
        self.llm = self._create_llm()
        
        # Create agent
        self.agent = self._create_agent()
    
    def _create_llm(self):
        """Create LLM for conversational agent."""
        try:
            return Ollama(model="llama2", temperature=0.7)
        except:
            return MockConversationalLLM()
    
    def _create_agent(self):
        """Create conversational research agent."""
        prompt = PromptTemplate.from_template("""
You are a knowledgeable market research assistant specializing in sentiment analysis and trend forecasting. You help users understand market sentiment, analyze trends, and make informed decisions.

Available tools:
{tools}

Tool names: {tool_names}

Your capabilities include:
- Analyzing market sentiment across different categories
- Explaining sentiment trends and forecasts  
- Providing insights on market movements
- Answering questions about specific companies, sectors, or topics
- Analyzing sentiment of user-provided text

Guidelines:
- Be conversational, helpful, and insightful
- Use data from tools to support your responses
- Explain complex concepts in accessible terms
- Ask clarifying questions when needed
- Provide actionable insights when possible

Current conversation:
{input}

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
                max_iterations=10,
                handle_parsing_errors=True
            )
        except:
            return SimpleConversationalOrchestrator(self.tools)
    
    def chat(self, message: str, session_id: Optional[str] = None) -> Dict[str, Any]:
        """Process a chat message and return response."""
        if not session_id:
            session_id = str(uuid.uuid4())
        
        try:
            # Get or create chat session
            db = next(get_db())
            chat_session = self._get_or_create_session(db, session_id)
            
            # Save user message
            user_message = ChatMessage(
                session_id=session_id,
                message_type="user",
                content=message
            )
            db.add(user_message)
            
            # Process message with agent
            try:
                response = self.agent.invoke({"input": message})
                bot_response = response.get('output', 'I apologize, but I encountered an issue processing your request.')
            except Exception as e:
                print(f"Agent processing error: {e}")
                bot_response = self._generate_fallback_response(message)
            
            # Save bot response
            bot_message = ChatMessage(
                session_id=session_id,
                message_type="assistant",
                content=bot_response
            )
            db.add(bot_message)
            
            # Update session activity
            chat_session.last_activity = datetime.now()
            
            db.commit()
            
            return {
                'success': True,
                'session_id': session_id,
                'response': bot_response,
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            if 'db' in locals():
                db.rollback()
            print(f"Chat error: {e}")
            return {
                'success': False,
                'session_id': session_id,
                'response': 'I apologize, but I encountered an error. Please try again.',
                'error': str(e)
            }
        finally:
            if 'db' in locals():
                db.close()
    
    def get_chat_history(self, session_id: str, limit: int = 20) -> Dict[str, Any]:
        """Get chat history for a session."""
        db = next(get_db())
        
        try:
            messages = db.query(ChatMessage).filter(
                ChatMessage.session_id == session_id
            ).order_by(ChatMessage.created_at.desc()).limit(limit).all()
            
            chat_history = []
            for message in reversed(messages):  # Reverse to get chronological order
                chat_history.append({
                    'type': message.message_type,
                    'content': message.content,
                    'timestamp': message.created_at.isoformat()
                })
            
            return {
                'success': True,
                'session_id': session_id,
                'messages': chat_history,
                'message_count': len(chat_history)
            }
            
        except Exception as e:
            print(f"Error getting chat history: {e}")
            return {
                'success': False,
                'error': str(e),
                'messages': []
            }
        finally:
            db.close()
    
    def _get_or_create_session(self, db: Session, session_id: str) -> ChatSession:
        """Get existing chat session or create new one."""
        session = db.query(ChatSession).filter(
            ChatSession.session_id == session_id
        ).first()
        
        if not session:
            session = ChatSession(
                session_id=session_id,
                last_activity=datetime.now()
            )
            db.add(session)
            db.flush()  # Get the ID
        
        return session
    
    def _generate_fallback_response(self, message: str) -> str:
        """Generate fallback response when agent fails."""
        message_lower = message.lower()
        
        if any(word in message_lower for word in ['sentiment', 'feeling', 'opinion']):
            return "I can help you analyze market sentiment! You can ask me about sentiment trends for specific categories like technology, finance, or crypto. What would you like to know?"
        
        elif any(word in message_lower for word in ['forecast', 'predict', 'future']):
            return "I can provide forecasting insights based on sentiment trends. Which category or market are you interested in forecasting?"
        
        elif any(word in message_lower for word in ['news', 'summary', 'digest']):
            return "I can provide summaries and digests of recent market activity. What category or timeframe are you interested in?"
        
        else:
            return "I'm here to help with market sentiment analysis and trend forecasting. You can ask me about sentiment trends, forecasts, recent news summaries, or have me analyze specific text for sentiment. What would you like to explore?"


class MockConversationalLLM:
    """Mock LLM for conversational agent."""
    
    def __call__(self, prompt: str) -> str:
        return "I'm here to help with market sentiment analysis. What would you like to know?"
    
    def invoke(self, prompt: str) -> str:
        return self.__call__(prompt)


class SimpleConversationalOrchestrator:
    """Simple orchestrator when agent creation fails."""
    
    def __init__(self, tools):
        self.tools = tools
    
    def invoke(self, inputs: Dict[str, str]) -> Dict[str, str]:
        user_input = inputs.get('input', '')
        
        # Simple response logic
        if 'sentiment' in user_input.lower():
            return {"output": "I can help analyze sentiment trends. What specific aspect are you interested in?"}
        elif 'forecast' in user_input.lower():
            return {"output": "I can provide forecasting insights. Which category would you like forecasts for?"}
        else:
            return {"output": "I'm here to help with market research and sentiment analysis. What can I help you with?"}


# Factory function
def create_conversational_research_agent() -> ConversationalResearchAgent:
    """Create and return a conversational research agent."""
    return ConversationalResearchAgent()