"""Main FastAPI application for SentimentScope."""

from fastapi import FastAPI, HTTPException, Depends, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
import asyncio
import schedule
import time
from contextlib import asynccontextmanager

# Import agents
from agents.data_collection_agent import create_data_collection_agent
from agents.sentiment_analysis_agent import create_sentiment_analysis_agent
from agents.forecasting_agent import create_forecasting_agent
from agents.summarization_agent import create_summarization_agent
from agents.conversational_research_agent import create_conversational_research_agent

# Import database
from database.database import get_db, create_tables
from config import config

# Initialize database
create_tables()

# Global agents (initialized on startup)
agents = {}

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Handle application startup and shutdown."""
    # Startup
    print("Starting SentimentScope application...")
    
    # Initialize agents
    try:
        agents['data_collection'] = create_data_collection_agent()
        agents['sentiment_analysis'] = create_sentiment_analysis_agent()
        agents['forecasting'] = create_forecasting_agent()
        agents['summarization'] = create_summarization_agent()
        agents['conversational'] = create_conversational_research_agent()
        print("All agents initialized successfully")
    except Exception as e:
        print(f"Error initializing agents: {e}")
    
    # Schedule background tasks
    schedule_background_tasks()
    
    yield
    
    # Shutdown
    print("Shutting down SentimentScope application...")

app = FastAPI(
    title="SentimentScope API",
    description="Market Sentiment Forecasting Platform with Agentic AI",
    version="1.0.0",
    lifespan=lifespan
)

# Enable CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3001"],  # React dev servers
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Pydantic models for requests
class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = None

class ChatResponse(BaseModel):
    success: bool
    session_id: str
    response: str
    timestamp: str
    error: Optional[str] = None

class InsightsResponse(BaseModel):
    success: bool
    timestamp: str
    category_insights: Dict[str, Any]
    sentiment_trends: Dict[str, Any]
    forecasts: Dict[str, Any]
    error: Optional[str] = None

class DigestResponse(BaseModel):
    success: bool
    date: str
    digest: Optional[Dict[str, Any]]
    recent_digests: Optional[Dict[str, Any]]
    error: Optional[str] = None


# Health check endpoint
@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "message": "SentimentScope API",
        "version": "1.0.0",
        "status": "running",
        "endpoints": {
            "insights": "/api/insights",
            "chat": "/api/chat", 
            "daily_digest": "/api/daily-digest",
            "health": "/api/health"
        }
    }

@app.get("/api/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "agents_loaded": len(agents),
        "database": "connected"
    }

# Insights endpoint
@app.get("/api/insights", response_model=InsightsResponse)
async def get_insights(category: Optional[str] = None, days_back: int = 7):
    """Get market sentiment insights and forecasts."""
    try:
        # Get sentiment trends
        sentiment_agent = agents.get('sentiment_analysis')
        if sentiment_agent:
            sentiment_trends = sentiment_agent.get_sentiment_trends(category, days_back)
            category_insights = sentiment_agent.get_category_insights()
        else:
            sentiment_trends = {"error": "Sentiment agent not available"}
            category_insights = {"error": "Sentiment agent not available"}
        
        # Get forecasts
        forecasting_agent = agents.get('forecasting')
        if forecasting_agent:
            if category:
                forecast_result = forecasting_agent.generate_single_category_forecast(category, days_back, 7)
                forecasts = {category: forecast_result}
            else:
                forecast_result = forecasting_agent.generate_category_forecasts(days_back, 7)
                forecasts = forecast_result.get('forecasts', {})
        else:
            forecasts = {"error": "Forecasting agent not available"}
        
        return InsightsResponse(
            success=True,
            timestamp=datetime.now().isoformat(),
            category_insights=category_insights,
            sentiment_trends=sentiment_trends,
            forecasts=forecasts
        )
        
    except Exception as e:
        return InsightsResponse(
            success=False,
            timestamp=datetime.now().isoformat(),
            category_insights={},
            sentiment_trends={},
            forecasts={},
            error=str(e)
        )

# Chat endpoint
@app.post("/api/chat", response_model=ChatResponse)
async def chat_with_ai(request: ChatRequest):
    """Chat with the research AI assistant."""
    try:
        conversational_agent = agents.get('conversational')
        if not conversational_agent:
            return ChatResponse(
                success=False,
                session_id=request.session_id or "unknown",
                response="Research AI is currently unavailable. Please try again later.",
                timestamp=datetime.now().isoformat(),
                error="Conversational agent not available"
            )
        
        # Process chat message
        chat_result = conversational_agent.chat(request.message, request.session_id)
        
        return ChatResponse(
            success=chat_result['success'],
            session_id=chat_result['session_id'],
            response=chat_result['response'],
            timestamp=chat_result['timestamp'],
            error=chat_result.get('error')
        )
        
    except Exception as e:
        return ChatResponse(
            success=False,
            session_id=request.session_id or "unknown",
            response="I apologize, but I encountered an error processing your request.",
            timestamp=datetime.now().isoformat(),
            error=str(e)
        )

# Daily digest endpoint
@app.get("/api/daily-digest", response_model=DigestResponse)
async def get_daily_digest(date: Optional[str] = None, days_back: int = 7):
    """Get daily digest summaries."""
    try:
        summarization_agent = agents.get('summarization')
        if not summarization_agent:
            return DigestResponse(
                success=False,
                date=date or datetime.now().date().isoformat(),
                digest=None,
                error="Summarization agent not available"
            )
        
        # If specific date requested
        if date:
            try:
                target_date = datetime.fromisoformat(date)
                digest_result = summarization_agent.get_digest_by_date(target_date)
                
                return DigestResponse(
                    success=digest_result['success'],
                    date=date,
                    digest=digest_result.get('digest'),
                    error=digest_result.get('message') if not digest_result['success'] else None
                )
            except ValueError:
                return DigestResponse(
                    success=False,
                    date=date,
                    digest=None,
                    error="Invalid date format. Use YYYY-MM-DD format."
                )
        
        # Get recent digests
        else:
            recent_digests = summarization_agent.get_recent_digests(days_back)
            
            return DigestResponse(
                success=recent_digests['success'],
                date=datetime.now().date().isoformat(),
                digest=None,
                recent_digests=recent_digests.get('digests'),
                error=recent_digests.get('error')
            )
        
    except Exception as e:
        return DigestResponse(
            success=False,
            date=date or datetime.now().date().isoformat(),
            digest=None,
            error=str(e)
        )

# Chat history endpoint
@app.get("/api/chat-history/{session_id}")
async def get_chat_history(session_id: str, limit: int = 20):
    """Get chat history for a session."""
    try:
        conversational_agent = agents.get('conversational')
        if not conversational_agent:
            raise HTTPException(status_code=503, detail="Conversational agent not available")
        
        history = conversational_agent.get_chat_history(session_id, limit)
        return history
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Manual data collection endpoint (for development/testing)
@app.post("/api/collect-data")
async def trigger_data_collection(categories: Optional[List[str]] = None):
    """Manually trigger data collection."""
    try:
        data_agent = agents.get('data_collection')
        if not data_agent:
            raise HTTPException(status_code=503, detail="Data collection agent not available")
        
        # Collect data
        if categories:
            collected_data = {}
            for category in categories:
                collected_data[category] = data_agent.collect_data_for_category(category)
        else:
            collected_data = data_agent.collect_data_for_categories()
        
        # Save to database
        data_agent.save_to_database(collected_data)
        
        return {
            "success": True,
            "message": "Data collection completed",
            "categories_processed": list(collected_data.keys()),
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Manual sentiment analysis endpoint
@app.post("/api/analyze-sentiment")
async def trigger_sentiment_analysis(hours_back: int = 24):
    """Manually trigger sentiment analysis."""
    try:
        sentiment_agent = agents.get('sentiment_analysis')
        if not sentiment_agent:
            raise HTTPException(status_code=503, detail="Sentiment analysis agent not available")
        
        # Analyze recent posts
        analysis_result = sentiment_agent.analyze_recent_posts(hours_back)
        
        return {
            "success": True,
            "analysis_result": analysis_result,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Manual forecast generation endpoint
@app.post("/api/generate-forecasts")
async def trigger_forecast_generation(category: Optional[str] = None):
    """Manually trigger forecast generation."""
    try:
        forecasting_agent = agents.get('forecasting')
        if not forecasting_agent:
            raise HTTPException(status_code=503, detail="Forecasting agent not available")
        
        if category:
            forecast_result = forecasting_agent.generate_single_category_forecast(category)
        else:
            forecast_result = forecasting_agent.generate_category_forecasts()
        
        return {
            "success": True,
            "forecast_result": forecast_result,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Manual digest generation endpoint
@app.post("/api/generate-digest")
async def trigger_digest_generation(date: Optional[str] = None):
    """Manually trigger daily digest generation."""
    try:
        summarization_agent = agents.get('summarization')
        if not summarization_agent:
            raise HTTPException(status_code=503, detail="Summarization agent not available")
        
        if date:
            target_date = datetime.fromisoformat(date)
        else:
            target_date = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        
        digest_result = summarization_agent.generate_daily_digest(target_date)
        
        return {
            "success": True,
            "digest_result": digest_result,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Synthetic data generation endpoints
class SyntheticDataRequest(BaseModel):
    count: int = 100
    platform: Optional[str] = None
    sentiment: Optional[str] = None
    market_segment: Optional[str] = None
    realistic_distribution: bool = True


@app.post("/api/synthetic/generate")
async def generate_synthetic_data(request: SyntheticDataRequest, background_tasks: BackgroundTasks):
    """Generate synthetic social media data and store in database."""
    try:
        # Import synthetic data generator
        from synthetic_data_generator import SyntheticDataGenerator
        from database.models import Post
        
        generator = SyntheticDataGenerator()
        db = next(get_db())
        
        # Generate synthetic data based on request
        if request.realistic_distribution:
            synthetic_posts = generator.generate_realistic_dataset(request.count)
        else:
            kwargs = {}
            if request.platform:
                kwargs['platform'] = request.platform
            if request.sentiment:
                kwargs['sentiment'] = request.sentiment
            if request.market_segment:
                kwargs['market_segment'] = request.market_segment
            
            synthetic_posts = generator.generate_batch(request.count, **kwargs)
        
        # Store in database
        stored_count = 0
        for post_data in synthetic_posts:
            try:
                # Convert datetime strings to datetime objects
                if isinstance(post_data.get('timestamp'), str):
                    post_data['timestamp'] = datetime.fromisoformat(post_data['timestamp'])
                if isinstance(post_data.get('published_at'), str):
                    post_data['published_at'] = datetime.fromisoformat(post_data['published_at'])
                
                # Create and store post
                db_post = Post(**post_data)
                db.add(db_post)
                db.commit()
                stored_count += 1
                
            except Exception as post_error:
                db.rollback()
                print(f"Error storing post: {post_error}")
                continue
        
        db.close()
        
        return {
            "success": True,
            "generated_count": len(synthetic_posts),
            "stored_count": stored_count,
            "timestamp": datetime.now().isoformat(),
            "message": f"Generated and stored {stored_count} synthetic posts"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/synthetic/stats")
async def get_synthetic_data_stats():
    """Get statistics about synthetic data in the database."""
    try:
        from database.models import Post
        from sqlalchemy import func
        
        db = next(get_db())
        
        # Total posts
        total_posts = db.query(Post).count()
        
        # Platform distribution
        platform_stats = db.query(
            Post.platform, 
            func.count(Post.id).label('count')
        ).group_by(Post.platform).all()
        
        # Sentiment distribution
        sentiment_stats = db.query(
            Post.sentiment_polarity,
            func.count(Post.id).label('count')
        ).group_by(Post.sentiment_polarity).all()
        
        # Market segment distribution
        segment_stats = db.query(
            Post.market_segment,
            func.count(Post.id).label('count')
        ).group_by(Post.market_segment).all()
        
        db.close()
        
        return {
            "success": True,
            "total_posts": total_posts,
            "platform_distribution": {platform: count for platform, count in platform_stats},
            "sentiment_distribution": {sentiment: count for sentiment, count in sentiment_stats},
            "market_segment_distribution": {segment: count for segment, count in segment_stats if segment},
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/synthetic/clear")
async def clear_synthetic_data():
    """Clear all synthetic data from the database."""
    try:
        from database.models import Post
        
        db = next(get_db())
        deleted_count = db.query(Post).count()
        db.query(Post).delete()
        db.commit()
        db.close()
        
        return {
            "success": True,
            "deleted_count": deleted_count,
            "timestamp": datetime.now().isoformat(),
            "message": f"Cleared {deleted_count} posts from database"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Background task functions
def run_data_collection():
    """Background task to collect data."""
    try:
        data_agent = agents.get('data_collection')
        if data_agent:
            print("Running scheduled data collection...")
            collected_data = data_agent.collect_data_for_categories()
            data_agent.save_to_database(collected_data)
            print(f"Data collection completed: {len(collected_data)} categories processed")
    except Exception as e:
        print(f"Error in scheduled data collection: {e}")

def run_sentiment_analysis():
    """Background task to analyze sentiment."""
    try:
        sentiment_agent = agents.get('sentiment_analysis')
        if sentiment_agent:
            print("Running scheduled sentiment analysis...")
            result = sentiment_agent.analyze_recent_posts(6)  # Analyze last 6 hours
            print(f"Sentiment analysis completed: {result.get('analyzed_count', 0)} posts analyzed")
    except Exception as e:
        print(f"Error in scheduled sentiment analysis: {e}")

def run_forecast_generation():
    """Background task to generate forecasts."""
    try:
        forecasting_agent = agents.get('forecasting')
        if forecasting_agent:
            print("Running scheduled forecast generation...")
            result = forecasting_agent.generate_category_forecasts()
            print(f"Forecast generation completed: {len(result.get('forecasts', {}))} categories forecasted")
    except Exception as e:
        print(f"Error in scheduled forecast generation: {e}")

def run_digest_generation():
    """Background task to generate daily digest."""
    try:
        summarization_agent = agents.get('summarization')
        if summarization_agent:
            print("Running scheduled digest generation...")
            result = summarization_agent.generate_daily_digest()
            print(f"Digest generation completed: {result.get('success', False)}")
    except Exception as e:
        print(f"Error in scheduled digest generation: {e}")

def schedule_background_tasks():
    """Schedule background tasks."""
    # Data collection every 30 minutes
    schedule.every(30).minutes.do(run_data_collection)
    
    # Sentiment analysis every hour
    schedule.every().hour.do(run_sentiment_analysis)
    
    # Forecast generation twice daily
    schedule.every().day.at("06:00").do(run_forecast_generation)
    schedule.every().day.at("18:00").do(run_forecast_generation)
    
    # Daily digest generation at 9 AM
    schedule.every().day.at("09:00").do(run_digest_generation)
    
    print("Background tasks scheduled")

# Background task runner (if needed)
async def background_task_runner():
    """Run background tasks."""
    while True:
        schedule.run_pending()
        await asyncio.sleep(60)  # Check every minute

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app", 
        host=config.HOST, 
        port=config.PORT, 
        reload=config.DEBUG
    )