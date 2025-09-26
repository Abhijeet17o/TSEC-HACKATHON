"""Enhanced data collection tools for social media, news APIs, and synthetic data generation."""

import requests
import tweepy
import praw
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
import json
import re
import sys
import os
from langchain.tools import BaseTool
from langchain.schema import Document
from pydantic import BaseModel, Field
from config import config

# Add path for synthetic data generator
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
try:
    from synthetic_data_generator import SyntheticDataGenerator
except ImportError:
    # Fallback if import fails
    SyntheticDataGenerator = None


class TwitterDataInput(BaseModel):
    """Input schema for Twitter data collection."""
    query: str = Field(description="Search query for Twitter")
    count: int = Field(default=50, description="Number of tweets to fetch")
    category: Optional[str] = Field(default=None, description="Category to assign to tweets")


class TwitterDataTool(BaseTool):
    """Tool for collecting data from Twitter API."""
    
    name = "twitter_data_collector"
    description = "Collect tweets based on search query and category"
    args_schema = TwitterDataInput
    
    def __init__(self):
        super().__init__()
        if config.TWITTER_BEARER_TOKEN:
            self.client = tweepy.Client(bearer_token=config.TWITTER_BEARER_TOKEN)
        else:
            self.client = None
    
    def _run(self, query: str, count: int = 50, category: Optional[str] = None) -> List[Dict[str, Any]]:
        """Fetch tweets from Twitter API."""
        if not self.client:
            # Return mock data if no API key
            return self._get_mock_twitter_data(query, count, category)
        
        try:
            tweets = self.client.search_recent_tweets(
                query=query,
                max_results=min(count, 100),
                tweet_fields=['created_at', 'author_id', 'public_metrics', 'context_annotations']
            )
            
            results = []
            if tweets.data:
                for tweet in tweets.data:
                    results.append({
                        'source': 'twitter',
                        'source_id': str(tweet.id),
                        'title': None,
                        'content': tweet.text,
                        'author': str(tweet.author_id),
                        'url': f"https://twitter.com/i/status/{tweet.id}",
                        'category': category or self._detect_category(tweet.text),
                        'published_at': tweet.created_at,
                        'metadata': {
                            'retweet_count': tweet.public_metrics.get('retweet_count', 0),
                            'like_count': tweet.public_metrics.get('like_count', 0),
                            'reply_count': tweet.public_metrics.get('reply_count', 0)
                        }
                    })
            
            return results
            
        except Exception as e:
            print(f"Error fetching Twitter data: {e}")
            return self._get_mock_twitter_data(query, count, category)
    
    def _get_mock_twitter_data(self, query: str, count: int, category: Optional[str]) -> List[Dict[str, Any]]:
        """Generate mock Twitter data for development."""
        mock_tweets = [
            f"Breaking: Major development in {query} industry today! #trending",
            f"Interesting analysis on {query} market trends. What do you think?",
            f"Just saw the latest news about {query}. This could change everything!",
            f"Market sentiment around {query} seems to be shifting positively",
            f"Concerned about the recent {query} developments. Need more transparency.",
        ]
        
        results = []
        for i in range(min(count, len(mock_tweets))):
            results.append({
                'source': 'twitter',
                'source_id': f"mock_tweet_{i}_{datetime.now().timestamp()}",
                'title': None,
                'content': mock_tweets[i % len(mock_tweets)],
                'author': f"user_{i}",
                'url': f"https://twitter.com/mock/status/{i}",
                'category': category or self._detect_category(mock_tweets[i % len(mock_tweets)]),
                'published_at': datetime.now() - timedelta(hours=i),
                'metadata': {'retweet_count': i*10, 'like_count': i*25, 'reply_count': i*5}
            })
        
        return results
    
    def _detect_category(self, text: str) -> str:
        """Detect category based on text content."""
        text_lower = text.lower()
        for category, keywords in config.CATEGORY_KEYWORDS.items():
            if any(keyword.lower() in text_lower for keyword in keywords):
                return category
        return "general"


class RedditDataInput(BaseModel):
    """Input schema for Reddit data collection."""
    subreddit: str = Field(description="Subreddit name to fetch from")
    limit: int = Field(default=50, description="Number of posts to fetch")
    category: Optional[str] = Field(default=None, description="Category to assign to posts")


