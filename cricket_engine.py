import streamlit as st
import pandas as pd
import math

def norm_cdf(x, mean, std):
    return 0.5 * (1 + math.erf((x - mean) / (std * math.sqrt(2))))

def calculate_cricket_prediction(format_type, venue_avg, t1_avg, t1_conc, t1_w, t1_l, t2_avg, t2_conc, t2_w, t2_l, bat_first, dew_factor, team1_name, team2_name):
    overs = 20 if format_type == "T20" else 50
    std_dev = 18.0 if format_type == "T20" else 32.0
    
    # সাম্প্রতিক ৫ ম্যাচের ব্যাটিং (৪৫%) + মাঠের গড় (৩৫%) + প্রতিপক্ষের বোলিং (২০%)
    t1_proj = round((t1_avg * 0.45) + (venue_avg * 0.35) + (t2_conc * 0.20))
    t2_proj = round((t2_avg * 0.45) + (venue_avg * 0.35) + (t1_conc * 0.20))
    
    # সাম্প্রতিক রান পার্থক্য (৬০%) + চলতি সিজনের জয়ের হার (৪০%)
    t1_net = (t1_avg - t1_conc) * (0.04 if format_type == "T20" else 0.02)
    t2_net = (t2_avg - t2_conc) * (0.04 if format_type == "T20" else 0.02)
    
    t1_wr = t1_w / max(1, t1_w + t1_l)
    t2_wr = t2_w / max(1, t2_w + t2_l)
    win_diff = (t1_wr - t2_wr) * 1.4
    
    diff = (t1_net - t2_net) + win_diff
    
    if dew_factor == "হ্যাঁ (রাতের ম্যাচ / শিশির আছে)":
        diff += (-0.30 if bat_first == team1_name else 0.30)
            
    t1_win_prob = (1 / (1 + math.exp(-diff))) * 100
    t2_win_prob = 100 - t1_win_prob
    
    first_inn_score = t2_proj if bat_first == team2_name else t1_proj
    first_inn_team = team2_name if bat_first == team2_name else team1_name
    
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
        "first_inn_team": first_inn_team,
        "first_inn_score": first_inn_score,
        "ou_df": pd.DataFrame(ou_rows),
        "overs": overs
    }

def run_cricket_ui():
    st.info("💡 চলতি সিজনের (Current Season) সাম্প্রতিক ৫ ম্যাচের গড় রান এবং বর্তমান লিগের জয়-পরাজয় বসিয়ে ফলাফল দেখুন।")
    
    c_top1, c_top2 = st.columns(2)
    with c_top1:
        format_type = st.selectbox("ফরম্যাট:", ["T20", "ODI"])
    with c_top2:
        default_venue = 165 if format_type == "T20" else 265
        venue_avg = st.number_input("মাঠের গড় ১ম ইনিংস স্কোর:", min_value=80, max_value=450, value=default_venue)
        
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("🏏 দল ১ (Team A)")
        t1_name = st.text_input("দল ১-এর নাম:", value="", placeholder="যেমন: BRH", key="ct1")
        t1_w = st.number_input("চলতি সিজনে জয় (W):", 0, 50, 2, key="cw1")
        t1_l = st.number_input("চলতি সিজনে হার (L):", 0, 50, 1, key="cl1")
        t1_avg = st.number_input("সাম্প্রতিক ৫ ম্যাচে গড় রান করেছে:", 50, 450, 162 if format_type=="T20" else 260, key="ta1")
        t1_conc = st.number_input("সাম্প্রতিক ৫ ম্যাচে গড় রান দিয়েছে:", 50, 450, 160 if format_type=="T20" else 255, key="tc1")
        
    with col2:
        st.subheader("🏏 দল ২ (Team B)")
        t2_name = st.text_input("দল ২-এর নাম:", value="", placeholder="যেমন: SYS", key="ct2")
        t2_w = st.number_input("চলতি সিজনে জয় (W):", 0, 50, 1, key="cw2")
        t2_l = st.number_input("চলতি সিজনে হার (L):", 0, 50, 2, key="cl2")
        t2_avg = st.number_input("সাম্প্রতিক ৫ ম্যাচে গড় রান করেছে:", 50, 450, 168 if format_type=="T20" else 270, key="ta2")
        t2_conc = st.number_input("সাম্প্রতিক ৫ ম্যাচে গড় রান দিয়েছে:", 50, 450, 158 if format_type=="T20" else 250, key="tc2")
        
    n1 = t1_name.strip() if t1_name.strip() else "Team A"
    n2 = t2_name.strip() if t2_name.strip() else "Team B"
    
    c_b1, c_b2 = st.columns(2)
    with c_b1:
        bat_first = st.selectbox("আগে ব্যাটিং করবে (1st Innings):", [n1, n2])
    with c_b2:
        dew_factor = st.selectbox("শিশিরের প্রভাব (Dew Factor):", ["না (দিনের ম্যাচ / শিশির নেই)", "হ্যাঁ (রাতের ম্যাচ / শিশির আছে)"])
        
    if st.button("🔮 ক্রিকেট এআই প্রেডিকশন দেখুন", key="cric_btn", use_container_width=True):
        res = calculate_cricket_prediction(format_type, venue_avg, t1_avg, t1_conc, t1_w, t1_l, t2_avg, t2_conc, t2_w, t2_l, bat_first, dew_factor, n1, n2)
        
        st.success(f"{format_type} ম্যাচের সাম্প্রতিক ফর্ম বিশ্লেষণ সম্পন্ন হয়েছে!")
        m1, m2 = st.columns(2)
        m1.metric(f"{n1} জয়ের সম্ভাবনা", f"{res['t1_win']:.1f}%")
        m2.metric(f"{n2} জয়ের সম্ভাবনা", f"{res['t2_win']:.1f}%")
        
        st.divider()
        st.subheader(f"📊 ১ম ইনিংস ওভার / আন্ডার ({res['first_inn_team']} - {res['overs']} ওভার)")
        st.write(f"**সম্ভাব্য ১ম ইনিংস স্কোর:** `{res['first_inn_score']}` রান")
        st.table(res['ou_df'])
