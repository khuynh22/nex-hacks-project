"""
chAIn Command Center Dashboard
==============================
Streamlit-based real-time monitoring interface for the Multi-Agent Council.

Features:
- Live agent debate trace
- World map with vessel tracking
- ROI metrics visualization
- Intervention timeline
"""

import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
import time

# Page configuration
st.set_page_config(
    page_title="chAIn Command Center",
    page_icon="🚢",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom CSS for styling
st.markdown("""
<style>
    .agent-message {
        padding: 10px;
        border-radius: 8px;
        margin: 5px 0;
    }
    .sensor { background-color: #e3f2fd; border-left: 4px solid #2196F3; }
    .cosmos { background-color: #f3e5f5; border-left: 4px solid #9C27B0; }
    .architect { background-color: #e8f5e9; border-left: 4px solid #4CAF50; }
    .skeptic { background-color: #fff3e0; border-left: 4px solid #FF9800; }
    .executor { background-color: #ffebee; border-left: 4px solid #F44336; }
    .metric-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 20px;
        border-radius: 12px;
        color: white;
    }
</style>
""", unsafe_allow_html=True)


def render_header():
    """Render the dashboard header."""
    col1, col2, col3 = st.columns([2, 4, 2])
    
    with col1:
        st.image("https://via.placeholder.com/150x50?text=chAIn", width=150)
    
    with col2:
        st.markdown("# 🚢 chAIn Command Center")
        st.markdown("*Autonomous Supply Chain Resilience Oracle*")
    
    with col3:
        st.metric("System Status", "🟢 ACTIVE")
        st.caption(f"Last update: {datetime.now().strftime('%H:%M:%S')}")


def render_world_map():
    """Render the world map with vessel tracking."""
    st.subheader("🗺️ Global Supply Chain View")
    
    # Sample vessel data
    vessels = [
        {"name": "MV Pacific Trader", "lat": 14.5, "lon": 120.9, "status": "At Risk"},
        {"name": "SS Atlantic Runner", "lat": 35.6, "lon": -74.0, "status": "On Schedule"},
        {"name": "MV Indian Ocean", "lat": 12.9, "lon": 77.6, "status": "On Schedule"},
    ]
    
    # Typhoon area
    typhoon_lat = [12, 14, 18, 20, 18, 14, 12]
    typhoon_lon = [118, 115, 118, 122, 126, 125, 118]
    
    fig = go.Figure()
    
    # Add typhoon warning zone
    fig.add_trace(go.Scattergeo(
        lat=typhoon_lat,
        lon=typhoon_lon,
        mode='lines',
        fill='toself',
        fillcolor='rgba(255, 0, 0, 0.2)',
        line=dict(color='red', width=2),
        name='Typhoon Zone',
    ))
    
    # Add vessels
    for vessel in vessels:
        color = 'red' if vessel["status"] == "At Risk" else 'green'
        fig.add_trace(go.Scattergeo(
            lat=[vessel["lat"]],
            lon=[vessel["lon"]],
            mode='markers+text',
            marker=dict(size=15, color=color, symbol='triangle-up'),
            text=[vessel["name"]],
            textposition='top center',
            name=vessel["name"],
        ))
    
    fig.update_layout(
        geo=dict(
            projection_type='natural earth',
            showland=True,
            landcolor='rgb(243, 243, 243)',
            countrycolor='rgb(204, 204, 204)',
            showocean=True,
            oceancolor='rgb(230, 245, 255)',
            center=dict(lat=20, lon=140),
        ),
        height=400,
        margin=dict(l=0, r=0, t=0, b=0),
    )
    
    st.plotly_chart(fig, use_container_width=True)


def render_agent_trace():
    """Render the agent debate trace."""
    st.subheader("🤖 Agent Council Debate")
    
    # Placeholder messages - will be replaced with live stream
    messages = [
        ("sensor", "[SENSOR] World snapshot updated. Detected: Typhoon Warning in South China Sea."),
        ("cosmos", "[COSMOS] Simulation complete. Primary outcome (65% prob): 3-day delay if current route maintained."),
        ("architect", "[ARCHITECT] Proposed: Northern Pacific Reroute. Net savings: $280,500"),
        ("skeptic", "[SKEPTIC] Challenging assumption: What's the confidence level on the typhoon track?"),
        ("architect", "[ARCHITECT] Updated analysis: NOAA model consensus at 85% confidence for current track."),
        ("skeptic", "[SKEPTIC] Plan APPROVED. ROI justified with $280,500 net savings."),
        ("executor", "[EXECUTOR] Reroute command sent. Confirmation ID: RRT-2026-0117-001"),
    ]
    
    trace_container = st.container()
    
    with trace_container:
        for agent, message in messages:
            st.markdown(f'<div class="agent-message {agent}">{message}</div>', unsafe_allow_html=True)


def render_roi_metrics():
    """Render ROI metrics cards."""
    st.subheader("💰 Intervention ROI Analysis")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric(
            "Cost of Inaction",
            "$292,500",
            delta=None,
            help="Expected loss if no action taken (65% × $450,000)"
        )
    
    with col2:
        st.metric(
            "Cost of Mitigation",
            "$12,000",
            delta=None,
            help="Additional fuel and time for northern reroute"
        )
    
    with col3:
        st.metric(
            "Net Savings",
            "$280,500",
            delta="+2,337%",
            delta_color="normal",
            help="ROI from executing the intervention"
        )


def render_simulation_outcomes():
    """Render simulation outcome probabilities."""
    st.subheader("🎯 NVIDIA Cosmos Simulation Outcomes")
    
    outcomes = {
        "3-Day Delay (Current Route)": 65,
        "Minor Delay (12h)": 20,
        "No Impact": 15,
    }
    
    fig = px.pie(
        values=list(outcomes.values()),
        names=list(outcomes.keys()),
        hole=0.4,
        color_discrete_sequence=['#FF6B6B', '#FFE66D', '#4ECDC4']
    )
    
    fig.update_layout(
        height=300,
        margin=dict(l=20, r=20, t=20, b=20),
    )
    
    st.plotly_chart(fig, use_container_width=True)


def render_timeline():
    """Render intervention timeline."""
    st.subheader("⏱️ Time to Action")
    
    timeline_data = {
        "Phase": ["Detection", "Simulation", "Debate", "Consensus", "Execution"],
        "Duration (sec)": [45, 120, 90, 30, 15],
        "Status": ["✅", "✅", "✅", "✅", "✅"],
    }
    
    col1, col2 = st.columns([3, 1])
    
    with col1:
        fig = px.bar(
            x=timeline_data["Duration (sec)"],
            y=timeline_data["Phase"],
            orientation='h',
            color=timeline_data["Duration (sec)"],
            color_continuous_scale='Viridis',
        )
        fig.update_layout(
            height=250,
            margin=dict(l=0, r=0, t=0, b=0),
            showlegend=False,
            xaxis_title="Seconds",
            yaxis_title="",
        )
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        total_time = sum(timeline_data["Duration (sec)"])
        st.metric("Total Time", f"{total_time} sec")
        st.metric("Traditional", "48 hours")
        st.metric("Improvement", "576x faster", delta="🚀")


def render_sidebar():
    """Render the sidebar with controls."""
    with st.sidebar:
        st.markdown("## ⚙️ Control Panel")
        
        st.markdown("### Scenario Selection")
        scenario = st.selectbox(
            "Active Scenario",
            ["Typhoon - Pacific Route", "Port Strike - LA", "Suez Canal Blockage"]
        )
        
        st.markdown("### Agent Settings")
        skeptic_rigor = st.slider("Skeptic Rigor", 1, 10, 7)
        auto_execute = st.checkbox("Auto-Execute on Consensus", value=False)
        
        st.markdown("### Data Sources")
        st.checkbox("Weather MCP", value=True)
        st.checkbox("Maritime AIS", value=True)
        st.checkbox("Traffic Data", value=True)
        
        st.markdown("---")
        
        if st.button("🔄 Run New Simulation", type="primary", use_container_width=True):
            st.toast("Triggering new Council session...")
        
        if st.button("📊 Export Report", use_container_width=True):
            st.toast("Generating PDF report...")


def main():
    """Main dashboard entry point."""
    render_sidebar()
    render_header()
    
    st.markdown("---")
    
    # Main content area
    col1, col2 = st.columns([2, 1])
    
    with col1:
        render_world_map()
        render_agent_trace()
    
    with col2:
        render_roi_metrics()
        render_simulation_outcomes()
    
    st.markdown("---")
    render_timeline()
    
    # Footer
    st.markdown("---")
    st.markdown(
        "<center><small>chAIn v0.1.0 | nexHacks 2026 | "
        "Powered by NVIDIA Cosmos & LangGraph</small></center>",
        unsafe_allow_html=True
    )


if __name__ == "__main__":
    main()
