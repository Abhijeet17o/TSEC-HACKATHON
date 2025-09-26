"""Data Collection Agent for orchestrating data fetching from multiple sources."""

from typing import List, Dict, Any, Optional
from datetime import datetime
from langchain.agents import initialize_agent, AgentType
from langchain.schema import Document
from langchain.memory import ConversationBufferMemory
from langchain_community.llms import HuggingFacePipeline
from langchain.agents.agent_toolkits import create_python_agent
from langchain.agents import Tool, AgentExecutor, create_react_agent
from langchain.prompts import PromptTemplate
from langchain_community.llms import Ollama

from tools.data_collection import (
    TwitterDataTool,
    RedditDataTool, 
    NewsDataTool,
    DataPreprocessingTool,
    SyntheticDataTool
)
from database.database import get_db
from database.models import Post
from config import config


class DataCollectionAgent:
    """Agent responsible for collecting and preprocessing data from multiple sources."""
    
    def __init__(self):
        """Initialize the data collection agent."""
        self.tools = [
            TwitterDataTool(),
            RedditDataTool(),
            NewsDataTool(), 
            DataPreprocessingTool()
        ]
        
        # Use a simple LLM for agent orchestration
        # In a production environment, you might want to use a more sophisticated model
        self.llm = self._create_llm()
        
        # Create agent with tools
        self.agent = self._create_agent()
        
    def _create_llm(self):
        """Create LLM for agent."""
        try:
            # Try to use a local model first (requires Ollama)
            return Ollama(model="llama2", temperature=0.1)
        except:
            # Fallback to a simple mock LLM for development
            return MockLLM()
    
    def _create_agent(self):
        """Create the data collection agent."""
        prompt = PromptTemplate.from_template("""
You are a data collection agent responsible for gathering market sentiment data.

Available tools:
{tools}

Tool names: {tool_names}

Your task is to collect data from multiple sources based on the given query and categories.

Always follow this workflow:
1. Identify the best sources for the given query
2. Collect data from Twitter using relevant hashtags and keywords
3. Collect data from Reddit using relevant subreddits
4. Collect news articles related to the query
5. Preprocess all collected data to clean and standardize it
6. Return the processed data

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
                max_iterations=10,
                handle_parsing_errors=True
            )
        except:
            # Fallback to simple orchestrator
            return SimpleDataOrchestrator(self.tools)
    
    def collect_data_for_categories(self, categories: Optional[List[str]] = None) -> Dict[str, List[Dict[str, Any]]]:
        """Collect data for specified categories."""
        if not categories:
            categories = config.CATEGORIES
        
        all_collected_data = {}
        
        for category in categories:
            try:
                category_data = self.collect_data_for_category(category)
                all_collected_data[category] = category_data
            except Exception as e:
                print(f"Error collecting data for category {category}: {e}")
                all_collected_data[category] = []
        
        return all_collected_data
    
    def collect_data_for_category(self, category: str) -> List[Dict[str, Any]]:
        """Collect data for a specific category."""
        keywords = config.CATEGORY_KEYWORDS.get(category, [category])
        query = " OR ".join(keywords[:3])  # Use top 3 keywords
        
        try:
            # Use agent to orchestrate data collection
            result = self.agent.invoke({
                "input": f"Collect market sentiment data for category: {category}, using keywords: {query}"
            })
            
            if isinstance(result, dict) and 'output' in result:
                return self._parse_agent_output(result['output'])
            else:
                # Fallback to direct tool usage
                return self._direct_data_collection(category, query)
                
        except Exception as e:
            print(f"Error with agent, using direct collection: {e}")
            return self._direct_data_collection(category, query)
    
    def _direct_data_collection(self, category: str, query: str) -> List[Dict[str, Any]]:
        """Direct data collection without agent orchestration."""
        all_data = []
        
        # Collect from Twitter
        try:
            twitter_tool = TwitterDataTool()
            twitter_data = twitter_tool._run(query=query, count=30, category=category)
            all_data.extend(twitter_data)
        except Exception as e:
            print(f"Twitter collection error: {e}")
        
        # Collect from Reddit
        try:
            reddit_tool = RedditDataTool()
            subreddit = self._get_relevant_subreddit(category)
            reddit_data = reddit_tool._run(subreddit=subreddit, limit=20, category=category)
            all_data.extend(reddit_data)
        except Exception as e:
            print(f"Reddit collection error: {e}")
        
        # Collect from News
        try:
            news_tool = NewsDataTool()
            news_data = news_tool._run(query=query, category=category, page_size=25)
            all_data.extend(news_data)
        except Exception as e:
            print(f"News collection error: {e}")
        
        # Preprocess data
        try:
            preprocessing_tool = DataPreprocessingTool()
            processed_data = preprocessing_tool._run(raw_data=all_data)
            return processed_data
        except Exception as e:
            print(f"Preprocessing error: {e}")
            return all_data
    
    def _get_relevant_subreddit(self, category: str) -> str:
        """Get relevant subreddit for category."""
        subreddit_mapping = {
            "technology": "technology",
            "finance": "investing", 
            "crypto": "cryptocurrency",
            "politics": "politics",
            "healthcare": "science",
            "entertainment": "entertainment",
            "sports": "sports"
        }
        return subreddit_mapping.get(category, "all")
    
    def _parse_agent_output(self, output: str) -> List[Dict[str, Any]]:
        """Parse agent output to extract collected data."""
        # This is a simplified parser - in a real implementation,
        # you would need more sophisticated parsing
        try:
            import json
            if output.startswith('[') and output.endswith(']'):
                return json.loads(output)
        except:
            pass
        
        # Return empty list if parsing fails
        return []
    
    def save_to_database(self, collected_data: Dict[str, List[Dict[str, Any]]]):
        """Save collected data to database."""
        db = next(get_db())
        
        try:
            for category, posts in collected_data.items():
                for post_data in posts:
                    # Check if post already exists
                    existing_post = db.query(Post).filter(
                        Post.source_id == post_data['source_id']
                    ).first()
                    
                    if not existing_post:
                        # Create new post
                        post = Post(
                            source=post_data['source'],
                            source_id=post_data['source_id'],
                            title=post_data.get('title'),
                            content=post_data['content'],
                            author=post_data.get('author'),
                            url=post_data.get('url'),
                            category=post_data.get('category', category),
                            published_at=post_data['published_at']
                        )
                        
                        db.add(post)
            
            db.commit()
            print(f"Successfully saved data to database")
            
        except Exception as e:
            print(f"Error saving to database: {e}")
            db.rollback()
        finally:
            db.close()


class MockLLM:
    """Mock LLM for development when no real LLM is available."""
    
    def __call__(self, prompt: str) -> str:
        return "I'll collect data from multiple sources and preprocess it."
    
    def invoke(self, prompt: str) -> str:
        return self.__call__(prompt)


class SimpleDataOrchestrator:
    """Simple orchestrator when agent creation fails."""
    
    def __init__(self, tools):
        self.tools = tools
    
    def invoke(self, inputs: Dict[str, str]) -> Dict[str, str]:
        """Simple orchestration without LLM."""
        return {"output": "[]"}  # Return empty result for now


# Factory function to create data collection agent
def create_data_collection_agent() -> DataCollectionAgent:
    """Create and return a data collection agent."""
    return DataCollectionAgent()