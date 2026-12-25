import streamlit as st
import requests
import pandas as pd
from scipy.stats import poisson
from datetime import datetime, timedelta

st.set_page_config(page_title="Football AI Predictor", page_icon="⚽", layout="centered")

st.title("⚽ AI Football Match Predictor")
st.write("হোম ও অ্যাওয়ে আলাদা ফর্ম এবং দীর্ঘমেয়াদী ডেটা বিশ্লেষণকারী এআই মডেল।")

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

def display_results(h_name, a_name, res, info_text=""):
    st.success("বিশ্লেষণ সম্পন্ন হয়েছে!")
    if info_text:
        st.caption(info_text)
        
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

tab1, tab2 = st.tabs(["🌍 বড় লিগ ও কাপ (অটো ২৫ ম্যাচ)", "🏆 ছোট কাপ ও কাস্টম (১-১০০ ম্যাচ)"])

# ================= ট্যাব ১: অটোমেটিক ২৫ ম্যাচ ও হোম/অ্যাওয়ে ফর্ম =================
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
        def get_team_venue_goals(team_id, is_home=True):
            # শেষ ২৫টি ম্যাচ থেকে হোম বা অ্যাওয়ে আলাদা ফর্ম বের করা
            url = f"{BASE_URL}/teams/{team_id}/matches?status=FINISHED&limit=25"
            res = requests.get(url, headers=HEADERS)
            if res.status_code != 200:
                return None
            matches = res.json().get('matches', [])
            
            venue_scored, venue_conceded, venue_count = 0, 0, 0
            all_scored, all_conceded, all_count = 0, 0, 0
            
            for m in matches:
                score = m.get('score', {}).get('fullTime', {})
                h_goals, a_goals = score.get('home'), score.get('away')
                if h_goals is not None and a_goals is not None:
                    if m['homeTeam']['id'] == team_id:
                        all_scored += h_goals
                        all_conceded += a_goals
                        all_count += 1
                        if is_home:
                            venue_scored += h_goals
                            venue_conceded += a_goals
                            venue_count += 1
                    else:
                        all_scored += a_goals
                        all_conceded += h_goals
                        all_count += 1
                        if not is_home:
                            venue_scored += a_goals
                            venue_conceded += h_goals
                            venue_count += 1
                            
            if all_count == 0:
                return None
            # অন্তত ৪টি হোম/অ্যাওয়ে ম্যাচ থাকলে সেটির গড় নেবে, নাহলে সব ম্যাচের গড় নেবে
            if venue_count >= 4:
                return {"avg_scored": venue_scored / venue_count, "avg_conceded": venue_conceded / venue_count, "used": f"ঘরের/বাইরের মাঠের {venue_count} ম্যাচ"}
            return {"avg_scored": all_scored / all_count, "avg_conceded": all_conceded / all_count, "used": f"মোট {all_count} ম্যাচ"}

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
                
                with st.spinner("শেষ ২৫ ম্যাচ থেকে হোম ও অ্যাওয়ে ফর্ম বিশ্লেষণ করা হচ্ছে..."):
                    h_stats = get_team_venue_goals(h_id, is_home=True)
                    a_stats = get_team_venue_goals(a_id, is_home=False)
                    
                if h_stats and a_stats:
                    res = calculate_prediction(h_stats['avg_scored'], h_stats['avg_conceded'], a_stats['avg_scored'], a_stats['avg_conceded'])
                    info = f"হিসাবের ভিত্তি: {h_name} ({h_stats['used']}) এবং {a_name} ({a_stats['used']})"
                    display_results(h_name, a_name, res, info)
                else:
                    st.error("এই দলগুলোর পর্যাপ্ত ডেটা পাওয়া যায়নি।")

# ================= ট্যাব ২: ছোট কাপ ও কাস্টম ম্যাচ (১-১০০ ম্যাচ) =================
with tab2:
    st.info("💡 বাংলাদেশ, কাতার, ইতালি কাপ বা যেকোনো লিগের পয়েন্ট টেবিল (Overall বা Home/Away) দেখে নিচের ঘরগুলো পূরণ করুন।")
    
    col_h, col_a = st.columns(2)
    with col_h:
        st.subheader("🏠 হোম টিম")
        m_home_name = st.text_input("হোম দলের নাম:", value="", placeholder="যেমন: Bashundhara Kings")
        h_matches = st.number_input("হোম দল কয়টি ম্যাচ খেলেছে?", min_value=1, max_value=100, value=20, key="hm")
        h_scored_total = st.number_input("মোট গোল করেছে:", min_value=0, max_value=300, value=35, key="hs")
        h_conceded_total = st.number_input("মোট গোল খেয়েছে:", min_value=0, max_value=300, value=15, key="hc")
        
    with col_a:
        st.subheader("✈️ অ্যাওয়ে টিম")
        m_away_name = st.text_input("অ্যাওয়ে দলের নাম:", value="", placeholder="যেমন: Abahani Limited")
        a_matches = st.number_input("অ্যাওয়ে দল কয়টি ম্যাচ খেলেছে?", min_value=1, max_value=100, value=20, key="am")
        a_scored_total = st.number_input("মোট গোল করেছে:", min_value=0, max_value=300, value=28, key="as")
        a_conceded_total = st.number_input("মোট গোল খেয়েছে:", min_value=0, max_value=300, value=18, key="ac")

    if st.button("🔮 কাস্টম ম্যাচ প্রেডিকশন দেখুন",     if st.button("🔮 কাস্টম ম্যাচ প্রেডিকশন দেখুন", key="manual_btn", use_container_width=True):
        home_label = m_home_name if m_home_name.strip() else "Home Team"
        away_label = m_away_name if m_away_name.strip() else "Away Team"
        
        res_manual = calculate_prediction(
            h_scored_total / h_matches,
            h_conceded_total / h_matches,
            a_scored_total / a_matches,
            a_conceded_total / a_matches
        )
        info_manual = f"হিসাবের ভিত্তি: {home_label} ({h_matches} ম্যাচ) এবং {away_label} ({a_matches} ম্যাচ)"
        display_results(home_label, away_label, res_manual, info_manual)

