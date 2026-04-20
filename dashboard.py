import streamlit as st
import requests
import pandas as pd
import plotly.express as px
from datetime import datetime, timedelta

st.set_page_config(
    page_title="X-Analytics Agent",
    page_icon="📊",
    layout="wide"
)

st.title("📊 X-Analytics Agent")
st.markdown("AI-powered analytics for your X/Twitter account")

# Sidebar
st.sidebar.header("Settings")
api_url = st.sidebar.text_input("API URL", "http://localhost:8000")
days = st.sidebar.slider("Analysis Period (days)", 7, 90, 30)

# Main content
col1, col2, col3 = st.columns(3)

try:
    response = requests.get(f"{api_url}/analytics?days={days}")
    if response.status_code == 200:
        data = response.json()
        
        with col1:
            st.metric("Total Posts", data['total_posts'])
        with col2:
            st.metric("Avg Engagement", f"{data['avg_engagement_rate']:.2f}%")
        with col3:
            st.metric("Trend", data['growth_trend'])
        
        # Best posting times
        st.subheader("⏰ Best Posting Times")
        times_df = pd.DataFrame({
            'Hour': data['best_posting_times'],
            'Engagement': range(len(data['best_posting_times']), 0, -1)
        })
        fig = px.bar(times_df, x='Hour', y='Engagement', color='Engagement',
                     color_continuous_scale='viridis')
        st.plotly_chart(fig, use_container_width=True)
        
        # Top hashtags
        if data['top_performing_hashtags']:
            st.subheader("#️⃣ Top Performing Hashtags")
            hashtags_text = " ".join([f"`{tag}`" for tag in data['top_performing_hashtags']])
            st.markdown(hashtags_text)
        
        # AI Insights
        st.subheader("🤖 AI Insights")
        for insight in data['ai_insights']:
            st.info(insight)
    else:
        st.error("Failed to fetch analytics. Make sure the API is running.")
        
except requests.exceptions.ConnectionError:
    st.error("Cannot connect to API. Please ensure the server is running on port 8000.")
    st.code("python -m x_analytics_agent.main", language="bash")

# Footer
st.markdown("---")
st.markdown("Built with ❤️ by aiordiy")
