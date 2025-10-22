from langchain_core.tools import tool
from typing import List, Dict

@tool
def get_market_sentiment(market_topic: str) -> Dict:
    """
    Analyze sentiment for a specific market or topic
    Args:
        market_topic: e.g., "Trump 2024 election chances"
    """
    # Actual implementation would:
    # 1. Search recent news/articles about the topic
    # 2. Run sentiment analysis on the content
    # 3. Aggregate results
    
    news_articles = search_news(market_topic)
    sentiment_scores = [analyze_sentiment(article) for article in news_articles]
    avg_sentiment = sum(sentiment_scores) / len(sentiment_scores)
    
    return {
        "topic": market_topic,
        "average_sentiment": avg_sentiment,
        "sentiment_label": "positive" if avg_sentiment >= 0.5 else "negative",
        "articles_analyzed": len(news_articles),
        "confidence": min(len(news_articles) / 10, 1.0)
    }

from typing import List, Dict
import requests

def search_news(market_topic: str) -> List[str]:
    """
    Search for recent news articles about a market topic.
    Returns a list of article snippets/previews.
    """

    news_library = {
        "trump elections": [
            "Recent polls show Trump leading in key swing states by 3-5 points",
            "Fundraising reports indicate Trump campaign raised $45M last quarter",
            "Debate performance analysis suggests improved messaging with suburban voters"
        ],
        "stocks": [
            "Federal Reserve signals potential rate cuts in Q4, markets rally 2%",
            "Tech earnings exceed expectations, led by AI-focused companies",
            "Market volatility index drops to 3-month low as investor confidence grows"
        ],
        "oil": [
            "OPEC+ announces production cuts of 1M barrels per day through year-end",
            "US crude inventories fall more than expected, Brent crude hits $85",
            "Geopolitical tensions in Middle East create supply chain concerns"
        ],
        "bitcoin": [
            "Institutional adoption accelerates with new ETF approvals",
            "Halving event scheduled for April 2024 reduces new supply by 50%",
            "Regulatory clarity improves as major economies establish frameworks"
        ]
    }
    
    # Case-insensitive search with fallback
    topic_lower = market_topic.lower()
    
    for key in news_library:
        if key in topic_lower or topic_lower in key:
            return news_library[key]
    
    # Default realistic response for unknown topics
    return [
        f"Market analysts are closely watching {market_title} developments",
        f"Trading volume for {market_title} has increased 15% this week",
        f"Expert opinions on {market_title} remain divided amid recent volatility"
    ]

def analyze_sentiment(text: str) -> float:
    """
    Simple hard-coded sentiment analysis.
    Returns -1.0 (negative) to 1.0 (positive)
    """
    text_lower = text.lower()
    
    # Simple keyword matching
    positive_words = ['bullish', 'rally', 'gain', 'growth', 'positive', 'strong', 'beat', 'win', 'approval', 'leading']
    negative_words = ['bearish', 'drop', 'fall', 'loss', 'negative', 'weak', 'miss', 'fail', 'rejection', 'trailing']
    
    positive_count = sum(1 for word in positive_words if word in text_lower)
    negative_count = sum(1 for word in negative_words if word in text_lower)
    
    if positive_count > negative_count:
        return 0.8  # Positive
    elif negative_count > positive_count:
        return -0.8  # Negative
    else:
        return 0.1  # Slightly positive neutral