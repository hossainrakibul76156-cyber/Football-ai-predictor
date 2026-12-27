import streamlit as st

def run_market_ui():
    st.subheader("⚡ সহজ De-vig ও অডস মুভমেন্ট চেকার")
    
    # অংশ ১: সহজ De-vig ক্যালকুলেটর (সব ফলাফল একসাথে)
    st.markdown("#### ১. বর্তমান রেট থেকে আসল সম্ভাবনা (De-vig)")
    m_type = st.radio("মার্কেট:", ["2-Way (ক্রিকেট / Over-Under / BTTS)", "3-Way (ফুটবল 1X2)"], horizontal=True)
    
    if m_type == "2-Way (ক্রিকেট / Over-Under / BTTS)":
        c1, c2 = st.columns(2)
        o1 = c1.number_input("অপশন ১ রেট (Home / Over / Yes):", 1.01, 50.0, 1.85, 0.01)
        o2 = c2.number_input("অপশন ২ রেট (Away / Under / No):", 1.01, 50.0, 2.00, 0.01)
        
        if st.button("✅ আসল সম্ভাবনা দেখুন", key="easy_dv2", use_container_width=True):
            p1, p2 = (1/o1)*100, (1/o2)*100
            tot = p1 + p2
            st.caption(f"মার্কেট কমিশন (Vig): {tot - 100:.2f}%")
            r1, r2 = st.columns(2)
            r1.metric("অপশন ১ (আসল %)", f"{(p1/tot)*100:.1f}%")
            r2.metric("অপশন ২ (আসল %)", f"{(p2/tot)*100:.1f}%")
            
    else:
        c1, c2, c3 = st.columns(3)
        o1 = c1.number_input("হোম (1) রেট:", 1.01, 50.0, 2.00, 0.01)
        ox = c2.number_input("ড্র (X) রেট:", 1.01, 50.0, 3.40, 0.01)
        o2 = c3.number_input("অ্যাওয়ে (2) রেট:", 1.01, 50.0, 3.80, 0.01)
        
        if st.button("✅ আসল সম্ভাবনা দেখুন", key="easy_dv3", use_container_width=True):
            p1, px, p2 = (1/o1)*100, (1/ox)*100, (1/o2)*100
            tot = p1 + px + p2
            st.caption(f"মার্কেট কমিশন (Vig): {tot - 100:.2f}%")
            r1, r2, r3 = st.columns(3)
            r1.metric("হোম (1)", f"{(p1/tot)*100:.1f}%")
            r2.metric("ড্র (X)", f"{(px/tot)*100:.1f}%")
            r3.metric("অ্যাওয়ে (2)", f"{(p2/tot)*100:.1f}%")

    st.divider()

    # অংশ ২: দ্রুত মার্কেট মুভমেন্ট চেকার (মাত্র ২ সংখ্যায়)
    st.markdown("#### ২. দ্রুত রেট পরিবর্তন চেকার (Opening বনাম Current)")
    st.caption("যেকোনো একটি দলের বা Over/Under-এর শুরুর রেট এবং বর্তমান রেট বসান:")
    
    mc1, mc2 = st.columns(2)
    op_odd = mc1.number_input("শুরুর রেট (Opening Odds):", 1.01, 50.0, 2.15, 0.01)
    cu_odd = mc2.number_input("বর্তমান রেট (Current Odds):", 1.01, 50.0, 1.85, 0.01)
    
    if st.button("📈 মার্কেট মুভমেন্ট চেক করুন", key="easy_mv", use_container_width=True):
        op_p = (1 / op_odd) * 100
        cu_p = (1 / cu_odd) * 100
        diff = cu_p - op_p
        
        if diff >= 5.0:
            st.success(f"🔥 শক্তিশালী সমর্থন (Steam Move): মার্কেটে সম্ভাবনা **{diff:+.1f}%** বেড়েছে!")
        elif diff >= 2.0:
            st.info(f"📈 ইতিবাচক মুভ: সম্ভাবনা **{diff:+.1f}%** বেড়েছে।")
        elif diff <= -4.0:
            st.warning(f"⚠️ সতর্কতা: রেট বেড়ে যাওয়ায় সম্ভাবনা **{diff:+.1f}%** কমে গেছে!")
        else:
            st.write(f"⚖️ স্বাভাবিক অবস্থা: পরিবর্তন মাত্র **{diff:+.1f}%**।")
