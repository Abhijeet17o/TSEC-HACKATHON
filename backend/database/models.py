"""Database models for SentimentScope application with comprehensive social media features."""

import os
from sqlalchemy import Column, Integer, String, Float, DateTime, Text, Boolean, ForeignKey, JSON, BigInteger
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from datetime import datetime

Base = declarative_base()


class Post(Base):
    """Comprehensive model for storing social media posts with full feature set."""
    
    __tablename__ = "posts"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Common Meta-Attributes
    post_id = Column(String(255), unique=True, nullable=False, index=True)
    platform = Column(String(50), index=True)  # Twitter, YouTube, Instagram, Ads
    timestamp = Column(DateTime, default=func.now())
    user_id = Column(String(255), index=True)
    user_type = Column(String(50))  # Regular, Verified, Influencer, Brand
    location = Column(String(255))  # Country/State/City
    language = Column(String(10), default="English")
    
    # Content Features
    content = Column(Text, nullable=False)  # Main post content
    title = Column(String(500))  # For backward compatibility
    media_type = Column(String(50))  # Text, Image, Video, Live
    hashtags = Column(JSON)  # List of hashtags
    mentions = Column(JSON)  # List of @mentions
    urls = Column(JSON)  # List of URLs/links
    
    # Engagement Metrics
    likes_count = Column(BigInteger, default=0)
    retweets_count = Column(BigInteger, default=0)
    comments_count = Column(BigInteger, default=0)
    views_count = Column(BigInteger, default=0)
    click_through_rate = Column(Float, default=0.0)  # For ads
    impressions = Column(BigInteger, default=0)
    
    # Sentiment & Emotion Scores (Pre-calculated)
    sentiment_polarity = Column(String(20))  # Positive, Negative, Neutral
    sentiment_score = Column(Float)  # Range -1 to +1
    emotion_tags = Column(JSON)  # List of emotions: Fear, Joy, Anger, etc.
    confidence_score = Column(Float)  # Confidence level of sentiment detection
    
    # Topic & Category Features
    product_mentioned = Column(String(255))
    topic_tags = Column(JSON)  # List of topic categories
    campaign_id = Column(String(255))
    market_segment = Column(String(100))  # Retail, Finance, Consumer Goods
    
    # Ad-Specific Data
    ad_spend = Column(Float)  # Null for non-ads
    target_audience = Column(String(500))
    ad_format = Column(String(100))  # Banner, Video, Sponsored Post
    conversions = Column(Integer, default=0)
    
    # Temporal Features
    day_of_week = Column(String(20))
    time_of_day = Column(String(20))  # Morning, Afternoon, Evening, Night
    event_indicator = Column(Boolean, default=False)
    
    # Legacy fields for backward compatibility
    source = Column(String(50))  # Maps to platform
    source_id = Column(String(255))  # Maps to post_id
    author = Column(String(255))  # Maps to user_id
    url = Column(String(1000))  # Single URL from urls array
    category = Column(String(100))  # Maps to market_segment
    published_at = Column(DateTime)  # Maps to timestamp
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    sentiments = relationship("Sentiment", back_populates="post")


class Sentiment(Base):
    """Model for storing sentiment analysis results."""
    
    __tablename__ = "sentiments"
    
    id = Column(Integer, primary_key=True, index=True)
    post_id = Column(Integer, ForeignKey("posts.id"), nullable=False)
    model_name = Column(String(100), nullable=False)
    sentiment_label = Column(String(50), nullable=False)  # positive, negative, neutral
    confidence_score = Column(Float, nullable=False)
    raw_scores = Column(Text)  # JSON string of all model outputs
    created_at = Column(DateTime, default=func.now())
    
    # Relationships
    post = relationship("Post", back_populates="sentiments")


class SentimentAggregation(Base):
    """Model for storing aggregated sentiment data by category and time."""
    
    __tablename__ = "sentiment_aggregations"
    
    id = Column(Integer, primary_key=True, index=True)
    category = Column(String(100), nullable=False)
    date = Column(DateTime, nullable=False)
    positive_score = Column(Float, default=0.0)
    negative_score = Column(Float, default=0.0)
    neutral_score = Column(Float, default=0.0)
    post_count = Column(Integer, default=0)
    avg_confidence = Column(Float, default=0.0)
    created_at = Column(DateTime, default=func.now())


class Forecast(Base):
    """Model for storing sentiment forecasts."""
    
    __tablename__ = "forecasts"
    
    id = Column(Integer, primary_key=True, index=True)
    category = Column(String(100), nullable=False)
    forecast_date = Column(DateTime, nullable=False)
    predicted_sentiment = Column(Float, nullable=False)
    confidence_interval_lower = Column(Float)
    confidence_interval_upper = Column(Float)
    model_params = Column(Text)  # JSON string of Prophet parameters
    created_at = Column(DateTime, default=func.now())


class DailyDigest(Base):
    """Model for storing daily digest summaries."""
    
    __tablename__ = "daily_digests"
    
    id = Column(Integer, primary_key=True, index=True)
    category = Column(String(100), nullable=False)
    date = Column(DateTime, nullable=False)
    summary = Column(Text, nullable=False)
    top_posts_ids = Column(Text)  # JSON array of post IDs used for summary
    sentiment_trend = Column(String(50))  # overall trend for the day
    created_at = Column(DateTime, default=func.now())


class ChatSession(Base):
    """Model for storing chat sessions and conversation history."""
    
    __tablename__ = "chat_sessions"
    
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String(100), unique=True, nullable=False)
    created_at = Column(DateTime, default=func.now())
    last_activity = Column(DateTime, default=func.now())
    
    # Relationships
    messages = relationship("ChatMessage", back_populates="session")


class ChatMessage(Base):
    """Model for storing individual chat messages."""
    
    __tablename__ = "chat_messages"
    
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String(100), ForeignKey("chat_sessions.session_id"), nullable=False)
    message_type = Column(String(20), nullable=False)  # user, assistant
    content = Column(Text, nullable=False)
    context_data = Column(Text)  # JSON string of context used for response
    created_at = Column(DateTime, default=func.now())
    
    # Relationships
    session = relationship("ChatSession", back_populates="messages")