import streamlit as st
import requests
import pandas as pd
from scipy.stats import poisson
from datetime import datetime, timedelta

st.set_page_config(page_title="Football AI Predictor", page_icon="⚽", layout="centered")

st.title("⚽ AI Football Match Predictor")
st.write("বড় লিগের ম্যাচ সিলেক্ট করুন এবং অটোমেটিক গাণিতিক প্রেডিকশন দেখুন।")

api_key = st.secrets.get("API_FOOTBALL_KEY", "").strip()
if not api_key:
    api_key = st.text_input("আপনার API-Football Key দিন:", type="password").strip()

if not api_key:
    st.warning("অনুগ্রহ করে আপনার API-Football Key প্রদান করুন।")
    st.stop()

HEADERS = {
    'x-apisports-key': api_key
}
BASE_URL = "https://" + "v3.football." + "api-sports.io"

LEAGUES = {
    "🏴󠁧󠁢󠁥󠁮󠁧󠁿 Premier League (England)": 39,
    "🇪🇸 La Liga (Spain)": 140,
    "🇩🇪 Bundesliga (Germany)": 78,
    "🇮🇹 Serie A (Italy)": 135,
    "🇫🇷 Ligue 1 (France)": 61,
    "🏆 UEFA Champions League": 2,
    "🇧🇷 Brasileirão Serie A": 71,
    "🇳🇱 Eredivisie (Netherlands)": 88
}

@st.cache_data(ttl=3600)
def get_upcoming_fixtures(league_id):
    today = datetime.utcnow().strftime('%Y-%m-%d')
    next_week = (datetime.utcnow() + timedelta(days=7)).strftime('%Y-%m-%d')
    current_year = datetime.utcnow().year
    season = current_year if datetime.utcnow().month >= 7 else current_year - 1
    
    url = f"{BASE_URL}/fixtures?league={league_id}&season={season}&from={today}&to={next_week}"
    response = requests.get(url, headers=HEADERS)
    if response.status_code != 200:
        return [], season, f"API Error: {response.status_code}"
    res = response.json()
    if res.get('errors'):
        return [], season, str(res['errors'])
    return res.get('response', []), season, None

@st.cache_data(ttl=86400)
def get_team_stats(league_id, season, team_id):
    url = f"{BASE_URL}/teams/statistics?league={league_id}&season={season}&team={team_id}"
    response = requests.get(url, headers=HEADERS)
    if response.status_code != 200:
        return {}
    return response.json().get('response', {})

def predict_match(home_stats, away_stats):
    try:
        home_for = float(home_stats['goals']['for']['average']['home'])
        home_against = float(home_stats['goals']['against']['average']['home'])
        
        away_for = float(away_stats['goals']['for']['average']['away'])
        away_against = float(away_stats['goals']['against']['average']['away'])
        
        home_xg = (home_for + away_against) / 2
        away_xg = (away_for + home_against) / 2
        
        home_probs = [poisson.pmf(i, home_xg) for i in range(7)]
        away_probs = [poisson.pmf(i, away_xg) for i in range(7)]
        
        home_win, draw, away_win = 0.0, 0.0, 0.0
        best_score = (0, 0)
        max_prob = 0.0
        
        for h in range(7):
            for a in range(7):
                prob = home_probs[h] * away_probs[a]
                if prob > max_prob:
                    max_prob = prob
                    best_score = (h, a)
                if h > a:
                    home_win += prob
                elif h == a:
                    draw += prob
                else:
                    away_win += prob
                    
        total = home_win + draw + away_win
        return {
            "home_win": (home_win / total) * 100,
            "draw": (draw / total) * 100,
            "away_win": (away_win / total) * 100,
            "home_xg": home_xg,
            "away_xg": away_xg,
            "best_score": f"{best_score[0]} - {best_score[1]}"
        }
    except Exception:
        return None

selected_league_name = st.selectbox("১. লিগ নির্বাচন করুন:", list(LEAGUES.keys()))
league_id = LEAGUES[selected_league_name]

with st.spinner("আসন্ন ম্যাচের তালিকা লোড হচ্ছে..."):
    fixtures, season, err_msg = get_upcoming_fixtures(league_id)

if err_msg:
    st.error(f"ডেটা আনতে সমস্যা হয়েছে: {err_msg}")
elif not fixtures:
    st.info("আগামী ৭ দিনে এই লিগে কোনো নির্ধারিত ম্যাচ পাওয়া যায়নি। অন্য একটি লিগ সিলেক্ট করে দেখুন।")
else:
    match_options = {}
    for f in fixtures:
        home_name = f['teams']['home']['name']
        away_name = f['teams']['away']['name']
        match_date = f['fixture']['date'][:10]
        label = f"{home_name} vs {away_name} ({match_date})"
        match_options[label] = f

    selected_match_label = st.selectbox("২. ম্যাচ নির্বাচন করুন:", list(match_options.keys()))
    
    if st.button("🔮 এআই প্রেডিকশন দেখুন", use_container_width=True):
        match_data = match_options[selected_match_label]
        home_id = match_data['teams']['home']['id']
        away_id = match_data['teams']['away']['id']
        home_name = match_data['teams']['home']['name']
        away_name = match_data['teams']['away']['name']
        
        with st.spinner(f"{home_name} এবং {away_name}-এর সাম্প্রতিক ডেটা বিশ্লেষণ করা হচ্ছে..."):
            h_stats = get_team_stats(league_id, season, home_id)
            a_stats = get_team_stats(league_id, season, away_id)
            result = predict_match(h_stats, a_stats)
            
        if result:
            st.success("বিশ্লেষণ সম্পন্ন হয়েছে!")
            col1, col2, col3 = st.columns(3)
            col1.metric(f"{home_name} জয়", f"{result['home_win']:.1f}%")
            col2.metric("ড্র (Draw)", f"{result['draw']:.1f}%")
            col3.metric(f"{away_name} জয়", f"{result['away_win']:.1f}%")
            
            st.divider()
            st.subheader("📊 বিস্তারিত গাণিতিক অনুমান")
            st.write(f"**সম্ভাব্য সঠিক স্কোর (Most Likely Score):** `{result['best_score']}`")
            st.write(f"**এক্সপেক্টেড গোল (xG):** {home_name} (`{result['home_xg']:.2f}`) — {away_name} (`{result['away_xg']:.2f}`)")
        else:
            st.error("এই ম্যাচের পর্যাপ্ত পরিসংখ্যান ডেটা API-তে পাওয়া যায়নি।")
