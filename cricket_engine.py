import streamlit as st
import pandas as pd
import math

# Normal CDF ফাংশন (ওভার/আন্ডার শতাংশ বের করার জন্য)
def norm_cdf(x, mean, std):
    return 0.5 * (1 + math.erf((x - mean) / (std * math.sqrt(2))))

def calculate_cricket_prediction(format_type, t1_nrr, t1_wins, t1_losses, t2_nrr, t2_wins, t2_losses, pitch_type, toss_winner, bat_first, team1_name, team2_name):
    overs = 20 if format_type == "T20" else 50
    base_rr = 8.0 if format_type == "T20" else 5.5
    std_dev = 22.0 if format_type == "T20" else 38.0
    
    pitch_factor = 1.08 if pitch_type == "ব্যাটিং পিচ (High Scoring)" else (0.92 if pitch_type == "বোলিং/স্পিন পিচ (Low Scoring)" else 1.0)
    
    t1_expected_rr = (base_rr + (t1_nrr / 2) - (t2_nrr / 2)) * pitch_factor
    t2_expected_rr = (base_rr + (t2_nrr / 2) - (t1_nrr / 2)) * pitch_factor
    
    t1_proj_score = round(t1_expected_rr * overs)
    t2_proj_score = round(t2_expected_rr * overs)
    
    t1_matches = max(1, t1_wins + t1_losses)
    t2_matches = max(1, t2_wins + t2_losses)
    
    t1_win_rate = t1_wins / t1_matches
    t2_win_rate = t2_wins / t2_matches
    
    nrr_diff = (t1_nrr - t2_nrr) * 0.6
    win_diff = (t1_win_rate - t2_win_rate) * 1.5
    total_score = nrr_diff + win_diff
    
    if toss_winner == team1_name:
        total_score += 0.25
    elif toss_winner == team2_name:
        total_score -= 0.25
        
    t1_win_prob = (1 / (1 + math.exp(-total_score))) * 100
    t2_win_prob = 100 - t1_win_prob
    
    # ১ম ইনিংসে ব্যাট করা দলের স্কোর ও Over/Under লাইন
    first_inn_score = t2_proj_score if bat_first == team2_name else t1_proj_score
    first_inn_team = team2_name if bat_first == team2_name else team1_name
    
    # গড় স্কোরের কাছাকাছি ৩টি বাস্তবসম্মত রান লাইন তৈরি
    mid_line = round(first_inn_score / 5) * 5 - 0.5
    step = 10 if format_type == "T20" else 15
    lines = [mid_line - step, mid_line, mid_line + step]
    
    ou_rows = []
    for line in lines:
        under_p = norm_cdf(line, first_inn_score, std_dev) * 100
        over_p = 100 - under_p
        ou_rows.append({
            "১ম ইনিংস রান লাইন": f"{line} রান",
            "Over (বেশি)": f"{over_p:.1f}%",
            "Under (কম)": f"{under_p:.1f}%"
        })
    
    return {
        "t1_win": t1_win_prob,
        "t2_win": t2_win_prob,
        "t1_score": t1_proj_score,
        "t2_score": t2_proj_score,
        "t1_rr": t1_expected_rr,
        "t2_rr": t2_expected_rr,
        "first_inn_team": first_inn_team,
        "first_inn_score": first_inn_score,
        "ou_df": pd.DataFrame(ou_rows),
        "overs": overs
    }

def run_cricket_ui():
    st.info("💡 Cricbuzz পয়েন্ট টেবিল থেকে দলের জয় (W), পরাজয় (L) এবং NRR বসিয়ে ১ম ইনিংসের Over/Under ও জয়ের সম্ভাবনা দেখুন।")
    
    c_top1, c_top2 = st.columns(2)
    with c_top1:
        format_type = st.selectbox("ফরম্যাট নির্বাচন করুন:", ["T20", "ODI"])
    with c_top2:
        pitch_type = st.selectbox("পিচের ধরন:", ["ব্যালেন্সড পিচ (Balanced)", "ব্যাটিং পিচ (High Scoring)", "বোলিং/স্পিন পিচ (Low Scoring)"])
        
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("🏏 দল ১ (Team A)")
        t1_name = st.text_input("দল ১-এর নাম:", value="", placeholder="যেমন: BRH", key="ct1")
        t1_wins = st.number_input("মোট জয় (W):", min_value=0, max_value=50, value=2, key="tw1")
        t1_losses = st.number_input("মোট পরাজয় (L):", min_value=0, max_value=50, value=1, key="tl1")
        t1_nrr = st.number_input("নেট রান রেট (NRR):", min_value=-10.000, max_value=10.000, value=-0.520, step=0.001, format="%.3f", key="tnrr1")
        
    with col2:
        st.subheader("🏏 দল ২ (Team B)")
        t2_name = st.text_input("দল ২-এর নাম:", value="", placeholder="যেমন: SYS", key="ct2")
        t2_wins = st.number_input("মোট জয় (W):", min_value=0, max_value=50, value=1, key="tw2")
        t2_losses = st.number_input("মোট পরাজয় (L):", min_value=0, max_value=50, value=2, key="tl2")
        t2_nrr = st.number_input("নেট রান রেট (NRR):", min_value=-10.000, max_value=10.000, value=0.456, step=0.001, format="%.3f", key="tnrr2")
        
    n1 = t1_name.strip() if t1_name.strip() else "Team A"
    n2 = t2_name.strip() if t2_name.strip() else "Team B"
    
    c_toss1, c_toss2 = st.columns(2)
    with c_toss1:
        toss_winner = st.selectbox("টস জয়ী দল:", ["এখনো টস হয়নি", n1, n2])
    with c_toss2:
        bat_first = st.selectbox("আগে ব্যাটিং করবে (1st Innings):", [n1, n2])
        
    if st.button("🔮 ক্রিকেট এআই প্রেডিকশন দেখুন", key="cric_btn", use_container_width=True):
        res = calculate_cricket_prediction(format_type, t1_nrr, t1_wins, t1_losses, t2_nrr, t2_wins, t2_losses, pitch_type, toss_winner, bat_first, n1, n2)
        
        st.success(f"{format_type} ম্যাচের বিশ্লেষণ সম্পন্ন হয়েছে!")
        m1, m2 = st.columns(2)
        m1.metric(f"{n1} জয়ের সম্ভাবনা", f"{res['t1_win']:.1f}%")
        m2.metric(f"{n2} জয়ের সম্ভাবনা", f"{res['t2_win']:.1f}%")
        
        st.divider()
        st.subheader(f"📊 ১ম ইনিংস ওভার / আন্ডার ({res['first_inn_team']} - {res['overs']} ওভার)")
        st.write(f"**সম্ভাব্য ১ম ইনিংস গড় স্কোর:** `{res['first_inn_score']}` রান")
        st.table(res['ou_df'])
