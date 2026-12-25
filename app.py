import streamlit as st
import requests
import pandas as pd
from scipy.stats import poisson
from datetime import datetime, timedelta

st.set_page_config(page_title="Football AI Predictor", page_icon="⚽", layout="centered")

st.title("⚽ AI Football Match Predictor")
st.write("বড় লিগের লাইভ ও আসন্ন ম্যাচ সিলেক্ট করুন এবং অটোমেটিক গাণিতিক প্রেডিকশন দেখুন।")

api_key = st.secrets.get("FOOTBALL_DATA_KEY", "").strip()
if not api_key:
    api_key = st.text_input("আপনার Football-Data.org API Token দিন:", type="password").strip()

if not api_key:
    st.warning("অনুগ্রহ করে আপনার Football-Data.org API Token প্রদান করুন।")
    st.stop()

HEADERS = {'X-Auth-Token': api_key}
BASE_URL = "https://" + "api.football-data.org/v4"

LEAGUES = {
    "🏴󠁧󠁢󠁥󠁮󠁧󠁿 Premier League (England)": "PL",
    "🇪🇸 La Liga (Spain)": "PD",
    "🇩🇪 Bundesliga (Germany)": "BL1",
    "🇮🇹 Serie A (Italy)": "SA",
    "🇫🇷 Ligue 1 (France)": "FL1",
    "🏆 UEFA Champions League": "CL",
    "🇳🇱 Eredivisie (Netherlands)": "DED",
    "🇧🇷 Brasileirão Serie A": "BSA"
}

@st.cache_data(ttl=1800)
def get_upcoming_matches(league_code):
    today = datetime.utcnow().strftime('%Y-%m-%d')
    next_days = (datetime.utcnow() + timedelta(days=10)).strftime('%Y-%m-%d')
    url = f"{BASE_URL}/competitions/{league_code}/matches?dateFrom={today}&dateTo={next_days}"
    res = requests.get(url, headers=HEADERS)
    if res.status_code != 200:
        return [], f"Error {res.status_code}: API Token সঠিক কি না চেক করুন।"
    return res.json().get('matches', []), None

@st.cache_data(ttl=3600)
def get_team_recent_goals(team_id):
    url = f"{BASE_URL}/teams/{team_id}/matches?status=FINISHED&limit=15"
    res = requests.get(url, headers=HEADERS)
    if res.status_code != 200:
        return None
    matches = res.json().get('matches', [])
    
    scored, conceded, count = 0, 0, 0
    for m in matches:
        score = m.get('score', {}).get('fullTime', {})
        h_goals = score.get('home')
        a_goals = score.get('away')
        if h_goals is not None and a_goals is not None:
            if m['homeTeam']['id'] == team_id:
                scored += h_goals
                conceded += a_goals
            else:
                scored += a_goals
                conceded += h_goals
            count += 1
            
    if count == 0:
        return None
    return {"avg_scored": scored / count, "avg_conceded": conceded / count, "matches": count}

def predict_match(h_data, a_data):
    home_xg = (h_data['avg_scored'] + a_data['avg_conceded']) / 2
    away_xg = (a_data['avg_scored'] + h_data['avg_conceded']) / 2
    
    home_probs = [poisson.pmf(i, home_xg) for i in range(7)]
    away_probs = [poisson.pmf(i, away_xg) for i in range(7)]
    
    home_win, draw, away_win, over_25, btts = 0.0, 0.0, 0.0, 0.0, 0.0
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
            if (h + a) > 2.5:
                over_25 += prob
            if h > 0 and a > 0:
                btts += prob
                
    total = home_win + draw + away_win
    return {
        "home_win": (home_win / total) * 100,
        "draw": (draw / total) * 100,
        "away_win": (away_win / total) * 100,
        "over_25": (over_25 / total) * 100,
        "btts": (btts / total) * 100,
        "home_xg": home_xg,
        "away_xg": away_xg,
        "best_score": f"{best_score[0]} - {best_score[1]}"
    }

selected_league = st.selectbox("১. লিগ নির্বাচন করুন:", list(LEAGUES.keys()))
league_code = LEAGUES[selected_league]

with st.spinner("আসন্ন ম্যাচের তালিকা লোড হচ্ছে..."):
    matches, err = get_upcoming_matches(league_code)

if err:
    st.error(err)
elif not matches:
    st.info("আগামী ১০ দিনে এই লিগে কোনো নির্ধারিত ম্যাচ নেই। অন্য একটি লিগ সিলেক্ট করুন।")
else:
    match_dict = {}
    for m in matches:
        h_name = m['homeTeam']['name']
        a_name = m['awayTeam']['name']
        date_str = m['utcDate'][:10]
        label = f"{h_name} vs {a_name} ({date_str})"
        match_dict[label] = m

    selected_label = st.selectbox("২. ম্যাচ নির্বাচন করুন:", list(match_dict.keys()))
    
    if st.button("🔮 এআই প্রেডিকশন দেখুন", use_container_width=True):
        m_info = match_dict[selected_label]
        h_id = m_info['homeTeam']['id']
        a_id = m_info['awayTeam']['id']
        h_name = m_info['homeTeam']['name']
        a_name = m_info['awayTeam']['name']
        
        with st.spinner(f"{h_name} এবং {a_name}-এর সাম্প্রতিক ১৫টি ম্যাচ বিশ্লেষণ করা হচ্ছে..."):
            h_stats = get_team_recent_goals(h_id)
            a_stats = get_team_recent_goals(a_id)
            
        if h_stats and a_stats:
            res = predict_match(h_stats, a_stats)
            st.success("বিশ্লেষণ সম্পন্ন হয়েছে!")
            
            col1, col2, col3 = st.columns(3)
            col1.metric(f"{h_name} জয়", f"{res['home_win']:.1f}%")
            col2.metric("ড্র (Draw)", f"{res['draw']:.1f}%")
            col3.metric(f"{a_name} জয়", f"{res['away_win']:.1f}%")
            
            st.divider()
            st.subheader("📊 বিস্তারিত প্রেডিকশন ও গোল সম্ভাবনা")
            c1, c2 = st.columns(2)
            c1.metric("সম্ভাব্য স্কোরলাইন", res['best_score'])
            c2.metric("Over 2.5 গোল", f"{res['over_25']:.1f}%")
            
            st.write(f"**উভয় দল গোল করবে (BTTS - Yes):** `{res['btts']:.1f}%`")
            st.write(f"**এক্সপেক্টেড গোল (xG):** {h_name} (`{res['home_xg']:.2f}`) — {a_name} (`{res['away_xg']:.2f}`)")
        else:
            st.error("এই দলগুলোর সাম্প্রতিক ম্যাচের পর্যাপ্ত ডেটা পাওয়া যায়নি।")
