"""
Minimal SentimentScope Backend - Test Version
Simple FastAPI server to test basic functionality.
"""

import sys
import os
from pathlib import Path

# Add the parent directory to Python path
parent_dir = Path(__file__).parent.parent
sys.path.insert(0, str(parent_dir))
sys.path.insert(0, str(parent_dir / "Lib" / "site-packages"))

try:
    from fastapi import FastAPI, HTTPException
    from fastapi.middleware.cors import CORSMiddleware
    from pydantic import BaseModel
    from typing import List, Dict, Any
    from datetime import datetime
    import uvicorn
    
    print("✅ All FastAPI imports successful!")
    
    # Create FastAPI app
    app = FastAPI(
        title="SentimentScope API",
        description="Market sentiment forecasting platform",
        version="1.0.0",
        docs_url="/docs",
        redoc_url="/redoc"
    )

    # Add CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Pydantic models
    class ChatMessage(BaseModel):
        message: str
        context: str = "market sentiment"

    class InsightRequest(BaseModel):
        timeframe: str = "7d"
        category: str = "all"

    # Test endpoints
    @app.get("/")
    async def root():
        return {
            "message": "🚀 SentimentScope API is running!",
            "version": "1.0.0",
            "status": "active",
            "timestamp": datetime.now().isoformat()
        }

    @app.get("/health")
    async def health_check():
        return {
            "status": "healthy",
            "platform": "SentimentScope",
            "components": {
                "api": "✅ Active",
                "database": "⚠️ Testing Mode", 
                "agents": "⚠️ Simplified Version"
            }
        }

    @app.get("/api/insights")
    async def get_insights(timeframe: str = "7d", category: str = "all"):
        """Mock insights data for testing."""
        return {
            "timeframe": timeframe,
            "category": category,
            "sentiment_score": 0.65,
            "trend": "positive",
            "confidence": 0.78,
            "data_points": 1250,
            "key_topics": [
                {"topic": "market_growth", "sentiment": 0.72, "mentions": 450},
                {"topic": "tech_innovation", "sentiment": 0.68, "mentions": 320},
                {"topic": "economic_outlook", "sentiment": 0.61, "mentions": 280}
            ],
            "forecast": {
                "next_24h": 0.67,
                "next_7d": 0.63,
                "confidence_interval": [0.55, 0.75]
            },
            "timestamp": datetime.now().isoformat()
        }

    @app.post("/api/chat")
    async def chat_with_ai(message: ChatMessage):
        """Mock chat response for testing."""
        return {
            "response": f"Based on current market sentiment analysis, regarding '{message.message}': The sentiment appears positive with moderate confidence. This is a test response from the simplified backend.",
            "sentiment_context": message.context,
            "confidence": 0.73,
            "sources_analyzed": 150,
            "timestamp": datetime.now().isoformat()
        }

    @app.get("/api/digest")
    async def get_daily_digest():
        """Mock daily digest for testing."""
        return {
            "date": datetime.now().strftime("%Y-%m-%d"),
            "summary": "Market sentiment shows positive trends across technology and healthcare sectors.",
            "key_findings": [
                "Technology sector sentiment increased by 12% over the past week",
                "Healthcare stocks show stable positive sentiment",
                "Energy sector sentiment remains volatile"
            ],
            "sentiment_distribution": {
                "positive": 0.45,
                "neutral": 0.35,
                "negative": 0.20
            },
            "top_trending_topics": [
                "AI advancement",
                "Healthcare innovation", 
                "Market volatility"
            ],
            "recommendation": "Generally positive market sentiment suggests continued stability",
            "timestamp": datetime.now().isoformat()
        }

    if __name__ == "__main__":
        print("🌐 Starting SentimentScope Backend...")
        print("📚 API Documentation: http://localhost:8000/docs")
        print("🛑 Press Ctrl+C to stop")
        print("-" * 50)
        
        uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)

except ImportError as e:
    print(f"❌ Import error: {e}")
    print("Please install missing dependencies:")
    print("python -m pip install fastapi uvicorn")
except Exception as e:
    print(f"❌ Unexpected error: {e}")
    print("\n🔍 Debugging info:")
    print(f"   Current directory: {os.getcwd()}")
    print(f"   Python executable: {sys.executable}")
    print(f"   Python version: {sys.version}")