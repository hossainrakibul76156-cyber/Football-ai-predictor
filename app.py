import streamlit as st
import requests
import pandas as pd
from scipy.stats import poisson
from datetime import datetime, timedelta

st.set_page_config(page_title="Football AI Predictor", page_icon="⚽", layout="centered")

st.title("⚽ AI Football Match Predictor")
st.write("হোম ও অ্যাওয়ে আলাদা ফর্ম, Top 3 স্কোর এবং HT/FT বিশ্লেষণকারী এআই মডেল।")

def calculate_prediction(home_for, home_against, away_for, away_against):
    home_xg = (home_for + away_against) / 2
    away_xg = (away_for + home_against) / 2
    
    home_probs = [poisson.pmf(i, home_xg) for i in range(8)]
    away_probs = [poisson.pmf(i, away_xg) for i in range(8)]
    
    home_win, draw, away_win = 0.0, 0.0, 0.0
    over_15, over_25, over_35, btts = 0.0, 0.0, 0.0, 0.0
    total_prob = 0.0
    score_list = []
    
    for h in range(8):
        for a in range(8):
            prob = home_probs[h] * away_probs[a]
            total_prob += prob
            score_list.append((f"{h} - {a}", prob))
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
                
    # শীর্ষ ৩টি সম্ভাব্য স্কোরলাইন বের করা
    score_list.sort(key=lambda x: x[1], reverse=True)
    top_3_scores = [(s, (p / total_prob) * 100) for s, p in score_list[:3]]
    
    # HT/FT (Half-Time / Full-Time) হিসাব (প্রথমার্ধে সাধারণত ৪৫% গোল হয়)
    ht_h_xg = home_xg * 0.45
    ht_a_xg = away_xg * 0.45
    sh_h_xg = home_xg * 0.55
    sh_a_xg = away_xg * 0.55
    
    ht_h_probs = [poisson.pmf(i, ht_h_xg) for i in range(6)]
    ht_a_probs = [poisson.pmf(i, ht_a_xg) for i in range(6)]
    sh_h_probs = [poisson.pmf(i, sh_h_xg) for i in range(6)]
    sh_a_probs = [poisson.pmf(i, sh_a_xg) for i in range(6)]
    
    ht_ft_probs = {"1/1": 0.0, "1/X": 0.0, "1/2": 0.0, "X/1": 0.0, "X/X": 0.0, "X/2": 0.0, "2/1": 0.0, "2/X": 0.0, "2/2": 0.0}
    ht_ft_total = 0.0
    
    for h1 in range(6):
        for a1 in range(6):
            p1 = ht_h_probs[h1] * ht_a_probs[a1]
            ht_res = "1" if h1 > a1 else ("X" if h1 == a1 else "2")
            for h2 in range(6):
                for a2 in range(6):
                    p2 = sh_h_probs[h2] * sh_a_probs[a2]
                    ft_h, ft_a = h1 + h2, a1 + a2
                    ft_res = "1" if ft_h > ft_a else ("X" if ft_h == ft_a else "2")
                    comb = f"{ht_res}/{ft_res}"
                    ht_ft_probs[comb] += p1 * p2
                    ht_ft_total += p1 * p2
                    
    sorted_ht_ft = sorted([(k, (v / ht_ft_total) * 100) for k, v in ht_ft_probs.items()], key=lambda x: x[1], reverse=True)
    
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
        "top_3_scores": top_3_scores,
        "ht_ft": sorted_ht_ft[:4]
    }

