"""
Synthetic Data Generator for SentimentScope
Generates realistic social media data with comprehensive features for sentiment analysis.
"""

import random
import json
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import uuid


class SyntheticDataGenerator:
    """Generates synthetic social media data with realistic features."""
    
    def __init__(self):
        self.platforms = ["Twitter", "YouTube", "Instagram", "Ads", "Reddit", "TikTok", "Facebook"]
        self.user_types = ["Regular", "Verified", "Influencer", "Brand", "Celebrity", "NewsOutlet"]
        self.media_types = ["Text", "Image", "Video", "Live", "Story", "Reel"]
        self.languages = ["English", "Hindi", "Spanish", "French", "German", "Japanese", "Chinese"]
        
        # Location data (Country, City combinations)
        self.locations = [
            "India,Mumbai", "India,Delhi", "India,Bangalore", "India,Chennai", "India,Kolkata",
            "USA,New York", "USA,Los Angeles", "USA,Chicago", "USA,Houston", "USA,Phoenix",
            "UK,London", "UK,Manchester", "Canada,Toronto", "Canada,Vancouver",
            "Australia,Sydney", "Australia,Melbourne", "Germany,Berlin", "France,Paris",
            "Japan,Tokyo", "Singapore,Singapore", "UAE,Dubai", "Brazil,São Paulo"
        ]
        
        # Market segments and products
        self.market_segments = [
            "Fashion & Retail", "Technology", "Finance", "Healthcare", "Entertainment",
            "Food & Beverage", "Automotive", "Real Estate", "Travel", "Education",
            "Gaming", "Beauty & Cosmetics", "Sports", "News & Media"
        ]
        
        self.products_by_segment = {
            "Fashion & Retail": ["Myntra", "Amazon Fashion", "H&M", "Zara", "Nike", "Adidas", "Uniqlo"],
            "Technology": ["Apple", "Google", "Microsoft", "Samsung", "Tesla", "Netflix", "Spotify"],
            "Finance": ["PayPal", "Stripe", "Razorpay", "HDFC Bank", "SBI", "Paytm", "PhonePe"],
            "Healthcare": ["Johnson & Johnson", "Pfizer", "1mg", "Apollo Hospitals", "Practo"],
            "Entertainment": ["Disney", "Netflix", "Amazon Prime", "Hotstar", "YouTube Premium"],
            "Food & Beverage": ["McDonald's", "Starbucks", "KFC", "Zomato", "Swiggy", "Coca-Cola"],
            "Automotive": ["Tesla", "BMW", "Mercedes", "Toyota", "Maruti Suzuki", "Tata Motors"],
            "Gaming": ["PlayStation", "Xbox", "Nintendo", "Steam", "Epic Games", "PUBG", "Valorant"]
        }
        
        # Sentiment and emotion combinations
        self.sentiment_emotions = {
            "Positive": ["Joy", "Excitement", "Love", "Admiration", "Hope", "Pride", "Satisfaction"],
            "Negative": ["Anger", "Fear", "Sadness", "Disgust", "Frustration", "Disappointment"],
            "Neutral": ["Curiosity", "Surprise", "Confusion", "Indifference"]
        }
        
        # Time periods
        self.days_of_week = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        self.times_of_day = ["Morning", "Afternoon", "Evening", "Night"]
        
        # Ad formats
        self.ad_formats = ["Banner", "Video", "Sponsored Post", "Story Ad", "Display", "Native", "Carousel"]
        
        # Sample content templates by platform and sentiment
        self.content_templates = {
            "Twitter": {
                "Positive": [
                    "Just got my order from {product}! Amazing quality and fast delivery 🔥 #satisfied #shopping",
                    "Loving the new features in {product}! Game changer for sure 💯 #{hashtag}",
                    "{product} customer service is top notch! Quick resolution 👏 #customerservice",
                    "Best investment I made this year - {product}! Highly recommend 🌟 #{hashtag}",
                    "Can't stop using {product}! Absolutely addicted in the best way possible 😍"
                ],
                "Negative": [
                    "Disappointed with {product} lately. Expected better quality 😞 #letdown #{hashtag}",
                    "Had a terrible experience with {product} support today 😡 #frustrated #badservice",
                    "{product} app keeps crashing! Fix this please 🤬 #buggy #{hashtag}",
                    "Overpriced and underwhelming - {product} needs to step up 👎 #overrated",
                    "Waited 2 hours for {product} delivery. Unacceptable! 😤 #delayed #poor"
                ],
                "Neutral": [
                    "Trying out {product} for the first time. Let's see how it goes 🤔 #{hashtag}",
                    "Anyone else using {product}? What's your experience? #curious #{hashtag}",
                    "{product} launched new features today. Checking them out 📱 #update",
                    "Comparing {product} with competitors. Still deciding 🤷‍♀️ #choices",
                    "Heard about {product} from friends. Might give it a try 💭 #{hashtag}"
                ]
            },
            "Instagram": {
                "Positive": [
                    "Obsessed with my new {product} purchase! 😍✨ #fashion #style #love",
                    "Living my best life with {product}! 🌟💖 #blessed #amazing #lifestyle",
                    "{product} just made my day perfect! 🥰📸 #happiness #grateful #perfect",
                    "Can't get enough of {product}! Best decision ever 💅✨ #obsessed #amazing"
                ],
                "Negative": [
                    "So disappointed with {product} quality 😔💔 #disappointed #quality #fail",
                    "{product} not what I expected at all 😤🙄 #letdown #overrated #meh",
                    "Regret buying from {product} 😞💸 #regret #waste #disappointed"
                ],
                "Neutral": [
                    "Testing out {product} today 📱🤔 #trying #new #review",
                    "What do you think about {product}? 🤷‍♀️💭 #opinions #thoughts #help",
                    "Exploring {product} features 🔍📊 #exploring #features #tech"
                ]
            }
        }
    
    def generate_post(self, 
                     platform: Optional[str] = None,
                     sentiment: Optional[str] = None,
                     market_segment: Optional[str] = None) -> Dict[str, Any]:
        """Generate a single synthetic post with comprehensive features."""
        
        # Select random values if not specified
        platform = platform or random.choice(self.platforms)
        sentiment = sentiment or random.choice(["Positive", "Negative", "Neutral"])
        market_segment = market_segment or random.choice(self.market_segments)
        
        # Generate basic metadata
        post_id = f"{platform.lower()}_{uuid.uuid4().hex[:12]}"
        user_id = f"user_{random.randint(1000, 999999)}"
        timestamp = self._generate_random_timestamp()
        
        # Select product and generate content
        products = self.products_by_segment.get(market_segment, ["Generic Brand"])
        product = random.choice(products)
        
        # Generate content based on platform and sentiment
        content = self._generate_content(platform, sentiment, product, market_segment)
        
        # Generate engagement metrics (realistic ranges based on platform and user type)
        user_type = random.choice(self.user_types)
        engagement = self._generate_engagement_metrics(platform, user_type, sentiment)
        
        # Generate hashtags and mentions
        hashtags = self._generate_hashtags(market_segment, product, sentiment)
        mentions = self._generate_mentions(platform, product)
        urls = self._generate_urls(product)
        
        # Calculate sentiment score
        sentiment_score = self._calculate_sentiment_score(sentiment)
        emotions = random.sample(self.sentiment_emotions[sentiment], random.randint(1, 3))
        
        # Generate temporal features
        day_of_week = timestamp.strftime("%A")
        time_of_day = self._get_time_of_day(timestamp)
        
        # Ad-specific data (20% chance of being an ad)
        is_ad = random.random() < 0.2
        ad_data = self._generate_ad_data() if is_ad else {}
        
        post_data = {
            # Common Meta-Attributes
            "post_id": post_id,
            "platform": platform,
            "timestamp": timestamp.isoformat(),
            "user_id": user_id,
            "user_type": user_type,
            "location": random.choice(self.locations),
            "language": random.choice(self.languages),
            
            # Content Features
            "content": content,
            "media_type": random.choice(self.media_types),
            "hashtags": hashtags,
            "mentions": mentions,
            "urls": urls,
            
            # Engagement Metrics
            "likes_count": engagement["likes"],
            "retweets_count": engagement["shares"],
            "comments_count": engagement["comments"],
            "views_count": engagement["views"],
            "click_through_rate": engagement["ctr"],
            "impressions": engagement["impressions"],
            
            # Sentiment & Emotion Scores
            "sentiment_polarity": sentiment,
            "sentiment_score": sentiment_score,
            "emotion_tags": emotions,
            "confidence_score": round(random.uniform(0.7, 0.99), 3),
            
            # Topic & Category Features
            "product_mentioned": product,
            "topic_tags": [market_segment, self._get_topic_category(market_segment)],
            "campaign_id": f"campaign_{random.randint(100, 999)}" if random.random() < 0.3 else None,
            "market_segment": market_segment,
            
            # Temporal Features
            "day_of_week": day_of_week,
            "time_of_day": time_of_day,
            "event_indicator": random.random() < 0.1,  # 10% chance of major event
            
            # Legacy compatibility fields
            "source": platform.lower(),
            "source_id": post_id,
            "title": content[:100] + "..." if len(content) > 100 else content,
            "author": f"@{user_id}",
            "url": urls[0] if urls else None,
            "category": market_segment,
            "published_at": timestamp.isoformat(),
            
            **ad_data  # Include ad-specific data if applicable
        }
        
        return post_data
    
    def generate_batch(self, count: int, **kwargs) -> List[Dict[str, Any]]:
        """Generate a batch of synthetic posts."""
        return [self.generate_post(**kwargs) for _ in range(count)]
    
    def generate_realistic_dataset(self, total_posts: int = 1000) -> List[Dict[str, Any]]:
        """Generate a realistic dataset with balanced distribution."""
        posts = []
        
        # Distribution weights for realistic data
        platform_weights = {
            "Twitter": 0.3, "Instagram": 0.25, "YouTube": 0.2, 
            "Facebook": 0.15, "Reddit": 0.05, "TikTok": 0.03, "Ads": 0.02
        }
        
        sentiment_weights = {"Positive": 0.45, "Neutral": 0.35, "Negative": 0.2}
        
        for _ in range(total_posts):
            platform = self._weighted_choice(platform_weights)
            sentiment = self._weighted_choice(sentiment_weights)
            market_segment = random.choice(self.market_segments)
            
            post = self.generate_post(platform, sentiment, market_segment)
            posts.append(post)
        
        return posts
    
    def _generate_random_timestamp(self) -> datetime:
        """Generate random timestamp within last 30 days."""
        end_date = datetime.now()
        start_date = end_date - timedelta(days=30)
        random_date = start_date + timedelta(
            seconds=random.randint(0, int((end_date - start_date).total_seconds()))
        )
        return random_date
    
    def _generate_content(self, platform: str, sentiment: str, product: str, market_segment: str) -> str:
        """Generate realistic content based on platform and sentiment."""
        templates = self.content_templates.get(platform, self.content_templates["Twitter"])
        sentiment_templates = templates.get(sentiment, templates["Neutral"])
        
        template = random.choice(sentiment_templates)
        hashtag = market_segment.lower().replace(" ", "").replace("&", "")
        
        content = template.format(product=product, hashtag=hashtag)
        
        # Add platform-specific elements
        if platform == "YouTube":
            content += " Don't forget to like and subscribe!"
        elif platform == "Instagram":
            content += " 📸✨"
        
        return content
    
    def _generate_engagement_metrics(self, platform: str, user_type: str, sentiment: str) -> Dict[str, int]:
        """Generate realistic engagement metrics."""
        # Base multipliers by user type
        multipliers = {
            "Regular": 1, "Verified": 3, "Influencer": 10, 
            "Brand": 5, "Celebrity": 50, "NewsOutlet": 7
        }
        
        # Sentiment impact on engagement
        sentiment_impact = {"Positive": 1.5, "Neutral": 1.0, "Negative": 1.2}
        
        base_multiplier = multipliers[user_type] * sentiment_impact[sentiment]
        
        # Platform-specific base engagement
        base_engagement = {
            "Twitter": {"likes": 50, "shares": 10, "comments": 5, "views": 500},
            "Instagram": {"likes": 100, "shares": 20, "comments": 15, "views": 800},
            "YouTube": {"likes": 200, "shares": 30, "comments": 25, "views": 2000},
            "TikTok": {"likes": 300, "shares": 50, "comments": 40, "views": 5000},
            "Facebook": {"likes": 80, "shares": 15, "comments": 10, "views": 600},
        }.get(platform, {"likes": 50, "shares": 10, "comments": 5, "views": 500})
        
        engagement = {}
        for metric, base_value in base_engagement.items():
            # Add randomness
            value = int(base_value * base_multiplier * random.uniform(0.5, 2.0))
            engagement[metric] = max(0, value)
        
        # Additional metrics
        engagement["impressions"] = engagement["views"] * random.randint(3, 8)
        engagement["ctr"] = round(random.uniform(0.01, 0.05), 4) if random.random() < 0.3 else 0.0
        
        return engagement
    
    def _generate_hashtags(self, market_segment: str, product: str, sentiment: str) -> List[str]:
        """Generate relevant hashtags."""
        hashtags = []
        
        # Add product/brand hashtag
        hashtags.append(product.replace(" ", "").replace("&", ""))
        
        # Add segment-related hashtags
        segment_hashtags = {
            "Fashion & Retail": ["fashion", "style", "shopping", "outfit", "trend"],
            "Technology": ["tech", "innovation", "gadgets", "digital", "future"],
            "Finance": ["fintech", "money", "investment", "banking", "finance"],
            "Healthcare": ["health", "wellness", "medical", "healthcare", "fitness"],
        }
        
        if market_segment in segment_hashtags:
            hashtags.extend(random.sample(segment_hashtags[market_segment], 2))
        
        # Add sentiment-related hashtags
        if sentiment == "Positive":
            hashtags.extend(random.sample(["love", "amazing", "best", "awesome", "perfect"], 1))
        elif sentiment == "Negative":
            hashtags.extend(random.sample(["disappointed", "fail", "worst", "bad"], 1))
        
        return hashtags[:5]  # Limit to 5 hashtags
    
    def _generate_mentions(self, platform: str, product: str) -> List[str]:
        """Generate user mentions."""
        mentions = []
        
        # Sometimes mention the official brand account
        if random.random() < 0.3:
            mentions.append(f"@{product.replace(' ', '').replace('&', '')}Official")
        
        # Add random user mentions
        if random.random() < 0.2:
            mentions.append(f"@user_{random.randint(1000, 9999)}")
        
        return mentions
    
    def _generate_urls(self, product: str) -> List[str]:
        """Generate relevant URLs."""
        urls = []
        
        if random.random() < 0.4:  # 40% chance of having URLs
            domain = product.lower().replace(" ", "").replace("&", "")
            urls.append(f"https://{domain}.com/product/{random.randint(1000, 9999)}")
        
        return urls
    
    def _calculate_sentiment_score(self, sentiment: str) -> float:
        """Calculate sentiment score based on polarity."""
        if sentiment == "Positive":
            return round(random.uniform(0.3, 1.0), 3)
        elif sentiment == "Negative":
            return round(random.uniform(-1.0, -0.3), 3)
        else:  # Neutral
            return round(random.uniform(-0.2, 0.2), 3)
    
    def _get_time_of_day(self, timestamp: datetime) -> str:
        """Determine time of day from timestamp."""
        hour = timestamp.hour
        if 5 <= hour < 12:
            return "Morning"
        elif 12 <= hour < 17:
            return "Afternoon"
        elif 17 <= hour < 22:
            return "Evening"
        else:
            return "Night"
    
    def _get_topic_category(self, market_segment: str) -> str:
        """Get additional topic category."""
        categories = {
            "Fashion & Retail": "Shopping",
            "Technology": "Innovation",
            "Finance": "Business",
            "Healthcare": "Wellness",
            "Entertainment": "Media",
            "Food & Beverage": "Lifestyle"
        }
        return categories.get(market_segment, "General")
    
    def _generate_ad_data(self) -> Dict[str, Any]:
        """Generate ad-specific data fields."""
        return {
            "ad_spend": round(random.uniform(10.0, 1000.0), 2),
            "target_audience": random.choice([
                "18-24 Male Tech Enthusiasts",
                "25-34 Female Fashion Lovers", 
                "35-44 High Income Professionals",
                "18-65 General Audience",
                "25-45 Parents with Children"
            ]),
            "ad_format": random.choice(self.ad_formats),
            "conversions": random.randint(0, 50)
        }
    
    def _weighted_choice(self, weights: Dict[str, float]) -> str:
        """Make a weighted random choice."""
        choices = list(weights.keys())
        weights_list = list(weights.values())
        return random.choices(choices, weights=weights_list)[0]


# Example usage and testing
if __name__ == "__main__":
    generator = SyntheticDataGenerator()
    
    # Generate single post
    single_post = generator.generate_post()
    print("Single post example:")
    print(json.dumps(single_post, indent=2, default=str))
    
    # Generate batch
    batch_posts = generator.generate_batch(5, platform="Twitter", sentiment="Positive")
    print(f"\nGenerated {len(batch_posts)} posts")
    
    # Generate realistic dataset
    dataset = generator.generate_realistic_dataset(100)
    print(f"Generated realistic dataset with {len(dataset)} posts")
    
    # Save to JSON file
    with open("synthetic_data_sample.json", "w") as f:
        json.dump(dataset[:10], f, indent=2, default=str)  # Save first 10 for inspection