class RedditDataTool(BaseTool):
    """Tool for collecting data from Reddit API."""
    
    name = "reddit_data_collector"
    description = "Collect posts from Reddit subreddits"
    args_schema = RedditDataInput
    
    def __init__(self):
        super().__init__()
        if config.REDDIT_CLIENT_ID and config.REDDIT_CLIENT_SECRET:
            self.reddit = praw.Reddit(
                client_id=config.REDDIT_CLIENT_ID,
                client_secret=config.REDDIT_CLIENT_SECRET,
                user_agent=config.REDDIT_USER_AGENT
            )
        else:
            self.reddit = None
    
    def _run(self, subreddit: str, limit: int = 50, category: Optional[str] = None) -> List[Dict[str, Any]]:
        """Fetch posts from Reddit."""
        if not self.reddit:
            return self._get_mock_reddit_data(subreddit, limit, category)
        
        try:
            subreddit_obj = self.reddit.subreddit(subreddit)
            posts = subreddit_obj.hot(limit=limit)
            
            results = []
            for post in posts:
                results.append({
                    'source': 'reddit',
                    'source_id': post.id,
                    'title': post.title,
                    'content': post.selftext or post.title,
                    'author': str(post.author) if post.author else 'unknown',
                    'url': post.url,
                    'category': category or subreddit,
                    'published_at': datetime.fromtimestamp(post.created_utc),
                    'metadata': {
                        'score': post.score,
                        'upvote_ratio': post.upvote_ratio,
                        'num_comments': post.num_comments
                    }
                })
            
            return results
            
        except Exception as e:
            print(f"Error fetching Reddit data: {e}")
            return self._get_mock_reddit_data(subreddit, limit, category)
    
    def _get_mock_reddit_data(self, subreddit: str, limit: int, category: Optional[str]) -> List[Dict[str, Any]]:
        """Generate mock Reddit data."""
        mock_posts = [
            f"Discussion: What's the future of {subreddit}?",
            f"Analysis: Recent trends in {subreddit} community",
            f"Breaking: Major announcement affects {subreddit} users",
            f"Opinion: Why {subreddit} matters more than ever",
            f"Question: How will {subreddit} evolve next year?",
        ]
        
        results = []
        for i in range(min(limit, len(mock_posts) * 10)):
            post_idx = i % len(mock_posts)
            results.append({
                'source': 'reddit',
                'source_id': f"mock_reddit_{i}_{datetime.now().timestamp()}",
                'title': mock_posts[post_idx],
                'content': f"This is a detailed discussion about {mock_posts[post_idx].lower()}. Here's what the community thinks...",
                'author': f"redditor_{i}",
                'url': f"https://reddit.com/r/{subreddit}/comments/mock{i}",
                'category': category or subreddit,
                'published_at': datetime.now() - timedelta(hours=i),
                'metadata': {'score': i*5, 'upvote_ratio': 0.85, 'num_comments': i*3}
            })
        
        return results


class NewsDataInput(BaseModel):
    """Input schema for News API data collection."""
    query: str = Field(description="Search query for news")
    sources: Optional[str] = Field(default=None, description="Comma-separated news sources")
    category: Optional[str] = Field(default=None, description="Category to assign to articles")
    page_size: int = Field(default=50, description="Number of articles to fetch")


class NewsDataTool(BaseTool):
    """Tool for collecting news data from News API."""
    
    name = "news_data_collector"
    description = "Collect news articles from various sources"
    args_schema = NewsDataInput
    
    def __init__(self):
        super().__init__()
        self.api_key = config.NEWS_API_KEY
        self.base_url = "https://newsapi.org/v2"
    
    def _run(self, query: str, sources: Optional[str] = None, category: Optional[str] = None, page_size: int = 50) -> List[Dict[str, Any]]:
        """Fetch news articles."""
        if not self.api_key:
            return self._get_mock_news_data(query, page_size, category)
        
        try:
            params = {
                'q': query,
                'apiKey': self.api_key,
                'pageSize': min(page_size, 100),
                'sortBy': 'publishedAt',
                'language': 'en'
            }
            
            if sources:
                params['sources'] = sources
            
            response = requests.get(f"{self.base_url}/everything", params=params)
            response.raise_for_status()
            
            data = response.json()
            results = []
            
            for article in data.get('articles', []):
                if article['title'] and article['description']:
                    results.append({
                        'source': 'news',
                        'source_id': f"news_{hash(article['url'])}",
                        'title': article['title'],
                        'content': article['description'] + ' ' + (article.get('content', '') or ''),
                        'author': article.get('author', 'Unknown'),
                        'url': article['url'],
                        'category': category or self._detect_category(article['title'] + ' ' + article['description']),
                        'published_at': datetime.fromisoformat(article['publishedAt'].replace('Z', '+00:00')),
                        'metadata': {
                            'source_name': article['source']['name']
                        }
                    })
            
            return results
            
        except Exception as e:
            print(f"Error fetching news data: {e}")
            return self._get_mock_news_data(query, page_size, category)
    
    def _get_mock_news_data(self, query: str, page_size: int, category: Optional[str]) -> List[Dict[str, Any]]:
        """Generate mock news data."""
        mock_articles = [
            {
                'title': f"Major breakthrough in {query} technology announced",
                'content': f"Scientists have made significant progress in {query} research, potentially revolutionizing the industry."
            },
            {
                'title': f"Market analysis: {query} sector shows strong growth",
                'content': f"Financial experts predict continued expansion in the {query} market over the next quarter."
            },
            {
                'title': f"New regulations proposed for {query} industry",
                'content': f"Government officials are considering new policies that could impact {query} operations."
            },
            {
                'title': f"Consumer sentiment towards {query} remains positive",
                'content': f"Recent surveys show that public opinion on {query} continues to be favorable."
            },
        ]
        
        results = []
        for i in range(min(page_size, len(mock_articles) * 10)):
            article_idx = i % len(mock_articles)
            article = mock_articles[article_idx]
            results.append({
                'source': 'news',
                'source_id': f"mock_news_{i}_{datetime.now().timestamp()}",
                'title': article['title'],
                'content': article['content'],
                'author': f"Reporter {i+1}",
                'url': f"https://example-news.com/article/{i}",
                'category': category or self._detect_category(article['title']),
                'published_at': datetime.now() - timedelta(hours=i),
                'metadata': {'source_name': f"News Source {i+1}"}
            })
        
        return results
    
    def _detect_category(self, text: str) -> str:
        """Detect category based on text content."""
        text_lower = text.lower()
        for category, keywords in config.CATEGORY_KEYWORDS.items():
            if any(keyword.lower() in text_lower for keyword in keywords):
                return category
        return "general"


class DataPreprocessingInput(BaseModel):
    """Input schema for data preprocessing."""
    raw_data: List[Dict[str, Any]] = Field(description="Raw data to preprocess")


