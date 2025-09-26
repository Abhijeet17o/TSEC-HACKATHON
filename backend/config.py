"""Configuration settings for SentimentScope application."""

import os
from typing import Dict, Any
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class Config:
    """Application configuration."""
    
    # Database
    DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./sentimentscope.db")
    
    # API Keys
    TWITTER_BEARER_TOKEN = os.getenv("TWITTER_BEARER_TOKEN")
    REDDIT_CLIENT_ID = os.getenv("REDDIT_CLIENT_ID")
    REDDIT_CLIENT_SECRET = os.getenv("REDDIT_CLIENT_SECRET")
    REDDIT_USER_AGENT = os.getenv("REDDIT_USER_AGENT", "SentimentScope/1.0")
    NEWS_API_KEY = os.getenv("NEWS_API_KEY")
    HUGGINGFACE_API_TOKEN = os.getenv("HUGGINGFACE_API_TOKEN")
    
    # Application Settings
    DEBUG = os.getenv("DEBUG", "False").lower() == "true"
    HOST = os.getenv("HOST", "0.0.0.0")
    PORT = int(os.getenv("PORT", 8000))
    
    # Data Collection Settings
    DATA_FETCH_INTERVAL = 300  # 5 minutes
    MAX_POSTS_PER_SOURCE = 100
    
    # Sentiment Analysis Models
    SENTIMENT_MODELS = {
        "general": "cardiffnlp/twitter-roberta-base-sentiment-latest",
        "financial": "ProsusAI/finbert",
        "crypto": "ElKulako/cryptobert"
    }
    
    # Summarization Model
    SUMMARIZATION_MODEL = "facebook/bart-large-cnn"
    
    # Conversational Model
    CONVERSATIONAL_MODEL = "microsoft/DialoGPT-medium"
    
    # Categories for analysis
    CATEGORIES = [
        "technology",
        "finance", 
        "crypto",
        "politics",
        "healthcare",
        "entertainment",
        "sports"
    ]
    
    # Keywords for each category
    CATEGORY_KEYWORDS = {
        "technology": ["AI", "tech", "software", "startup", "innovation"],
        "finance": ["stock", "market", "investment", "economy", "trading"],
        "crypto": ["bitcoin", "crypto", "blockchain", "NFT", "ethereum"],
        "politics": ["election", "government", "policy", "politics"],
        "healthcare": ["health", "medical", "vaccine", "disease"],
        "entertainment": ["movie", "music", "celebrity", "entertainment"],
        "sports": ["sports", "football", "basketball", "olympic"]
    }


config = Config()