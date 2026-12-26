import streamlit as st
import pandas as pd
from scipy.stats import poisson

def calculate_prediction(home_for, home_against, away_for, away_against):
    # হোম অ্যাডভান্টেজ (+৮% আক্রমণ, -৫% গোল হজম) যুক্ত করা হলো
    home_xg = ((home_for * 1.08) + (away_against * 1.05)) / 2
    away_xg = ((away_for * 0.95) + (home_against * 0.95)) / 2
    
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
                
    score_list.sort(key=lambda x: x[1], reverse=True)
    top_3_scores = [(s, (p / total_prob) * 100) for s, p in score_list[:3]]
    
    ht_h = [poisson.pmf(i, home_xg * 0.44) for i in range(6)]
    ht_a = [poisson.pmf(i, away_xg * 0.44) for i in range(6)]
    sh_h = [poisson.pmf(i, home_xg * 0.56) for i in range(6)]
    sh_a = [poisson.pmf(i, away_xg * 0.56) for i in range(6)]
    
    ht_ft = {"1/1": 0.0, "1/X": 0.0, "1/2": 0.0, "X/1": 0.0, "X/X": 0.0, "X/2": 0.0, "2/1": 0.0, "2/X": 0.0, "2/2": 0.0}
    ht_total = 0.0
    
    for h1 in range(6):
        for a1 in range(6):
            p1 = ht_h[h1] * ht_a[a1]
            r1 = "1" if h1 > a1 else ("X" if h1 == a1 else "2")
            for h2 in range(6):
                for a2 in range(6):
                    p2 = sh_h[h2] * sh_a[a2]
                    r2 = "1" if (h1 + h2) > (a1 + a2) else ("X" if (h1 + h2) == (a1 + a2) else "2")
                    ht_ft[f"{r1}/{r2}"] += p1 * p2
                    ht_total += p1 * p2
                    
    sorted_ht = sorted([(k, (v / ht_total) * 100) for k, v in ht_ft.items()], key=lambda x: x[1], reverse=True)
    o15, o25, o35 = (over_15 / total_prob) * 100, (over_25 / total_prob) * 100, (over_35 / total_prob) * 100
    
    return {
        "home_win": (home_win / total_prob) * 100, "draw": (draw / total_prob) * 100, "away_win": (away_win / total_prob) * 100,
        "over_15": o15, "under_15": 100 - o15, "over_25": o25, "under_25": 100 - o25, "over_35": o35, "under_35": 100 - o35,
        "btts_yes": (btts / total_prob) * 100, "btts_no": 100 - ((btts / total_prob) * 100),
        "home_xg": home_xg, "away_xg": away_xg, "top_3_scores": top_3_scores, "ht_ft": sorted_ht[:4]
    }

def display_results(h_name, a_name, res, info_text=""):
    st.success("বিশ্লেষণ সম্পন্ন হয়েছে!")
    if info_text:
        st.caption(info_text)
    c1, c2, c3 = st.columns(3)
    c1.metric(f"{h_name} জয় (1)", f"{res['home_win']:.1f}%")
    c2.metric("ড্র (X)", f"{res['draw']:.1f}%")
    c3.metric(f"{a_name} জয় (2)", f"{res['away_win']:.1f}%")
    
    st.divider()
    st.subheader("🎯 শীর্ষ ৩টি সম্ভাব্য কারেক্ট স্কোর")
    s1, s2, s3 = st.columns(3)
    s1.metric("১ম পছন্দ", res['top_3_scores'][0][0], f"{res['top_3_scores'][0][1]:.1f}%")
    s2.metric("২য় পছন্দ", res['top_3_scores'][1][0], f"{res['top_3_scores'][1][1]:.1f}%")
    s3.metric("৩য় পছন্দ", res['top_3_scores'][2][0], f"{res['top_3_scores'][2][1]:.1f}%")
    
    st.subheader("⏱️ সম্ভাব্য HT / FT (Half-Time / Full-Time)")
    st.table(pd.DataFrame({"HT / FT অপশন": [x[0] for x in res['ht_ft']], "সম্ভাবনা (%)": [f"{x[1]:.1f}%" for x in res['ht_ft']]}))
    
    st.subheader("⚽ ওভার / আন্ডার (Over / Under) গোল")
    st.table(pd.DataFrame({
        "গোল লাইন": ["1.5 গোল", "2.5 গোল", "3.5 গোল"],
        "Over (বেশি)": [f"{res['over_15']:.1f}%", f"{res['over_25']:.1f}%", f"{res['over_35']:.1f}%"],
        "Under (কম)": [f"{res['under_15']:.1f}%", f"{res['under_25']:.1f}%", f"{res['under_35']:.1f}%"]
    }))
    
    st.subheader("📊 অন্যান্য গুরুত্বপূর্ণ তথ্য")
    st.write(f"**BTTS (উভয় দল গোল):** Yes: `{res['btts_yes']:.1f}%` | No: `{res['btts_no']:.1f}%`")
    st.write(f"**এক্সপেক্টেড গোল (xG):** {h_name} (`{res['home_xg']:.2f}`) — {a_name} (`{res['away_xg']:.2f}`)")
