import streamlit as st
import requests
import plotly.graph_objects as go
import unicodedata
from fpdf import FPDF

# --- PDF Generation Function ---
def clean_text(text):
    """Clean text to prevent PDF encoding errors with special AI generated characters"""
    if not text: 
        return "N/A"
    return unicodedata.normalize('NFKD', str(text)).encode('ascii', 'ignore').decode('ascii')

def create_pdf(result_data, idea_name):
    """Creates a formatted PDF report from the JSON data"""
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    
    # Document Title
    pdf.set_font("helvetica", "B", 18)
    pdf.cell(0, 10, "Zero2StartUPP - Business Plan Report", ln=True, align="C")
    pdf.set_font("helvetica", "I", 12)
    pdf.cell(0, 10, f"Idea: {clean_text(idea_name)}", ln=True, align="C")
    pdf.ln(10)
    
    # Helper function for PDF sections
    def add_section(title, content_dict):
        pdf.set_font("helvetica", "B", 14)
        pdf.set_text_color(46, 108, 128) # Streamlit Primary Color
        pdf.cell(0, 10, title, ln=True)
        pdf.set_text_color(0, 0, 0)
        pdf.ln(2)
        
        for key, val in content_dict.items():
            pdf.set_font("helvetica", "B", 11)
            pdf.cell(0, 8, clean_text(key).replace("_", " ").title() + ":", ln=True)
            pdf.set_font("helvetica", "", 11)
            pdf.multi_cell(0, 6, clean_text(val))
            pdf.ln(4)

    # 1. Business Model Canvas
    add_section("1. Business Model Canvas", result_data.get("bmc", {}))
    pdf.add_page()
    
    # 2. Market Sizing
    add_section("2. Market Sizing", result_data.get("market", {}))
    pdf.ln(5)
    
    # 3. Competitors
    pdf.set_font("helvetica", "B", 14)
    pdf.set_text_color(46, 108, 128)
    pdf.cell(0, 10, "3. Competitors Analysis", ln=True)
    pdf.set_text_color(0, 0, 0)
    pdf.ln(2)
    
    comps = result_data.get("competitors", {}).get("competitors_list", [])
    for c in comps:
        pdf.set_font("helvetica", "B", 12)
        pdf.cell(0, 8, f"Competitor: {clean_text(c.get('name', ''))}", ln=True)
        pdf.set_font("helvetica", "", 11)
        pdf.multi_cell(0, 6, f"- Strengths: {clean_text(c.get('strengths', ''))}")
        pdf.multi_cell(0, 6, f"- Weaknesses: {clean_text(c.get('weaknesses', ''))}")
        pdf.ln(4)
        
    pdf.add_page()
    
    # 4. SWOT Analysis
    add_section("4. SWOT Analysis", result_data.get("swot", {}))
    
    # Return PDF as bytes
    return bytes(pdf.output())

# --- Streamlit UI Configuration ---
st.set_page_config(
    page_title="Zero2StartUPP | AI Co-Founder",
    layout="wide",
    page_icon="🚀",
    initial_sidebar_state="collapsed"
)

st.title("🚀 Zero2StartUPP AI Dashboard")
st.markdown("Enter your startup idea, and our AI agents will build a complete business plan in seconds.")

# Input Section
idea = st.text_input("💡 Startup Idea:", placeholder="e.g., A tech sales B2B platform in Egypt")

