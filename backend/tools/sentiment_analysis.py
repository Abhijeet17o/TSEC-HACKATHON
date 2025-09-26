"""Sentiment analysis tools using HuggingFace models."""

import json
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timedelta
from transformers import pipeline, AutoTokenizer, AutoModelForSequenceClassification
import torch
from langchain.tools import BaseTool
from pydantic import BaseModel, Field
import pandas as pd
from collections import defaultdict
from config import config


class SentimentAnalysisInput(BaseModel):
    """Input schema for sentiment analysis."""
    texts: List[str] = Field(description="List of texts to analyze")
    model_name: Optional[str] = Field(default="general", description="Model to use: general, financial, crypto")


class SentimentAnalysisTool(BaseTool):
    """Tool for analyzing sentiment using HuggingFace models."""
    
    name = "sentiment_analyzer"
    description = "Analyze sentiment of texts using pre-trained models"
    args_schema = SentimentAnalysisInput
    
    def __init__(self):
        super().__init__()
        self.models = {}
        self.tokenizers = {}
        self._initialize_models()
    
    def _initialize_models(self):
        """Initialize sentiment analysis models."""
        try:
            # General sentiment model (Twitter RoBERTa)
            model_name = config.SENTIMENT_MODELS["general"]
            self.models["general"] = pipeline(
                "sentiment-analysis",
                model=model_name,
                tokenizer=model_name,
                device=0 if torch.cuda.is_available() else -1,
                return_all_scores=True
            )
            print(f"Loaded general sentiment model: {model_name}")
            
            # Financial sentiment model (FinBERT)
            try:
                fin_model_name = config.SENTIMENT_MODELS["financial"] 
                self.models["financial"] = pipeline(
                    "sentiment-analysis",
                    model=fin_model_name,
                    tokenizer=fin_model_name,
                    device=0 if torch.cuda.is_available() else -1,
                    return_all_scores=True
                )
                print(f"Loaded financial sentiment model: {fin_model_name}")
            except Exception as e:
                print(f"Could not load financial model: {e}")
                self.models["financial"] = self.models["general"]
            
            # Crypto sentiment model (fallback to general if not available)
            try:
                crypto_model_name = config.SENTIMENT_MODELS.get("crypto")
                if crypto_model_name:
                    self.models["crypto"] = pipeline(
                        "sentiment-analysis", 
                        model=crypto_model_name,
                        tokenizer=crypto_model_name,
                        device=0 if torch.cuda.is_available() else -1,
                        return_all_scores=True
                    )
                else:
                    self.models["crypto"] = self.models["general"]
            except Exception as e:
                print(f"Could not load crypto model: {e}")
                self.models["crypto"] = self.models["general"]
                
        except Exception as e:
            print(f"Error initializing sentiment models: {e}")
            # Fallback to mock models for development
            self.models = {
                "general": MockSentimentModel(),
                "financial": MockSentimentModel(), 
                "crypto": MockSentimentModel()
            }
    
    def _run(self, texts: List[str], model_name: str = "general") -> List[Dict[str, Any]]:
        """Analyze sentiment of texts."""
        if model_name not in self.models:
            model_name = "general"
        
        model = self.models[model_name]
        results = []
        
        for text in texts:
            try:
                # Truncate text if too long
                truncated_text = text[:512] if len(text) > 512 else text
                
                # Get sentiment prediction
                prediction = model(truncated_text)
                
                if isinstance(model, MockSentimentModel):
                    sentiment_result = prediction
                else:
                    # Handle different model output formats
                    if isinstance(prediction[0], list):
                        scores = prediction[0]
                    else:
                        scores = prediction
                    
                    # Normalize label names
                    sentiment_result = self._normalize_sentiment_output(scores, model_name)
                
                results.append({
                    'text': text[:100] + "..." if len(text) > 100 else text,
                    'model': model_name,
                    'sentiment': sentiment_result['label'],
                    'confidence': sentiment_result['confidence'],
                    'all_scores': sentiment_result['all_scores']
                })
                
            except Exception as e:
                print(f"Error analyzing text: {e}")
                # Return neutral sentiment as fallback
                results.append({
                    'text': text[:100] + "..." if len(text) > 100 else text,
                    'model': model_name,
                    'sentiment': 'neutral',
                    'confidence': 0.5,
                    'all_scores': {'positive': 0.33, 'neutral': 0.34, 'negative': 0.33}
                })
        
        return results
    
    def _normalize_sentiment_output(self, scores: List[Dict], model_name: str) -> Dict[str, Any]:
        """Normalize sentiment output from different models."""
        # Convert scores to consistent format
        normalized_scores = {}
        
        for score_dict in scores:
            label = score_dict['label'].lower()
            confidence = score_dict['score']
            
            # Map different label formats to standard labels
            if 'pos' in label or label == 'label_2':
                normalized_scores['positive'] = confidence
            elif 'neg' in label or label == 'label_0':
                normalized_scores['negative'] = confidence  
            elif 'neu' in label or label == 'label_1':
                normalized_scores['neutral'] = confidence
            else:
                # Handle other label formats
                normalized_scores[label] = confidence
        
        # Ensure we have all three basic sentiments
        if 'positive' not in normalized_scores:
            normalized_scores['positive'] = 0.0
        if 'negative' not in normalized_scores:
            normalized_scores['negative'] = 0.0
        if 'neutral' not in normalized_scores:
            normalized_scores['neutral'] = 0.0
        
        # Determine primary sentiment
        primary_sentiment = max(normalized_scores, key=normalized_scores.get)
        primary_confidence = normalized_scores[primary_sentiment]
        
        return {
            'label': primary_sentiment,
            'confidence': primary_confidence,
            'all_scores': normalized_scores
        }


