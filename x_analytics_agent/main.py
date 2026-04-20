"""
X-Analytics Agent
AI-powered analytics for X/Twitter accounts
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
import sqlite3
import json
from datetime import datetime, timedelta
import asyncio

app = FastAPI(title="X-Analytics Agent", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Database setup
def init_db():
    conn = sqlite3.connect('analytics.db')
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS posts (
            id TEXT PRIMARY KEY,
            content TEXT,
            posted_at TIMESTAMP,
            likes INTEGER,
            replies INTEGER,
            reposts INTEGER,
            impressions INTEGER,
            engagement_rate REAL
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS insights (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            generated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            insight_type TEXT,
            content TEXT,
            confidence REAL
        )
    ''')
    conn.commit()
    conn.close()

init_db()

class Post(BaseModel):
    id: str
    content: str
    posted_at: datetime
    likes: int
    replies: int
    reposts: int
    impressions: int

class AnalyticsResponse(BaseModel):
    total_posts: int
    avg_engagement_rate: float
    best_posting_times: List[str]
    top_performing_hashtags: List[str]
    growth_trend: str
    ai_insights: List[str]

@app.get("/")
async def root():
    return {"message": "X-Analytics Agent API", "version": "1.0.0"}

@app.post("/posts", response_model=dict)
async def add_post(post: Post):
    conn = sqlite3.connect('analytics.db')
    c = conn.cursor()
    engagement_rate = ((post.likes + post.replies + post.reposts) / post.impressions * 100) if post.impressions > 0 else 0
    c.execute('''
        INSERT OR REPLACE INTO posts 
        (id, content, posted_at, likes, replies, reposts, impressions, engagement_rate)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ''', (post.id, post.content, post.posted_at, post.likes, post.replies, post.reposts, post.impressions, engagement_rate))
    conn.commit()
    conn.close()
    return {"status": "success", "id": post.id}

@app.get("/analytics", response_model=AnalyticsResponse)
async def get_analytics(days: int = 30):
    conn = sqlite3.connect('analytics.db')
    c = conn.cursor()
    
    # Get posts from last N days
    cutoff = datetime.now() - timedelta(days=days)
    c.execute('''
        SELECT COUNT(*), AVG(engagement_rate), 
               AVG(likes), AVG(replies), AVG(reposts)
        FROM posts WHERE posted_at > ?
    ''', (cutoff,))
    
    result = c.fetchone()
    total_posts = result[0] or 0
    avg_engagement = round(result[1] or 0, 2)
    
    # Analyze best posting times
    c.execute('''
        SELECT strftime('%H', posted_at) as hour, AVG(engagement_rate) as avg_eng
        FROM posts WHERE posted_at > ?
        GROUP BY hour ORDER BY avg_eng DESC LIMIT 5
    ''', (cutoff,))
    best_times = [f"{row[0]}:00" for row in c.fetchall()]
    
    # Extract hashtags
    c.execute('SELECT content FROM posts WHERE posted_at > ?', (cutoff,))
    posts = c.fetchall()
    hashtags = {}
    for post in posts:
        words = post[0].split()
        for word in words:
            if word.startswith('#'):
                hashtags[word] = hashtags.get(word, 0) + 1
    top_hashtags = sorted(hashtags.items(), key=lambda x: x[1], reverse=True)[:5]
    
    # Calculate growth trend
    c.execute('''
        SELECT date(posted_at) as day, AVG(engagement_rate)
        FROM posts WHERE posted_at > ?
        GROUP BY day ORDER BY day
    ''', (cutoff,))
    daily_rates = c.fetchall()
    
    trend = "stable"
    if len(daily_rates) > 7:
        first_week = sum(r[1] for r in daily_rates[:7]) / 7
        last_week = sum(r[1] for r in daily_rates[-7:]) / 7
        if last_week > first_week * 1.1:
            trend = "growing 📈"
        elif last_week < first_week * 0.9:
            trend = "declining 📉"
    
    # AI-generated insights (mock for now)
    insights = [
        f"Your engagement rate is {avg_engagement}%, which is {'above' if avg_engagement > 2 else 'below'} average",
        f"Best posting times: {', '.join(best_times[:3])}",
        f"Your account is {trend}",
        "Consider posting more visual content for higher engagement"
    ]
    
    conn.close()
    
    return AnalyticsResponse(
        total_posts=total_posts,
        avg_engagement_rate=avg_engagement,
        best_posting_times=best_times,
        top_performing_hashtags=[h[0] for h in top_hashtags],
        growth_trend=trend,
        ai_insights=insights
    )

@app.get("/dashboard")
async def dashboard():
    """Serve the Streamlit dashboard"""
    return {"message": "Run 'streamlit run dashboard.py' to view the dashboard"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
