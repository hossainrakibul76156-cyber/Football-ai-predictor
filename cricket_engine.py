import streamlit as st
import pandas as pd
import math

def calculate_cricket_prediction(format_type, team1_rr, team1_conc_rr, team2_rr, team2_conc_rr, pitch_type, toss_winner, toss_decision, team1_name, team2_name):
    overs = 20 if format_type == "T20" else 50
    
    # পিচের ধরন অনুযায়ী ফ্যাক্টর
    pitch_factor = 1.08 if pitch_type == "ব্যাটিং পিচ (High Scoring)" else (0.92 if pitch_type == "বোলিং/স্পিন পিচ (Low Scoring)" else 1.0)
    
    # প্রতি ওভারে সম্ভাব্য রান রেট হিসাব
    t1_expected_rr = ((team1_rr + team2_conc_rr) / 2) * pitch_factor
    t2_expected_rr = ((team2_rr + team1_conc_rr) / 2) * pitch_factor
    
    # সম্ভাব্য ইনিংস স্কোর
    t1_proj_score = round(t1_expected_rr * overs)
    t2_proj_score = round(t2_expected_rr * overs)
    
    # শক্তিমত্তা ও টস অ্যাডভান্টেজ হিসাব
    t1_strength = t1_expected_rr / (t1_expected_rr + t2_expected_rr)
    
    # টস অ্যাডভান্টেজ (সাধারণত ২% থেকে ৩% প্রভাব ফেলে)
    toss_bonus = 0.025
    if toss_winner == team1_name:
        t1_strength += toss_bonus
    elif toss_winner == team2_name:
        t1_strength -= toss_bonus
        
    # সিগময়েড ফাংশন দিয়ে বাস্তবসম্মত জয়ের শতাংশ বের করা
    diff = (t1_strength - 0.5) * 10
    t1_win_prob = (1 / (1 + math.exp(-diff))) * 100
    t2_win_prob = 100 - t1_win_prob
    
    # ওভার/আন্ডার রান লাইন
    avg_total = t1_proj_score + t2_proj_score
    
    return {
        "t1_win": t1_win_prob,
        "t2_win": t2_win_prob,
        "t1_score": t1_proj_score,
        "t2_score": t2_proj_score,
        "t1_rr": t1_expected_rr,
        "t2_rr": t2_expected_rr,
        "match_total": avg_total,
        "overs": overs
    }

def run_cricket_ui():
    st.info("💡 আন্তর্জাতিক ক্রিকেট, BPL, IPL, BBL বা যেকোনো T20 ও ODI ম্যাচের সাম্প্রতিক গড় রান রেট (Run Rate) বসিয়ে ফলাফল দেখুন।")
    
    c_top1, c_top2 = st.columns(2)
    with c_top1:
        format_type = st.selectbox("ফরম্যাট নির্বাচন করুন:", ["T20", "ODI"])
    with c_top2:
        pitch_type = st.selectbox("পিচের ধরন:", ["ব্যালেন্সড পিচ (Balanced)", "ব্যাটিং পিচ (High Scoring)", "বোলিং/স্পিন পিচ (Low Scoring)"])
        
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("🏏 দল ১ (Team A)")
        t1_name = st.text_input("দল ১-এর নাম:", value="", placeholder="যেমন: Bangladesh", key="ct1")
        t1_rr = st.number_input("গড় রান রেট (Runs/Over):", min_value=3.0, max_value=15.0, value=7.8, step=0.1, key="trr1")
        t1_conc_rr = st.number_input("প্রতিপক্ষকে দেওয়া রান রেট:", min_value=3.0, max_value=15.0, value=7.4, step=0.1, key="tcrr1")
        
    with col2:
        st.subheader("🏏 দল ২ (Team B)")
        t2_name = st.text_input("দল ২-এর নাম:", value="", placeholder="যেমন: India", key="ct2")
        t2_rr = st.number_input("গড় রান রেট (Runs/Over):", min_value=3.0, max_value=15.0, value=8.2, step=0.1, key="trr2")
        t2_conc_rr = st.number_input("প্রতিপক্ষকে দেওয়া রান রেট:", min_value=3.0, max_value=15.0, value=7.6, step=0.1, key="tcrr2")
        
    n1 = t1_name.strip() if t1_name.strip() else "Team A"
    n2 = t2_name.strip() if t2_name.strip() else "Team B"
    
    c_toss1, c_toss2 = st.columns(2)
    with c_toss1:
        toss_winner = st.selectbox("টস জয়ী দল:", ["এখনো টস হয়নি", n1, n2])
    with c_toss2:
        toss_decision = st.selectbox("টস সিদ্ধান্ত:", ["প্রযোজ্য নয়", "ব্যাটিং (Bat First)", "বোলিং (Bowl First)"])
        
    if st.button("🔮 ক্রিকেট এআই প্রেডিকশন দেখুন", key="cric_btn", use_container_width=True):
        res = calculate_cricket_prediction(format_type, t1_rr, t1_conc_rr, t2_rr, t2_conc_rr, pitch_type, toss_winner, toss_decision, n1, n2)
        
        st.success(f"{format_type} ম্যাচের বিশ্লেষণ সম্পন্ন হয়েছে!")
        m1, m2 = st.columns(2)
        m1.metric(f"{n1} জয়ের সম্ভাবনা", f"{res['t1_win']:.1f}%")
        m2.metric(f"{n2} জয়ের সম্ভাবনা", f"{res['t2_win']:.1f}%")
        
        st.divider()
        st.subheader(f"📊 সম্ভাব্য ইনিংস স্কোর ({res['overs']} ওভার)")
        s1, s2 = st.columns(2)
        s1.metric(f"{n1} সম্ভাব্য স্কোর", f"{res['t1_score']} রান", f"RR: {res['t1_rr']:.2f}")
        s2.metric(f"{n2} সম্ভাব্য স্কোর", f"{res['t2_score']} রান", f"RR: {res['t2_rr']:.2f}")
        
        st.write(f"**পুরো ম্যাচের সম্ভাব্য মোট রান (Match Total Runs):** `{res['match_total']}` রান")
