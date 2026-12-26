import streamlit as st
import math

def calculate_cricket_prediction(format_type, t1_nrr, t1_wins, t1_losses, t2_nrr, t2_wins, t2_losses, pitch_type, toss_winner, team1_name, team2_name):
    overs = 20 if format_type == "T20" else 50
    base_rr = 8.0 if format_type == "T20" else 5.5
    
    pitch_factor = 1.08 if pitch_type == "ব্যাটিং পিচ (High Scoring)" else (0.92 if pitch_type == "বোলিং/স্পিন পিচ (Low Scoring)" else 1.0)
    
    # NRR থেকে সম্ভাব্য রান রেট বের করা
    t1_expected_rr = (base_rr + (t1_nrr / 2) - (t2_nrr / 2)) * pitch_factor
    t2_expected_rr = (base_rr + (t2_nrr / 2) - (t1_nrr / 2)) * pitch_factor
    
    t1_proj_score = round(t1_expected_rr * overs)
    t2_proj_score = round(t2_expected_rr * overs)
    
    # NRR (৬০% গুরুত্ব) এবং জয়ের হার (৪০% গুরুত্ব) মিলিয়ে শক্তিমত্তা হিসাব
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
    
    return {
        "t1_win": t1_win_prob,
        "t2_win": t2_win_prob,
        "t1_score": t1_proj_score,
        "t2_score": t2_proj_score,
        "t1_rr": t1_expected_rr,
        "t2_rr": t2_expected_rr,
        "match_total": t1_proj_score + t2_proj_score,
        "overs": overs
    }

def run_cricket_ui():
    st.info("💡 Cricbuzz বা যেকোনো পয়েন্ট টেবিল (Table) থেকে সরাসরি দলের জয় (W), পরাজয় (L) এবং NRR বসিয়ে ফলাফল দেখুন।")
    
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
    
    toss_winner = st.selectbox("টস জয়ী দল:", ["এখনো টস হয়নি", n1, n2])
        
    if st.button("🔮 ক্রিকেট এআই প্রেডিকশন দেখুন", key="cric_btn", use_container_width=True):
        res = calculate_cricket_prediction(format_type, t1_nrr, t1_wins, t1_losses, t2_nrr, t2_wins, t2_losses, pitch_type, toss_winner, n1, n2)
        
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
