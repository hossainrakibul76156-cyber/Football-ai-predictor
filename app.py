import streamlit as st
import requests
from datetime import datetime, timedelta
from engine import calculate_prediction, display_results
from cricket_engine import run_cricket_ui

st.set_page_config(page_title="Sports AI Predictor", page_icon="🏆", layout="centered")
st.title("🏆 All-in-One Sports AI Predictor")

sport = st.radio("খেলা নির্বাচন করুন:", ["⚽ ফুটবল (Football AI)", "🏏 ক্রিকেট (Cricket AI - T20/ODI)"], horizontal=True)
st.divider()

if sport == "⚽ ফুটবল (Football AI)":
    mode = st.radio("ফুটবল মোড:", ["🌍 বড় লিগ (চলতি সিজনের সাম্প্রতিক ফর্ম)", "🏆 ছোট লিগ ও কাপ (কাস্টম ফর্ম)"], horizontal=True)

    if mode == "🌍 বড় লিগ (চলতি সিজনের সাম্প্রতিক ফর্ম)":
        api_key = st.secrets.get("FOOTBALL_DATA_KEY", "").strip()
        if not api_key:
            api_key = st.text_input("আপনার Football-Data.org API Token দিন:", type="password").strip()
        if not api_key:
            st.stop()

        HEADERS = {'X-Auth-Token': api_key}
        BASE_URL = "https://" + "api.football-data.org/v4"
        LEAGUES = {
            "🏴󠁧󠁢󠁥󠁮󠁧󠁿 Premier League": "PL", "🏴󠁧󠁢󠁥󠁮󠁧󠁿 EFL Championship": "ELC", "🇪🇸 La Liga": "PD",
            "🇩🇪 Bundesliga": "BL1", "🇮🇹 Serie A": "SA", "🇫🇷 Ligue 1": "FL1",
            "🏆 UEFA Champions League": "CL", "🇵🇹 Primeira Liga": "PPL", "🇳🇱 Eredivisie": "DED",
            "🇧🇷 Brasileirão Serie A": "BSA", "🌍 FIFA World Cup": "WC", "🇪🇺 Euro": "EC"
        }

        @st.cache_data(ttl=1800)
        def get_matches(code):
            d1 = datetime.utcnow().strftime('%Y-%m-%d')
            d2 = (datetime.utcnow() + timedelta(days=10)).strftime('%Y-%m-%d')
            r = requests.get(f"{BASE_URL}/competitions/{code}/matches?dateFrom={d1}&dateTo={d2}", headers=HEADERS)
            return (r.json().get('matches', []), None) if r.status_code == 200 else ([], f"Error {r.status_code}")

        @st.cache_data(ttl=3600)
        def get_weighted_recent_stats(tid):
            # চলতি সিজনের সর্বশেষ ১০টি ম্যাচ নেওয়া হচ্ছে
            r = requests.get(f"{BASE_URL}/teams/{tid}/matches?status=FINISHED&limit=10", headers=HEADERS)
            if r.status_code != 200:
                return None
            matches = r.json().get('matches', [])
            # নতুন ম্যাচগুলো আগে আনার জন্য রিভার্স করা হলো
            matches.reverse()
            
            goals_for, goals_against = [], []
            for m in matches:
                sc = m.get('score', {}).get('fullTime', {})
                hg, ag = sc.get('home'), sc.get('away')
                if hg is not None and ag is not None:
                    if m['homeTeam']['id'] == tid:
                        goals_for.append(hg)
                        goals_against.append(ag)
                    else:
                        goals_for.append(ag)
                        goals_against.append(hg)
                        
            n = len(goals_for)
            if n == 0:
                return None
            if n <= 5:
                return sum(goals_for)/n, sum(goals_against)/n, f"সাম্প্রতিক {n} ম্যাচ"
            
            # সর্বশেষ ৫ ম্যাচকে ৭০% এবং আগের ৫ ম্যাচকে ৩০% গুরুত্ব দেওয়া হলো
            rec_f = sum(goals_for[:5]) / 5
            rec_a = sum(goals_against[:5]) / 5
            old_f = sum(goals_for[5:]) / len(goals_for[5:])
            old_a = sum(goals_against[5:]) / len(goals_against[5:])
            
            w_f = (rec_f * 0.70) + (old_f * 0.30)
            w_a = (rec_a * 0.70) + (old_a * 0.30)
            return w_f, w_a, f"সাম্প্রতিক {n} ম্যাচ (শেষ ৫ ম্যাচে ৭০% গুরুত্ব)"

        lg = st.selectbox("১. লিগ নির্বাচন করুন:", list(LEAGUES.keys()))
        matches, err = get_matches(LEAGUES[lg])
        if err:
            st.error(err)
        elif not matches:
            st.info("আগামী ১০ দিনে কোনো ম্যাচ নেই।")
        else:
            m_dict = {f"{m['homeTeam']['name']} vs {m['awayTeam']['name']} ({m['utcDate'][:10]})": m for m in matches}
            sel = st.selectbox("২. ম্যাচ নির্বাচন করুন:", list(m_dict.keys()))
            if st.button("🔮 এআই প্রেডিকশন দেখুন", key="b1", use_container_width=True):
                mi = m_dict[sel]
                hs = get_weighted_recent_stats(mi['homeTeam']['id'])
                as_ = get_weighted_recent_stats(mi['awayTeam']['id'])
                if hs and as_:
                    res = calculate_prediction(hs[0], hs[1], as_[0], as_[1])
                    display_results(mi['homeTeam']['name'], mi['awayTeam']['name'], res, f"ভিত্তি: {hs[2]}")
                else:
                    st.error("পর্যাপ্ত ডেটা পাওয়া যায়নি।")

    else:
        st.info("💡 চলতি সিজনের একদম সাম্প্রতিক ৬ থেকে ১০টি ম্যাচের গোল সংখ্যা Flashscore দেখে নিচের ঘরে বসান।")
        c1, c2 = st.columns(2)
        with c1:
            st.subheader("🏠 হোম টিম")
            hn = st.text_input("হোম দলের নাম:", placeholder="Bashundhara Kings")
            hm = st.number_input("সাম্প্রতিক ম্যাচ সংখ্যা:", 3, 20, 6, key="hm")
            hs = st.number_input("মোট গোল করেছে:", 0, 100, 12, key="hs")
            hc = st.number_input("মোট গোল খেয়েছে:", 0, 100, 5, key="hc")
        with c2:
            st.subheader("✈️ অ্যাওয়ে টিম")
            an = st.text_input("অ্যাওয়ে দলের নাম:", placeholder="Abahani Limited")
            am = st.number_input("সাম্প্রতিক ম্যাচ সংখ্যা:", 3, 20, 6, key="am")
            as_ = st.number_input("মোট গোল করেছে:", 0, 100, 9, key="as")
            ac = st.number_input("মোট গোল খেয়েছে:", 0, 100, 7, key="ac")
        if st.button("🔮 কাস্টম প্রেডিকশন দেখুন", key="b2", use_container_width=True):
            h_lbl = hn.strip() if hn.strip() else "Home Team"
            a_lbl = an.strip() if an.strip() else "Away Team"
            res = calculate_prediction(hs/hm, hc/hm, as_/am, ac/am)
            display_results(h_lbl, a_lbl, res, f"ভিত্তি: চলতি সিজনের সাম্প্রতিক {hm} ও {am} ম্যাচ")

else:
    run_cricket_ui()