def display_results(h_name, a_name, res, info_text=""):
    st.success("বিশ্লেষণ সম্পন্ন হয়েছে!")
    if info_text:
        st.caption(info_text)
        
    col1, col2, col3 = st.columns(3)
    col1.metric(f"{h_name} জয় (1)", f"{res['home_win']:.1f}%")
    col2.metric("ড্র (X)", f"{res['draw']:.1f}%")
    col3.metric(f"{a_name} জয় (2)", f"{res['away_win']:.1f}%")
    
    st.divider()
    st.subheader("🎯 শীর্ষ ৩টি সম্ভাব্য কারেক্ট স্কোর")
    sc1, sc2, sc3 = st.columns(3)
    sc1.metric("১ম পছন্দ", res['top_3_scores'][0][0], f"{res['top_3_scores'][0][1]:.1f}%")
    sc2.metric("২য় পছন্দ", res['top_3_scores'][1][0], f"{res['top_3_scores'][1][1]:.1f}%")
    sc3.metric("৩য় পছন্দ", res['top_3_scores'][2][0], f"{res['top_3_scores'][2][1]:.1f}%")
    
    st.subheader("⏱️ সম্ভাব্য HT / FT (Half-Time / Full-Time)")
    ht_df = pd.DataFrame({
        "HT / FT অপশন": [item[0] for item in res['ht_ft']],
        "সম্ভাবনা (%)": [f"{item[1]:.1f}%" for item in res['ht_ft']]
    })
    st.table(ht_df)
    
    st.subheader("⚽ ওভার / আন্ডার (Over / Under) গোল")
    ou_df = pd.DataFrame({
        "গোল লাইন": ["1.5 গোল", "2.5 গোল", "3.5 গোল"],
        "Over (বেশি)": [f"{res['over_15']:.1f}%", f"{res['over_25']:.1f}%", f"{res['over_35']:.1f}%"],
        "Under (কম)": [f"{res['under_15']:.1f}%", f"{res['under_25']:.1f}%", f"{res['under_35']:.1f}%"]
    })
    st.table(ou_df)
    
    st.subheader("📊 অন্যান্য গুরুত্বপূর্ণ তথ্য")
    st.write(f"**BTTS (উভয় দল গোল):** Yes: `{res['btts_yes']:.1f}%` | No: `{res['btts_no']:.1f}%`")
    st.write(f"**এক্সপেক্টেড গোল (xG):** {h_name} (`{res['home_xg']:.2f}`) — {a_name} (`{res['away_xg']:.2f}`)")

tab1, tab2 = st.tabs(["🌍 বড় লিগ (ফ্রি অটো ১২টি)", "🏆 ইউরোপা/কনফারেন্স/এ-লিগ ও কাপ"])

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
            "🏴󠁧󠁢󠁥󠁮󠁧󠁿 EFL Championship": "ELC",
            "🇪🇸 La Liga (Spain)": "PD",
            "🇩🇪 Bundesliga (Germany)": "BL1",
            "🇮🇹 Serie A (Italy)": "SA",
            "🇫🇷 Ligue 1 (France)": "FL1",
            "🏆 UEFA Champions League": "CL",
            "🇵🇹 Primeira Liga (Portugal)": "PPL",
            "🇳🇱 Eredivisie (Netherlands)": "DED",
            "🇧🇷 Brasileirão Serie A": "BSA",
            "🌍 FIFA World Cup": "WC",
            "🇪🇺 UEFA European Championship": "EC"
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
            if venue_count >= 4:
                return {"avg_scored": venue_scored / venue_count, "avg_conceded": venue_conceded / venue_count, "used": f"ঘরের/বাইরের মাঠের {venue_count} ম্যাচ"}
            return {"avg_scored": all_scored / all_count, "avg_conceded": all_conceded / all_count, "used": f"মোট {all_count} ম্যাচ"}

        selected_league = st.selectbox("১. লিগ নির্বাচন করুন (ফ্রি প্ল্যানের ১২টি):", list(LEAGUES.keys()))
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
                
                with st.spinner("শেষ ২৫ ম্যাচ বিশ্লেষণ করা হচ্ছে..."):
                    h_stats = get_team_venue_goals(h_id, is_home=True)
                    a_stats = get_team_venue_goals(a_id, is_home=False)
                    
