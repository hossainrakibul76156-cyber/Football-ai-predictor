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
    mode = st.radio("ফুটবল মোড:", ["🌍 বড় লিগ (অটো ২৫ ম্যাচ)", "🏆 ইউরোপা/কনফারেন্স/এ-লিগ ও কাপ"], horizontal=True)

    if mode == "🌍 বড় লিগ (অটো ২৫ ম্যাচ)":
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
        def get_stats(tid, is_home):
            r = requests.get(f"{BASE_URL}/teams/{tid}/matches?status=FINISHED&limit=25", headers=HEADERS)
            if r.status_code != 200:
                return None
            vs, vc, vn, as_, ac, an = 0, 0, 0, 0, 0, 0
            for m in r.json().get('matches', []):
                sc = m.get('score', {}).get('fullTime', {})
                hg, ag = sc.get('home'), sc.get('away')
                if hg is not None and ag is not None:
                    if m['homeTeam']['id'] == tid:
                        as_ += hg; ac += ag; an += 1
                        if is_home: vs += hg; vc += ag; vn += 1
                    else:
                        as_ += ag; ac += hg; an += 1
                        if not is_home: vs += ag; vc += hg; vn += 1
            if an == 0: return None
            return (vs/vn, vc/vn, f"ভেন্যু {vn} ম্যাচ") if vn >= 4 else (as_/an, ac/an, f"মোট {an} ম্যাচ")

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
                hs = get_stats(mi['homeTeam']['id'], True)
                as_ = get_stats(mi['awayTeam']['id'], False)
                if hs and as_:
                    res = calculate_prediction(hs[0], hs[1], as_[0], as_[1])
                    display_results(mi['homeTeam']['name'], mi['awayTeam']['name'], res, f"ভিত্তি: {hs[2]} ও {as_[2]}")
                else:
                    st.error("পর্যাপ্ত ডেটা পাওয়া যায়নি।")

    else:
        st.info("💡 Europa League, Conference League, Australia A-League ও ঘরোয়া কাপের জন্য Flashscore দেখে নিচের ঘর পূরণ করুন।")
        c1, c2 = st.columns(2)
        with c1:
            st.subheader("🏠 হোম টিম")
            hn = st.text_input("হোম দলের নাম:", placeholder="Melbourne City")
            hm = st.number_input("ম্যাচ সংখ্যা:", 1, 100, 15, key="hm")
            hs = st.number_input("মোট গোল করেছে:", 0, 300, 24, key="hs")
            hc = st.number_input("মোট গোল খেয়েছে:", 0, 300, 14, key="hc")
        with c2:
            st.subheader("✈️ অ্যাওয়ে টিম")
            an = st.text_input("অ্যাওয়ে দলের নাম:", placeholder="Sydney FC")
            am = st.number_input("ম্যাচ সংখ্যা:", 1, 100, 15, key="am")
            as_ = st.number_input("মোট গোল করেছে:", 0, 300, 20, key="as")
            ac = st.number_input("মোট গোল খেয়েছে:", 0, 300, 18, key="ac")
        if st.button("🔮 কাস্টম প্রেডিকশন দেখুন", key="b2", use_container_width=True):
            h_lbl = hn.strip() if hn.strip() else "Home Team"
            a_lbl = an.strip() if an.strip() else "Away Team"
            res = calculate_prediction(hs/hm, hc/hm, as_/am, ac/am)
            display_results(h_lbl, a_lbl, res, f"ভিত্তি: {h_lbl} ({hm} ম্যাচ) ও {a_lbl} ({am} ম্যাচ)")

else:
    run_cricket_ui()
