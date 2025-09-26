"""Summarization Agent for generating daily digests and content summaries."""

from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from langchain.agents import Tool, AgentExecutor, create_react_agent
from langchain.prompts import PromptTemplate
from langchain_community.llms import Ollama
from sqlalchemy.orm import Session

from tools.summarization import (
    TextSummarizationTool,
    DailyDigestTool,
    KeyInsightsTool
)
from database.database import get_db
from database.models import Post, DailyDigest
from config import config
import json


class SummarizationAgent:
    """Agent responsible for generating summaries and daily digests."""
    
    def __init__(self):
        """Initialize the summarization agent."""
        self.tools = [
            TextSummarizationTool(),
            DailyDigestTool(),
            KeyInsightsTool()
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
        """Create summarization agent."""
        prompt = PromptTemplate.from_template("""
You are a summarization agent responsible for creating concise, informative summaries and daily digests.

Available tools:
{tools}

Tool names: {tool_names}

Your task is to:
1. Summarize individual posts and articles
2. Generate comprehensive daily digests by category
3. Identify key insights and trends from content
4. Create engaging, readable summaries that capture essential information

Focus on:
- Extracting key information and main themes
- Maintaining readability and engagement
- Highlighting important trends and developments
- Providing balanced coverage across categories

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
            return SimpleSummarizationOrchestrator(self.tools)
    
    def generate_daily_digest(self, date: Optional[datetime] = None) -> Dict[str, Any]:
        """Generate daily digest for a specific date."""
        if not date:
            date = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        
        db = next(get_db())
        
        try:
            # Check if digest already exists
            existing_digest = db.query(DailyDigest).filter(
                DailyDigest.date == date
            ).first()
            
            if existing_digest:
                return {
                    'success': True,
                    'message': 'Daily digest already exists',
                    'digest_date': date.isoformat(),
                    'existing_digest': True
                }
            
            # Get posts for the date
            start_date = date
            end_date = date + timedelta(days=1)
            
            posts = db.query(Post).filter(
                Post.published_at >= start_date,
                Post.published_at < end_date
            ).all()
            
            if not posts:
                return {
                    'success': False,
                    'message': f'No posts found for {date.date()}',
                    'digest_date': date.isoformat()
                }
            
            # Group posts by category
            posts_by_category = {}
            for post in posts:
                category = post.category or 'general'
                if category not in posts_by_category:
                    posts_by_category[category] = []
                
                posts_by_category[category].append({
                    'source_id': post.source_id,
                    'title': post.title,
                    'content': post.content,
                    'source': post.source,
                    'author': post.author,
                    'url': post.url,
                    'published_at': post.published_at,
                    'metadata': {}  # Could include engagement data
                })
            
            # Generate daily digest using tool
            digest_tool = DailyDigestTool()
            digest_results = digest_tool._run(
                posts_by_category=posts_by_category,
                date=date.isoformat(),
                top_posts_count=5
            )
            
            # Generate key insights
            insights_tool = KeyInsightsTool()
            key_insights = insights_tool._run(digest_data=digest_results)
            
            # Save digests to database
            self._save_digests_to_db(db, digest_results, key_insights, date)
            
            db.commit()
            
            return {
                'success': True,
                'digest_date': date.isoformat(),
                'digest_results': digest_results,
                'key_insights': key_insights,
                'posts_processed': len(posts)
            }
            
        except Exception as e:
            db.rollback()
            print(f"Error generating daily digest: {e}")
            return {
                'success': False,
                'error': str(e),
                'digest_date': date.isoformat()
            }
        finally:
            db.close()
    
    def get_recent_digests(self, days_back: int = 7) -> Dict[str, Any]:
        """Get recent daily digests."""
        db = next(get_db())
        
        try:
            cutoff_date = datetime.now() - timedelta(days=days_back)
            
            digests = db.query(DailyDigest).filter(
                DailyDigest.date >= cutoff_date
            ).order_by(DailyDigest.date.desc()).all()
            
            digest_data = {}
            
            for digest in digests:
                date_key = digest.date.isoformat()
                category = digest.category
                
                if date_key not in digest_data:
                    digest_data[date_key] = {}
                
                digest_data[date_key][category] = {
                    'summary': digest.summary,
                    'sentiment_trend': digest.sentiment_trend,
                    'top_posts_ids': json.loads(digest.top_posts_ids) if digest.top_posts_ids else [],
                    'created_at': digest.created_at.isoformat()
                }
            
            return {
                'success': True,
                'digests': digest_data,
                'days_back': days_back,
                'total_digests': len(digests)
            }
            
        except Exception as e:
            print(f"Error getting recent digests: {e}")
            return {
                'success': False,
                'error': str(e),
                'digests': {}
            }
        finally:
            db.close()
    
    def get_digest_by_date(self, date: datetime) -> Dict[str, Any]:
        """Get daily digest for a specific date."""
        db = next(get_db())
        
        try:
            digests = db.query(DailyDigest).filter(
                DailyDigest.date == date.date()
            ).all()
            
            if not digests:
                return {
                    'success': False,
                    'message': f'No digest found for {date.date()}',
                    'digest': None
                }
            
            # Group by category
            digest_by_category = {}
            for digest in digests:
                digest_by_category[digest.category] = {
                    'summary': digest.summary,
                    'sentiment_trend': digest.sentiment_trend,
                    'top_posts_ids': json.loads(digest.top_posts_ids) if digest.top_posts_ids else [],
                    'created_at': digest.created_at.isoformat()
                }
            
            return {
                'success': True,
                'date': date.isoformat(),
                'digest': digest_by_category
            }
            
        except Exception as e:
            print(f"Error getting digest for date: {e}")
            return {
                'success': False,
                'error': str(e),
                'digest': None
            }
        finally:
            db.close()
    
    def summarize_posts(self, post_ids: List[str]) -> Dict[str, Any]:
        """Summarize specific posts by their IDs."""
        db = next(get_db())
        
        try:
            posts = db.query(Post).filter(Post.source_id.in_(post_ids)).all()
            
            if not posts:
                return {
                    'success': False,
                    'message': 'No posts found with provided IDs',
                    'summaries': []
                }
            
            # Extract texts for summarization
            texts_to_summarize = []
            post_metadata = []
            
            for post in posts:
                post_text = ""
                if post.title:
                    post_text += post.title + ". "
                post_text += post.content
                
                texts_to_summarize.append(post_text)
                post_metadata.append({
                    'source_id': post.source_id,
                    'title': post.title,
                    'source': post.source,
                    'category': post.category,
                    'published_at': post.published_at.isoformat()
                })
            
            # Generate summaries
            summarization_tool = TextSummarizationTool()
            summaries = summarization_tool._run(texts_to_summarize)
            
            # Combine with metadata
            results = []
            for i, summary in enumerate(summaries):
                if i < len(post_metadata):
                    result = post_metadata[i].copy()
                    result['summary'] = summary['summary']
                    result['summary_method'] = summary['method']
                    results.append(result)
            
            return {
                'success': True,
                'summaries': results,
                'posts_summarized': len(results)
            }
            
        except Exception as e:
            print(f"Error summarizing posts: {e}")
            return {
                'success': False,
                'error': str(e),
                'summaries': []
            }
        finally:
            db.close()
    
    def generate_category_summary(self, category: str, days_back: int = 1) -> Dict[str, Any]:
        """Generate summary for a specific category."""
        db = next(get_db())
        
        try:
            cutoff_date = datetime.now() - timedelta(days=days_back)
            
            posts = db.query(Post).filter(
                Post.category == category,
                Post.published_at >= cutoff_date
            ).order_by(Post.published_at.desc()).all()
            
            if not posts:
                return {
                    'success': False,
                    'message': f'No recent posts found for category: {category}',
                    'summary': None
                }
            
            # Prepare posts data
            posts_data = []
            for post in posts:
                posts_data.append({
                    'title': post.title,
                    'content': post.content,
                    'source': post.source,
                    'published_at': post.published_at,
                    'metadata': {}
                })
            
            # Generate category digest
            digest_tool = DailyDigestTool()
            category_digest = digest_tool._generate_category_digest(
                category, posts_data, top_count=10
            )
            
            return {
                'success': True,
                'category': category,
                'summary': category_digest,
                'posts_analyzed': len(posts)
            }
            
        except Exception as e:
            print(f"Error generating category summary: {e}")
            return {
                'success': False,
                'error': str(e),
                'summary': None
            }
        finally:
            db.close()
    
    def _save_digests_to_db(self, db: Session, digest_results: Dict[str, Any], key_insights: Dict[str, Any], date: datetime):
        """Save digest results to database."""
        categories_data = digest_results.get('categories', {})
        
        for category, category_data in categories_data.items():
            try:
                # Extract top post IDs
                top_post_ids = []
                for post in category_data.get('top_posts', []):
                    if 'source_id' in post:
                        top_post_ids.append(post['source_id'])
                
                # Determine sentiment trend
                sentiment_trend = 'neutral'
                if category in key_insights.get('trending_categories', []):
                    sentiment_trend = 'trending'
                
                # Create digest entry
                digest = DailyDigest(
                    category=category,
                    date=date,
                    summary=category_data.get('summary', ''),
                    top_posts_ids=json.dumps(top_post_ids),
                    sentiment_trend=sentiment_trend
                )
                
                db.add(digest)
                
            except Exception as e:
                print(f"Error saving digest for category {category}: {e}")
                continue


class MockLLM:
    """Mock LLM for development."""
    
    def __call__(self, prompt: str) -> str:
        return "I'll generate summaries and daily digests from the collected content."
    
    def invoke(self, prompt: str) -> str:
        return self.__call__(prompt)


class SimpleSummarizationOrchestrator:
    """Simple orchestrator when agent creation fails."""
    
    def __init__(self, tools):
        self.tools = tools
    
    def invoke(self, inputs: Dict[str, str]) -> Dict[str, str]:
        return {"output": "Summarization completed"}


# Factory function
def create_summarization_agent() -> SummarizationAgent:
    """Create and return a summarization agent."""
    return SummarizationAgent()