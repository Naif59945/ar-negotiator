import streamlit as st
import pandas as pd
import google.generativeai as genai
import smtplib
from email.message import EmailMessage

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(page_title="AR Negotiator", page_icon="💼", layout="wide")

# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
  @import url('https://fonts.googleapis.com/css2?family=DM+Serif+Display&family=DM+Sans:wght@300;400;500;600&display=swap');
  html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
  .stApp { background: #f5f2ec; }
  [data-testid="stSidebar"] { background: #1a1a2e; border-right: 3px solid #c9a84c; }
  [data-testid="stSidebar"] * { color: #e8e0d0 !important; }
  [data-testid="stSidebar"] .stTextInput input { background: #0f0f1e; border: 1px solid #c9a84c; color: #e8e0d0 !important; border-radius: 6px; }
  .main-header { font-family: 'DM Serif Display', serif; font-size: 2.8rem; color: #1a1a2e; letter-spacing: -0.5px; line-height: 1.1; margin-bottom: 0.2rem; }
  .main-sub { font-size: 1rem; color: #6b6560; font-weight: 300; letter-spacing: 0.4px; margin-bottom: 2rem; }
  .gold-divider { height: 3px; background: linear-gradient(90deg, #c9a84c, #f0d080, #c9a84c); border-radius: 2px; margin: 1.5rem 0; }
  .section-label { font-family: 'DM Sans', sans-serif; font-size: 0.7rem; font-weight: 600; letter-spacing: 2px; text-transform: uppercase; color: #c9a84c; margin-bottom: 0.6rem; }
  .email-card { background: #ffffff; border-left: 4px solid #c9a84c; border-radius: 0 8px 8px 0; padding: 1.4rem 1.6rem; margin-bottom: 1.4rem; box-shadow: 0 2px 8px rgba(0,0,0,0.06); }
  .email-client { font-family: 'DM Serif Display', serif; font-size: 1.2rem; color: #1a1a2e; margin-bottom: 0.2rem; }
  .email-meta { font-size: 0.8rem; color: #8a7e6e; margin-bottom: 0.8rem; }
  .email-body { font-size: 0.9rem; color: #3a3530; white-space: pre-wrap; line-height: 1.7; font-family: 'DM Sans', sans-serif; }
  .stButton > button { background: #1a1a2e !important; color: #c9a84c !important; border: 2px solid #c9a84c !important; border-radius: 6px !important; font-family: 'DM Sans', sans-serif !important; font-weight: 600 !important; padding: 0.6rem 2rem !important; transition: all 0.2s ease !important; }
  .stButton > button:hover { background: #c9a84c !important; color: #1a1a2e !important; }
  [data-testid="stDataFrame"] { border-radius: 8px; overflow: hidden; border: 1px solid #ddd6c8; }
  [data-testid="stFileUploader"] { background: #ffffff; border: 2px dashed #c9a84c; border-radius: 10px; padding: 0.5rem; }
</style>
""", unsafe_allow_html=True)

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### 💼 AR Negotiator")
    st.markdown("---")
    
    st.markdown("**1. Google Gemini API Key**")
    api_key = st.text_input("Gemini Key", type="password", placeholder="AIza...", label_visibility="collapsed")
    
    st.markdown("**2. Gmail Sending Setup (Optional)**")
    sender_email = st.text_input("Sender Gmail Address", placeholder="you@gmail.com")
    app_password = st.text_input("Gmail App Password", type="password", placeholder="16-letter code")
    
    if sender_email and app_password:
        st.success("Live Sending Mode: ENABLED 🟢")
        mode = "live"
    else:
        st.warning("Preview Mode: Emails will NOT be sent 🟡")
        mode = "preview"

# ── Main page ─────────────────────────────────────────────────────────────────
st.markdown('<div class="main-header">Accounts Receivable<br>Negotiator</div>', unsafe_allow_html=True)
st.markdown('<div class="main-sub">AI-powered debt collection emails — professional, firm, and effective.</div>', unsafe_allow_html=True)
st.markdown('<div class="gold-divider"></div>', unsafe_allow_html=True)

# ── File upload ───────────────────────────────────────────────────────────────
st.markdown('<div class="section-label">Step 1 — Upload your receivables CSV</div>', unsafe_allow_html=True)
uploaded_file = st.file_uploader("Drop your CSV here", type=["csv"], label_visibility="collapsed")

df = None
REQUIRED_COLUMNS = {"Client Name", "Email", "Amount Owed", "Days Late"}

if uploaded_file:
    try:
        df = pd.read_csv(uploaded_file)
        missing = REQUIRED_COLUMNS - set(df.columns)
        if missing:
            st.error(f"❌ Missing columns: {', '.join(missing)}")
            df = None
        else:
            st.dataframe(df, use_container_width=True, hide_index=True)
    except Exception as e:
        st.error(f"Could not read the file: {e}")

# ── Generate & Send ───────────────────────────────────────────────────────────
st.markdown('<div class="gold-divider"></div>', unsafe_allow_html=True)
st.markdown('<div class="section-label">Step 2 — Generate & Send</div>', unsafe_allow_html=True)

btn_text = "🚀 Generate & Send Emails" if mode == "live" else "👁️ Preview Emails Only"
generate_btn = st.button(btn_text)

if generate_btn:
    if not api_key:
        st.error("⚠️ Please enter your Gemini API key in the sidebar first.")
    elif df is None:
        st.error("⚠️ Please upload a valid CSV file first.")
    else:
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel("gemini-2.5-flash") # Using the safe, free model
        
        progress = st.progress(0, text="Starting…")
        total = len(df)
        sent_count = 0
        
        for i, row in df.iterrows():
            client = row["Client Name"]
            target_email = row["Email"]
            amount = row["Amount Owed"]
            days = int(row["Days Late"])
            
            # 1. Generate Email via AI
            plan_text = "propose a 3-part payment plan" if days > 30 else "do not propose a payment plan"
            prompt = f"Write a professional debt collection email to {client}. Amount: ${amount}. Days Late: {days}. Instructions: {plan_text}. No subject line, just the body. End with 'Regards, Accounts Team'."
            
            try:
                response = model.generate_content(prompt)
                email_body = response.text.strip()
            except Exception as e:
                email_body = f"[AI Error: {e}]"
                
            # 2. Send Email via Gmail (If Live Mode)
            send_status = "🟡 PREVIEW ONLY"
            status_color = "#8a7e6e"
            
            if mode == "live" and "AI Error" not in email_body:
                try:
                    msg = EmailMessage()
                    msg.set_content(email_body)
                    msg['Subject'] = f"Important: Outstanding Invoice for {client}"
                    msg['From'] = sender_email
                    msg['To'] = target_email
                    
                    with smtplib.SMTP_SSL('smtp.gmail.com', 465) as smtp:
                        smtp.login(sender_email, app_password)
                        smtp.send_message(msg)
                    
                    send_status = "🟢 EMAIL SENT"
                    status_color = "#2e7d32"
                    sent_count += 1
                except Exception as e:
                    send_status = f"🔴 FAILED TO SEND: {e}"
                    status_color = "#c0392b"

            # 3. Display Card
            badge = "PAYMENT PLAN" if days > 30 else "STANDARD"
            st.markdown(f"""
            <div class="email-card">
                <div class="email-client">{client} <span style="font-size:0.7rem; color:#c9a84c;">[{badge}]</span></div>
                <div class="email-meta">📧 {target_email} | 💰 ${amount} | 🕐 {days} days late</div>
                <div class="email-body">{email_body}</div>
                <div style="margin-top:1rem; font-size:0.8rem; font-weight:bold; color:{status_color};">{send_status}</div>
            </div>
            """, unsafe_allow_html=True)
            
            progress.progress((i + 1) / total, text=f"Processing {i + 1} of {total}…")
            
        progress.empty()
        st.success(f"✅ Process complete! Sent {sent_count} out of {total} emails.")