class DataPreprocessingTool(BaseTool):
    """Tool for cleaning and preprocessing collected data."""
    
    name = "data_preprocessor"
    description = "Clean and preprocess raw social media and news data"
    args_schema = DataPreprocessingInput
    
    def _run(self, raw_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Clean and preprocess raw data."""
        processed_data = []
        
        for item in raw_data:
            try:
                # Clean text content
                content = self._clean_text(item.get('content', ''))
                title = self._clean_text(item.get('title', '')) if item.get('title') else None
                
                # Skip items with insufficient content
                if len(content.strip()) < 10:
                    continue
                
                # Standardize the data structure
                processed_item = {
                    'source': item['source'],
                    'source_id': item['source_id'],
                    'title': title,
                    'content': content,
                    'author': item.get('author', 'Unknown'),
                    'url': item.get('url', ''),
                    'category': item.get('category', 'general'),
                    'published_at': item['published_at'],
                    'metadata': item.get('metadata', {})
                }
                
                processed_data.append(processed_item)
                
            except Exception as e:
                print(f"Error processing item: {e}")
                continue
        
        return processed_data
    
    def _clean_text(self, text: str) -> str:
        """Clean text content."""
        if not text:
            return ""
        
        # Remove URLs
        text = re.sub(r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+', '', text)
        
        # Remove mentions and hashtags (but keep the text)
        text = re.sub(r'@\w+', '', text)
        text = re.sub(r'#(\w+)', r'\1', text)
        
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Remove special characters but keep basic punctuation
        text = re.sub(r'[^\w\s.,!?-]', '', text)
        
        return text.strip()


class SyntheticDataInput(BaseModel):
    """Input schema for synthetic data generation."""
    count: int = Field(default=100, description="Number of synthetic posts to generate")
    platform: Optional[str] = Field(default=None, description="Specific platform (Twitter, Instagram, etc.)")
    sentiment: Optional[str] = Field(default=None, description="Specific sentiment (Positive, Negative, Neutral)")
    market_segment: Optional[str] = Field(default=None, description="Market segment (Technology, Fashion, etc.)")
    realistic_distribution: bool = Field(default=True, description="Use realistic platform/sentiment distribution")


class SyntheticDataTool(BaseTool):
    """Tool for generating comprehensive synthetic social media data."""
    
    name = "synthetic_data_generator"
    description = "Generate realistic synthetic social media posts with engagement metrics, sentiment scores, and comprehensive platform features"
    args_schema = SyntheticDataInput
    
    def __init__(self):
        super().__init__()
        if SyntheticDataGenerator:
            self.generator = SyntheticDataGenerator()
        else:
            self.generator = None
    
    def _run(self, count: int = 100, platform: Optional[str] = None, 
             sentiment: Optional[str] = None, market_segment: Optional[str] = None,
             realistic_distribution: bool = True) -> List[Dict[str, Any]]:
        """Generate synthetic social media posts."""
        
        if not self.generator:
            return self._get_fallback_data(count)
        
        try:
            if realistic_distribution:
                # Generate realistic dataset with balanced distribution
                synthetic_posts = self.generator.generate_realistic_dataset(count)
            else:
                # Generate with specific parameters
                kwargs = {}
                if platform:
                    kwargs['platform'] = platform
                if sentiment:
                    kwargs['sentiment'] = sentiment  
                if market_segment:
                    kwargs['market_segment'] = market_segment
                
                synthetic_posts = self.generator.generate_batch(count, **kwargs)
            
            # Convert to the format expected by the database
            processed_posts = []
            for post in synthetic_posts:
                # Ensure datetime objects are properly handled
                if isinstance(post.get('timestamp'), str):
                    try:
                        post['timestamp'] = datetime.fromisoformat(post['timestamp'])
                    except ValueError:
                        post['timestamp'] = datetime.now()
                
                if isinstance(post.get('published_at'), str):
                    try:
                        post['published_at'] = datetime.fromisoformat(post['published_at'])
                    except ValueError:
                        post['published_at'] = post.get('timestamp', datetime.now())
                
                # Ensure required fields are present
                post.setdefault('source', post.get('platform', 'synthetic').lower())
                post.setdefault('source_id', post.get('post_id', f"synthetic_{count}"))
                post.setdefault('category', post.get('market_segment', 'General'))
                
                processed_posts.append(post)
            
            return processed_posts
            
        except Exception as e:
            print(f"Error generating synthetic data: {e}")
            return self._get_fallback_data(count)
    
    def _get_fallback_data(self, count: int) -> List[Dict[str, Any]]:
        """Fallback synthetic data when generator is not available."""
        fallback_posts = []
        
        platforms = ["Twitter", "Instagram", "YouTube", "Facebook"]
        sentiments = ["Positive", "Negative", "Neutral"]
        segments = ["Technology", "Finance", "Fashion & Retail", "Entertainment"]
        
        for i in range(count):
            platform = platforms[i % len(platforms)]
            sentiment = sentiments[i % len(sentiments)]
            segment = segments[i % len(segments)]
            
            post = {
                "post_id": f"fallback_{i}_{platform.lower()}",
                "platform": platform,
                "timestamp": datetime.now() - timedelta(hours=i),
                "user_id": f"user_{1000 + i}",
                "user_type": "Regular",
                "location": "Global",
                "language": "English",
                "content": f"Sample {sentiment.lower()} post about {segment} from {platform}. This is synthetic data for testing purposes. #sample #test",
                "media_type": "Text",
                "hashtags": ["sample", "test", segment.lower().replace(" ", "")],
                "mentions": [],
                "urls": [],
                "likes_count": 10 + (i % 100),
                "retweets_count": 2 + (i % 20),
                "comments_count": 1 + (i % 10),
                "views_count": 100 + (i % 1000),
                "click_through_rate": 0.02,
                "impressions": 500 + (i % 2000),
                "sentiment_polarity": sentiment,
                "sentiment_score": 0.5 if sentiment == "Neutral" else (0.8 if sentiment == "Positive" else -0.6),
                "emotion_tags": ["Neutral"] if sentiment == "Neutral" else (["Joy"] if sentiment == "Positive" else ["Disappointment"]),
                "confidence_score": 0.85,
                "product_mentioned": f"Brand{i % 5}",
                "topic_tags": [segment],
                "campaign_id": None,
                "market_segment": segment,
                "ad_spend": None,
                "target_audience": None,
                "ad_format": None,
                "conversions": 0,
                "day_of_week": datetime.now().strftime("%A"),
                "time_of_day": "Afternoon",
                "event_indicator": False,
                "source": platform.lower(),
                "source_id": f"fallback_{i}",
                "title": f"Sample {segment} post",
                "author": f"@user_{1000 + i}",
                "url": None,
                "category": segment,
                "published_at": datetime.now() - timedelta(hours=i)
            }
            
            fallback_posts.append(post)
        
        return fallback_posts