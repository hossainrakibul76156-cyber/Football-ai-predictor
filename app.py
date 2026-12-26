import streamlit as st
import requests
from datetime import datetime, timedelta
from engine import calculate_prediction, display_results
from cricket_engine import run_cricket_ui

st.set_page_config(page_title="Sports AI Predictor", page_icon="🏆", layout="centered")
st.title("🏆 All-in-One Sports AI Predictor")

sport = st.radio("বিভাগ নির্বাচন করুন:", ["⚽ ফুটবল (Football AI)", "🏏 ক্রিকেট (Cricket AI)", "📊 De-vig ও CLV চেকার"], horizontal=True)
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
            r = requests.get(f"{BASE_URL}/teams/{tid}/matches?status=FINISHED&limit=10", headers=HEADERS)
            if r.status_code != 200:
                return None
            matches = r.json().get('matches', [])
            matches.reverse()
            goals_for, goals_against = [], []
            for m in matches:
                sc = m.get('score', {}).get('fullTime', {})
                hg, ag = sc.get('home'), sc.get('away')
                if hg is not None and ag is not None:
                    if m['homeTeam']['id'] == tid:
                        goals_for.append(hg); goals_against.append(ag)
                    else:
                        goals_for.append(ag); goals_against.append(hg)
            n = len(goals_for)
            if n == 0: return None
            if n <= 5: return sum(goals_for)/n, sum(goals_against)/n, f"সাম্প্রতিক {n} ম্যাচ"
            w_f = ((sum(goals_for[:5]) / 5) * 0.70) + ((sum(goals_for[5:]) / len(goals_for[5:])) * 0.30)
            w_a = ((sum(goals_against[:5]) / 5) * 0.70) + ((sum(goals_against[5:]) / len(goals_against[5:])) * 0.30)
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
        st.info("💡 চলতি সিজনের সাম্প্রতিক ৬ থেকে ১০টি ম্যাচের গোল সংখ্যা Flashscore দেখে নিচের ঘরে বসান।")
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

elif sport == "🏏 ক্রিকেট (Cricket AI)":
    run_cricket_ui()

else:
    st.subheader("📊 De-vig Probability এবং CLV ক্যালকুলেটর")
    st.info("💡 যেকোনো মার্কেট (Over/Under, BTTS Yes/No, Home/Draw/Away) সিলেক্ট করে আসল সম্ভাবনা ও CLV দেখুন।")
    
    m_type = st.radio("মার্কেটের ধরন:", ["2-Way (Over/Under, BTTS বা ক্রিকেট)", "3-Way (ফুটবল 1X2)"], horizontal=True)
    
    if m_type == "2-Way (Over/Under, BTTS বা ক্রিকেট)":
        sub_market = st.selectbox("সাব-মার্কেট বেছে নিন:", ["Over / Under (গোল বা রান)", "BTTS (Yes / No)", "ক্রিকেট / ২-দলের ম্যাচ (Team 1 / Team 2)"])
        
        if sub_market == "Over / Under (গোল বা রান)":
            lbl1, lbl2 = "Over (যেমন: Over 2.5)", "Under (যেমন: Under 2.5)"
        elif sub_market == "BTTS (Yes / No)":
            lbl1, lbl2 = "BTTS Yes (উভয় দল গোল)", "BTTS No (গোল হবে না)"
        else:
            lbl1, lbl2 = "দল ১ জয় (Team 1)", "দল ২ জয় (Team 2)"

        c1, c2 = st.columns(2)
        with c1:
            o1 = st.number_input(f"{lbl1} অডস:", min_value=1.01, max_value=50.0, value=1.86, step=0.01)
        with c2:
            o2 = st.number_input(f"{lbl2} অডস:", min_value=1.01, max_value=50.0, value=2.00, step=0.01)
            
        target_opt = st.selectbox("কোন অপশনটির সাথে এআই মডেলের তুলনা করবেন?", [lbl1, lbl2])
        ai_prob = st.number_input(f"আপনার এআই মডেলের দেওয়া '{target_opt}'-এর সম্ভাবনা (%):", min_value=1.0, max_value=99.0, value=53.0, step=0.1)
        
        if st.button("🧮 De-vig ও CLV হিসাব করুন", key="dv2", use_container_width=True):
            p1, p2 = (1 / o1) * 100, (1 / o2) * 100
            tot = p1 + p2
            vig = tot - 100
            dv1, dv2 = (p1 / tot) * 100, (p2 / tot) * 100
            
            selected_dv = dv1 if target_opt == lbl1 else dv2
            clv_diff = ai_prob - selected_dv
            
            st.success(f"মার্কেট কমিশন (Vig): {vig:.2f}%")
            r1, r2 = st.columns(2)
            r1.metric(f"{lbl1} (De-vig)", f"{dv1:.1f}%")
            r2.metric(f"{lbl2} (De-vig)", f"{dv2:.1f}%")
            st.metric(f"'{target_opt}'-এ মডেল বনাম মার্কেট (CLV Edge)", f"{clv_diff:+.1f}%", delta=f"{clv_diff:+.1f}%")
            
    else:
        c1, c2, c3 = st.columns(3)
        with c1:
            o1 = st.number_input("হোম জয় (1) অডস:", min_value=1.01, max_value=50.0, value=2.00, step=0.01)
        with c2:
            ox = st.number_input("ড্র (X) অডস:", min_value=1.01, max_value=50.0, value=3.50, step=0.01)
        with c3:
            o2 = st.number_input("অ্যাওয়ে জয় (2) অডস:", min_value=1.01, max_value=50.0, value=4.00, step=0.01)
            
        target_3way = st.selectbox("কোন ফলাফলটির সাথে এআই মডেলের তুলনা করবেন?", ["হোম জয় (1)", "ড্র (X)", "অ্যাওয়ে জয় (2)"])
        ai_prob3 = st.number_input(f"আপনার এআই মডেলের দেওয়া '{target_3way}'-এর সম্ভাবনা (%):", min_value=1.0, max_value=99.0, value=50.0, step=0.1)
        
        if st.button("🧮 De-vig ও CLV হিসাব করুন", key="dv3", use_container_width=True):
            p1, px, p2 = (1 / o1) * 100, (1 / ox) * 100, (1 / o2) * 100
            tot = p1 + px + p2
            vig = tot - 100
            dv1, dvx, dv2 = (p1 / tot) * 100, (px / tot) * 100, (p2 / tot) * 100
            
            selected_dv3 = dv1 if target_3way == "হোম জয় (1)" else (dvx if target_3way == "ড্র (X)" else dv2)
            clv_diff = ai_prob3 - selected_dv3
            
            st.success(f"মার্কেট কমিশন (Vig): {vig:.2f}%")
            r1, r2, r3 = st.columns(3)
            r1.metric("হোম জয় (De-vig)", f"{dv1:.1f}%")
            r2.metric("ড্র (De-vig)", f"{dvx:.1f}%")
            r3.metric("অ্যাওয়ে জয় (De-vig)", f"{dv2:.1f}%")
            st.metric(f"'{target_3way}'-এ মডেল বনাম মার্কেট (CLV)", f"{clv_diff:+.1f}%", delta=f"{clv_diff:+.1f}%")
