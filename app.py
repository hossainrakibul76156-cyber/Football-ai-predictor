import streamlit as st
import requests
import pandas as pd
from scipy.stats import poisson
from datetime import datetime, timedelta

st.set_page_config(page_title="Football AI Predictor", page_icon="⚽", layout="centered")

st.title("⚽ AI Football Match Predictor")
st.write("বড় লিগের অটোমেটিক প্রেডিকশন এবং ছোট ঘরোয়া কাপের কাস্টম বিশ্লেষণ।")

# প্রেডিকশন ক্যালকুলেশন ফাংশন (উভয় ট্যাবের জন্য)
def calculate_prediction(home_for, home_against, away_for, away_against):
    home_xg = (home_for + away_against) / 2
    away_xg = (away_for + home_against) / 2
    
    home_probs = [poisson.pmf(i, home_xg) for i in range(8)]
    away_probs = [poisson.pmf(i, away_xg) for i in range(8)]
    
    home_win, draw, away_win = 0.0, 0.0, 0.0
    over_15, over_25, over_35, btts = 0.0, 0.0, 0.0, 0.0
    best_score = (0, 0)
    max_prob = 0.0
    total_prob = 0.0
    
    for h in range(8):
        for a in range(8):
            prob = home_probs[h] * away_probs[a]
            total_prob += prob
            if prob > max_prob:
                max_prob = prob
                best_score = (h, a)
            if h > a:
                home_win += prob
            elif h == a:
                draw += prob
            else:
                away_win += prob
            if (h + a) > 1.5:
                over_15 += prob
            if (h + a) > 2.5:
                over_25 += prob
            if (h + a) > 3.5:
                over_35 += prob
            if h > 0 and a > 0:
                btts += prob
                
    o15 = (over_15 / total_prob) * 100
    o25 = (over_25 / total_prob) * 100
    o35 = (over_35 / total_prob) * 100
    
    return {
        "home_win": (home_win / total_prob) * 100,
        "draw": (draw / total_prob) * 100,
        "away_win": (away_win / total_prob) * 100,
        "over_15": o15,
        "under_15": 100 - o15,
        "over_25": o25,
        "under_25": 100 - o25,
        "over_35": o35,
        "under_35": 100 - o35,
        "btts_yes": (btts / total_prob) * 100,
        "btts_no": 100 - ((btts / total_prob) * 100),
        "home_xg": home_xg,
        "away_xg": away_xg,
        "best_score": f"{best_score[0]} - {best_score[1]}"
    }

def display_results(h_name, a_name, res):
    st.success("বিশ্লেষণ সম্পন্ন হয়েছে!")
    col1, col2, col3 = st.columns(3)
    col1.metric(f"{h_name} জয়", f"{res['home_win']:.1f}%")
    col2.metric("ড্র (Draw)", f"{res['draw']:.1f}%")
    col3.metric(f"{a_name} জয়", f"{res['away_win']:.1f}%")
    
    st.divider()
    st.subheader("⚽ ওভার / আন্ডার (Over / Under) গোল")
    ou_df = pd.DataFrame({
        "গোল লাইন": ["1.5 গোল", "2.5 গোল", "3.5 গোল"],
        "Over (বেশি)": [f"{res['over_15']:.1f}%", f"{res['over_25']:.1f}%", f"{res['over_35']:.1f}%"],
        "Under (কম)": [f"{res['under_15']:.1f}%", f"{res['under_25']:.1f}%", f"{res['under_35']:.1f}%"]
    })
    st.table(ou_df)
    
    st.subheader("📊 অন্যান্য গুরুত্বপূর্ণ তথ্য")
    c1, c2 = st.columns(2)
    c1.metric("সম্ভাব্য স্কোরলাইন", res['best_score'])
    c2.metric("BTTS (উভয় দল গোল)", f"Yes: {res['btts_yes']:.1f}% | No: {res['btts_no']:.1f}%")
    st.write(f"**এক্সপেক্টেড গোল (xG):** {h_name} (`{res['home_xg']:.2f}`) — {a_name} (`{res['away_xg']:.2f}`)")

# দুটি আলাদা ট্যাব তৈরি
tab1, tab2 = st.tabs(["🌍 বড় লিগ ও কাপ (অটো)", "🏆 ছোট কাপ (বাংলাদেশ/কাতার/ইতালি)"])