if st.button("Analyze Idea Now", type="primary"):
    if not idea:
        st.warning("⚠️ Please enter a startup idea first!")
    else:
        with st.spinner("🧠 AI Agents are analyzing the market and competitors... Please wait."):
            try:
                response = requests.post(
                    "http://127.0.0.1:8000/api/v1/analyze", 
                    json={"idea": idea},
                    timeout=120
                )
                response.raise_for_status()
                result = response.json()
                
                st.success("✅ Analysis Completed Successfully!")
                
                # Generate PDF Bytes
                pdf_bytes = create_pdf(result, idea)
                
                # --- PDF Download Button ---
                st.download_button(
                    label="📄 Download Report as PDF",
                    data=pdf_bytes,
                    file_name="Zero2StartUPP_Business_Plan.pdf",
                    mime="application/pdf",
                    type="secondary"
                )
                st.markdown("---")
                
                # Tabs Layout
                tab1, tab2, tab3, tab4 = st.tabs([
                    "🧩 Business Model Canvas", 
                    "📊 Market Sizing", 
                    "⚔️ Competitors", 
                    "🎯 SWOT Analysis"
                ])
                
                # --- TAB 1: Business Model Canvas (BMC) ---
                with tab1:
                    st.header("Business Model Canvas")
                    bmc = result.get("bmc", {})
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.info(f"**🤝 Key Partners:**\n\n{bmc.get('key_partners', 'N/A')}")
                        st.info(f"**⚙️ Key Activities:**\n\n{bmc.get('key_activities', 'N/A')}")
                        st.info(f"**📦 Key Resources:**\n\n{bmc.get('key_resources', 'N/A')}")
                    with col2:
                        st.success(f"**💎 Value Proposition:**\n\n{bmc.get('value_proposition', 'N/A')}")
                        st.success(f"**❤️ Customer Relationships:**\n\n{bmc.get('customer_relationships', 'N/A')}")
                        st.success(f"**🚚 Channels:**\n\n{bmc.get('channels', 'N/A')}")
                    with col3:
                        st.warning(f"**🎯 Customer Segments:**\n\n{bmc.get('customer_segments', 'N/A')}")
                        st.error(f"**💰 Cost Structure:**\n\n{bmc.get('cost_structure', 'N/A')}")
                        st.error(f"**💵 Revenue Streams:**\n\n{bmc.get('revenue_streams', 'N/A')}")

                # --- TAB 2: Market Sizing & Funnel Chart ---
                with tab2:
                    st.header("Market Sizing (TAM, SAM, SOM)")
                    market = result.get("market", {})
                    tam_val = market.get("tam", "N/A")
                    sam_val = market.get("sam", "N/A")
                    som_val = market.get("som", "N/A")
                    
                    m_col1, m_col2, m_col3 = st.columns(3)
                    m_col1.metric("🌍 TAM (Total Addressable)", tam_val)
                    m_col2.metric("🎯 SAM (Serviceable Available)", sam_val)
                    m_col3.metric("🎯 SOM (Serviceable Obtainable)", som_val)

                    st.markdown("---")
                    fig = go.Figure(go.Funnel(
                        y=["TAM", "SAM", "SOM"],
                        x=[100, 50, 15], 
                        textposition="inside",
                        textinfo="text",
                        text=[f"TAM: {tam_val}", f"SAM: {sam_val}", f"SOM: {som_val}"],
                        marker={"color": ["#1f77b4", "#ff7f0e", "#2ca02c"]}
                    ))
                    fig.update_layout(
                        margin={"l": 20, "r": 20, "t": 30, "b": 20},
                        paper_bgcolor="rgba(0,0,0,0)",
                        plot_bgcolor="rgba(0,0,0,0)"
                    )
                    st.plotly_chart(fig, use_container_width=True)

                # --- TAB 3: Competitors ---
                with tab3:
                    st.header("Key Competitors")
                    competitors = result.get("competitors", {}).get("competitors_list", [])
                    if competitors:
                        for comp in competitors:
                            with st.expander(f"🏢 {comp.get('name', 'Unknown')}", expanded=True):
                                st.write(f"**💪 Strengths:** {comp.get('strengths', 'N/A')}")
                                st.write(f"**📉 Weaknesses:** {comp.get('weaknesses', 'N/A')}")
                    else:
                        st.info("ℹ️ No direct competitors found.")

                # --- TAB 4: SWOT Analysis ---
                with tab4:
                    st.header("SWOT Analysis")
                    swot = result.get("swot", {})
                    s_col1, s_col2 = st.columns(2)
                    with s_col1:
                        st.success(f"**💪 Strengths:**\n\n{swot.get('strengths', 'N/A')}")
                        st.info(f"**🚀 Opportunities:**\n\n{swot.get('opportunities', 'N/A')}")
                    with s_col2:
                        st.error(f"**📉 Weaknesses:**\n\n{swot.get('weaknesses', 'N/A')}")
                        st.warning(f"**⚠️ Threats:**\n\n{swot.get('threats', 'N/A')}")

            except requests.exceptions.ConnectionError:
                st.error("❌ Connection Error: Ensure your FastAPI backend (uvicorn) is running.")
            except Exception as e:
                st.error(f"❌ An error occurred: {e}")