class SentimentAggregationInput(BaseModel):
    """Input schema for sentiment aggregation."""
    sentiment_results: List[Dict[str, Any]] = Field(description="List of sentiment analysis results")
    category: str = Field(description="Category to aggregate by")
    time_period: Optional[str] = Field(default="day", description="Time period: hour, day, week")


class SentimentAggregationTool(BaseTool):
    """Tool for aggregating sentiment results by category and time."""
    
    name = "sentiment_aggregator"
    description = "Aggregate sentiment results by category and time period"
    args_schema = SentimentAggregationInput
    
    def _run(self, sentiment_results: List[Dict[str, Any]], category: str, time_period: str = "day") -> Dict[str, Any]:
        """Aggregate sentiment results."""
        if not sentiment_results:
            return {
                'category': category,
                'time_period': time_period,
                'aggregated_sentiment': {'positive': 0.0, 'neutral': 0.0, 'negative': 0.0},
                'post_count': 0,
                'confidence': 0.0,
                'trend': 'neutral'
            }
        
        # Aggregate scores
        total_positive = 0.0
        total_negative = 0.0
        total_neutral = 0.0
        total_confidence = 0.0
        count = 0
        
        for result in sentiment_results:
            if 'all_scores' in result:
                scores = result['all_scores']
                total_positive += scores.get('positive', 0.0)
                total_negative += scores.get('negative', 0.0)
                total_neutral += scores.get('neutral', 0.0)
                total_confidence += result.get('confidence', 0.0)
                count += 1
        
        if count > 0:
            avg_positive = total_positive / count
            avg_negative = total_negative / count
            avg_neutral = total_neutral / count
            avg_confidence = total_confidence / count
        else:
            avg_positive = avg_negative = avg_neutral = avg_confidence = 0.0
        
        # Determine overall trend
        if avg_positive > avg_negative and avg_positive > avg_neutral:
            trend = 'positive'
        elif avg_negative > avg_positive and avg_negative > avg_neutral:
            trend = 'negative'
        else:
            trend = 'neutral'
        
        return {
            'category': category,
            'time_period': time_period,
            'aggregated_sentiment': {
                'positive': round(avg_positive, 3),
                'neutral': round(avg_neutral, 3),
                'negative': round(avg_negative, 3)
            },
            'post_count': count,
            'confidence': round(avg_confidence, 3),
            'trend': trend
        }


class BatchSentimentAnalysisInput(BaseModel):
    """Input schema for batch sentiment analysis."""
    posts_data: List[Dict[str, Any]] = Field(description="List of posts with content and metadata")


class BatchSentimentAnalysisTool(BaseTool):
    """Tool for batch sentiment analysis of posts."""
    
    name = "batch_sentiment_analyzer"
    description = "Analyze sentiment for multiple posts with category-specific models"
    args_schema = BatchSentimentAnalysisInput
    
    def __init__(self):
        super().__init__()
        self.sentiment_tool = SentimentAnalysisTool()
        self.aggregation_tool = SentimentAggregationTool()
    
    def _run(self, posts_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze sentiment for batch of posts."""
        results = {
            'individual_results': [],
            'category_aggregations': {},
            'overall_aggregation': None
        }
        
        # Group posts by category
        posts_by_category = defaultdict(list)
        all_texts = []
        all_posts = []
        
        for post in posts_data:
            category = post.get('category', 'general')
            posts_by_category[category].append(post)
            all_texts.append(post['content'])
            all_posts.append(post)
        
        # Analyze sentiment for each category
        for category, category_posts in posts_by_category.items():
            try:
                # Determine best model for category
                model_name = self._select_model_for_category(category)
                
                # Extract texts
                texts = [post['content'] for post in category_posts]
                
                # Analyze sentiment
                sentiment_results = self.sentiment_tool._run(texts, model_name)
                
                # Add post metadata to results
                for i, result in enumerate(sentiment_results):
                    result.update({
                        'post_id': category_posts[i].get('source_id'),
                        'category': category,
                        'source': category_posts[i].get('source'),
                        'published_at': category_posts[i].get('published_at')
                    })
                
                results['individual_results'].extend(sentiment_results)
                
                # Aggregate by category
                category_aggregation = self.aggregation_tool._run(
                    sentiment_results, category
                )
                results['category_aggregations'][category] = category_aggregation
                
            except Exception as e:
                print(f"Error processing category {category}: {e}")
        
        # Overall aggregation
        if results['individual_results']:
            overall_aggregation = self.aggregation_tool._run(
                results['individual_results'], 'overall'
            )
            results['overall_aggregation'] = overall_aggregation
        
        return results
    
    def _select_model_for_category(self, category: str) -> str:
        """Select appropriate model for category."""
        category_model_mapping = {
            'finance': 'financial',
            'crypto': 'crypto', 
            'technology': 'general',
            'politics': 'general',
            'healthcare': 'general',
            'entertainment': 'general',
            'sports': 'general'
        }
        
        return category_model_mapping.get(category, 'general')


class MockSentimentModel:
    """Mock sentiment model for development."""
    
    def __call__(self, text: str) -> Dict[str, Any]:
        """Mock sentiment analysis."""
        import random
        
        # Generate mock sentiment scores
        positive = random.uniform(0.1, 0.9)
        negative = random.uniform(0.1, 0.9 - positive)
        neutral = 1.0 - positive - negative
        
        scores = {
            'positive': positive,
            'negative': negative, 
            'neutral': neutral
        }
        
        primary_sentiment = max(scores, key=scores.get)
        
        return {
            'label': primary_sentiment,
            'confidence': scores[primary_sentiment],
            'all_scores': scores
        }