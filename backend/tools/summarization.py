"""Summarization tools using HuggingFace models for daily digest generation."""

from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from transformers import pipeline, AutoTokenizer, AutoModelForSeq2SeqLM
import torch
from langchain.tools import BaseTool
from pydantic import BaseModel, Field
import re
from collections import Counter
from config import config


class TextSummarizationInput(BaseModel):
    """Input schema for text summarization."""
    texts: List[str] = Field(description="List of texts to summarize")
    max_length: int = Field(default=150, description="Maximum length of summary")
    min_length: int = Field(default=50, description="Minimum length of summary")


class TextSummarizationTool(BaseTool):
    """Tool for summarizing texts using HuggingFace models."""
    
    name = "text_summarizer"
    description = "Summarize texts using pre-trained summarization models"
    args_schema = TextSummarizationInput
    
    def __init__(self):
        super().__init__()
        self.summarizer = None
        self._initialize_model()
    
    def _initialize_model(self):
        """Initialize summarization model."""
        try:
            model_name = config.SUMMARIZATION_MODEL
            self.summarizer = pipeline(
                "summarization",
                model=model_name,
                tokenizer=model_name,
                device=0 if torch.cuda.is_available() else -1
            )
            print(f"Loaded summarization model: {model_name}")
            
        except Exception as e:
            print(f"Error loading summarization model: {e}")
            self.summarizer = MockSummarizer()
    
    def _run(self, texts: List[str], max_length: int = 150, min_length: int = 50) -> List[Dict[str, Any]]:
        """Summarize list of texts."""
        results = []
        
        for text in texts:
            try:
                # Clean and prepare text
                cleaned_text = self._clean_text(text)
                
                # Skip very short texts
                if len(cleaned_text.split()) < 10:
                    results.append({
                        'original_text': text[:100] + "...",
                        'summary': cleaned_text,
                        'method': 'no_summary_needed'
                    })
                    continue
                
                # Generate summary
                if isinstance(self.summarizer, MockSummarizer):
                    summary = self.summarizer(cleaned_text, max_length, min_length)
                else:
                    # Truncate text if too long for model
                    max_input_length = 1024
                    if len(cleaned_text) > max_input_length:
                        cleaned_text = cleaned_text[:max_input_length]
                    
                    summary_result = self.summarizer(
                        cleaned_text,
                        max_length=max_length,
                        min_length=min_length,
                        do_sample=False
                    )
                    
                    summary = summary_result[0]['summary_text']
                
                results.append({
                    'original_text': text[:100] + "..." if len(text) > 100 else text,
                    'summary': summary,
                    'method': 'model_generated'
                })
                
            except Exception as e:
                print(f"Error summarizing text: {e}")
                # Fallback to extractive summary
                fallback_summary = self._extractive_summary(text, max_length)
                results.append({
                    'original_text': text[:100] + "...",
                    'summary': fallback_summary,
                    'method': 'extractive_fallback'
                })
        
        return results
    
    def _clean_text(self, text: str) -> str:
        """Clean text for summarization."""
        # Remove URLs
        text = re.sub(r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+', '', text)
        
        # Remove mentions and hashtags
        text = re.sub(r'@\w+', '', text)
        text = re.sub(r'#\w+', '', text)
        
        # Clean extra whitespace
        text = re.sub(r'\s+', ' ', text)
        
        return text.strip()
    
    def _extractive_summary(self, text: str, max_length: int) -> str:
        """Simple extractive summary as fallback."""
        sentences = re.split(r'[.!?]+', text)
        if len(sentences) <= 2:
            return text[:max_length] + "..." if len(text) > max_length else text
        
        # Return first sentence or two
        summary = sentences[0]
        if len(summary.split()) < 20 and len(sentences) > 1:
            summary += ". " + sentences[1]
        
        return summary.strip() + "." if not summary.endswith('.') else summary.strip()


class DailyDigestInput(BaseModel):
    """Input schema for daily digest generation."""
    posts_by_category: Dict[str, List[Dict[str, Any]]] = Field(description="Posts grouped by category")
    date: str = Field(description="Date for the digest")
    top_posts_count: int = Field(default=5, description="Number of top posts per category")


class DailyDigestTool(BaseTool):
    """Tool for generating daily digests from top posts."""
    
    name = "daily_digest_generator"
    description = "Generate daily digest summaries from top posts by category"
    args_schema = DailyDigestInput
    
    def __init__(self):
        super().__init__()
        self.summarizer_tool = TextSummarizationTool()
    
    def _run(self, posts_by_category: Dict[str, List[Dict[str, Any]]], date: str, top_posts_count: int = 5) -> Dict[str, Any]:
        """Generate daily digest for all categories."""
        digest_results = {
            'date': date,
            'categories': {},
            'overall_summary': '',
            'top_trending_topics': []
        }
        
        all_summaries = []
        trending_topics = Counter()
        
        for category, posts in posts_by_category.items():
            try:
                category_digest = self._generate_category_digest(category, posts, top_posts_count)
                digest_results['categories'][category] = category_digest
                
                if category_digest['summary']:
                    all_summaries.append(category_digest['summary'])
                
                # Collect trending topics
                trending_topics.update(category_digest.get('key_topics', []))
                
            except Exception as e:
                print(f"Error generating digest for {category}: {e}")
                digest_results['categories'][category] = {
                    'error': str(e),
                    'summary': '',
                    'top_posts': []
                }
        
        # Generate overall summary
        if all_summaries:
            overall_text = " ".join(all_summaries)
            overall_summary_result = self.summarizer_tool._run(
                [overall_text], 
                max_length=200, 
                min_length=80
            )
            
            if overall_summary_result:
                digest_results['overall_summary'] = overall_summary_result[0]['summary']
        
        # Set top trending topics
        digest_results['top_trending_topics'] = [
            topic for topic, count in trending_topics.most_common(10)
        ]
        
        return digest_results
    
    def _generate_category_digest(self, category: str, posts: List[Dict[str, Any]], top_count: int) -> Dict[str, Any]:
        """Generate digest for a single category."""
        if not posts:
            return {
                'category': category,
                'summary': f"No posts available for {category} today.",
                'top_posts': [],
                'post_count': 0,
                'key_topics': []
            }
        
        # Select top posts based on engagement or recency
        top_posts = self._select_top_posts(posts, top_count)
        
        # Extract texts for summarization
        texts_to_summarize = []
        for post in top_posts:
            post_text = ""
            if post.get('title'):
                post_text += post['title'] + ". "
            post_text += post.get('content', '')
            texts_to_summarize.append(post_text)
        
        # Generate summaries
        summaries = self.summarizer_tool._run(texts_to_summarize, max_length=100, min_length=30)
        
        # Combine summaries into category digest
        category_summary_texts = [s['summary'] for s in summaries if s['summary']]
        
        if category_summary_texts:
            combined_text = " ".join(category_summary_texts)
            final_summary_result = self.summarizer_tool._run(
                [combined_text], 
                max_length=150, 
                min_length=60
            )
            
            category_summary = final_summary_result[0]['summary'] if final_summary_result else combined_text[:150] + "..."
        else:
            category_summary = f"Various discussions and updates in {category} throughout the day."
        
        # Extract key topics
        key_topics = self._extract_key_topics(texts_to_summarize)
        
        return {
            'category': category,
            'summary': category_summary,
            'top_posts': [self._format_post_for_digest(post, summaries[i] if i < len(summaries) else None) 
                         for i, post in enumerate(top_posts)],
            'post_count': len(posts),
            'key_topics': key_topics
        }
    
    def _select_top_posts(self, posts: List[Dict[str, Any]], count: int) -> List[Dict[str, Any]]:
        """Select top posts based on engagement metrics."""
        # Sort by engagement score (if available) or recency
        def engagement_score(post):
            metadata = post.get('metadata', {})
            score = 0
            
            # Social media engagement
            score += metadata.get('like_count', 0) * 2
            score += metadata.get('retweet_count', 0) * 3
            score += metadata.get('reply_count', 0) * 1
            score += metadata.get('score', 0)  # Reddit score
            score += metadata.get('num_comments', 0)
            
            # Boost recent posts
            published_at = post.get('published_at')
            if published_at:
                if isinstance(published_at, str):
                    published_at = datetime.fromisoformat(published_at.replace('Z', '+00:00'))
                
                hours_ago = (datetime.now() - published_at.replace(tzinfo=None)).total_seconds() / 3600
                if hours_ago < 24:
                    score += (24 - hours_ago) * 10  # Recency bonus
            
            return score
        
        sorted_posts = sorted(posts, key=engagement_score, reverse=True)
        return sorted_posts[:count]
    
    def _extract_key_topics(self, texts: List[str]) -> List[str]:
        """Extract key topics from texts."""
        # Simple keyword extraction
        all_words = []
        for text in texts:
            words = re.findall(r'\b[A-Za-z]{3,}\b', text.lower())
            all_words.extend(words)
        
        # Filter common words and get most frequent
        common_words = {'the', 'and', 'for', 'are', 'but', 'not', 'you', 'all', 'can', 'her', 'was', 'one', 'our', 'had', 'day', 'get', 'has', 'him', 'his', 'how', 'its', 'may', 'new', 'now', 'old', 'see', 'two', 'who', 'boy', 'did', 'she', 'use', 'her', 'way', 'she', 'man'}
        
        filtered_words = [word for word in all_words if word not in common_words and len(word) > 3]
        word_counts = Counter(filtered_words)
        
        return [word for word, count in word_counts.most_common(8) if count > 1]
    
    def _format_post_for_digest(self, post: Dict[str, Any], summary: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        """Format post for inclusion in digest."""
        return {
            'title': post.get('title', ''),
            'source': post.get('source', ''),
            'author': post.get('author', ''),
            'url': post.get('url', ''),
            'published_at': post.get('published_at', ''),
            'summary': summary['summary'] if summary else post.get('content', '')[:100] + "...",
            'engagement': post.get('metadata', {})
        }


class KeyInsightsInput(BaseModel):
    """Input schema for generating key insights."""
    digest_data: Dict[str, Any] = Field(description="Daily digest data")


class KeyInsightsTool(BaseTool):
    """Tool for generating key insights from daily digest."""
    
    name = "key_insights_generator"
    description = "Generate key insights and trends from daily digest data"
    args_schema = KeyInsightsInput
    
    def _run(self, digest_data: Dict[str, Any]) -> Dict[str, Any]:
        """Generate key insights from digest data."""
        insights = {
            'market_sentiment': 'neutral',
            'trending_categories': [],
            'key_themes': [],
            'notable_events': [],
            'sentiment_shifts': []
        }
        
        categories_data = digest_data.get('categories', {})
        
        # Analyze category activity
        category_activity = []
        for category, data in categories_data.items():
            post_count = data.get('post_count', 0)
            category_activity.append({
                'category': category,
                'post_count': post_count,
                'summary_length': len(data.get('summary', ''))
            })
        
        # Sort by activity
        sorted_categories = sorted(category_activity, key=lambda x: x['post_count'], reverse=True)
        insights['trending_categories'] = [cat['category'] for cat in sorted_categories[:3]]
        
        # Extract key themes from trending topics
        trending_topics = digest_data.get('top_trending_topics', [])
        insights['key_themes'] = trending_topics[:5]
        
        # Identify notable events (categories with high activity)
        high_activity_threshold = sum(cat['post_count'] for cat in category_activity) / len(category_activity) * 1.5
        
        for cat_data in category_activity:
            if cat_data['post_count'] > high_activity_threshold:
                insights['notable_events'].append(
                    f"High activity in {cat_data['category']} with {cat_data['post_count']} posts"
                )
        
        return insights


class MockSummarizer:
    """Mock summarizer for development."""
    
    def __call__(self, text: str, max_length: int = 150, min_length: int = 50) -> str:
        """Generate mock summary."""
        sentences = re.split(r'[.!?]+', text)
        
        if len(sentences) <= 1:
            return text[:max_length] + "..." if len(text) > max_length else text
        
        # Return first sentence(s) up to max_length
        summary = sentences[0]
        i = 1
        while i < len(sentences) and len(summary + sentences[i]) < max_length:
            summary += ". " + sentences[i]
            i += 1
        
        return summary.strip() + "." if not summary.endswith('.') else summary.strip()