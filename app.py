import streamlit as st
import requests
from datetime import datetime, timedelta
from engine import calculate_prediction, display_results
from cricket_engine import run_cricket_ui

st.set_page_config(page_title="Sports AI Predictor", page_icon="🏆", layout="centered")
st.title("🏆 All-in-One Sports AI Predictor")

sport = st.radio("বিভাগ নির্বাচন করুন:", ["⚽ ফুটবল (Football AI)", "🏏 ক্রিকেট (Cricket AI)", "📊 De-vig ও মার্কেট মুভমেন্ট"], horizontal=True)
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
    st.subheader("📊 De-vig Probability ও মার্কেট মুভমেন্ট (ফুটবল ও ক্রিকেট)")
    st.info("💡 Pinnacle বা OddsPortal থেকে Opening Odds এবং Current Odds বসিয়ে মার্কেট কোন দিকে ঝুঁকছে তা দেখুন।")
    
    m_type = st.radio("মার্কেটের ধরন:", ["2-Way (ক্রিকেট, Over/Under বা BTTS)", "3-Way (ফুটবল 1X2)"], horizontal=True)
    
    def show_movement_signal(move_pct, option_name):
        if move_pct >= 7.0:
            st.success(f"🔥 শক্তিশালী সংকেত (Steam Move): '{option_name}'-এর সম্ভাবনা মার্কেটে **{move_pct:+.1f}%** বেড়েছে!")
        elif move_pct >= 3.0:
            st.info(f"📈 মাঝারি সমর্থন (Moderate Move): '{option_name}'-এর দিকে মার্কেট **{move_pct:+.1f}%** ঝুঁকছে।")
        elif move_pct <= -6.0:
            st.warning(f"⚠️ সতর্ক সংকেত: '{option_name}'-এর সম্ভাবনা মার্কেটে **{move_pct:+.1f}%** কমে গেছে!")
        else:
            st.write(f"⚖️ স্বাভাবিক ওঠানামা (Market Noise): পরিবর্তন মাত্র **{move_pct:+.1f}%** (বড় কোনো মুভ নেই)।")

    if m_type == "2-Way (ক্রিকেট, Over/Under বা BTTS)":
        sub_market = st.selectbox("সাব-মার্কেট বেছে নিন:", ["ক্রিকেট ম্যাচ উইনার (Team 1 / Team 2)", "Over / Under (গোল বা রান)", "BTTS (Yes / No)"])
        
        if sub_market == "ক্রিকেট ম্যাচ উইনার (Team 1 / Team 2)":
            lbl1, lbl2 = "দল ১ জয় (Team 1)", "দল ২ জয় (Team 2)"
        elif sub_market == "Over / Under (গোল বা রান)":
            lbl1, lbl2 = "Over (যেমন: Over 2.5)", "Under (যেমন: Under 2.5)"
        else:
            lbl1, lbl2 = "BTTS Yes (উভয় দল গোল)", "BTTS No (গোল হবে না)"

        st.markdown("##### ১. শুরুর রেট (Opening Odds)")
        oc1, oc2 = st.columns(2)
        with oc1:
            op1 = st.number_input(f"{lbl1} Opening Odds:", min_value=1.01, max_value=50.0, value=2.10, step=0.01)
        with oc2:
            op2 = st.number_input(f"{lbl2} Opening Odds:", min_value=1.01, max_value=50.0, value=1.78, step=0.01)

        st.markdown("##### ২. বর্তমান রেট (Current Odds)")
        cc1, cc2 = st.columns(2)
        with cc1:
            cu1 = st.number_input(f"{lbl1} Current Odds:", min_value=1.01, max_value=50.0, value=1.85, step=0.01)
        with cc2:
            cu2 = st.number_input(f"{lbl2} Current Odds:", min_value=1.01, max_value=50.0, value=2.02, step=0.01)
            
        target_opt = st.selectbox("কোন অপশনটি বিশ্লেষণ করবেন?", [lbl1, lbl2])
        ai_prob = st.number_input(f"আপনার এআই মডেলের দেওয়া '{target_opt}'-এর সম্ভাবনা (%):", min_value=1.0, max_value=99.0, value=55.0, step=0.1)
        
        if st.button("🧮 মার্কেট মুভমেন্ট ও CLV হিসাব করুন", key="dv2", use_container_width=True):
            # Opening De-vig
            p_op1, p_op2 = (1 / op1) * 100, (1 / op2) * 100
            dv_op1, dv_op2 = (p_op1 / (p_op1 + p_op2)) * 100, (p_op2 / (p_op1 + p_op2)) * 100
            
            # Current De-vig
            p_cu1, p_cu2 = (1 / cu1) * 100, (1 / cu2) * 100
            tot_cu = p_cu1 + p_cu2
            vig = tot_cu - 100
            dv_cu1, dv_cu2 = (p_cu1 / tot_cu) * 100, (p_cu2 / tot_cu) * 100
            
            sel_op = dv_op1 if target_opt == lbl1 else dv_op2
            sel_cu = dv_cu1 if target_opt == lbl1 else dv_cu2
            move_pct = sel_cu - sel_op
            clv_diff = ai_prob - sel_cu
            
            show_movement_signal(move_pct, target_opt)
            st.caption(f"বর্তমান মার্কেট কমিশন (Vig): {vig:.2f}%")
            
            r1, r2, r3 = st.columns(3)
            r1.metric("শুরুর সম্ভাবনা", f"{sel_op:.1f}%")
            r2.metric("বর্তমান সম্ভাবনা", f"{sel_cu:.1f}%", delta=f"{move_pct:+.1f}%")
            r3.metric("মডেল বনাম মার্কেট (CLV)", f"{clv_diff:+.1f}%", delta=f"{clv_diff:+.1f}%")
            
    else:
        st.markdown("##### ১. শুরুর রেট (Opening Odds)")
        oc1, oc2, oc3 = st.columns(3)
        with oc1:
            op1 = st.number_input("হোম (1) Opening:", min_value=1.01, max_value=50.0, value=2.20, step=0.01)
        with oc2:
            opx = st.number_input("ড্র (X) Opening:", min_value=1.01, max_value=50.0, value=3.40, step=0.01)
        with oc3:
            op2 = st.number_input("অ্যাওয়ে (2) Opening:", min_value=1.01, max_value=50.0, value=3.30, step=0.01)

        st.markdown("##### ২. বর্তমান রেট (Current Odds)")
        cc1, cc2, cc3 = st.columns(3)
        with cc1:
            cu1 = st.number_input("হোম (1) Current:", min_value=1.01, max_value=50.0, value=1.90, step=0.01)
        with cc2:
