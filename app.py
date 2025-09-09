import re
import json
import pandas as pd
import streamlit as st

# from backend.semantic_scholar import targeted_search
from backend.reports import build_achievement_report
from backend.resume import extract_pdf_text, evaluate_resume
from backend.twitter import fetch_tweets, summarize_trends
from frontend.theme import inject_global_css, header
from frontend.navigation import create_sidebar_navigation, create_sidebar_settings, create_sidebar_export
from frontend.home import render_home_page
from frontend.targeted_search import render_targeted_search_page, apply_targeted_search_styles
from frontend.achievement_report import render_achievement_report_page, apply_achievement_report_styles
from frontend.trend_radar import render_trend_radar_page, apply_trend_radar_styles
from frontend.resume_evaluation import render_resume_evaluation_page, apply_resume_evaluation_styles


st.set_page_config(page_title="Talent Copilot HR", page_icon="🎯", layout="wide", initial_sidebar_state="expanded")
inject_global_css()

# Session defaults
st.session_state.setdefault("search_results", pd.DataFrame())
st.session_state.setdefault("current_report", {})
st.session_state.setdefault("evaluation_result", {})
st.session_state.setdefault("trends_data", [])
st.session_state.setdefault("trends_summary", "")

# Create sidebar components
page = create_sidebar_navigation()
openai_key, search_api_key, twitter_bearer = create_sidebar_settings()
create_sidebar_export()

# Store API keys in session state for use across the app
st.session_state.setdefault("openai_api_key", "")
st.session_state.setdefault("search_api_key", "")
st.session_state.setdefault("twitter_bearer", "")

# Update session state with current values
if openai_key:
    st.session_state.openai_api_key = openai_key
if search_api_key:
    st.session_state.search_api_key = search_api_key
if twitter_bearer:
    st.session_state.twitter_bearer = twitter_bearer

# Page content based on selection
if page == "🏠 Home":
    render_home_page()

elif page == "🔍 Targeted Search":
    apply_targeted_search_styles()
    render_targeted_search_page()

elif page == "📊 Achievement Report":
    apply_achievement_report_styles()
    render_achievement_report_page()

elif page == "📄 Resume Evaluation":
    import json
    import streamlit as st
    apply_resume_evaluation_styles()
    render_resume_evaluation_page()
    
elif page == "📈 Trend Radar":
    apply_trend_radar_styles()
    render_trend_radar_page()


