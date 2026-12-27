import streamlit as st

def show_movement_signal(move_pct, option_name):
    if move_pct >= 7.0:
        st.success(f"🔥 শক্তিশালী সংকেত (Steam Move): '{option_name}'-এর সম্ভাবনা মার্কেটে **{move_pct:+.1f}%** বেড়েছে!")
    elif move_pct >= 3.0:
        st.info(f"📈 মাঝারি সমর্থন (Moderate Move): '{option_name}'-এর দিকে মার্কেট **{move_pct:+.1f}%** ঝুঁকছে।")
    elif move_pct <= -6.0:
        st.warning(f"⚠️ সতর্ক সংকেত: '{option_name}'-এর সম্ভাবনা মার্কেটে **{move_pct:+.1f}%** কমে গেছে!")
    else:
        st.write(f"⚖️ স্বাভাবিক ওঠানামা (Market Noise): পরিবর্তন মাত্র **{move_pct:+.1f}%** (বড় কোনো মুভ নেই)।")

def run_market_ui():
    st.subheader("📊 De-vig Probability ও মার্কেট মুভমেন্ট (ফুটবল ও ক্রিকেট)")
    st.info("💡 Pinnacle বা OddsPortal থেকে Opening Odds এবং Current Odds বসিয়ে মার্কেট কোন দিকে ঝুঁকছে তা দেখুন।")
    
    m_type = st.radio("মার্কেটের ধরন:", ["2-Way (ক্রিকেট, Over/Under বা BTTS)", "3-Way (ফুটবল 1X2)"], horizontal=True)
    
    if m_type == "2-Way (ক্রিকেট, Over/Under বা BTTS)":
        sub = st.selectbox("সাব-মার্কেট বেছে নিন:", ["ক্রিকেট ম্যাচ উইনার (Team 1 / Team 2)", "Over / Under (গোল বা রান)", "BTTS (Yes / No)"])
        if sub == "ক্রিকেট ম্যাচ উইনার (Team 1 / Team 2)":
            lbl1, lbl2 = "দল ১ জয় (Team 1)", "দল ২ জয় (Team 2)"
        elif sub == "Over / Under (গোল বা রান)":
            lbl1, lbl2 = "Over (যেমন: Over 2.5)", "Under (যেমন: Under 2.5)"
        else:
            lbl1, lbl2 = "BTTS Yes (উভয় দল গোল)", "BTTS No (গোল হবে না)"

        st.markdown("##### ১. শুরুর রেট (Opening Odds)")
        oc1, oc2 = st.columns(2)
        op1 = oc1.number_input(f"{lbl1} Opening:", 1.01, 50.0, 2.10, 0.01)
        op2 = oc2.number_input(f"{lbl2} Opening:", 1.01, 50.0, 1.78, 0.01)

        st.markdown("##### ২. বর্তমান রেট (Current Odds)")
        cc1, cc2 = st.columns(2)
        cu1 = cc1.number_input(f"{lbl1} Current:", 1.01, 50.0, 1.85, 0.01)
        cu2 = cc2.number_input(f"{lbl2} Current:", 1.01, 50.0, 2.02, 0.01)
            
        target = st.selectbox("কোন অপশনটি বিশ্লেষণ করবেন?", [lbl1, lbl2])
        ai_p = st.number_input(f"আপনার এআই মডেলের দেওয়া '{target}'-এর সম্ভাবনা (%):", 1.0, 99.0, 55.0, 0.1)
        
        if st.button("🧮 মার্কেট মুভমেন্ট ও CLV হিসাব করুন", key="dv2", use_container_width=True):
            p_op1, p_op2 = (1 / op1) * 100, (1 / op2) * 100
            dv_op1, dv_op2 = (p_op1 / (p_op1 + p_op2)) * 100, (p_op2 / (p_op1 + p_op2)) * 100
            
            p_cu1, p_cu2 = (1 / cu1) * 100, (1 / cu2) * 100
            tot_cu = p_cu1 + p_cu2
            vig = tot_cu - 100
            dv_cu1, dv_cu2 = (p_cu1 / tot_cu) * 100, (p_cu2 / tot_cu) * 100
            
            sel_op = dv_op1 if target == lbl1 else dv_op2
            sel_cu = dv_cu1 if target == lbl1 else dv_cu2
            move_pct = sel_cu - sel_op
            clv_diff = ai_p - sel_cu
            
            show_movement_signal(move_pct, target)
            st.caption(f"বর্তমান মার্কেট কমিশন (Vig): {vig:.2f}%")
            r1, r2, r3 = st.columns(3)
            r1.metric("শুরুর সম্ভাবনা", f"{sel_op:.1f}%")
            r2.metric("বর্তমান সম্ভাবনা", f"{sel_cu:.1f}%", delta=f"{move_pct:+.1f}%")
            r3.metric("মডেল বনাম মার্কেট (CLV)", f"{clv_diff:+.1f}%", delta=f"{clv_diff:+.1f}%")
            
    else:
        st.markdown("##### ১. শুরুর রেট (Opening Odds)")
        oc1, oc2, oc3 = st.columns(3)
        op1 = oc1.number_input("হোম (1) Opening:", 1.01, 50.0, 2.20, 0.01)
        opx = oc2.number_input("ড্র (X) Opening:", 1.01, 50.0, 3.40, 0.01)
        op2 = oc3.number_input("অ্যাওয়ে (2) Opening:", 1.01, 50.0, 3.30, 0.01)

        st.markdown("##### ২. বর্তমান রেট (Current Odds)")
        cc1, cc2, cc3 = st.columns(3)
        cu1 = cc1.number_input("হোম (1) Current:", 1.01, 50.0, 1.90, 0.01)
        cux = cc2.number_input("ড্র (X) Current:", 1.01, 50.0, 3.50, 0.01)
        cu2 = cc3.number_input("অ্যাওয়ে (2) Current:", 1.01, 50.0, 4.10, 0.01)
            
        target3 = st.selectbox("কোন ফলাফলটি বিশ্লেষণ করবেন?", ["হোম জয় (1)", "ড্র (X)", "অ্যাওয়ে জয় (2)"])
        ai_p3 = st.number_input(f"আপনার এআই মডেলের দেওয়া '{target3}'-এর সম্ভাবনা (%):", 1.0, 99.0, 52.0, 0.1)
        
        if st.button("🧮 মার্কেট মুভমেন্ট ও CLV হিসাব করুন", key="dv3", use_container_width=True):
            p_op1, p_opx, p_op2 = (1 / op1) * 100, (1 / opx) * 100, (1 / op2) * 100
            tot_op = p_op1 + p_opx + p_op2
            dv_op1, dv_opx, dv_op2 = (p_op1 / tot_op) * 100, (p_opx / tot_op) * 100, (p_op2 / tot_op) * 100
            
            p_cu1, p_cux, p_cu2 = (1 / cu1) * 100, (1 / cux) * 100, (1 / cu2) * 100
            tot_cu = p_cu1 + p_cux + p_cu2
            vig = tot_cu - 100
            dv_cu1, dv_cux, dv_cu2 = (p_cu1 / tot_cu) * 100, (p_cux / tot_cu) * 100, (p_cu2 / tot_cu) * 100
            
            sel_op3 = dv_op1 if target3 == "হোম জয় (1)" else (dv_opx if target3 == "ড্র (X)" else dv_op2)
            sel_cu3 = dv_cu1 if target3 == "হোম জয় (1)" else (dv_cux if target3 == "ড্র (X)" else dv_cu2)
            move_pct = sel_cu3 - sel_op3
            clv_diff = ai_p3 - sel_cu3
            
            show_movement_signal(move_pct, target3)
            st.caption(f"বর্তমান মার্কেট কমিশন (Vig): {vig:.2f}%")
            r1, r2, r3 = st.columns(3)
            r1.metric("শুরুর সম্ভাবনা", f"{sel_op3:.1f}%")
            r2.metric("বর্তমান সম্ভাবনা", f"{sel_cu3:.1f}%", delta=f"{move_pct:+.1f}%")
            r3.metric("মডেল বনাম মার্কেট (CLV)", f"{clv_diff:+.1f}%", delta=f"{clv_diff:+.1f}%")