# ================= ট্যাব ১: অটোমেটিক বড় লিগ ও কাপ =================
with tab1:
    api_key = st.secrets.get("FOOTBALL_DATA_KEY", "").strip()
    if not api_key:
        api_key = st.text_input("আপনার Football-Data.org API Token দিন:", type="password").strip()

    if not api_key:
        st.warning("অনুগ্রহ করে আপনার Football-Data.org API Token প্রদান করুন।")
    else:
        HEADERS = {'X-Auth-Token': api_key}
        BASE_URL = "https://" + "api.football-data.org/v4"

        LEAGUES = {
            "🏴󠁧󠁢󠁥󠁮󠁧󠁿 Premier League (England)": "PL",
            "🏆 FA Cup (England)": "FAC",
            "🏴󠁧󠁢󠁥󠁮󠁧󠁿 EFL Championship": "ELC",
            "🇪🇸 La Liga (Spain)": "PD",
            "🇩🇪 Bundesliga (Germany)": "BL1",
            "🇮🇹 Serie A (Italy)": "SA",
            "🇫🇷 Ligue 1 (France)": "FL1",
            "🏆 UEFA Champions League": "CL",
            "🇵🇹 Primeira Liga (Portugal)": "PPL",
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
                return [], f"Error {res.status_code}: API Token চেক করুন।"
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
                h_goals, a_goals = score.get('home'), score.get('away')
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
            return {"avg_scored": scored / count, "avg_conceded": conceded / count}

        selected_league = st.selectbox("১. লিগ বা কাপ নির্বাচন করুন:", list(LEAGUES.keys()))
        league_code = LEAGUES[selected_league]

        with st.spinner("ম্যাচের তালিকা লোড হচ্ছে..."):
            matches, err = get_upcoming_matches(league_code)

        if err:
            st.error(err)
        elif not matches:
            st.info("আগামী ১০ দিনে এই প্রতিযোগিতায় কোনো নির্ধারিত ম্যাচ নেই।")
        else:
            match_dict = {f"{m['homeTeam']['name']} vs {m['awayTeam']['name']} ({m['utcDate'][:10]})": m for m in matches}
            selected_label = st.selectbox("২. ম্যাচ নির্বাচন করুন:", list(match_dict.keys()))
            
            if st.button("🔮 এআই প্রেডিকশন দেখুন", key="auto_btn", use_container_width=True):
                m_info = match_dict[selected_label]
                h_id, a_id = m_info['homeTeam']['id'], m_info['awayTeam']['id']
                h_name, a_name = m_info['homeTeam']['name'], m_info['awayTeam']['name']
                
                with st.spinner("সাম্প্রতিক ফর্ম বিশ্লেষণ করা হচ্ছে..."):
                    h_stats = get_team_recent_goals(h_id)
                    a_stats = get_team_recent_goals(a_id)
                    
                if h_stats and a_stats:
                    res = calculate_prediction(h_stats['avg_scored'], h_stats['avg_conceded'], a_stats['avg_scored'], a_stats['avg_conceded'])
                    display_results(h_name, a_name, res)
                else:
                    st.error("এই দলগুলোর পর্যাপ্ত ডেটা পাওয়া যায়নি।")

# ================= ট্যাব ২: ছোট কাপ ও ঘরোয়া লিগ (Flashscore ডেটা দিয়ে) =================
with tab2:
    st.info("💡 বাংলাদেশ ফেডারেশন কাপ, কাতার কাপ, ইতালি কাপ বা আলজেরিয়া কাপের জন্য Flashscore দেখে নিচের ঘরগুলো পূরণ করুন।")
    
    num_matches = st.slider("কতটি শেষ ম্যাচের হিসাব দিচ্ছেন?", min_value=3, max_value=10, value=5)
    
    col_h, col_a = st.columns(2)
    with col_h:
        st.subheader("🏠 হোম টিম")
        m_home_name = st.text_input("হোম দলের নাম:", value="Bashundhara Kings")
        h_scored_total = st.number_input(f"শেষ {num_matches} ম্যাচে মোট গোল করেছে:", min_value=0, max_value=50, value=9, key="hs")
        h_conceded_total = st.number_input(f"শেষ {num_matches} ম্যাচে মোট গোল খেয়েছে:", min_value=0, max_value=50, value=4, key="hc")
        
    with col_a:
        st.subheader("✈️ অ্যাওয়ে টিম")
        m_away_name = st.text_input("অ্যাওয়ে দলের নাম:", value="Abahani Limited")
        a_scored_total = st.number_input(f"শেষ {num_matches} ম্যাচে মোট গোল করেছে:", min_value=0, max_value=50, value=7, key="as")
        a_conceded_total = st.number_input(f"শেষ {num_matches} ম্যাচে মোট গোল খেয়েছে:", min_value=0, max_value=50, value=5, key="ac")

    if st.button("🔮 কাস্টম ম্যাচ প্রেডিকশন দেখুন", key="manual_btn", use_container_width=True):
        res_manual = calculate_prediction(
            h_scored_total / num_matches,
            h_conceded_total / num_matches,
            a_scored_total / num_matches,
            a_conceded_total / num_matches
        )
        display_results(m_home_name, m_away_name, res_manual)
