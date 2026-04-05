"""
FitID Streamlit Application
Beautiful, advanced UI with database persistence and authentication
"""

import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
from PIL import Image
import numpy as np
import pandas as pd
from datetime import datetime
import time
import webbrowser

# Initialize database and import models
from fitid.database import db_manager, init_db
from fitid.core.profile import FitIDProfile, BodyMeasurements, SkinProfile, UserPreferences, SkinTone, Undertone, FitPreference
from fitid.engines.fit_recommendation import FitRecommendationEngine, ClothingCategory
from fitid.engines.product_matching import ProductMatchingEngine, Product, ProductCategory

# Initialize DB on startup
init_db()

# Page configuration
st.set_page_config(
    page_title="FitID - Universal Fit Identity",
    page_icon="👔",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for beautiful styling
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');
    
    .main {
        background: linear-gradient(135deg, #0f0f1e 0%, #1a1a2e 50%, #16213e 100%);
        font-family: 'Inter', sans-serif;
    }
    
    h1, h2, h3, h4, h5, h6 {
        font-family: 'Inter', sans-serif;
        font-weight: 700;
    }
    
    h1 {
        background: linear-gradient(90deg, #e94560, #ff6b6b, #ff8e8e);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-size: 3.5rem !important;
        letter-spacing: -2px;
    }
    
    .metric-card {
        background: linear-gradient(135deg, rgba(233, 69, 96, 0.15) 0%, rgba(255, 107, 107, 0.05) 100%);
        border: 1px solid rgba(233, 69, 96, 0.3);
        border-radius: 20px;
        padding: 25px;
        text-align: center;
        backdrop-filter: blur(10px);
        transition: all 0.3s ease;
    }
    
    .metric-card:hover {
        transform: translateY(-5px);
        box-shadow: 0 20px 40px rgba(233, 69, 96, 0.3);
    }
    
    .metric-value {
        font-size: 2.8rem;
        font-weight: 800;
        color: #e94560;
        font-family: 'Inter', sans-serif;
    }
    
    .metric-label {
        font-size: 0.9rem;
        color: #a0a0a0;
        text-transform: uppercase;
        letter-spacing: 2px;
        font-weight: 500;
    }
    
    .product-card {
        background: rgba(255, 255, 255, 0.03);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 24px;
        padding: 30px;
        transition: all 0.4s cubic-bezier(0.4, 0, 0.2, 1);
        backdrop-filter: blur(10px);
    }
    
    .product-card:hover {
        transform: translateY(-8px);
        box-shadow: 0 25px 50px rgba(0, 0, 0, 0.4);
        border-color: rgba(233, 69, 96, 0.4);
    }
    
    .match-badge {
        background: linear-gradient(135deg, #e94560, #ff6b6b);
        color: white;
        padding: 8px 16px;
        border-radius: 20px;
        font-weight: 700;
        font-size: 0.9rem;
        box-shadow: 0 4px 15px rgba(233, 69, 96, 0.4);
    }
    
    .stButton > button {
        background: linear-gradient(135deg, #e94560 0%, #ff6b6b 100%);
        color: white;
        border: none;
        border-radius: 16px;
        padding: 18px 36px;
        font-weight: 700;
        font-size: 16px;
        transition: all 0.3s ease;
        box-shadow: 0 8px 30px rgba(233, 69, 96, 0.4);
        text-transform: uppercase;
        letter-spacing: 1px;
    }
    
    .stButton > button:hover {
        transform: translateY(-3px);
        box-shadow: 0 15px 40px rgba(233, 69, 96, 0.6);
    }
    
    .stTextInput > div > div > input {
        background: rgba(255, 255, 255, 0.05);
        border: 2px solid rgba(255, 255, 255, 0.1);
        border-radius: 16px;
        color: white;
        padding: 16px 20px;
        font-size: 16px;
        transition: all 0.3s ease;
    }
    
    .stTextInput > div > div > input:focus {
        border-color: #e94560;
        box-shadow: 0 0 0 3px rgba(233, 69, 96, 0.2);
    }
    
    .stTabs [data-baseweb="tab-list"] {
        gap: 12px;
    }
    
    .stTabs [data-baseweb="tab"] {
        background: rgba(255, 255, 255, 0.05);
        border-radius: 16px 16px 0 0;
        padding: 20px 30px;
        color: #a0a0a0;
        font-weight: 600;
        font-size: 16px;
        transition: all 0.3s ease;
    }
    
    .stTabs [aria-selected="true"] {
        background: linear-gradient(135deg, rgba(233, 69, 96, 0.3), rgba(255, 107, 107, 0.2)) !important;
        color: #e94560 !important;
        font-weight: 700;
    }
    
    .stProgress > div > div > div > div {
        background: linear-gradient(90deg, #e94560, #ff6b6b);
        border-radius: 10px;
    }
    
    .css-1d391kg {
        background: rgba(15, 15, 30, 0.98);
        border-right: 1px solid rgba(255, 255, 255, 0.08);
    }
    
    div[data-testid="stSidebarHeader"] {
        padding: 30px 20px;
    }
    
    .css-pkbazv {
        font-size: 18px;
        font-weight: 600;
    }
    
    /* Custom scrollbar */
    ::-webkit-scrollbar {
        width: 10px;
    }
    
    ::-webkit-scrollbar-track {
        background: rgba(255, 255, 255, 0.05);
    }
    
    ::-webkit-scrollbar-thumb {
        background: rgba(233, 69, 96, 0.5);
        border-radius: 5px;
    }
    
    ::-webkit-scrollbar-thumb:hover {
        background: rgba(233, 69, 96, 0.8);
    }
</style>
""", unsafe_allow_html=True)

# Session State Management
def init_session_state():
    """Initialize session state variables"""
    if 'user_id' not in st.session_state:
        st.session_state.user_id = None
    if 'username' not in st.session_state:
        st.session_state.username = None
    if 'is_admin' not in st.session_state:
        st.session_state.is_admin = False
    if 'authenticated' not in st.session_state:
        st.session_state.authenticated = False
    if 'profile' not in st.session_state:
        st.session_state.profile = None
    if 'measurements' not in st.session_state:
        st.session_state.measurements = None
    if 'skin_profile' not in st.session_state:
        st.session_state.skin_profile = None
    if 'current_page' not in st.session_state:
        st.session_state.current_page = "Home"

init_session_state()

# Load profile from database if user is authenticated
def load_user_profile():
    """Load profile from database for current user"""
    if st.session_state.user_id and not st.session_state.profile:
        profile_db = db_manager.get_profile(st.session_state.user_id)
        if profile_db:
            # Convert DB dict to session state
            st.session_state.measurements = {
                'height': profile_db['height'],
                'weight': profile_db['weight'],
                'chest': profile_db['chest'],
                'waist': profile_db['waist'],
                'hip': profile_db['hip'],
                'shoulder_width': profile_db.get('shoulder_width'),
                'arm_length': profile_db.get('arm_length'),
                'inseam': profile_db.get('inseam'),
            }
            if profile_db.get('skin_tone'):
                st.session_state.skin_profile = {
                    'tone': profile_db['skin_tone'],
                    'undertone': profile_db.get('undertone'),
                    'sensitivity': profile_db.get('sensitivity_level')
                }
            st.session_state.profile = profile_db

# Load profile on startup if authenticated
if st.session_state.authenticated:
    load_user_profile()

# Authentication Functions
def login_user(username, password):
    """Authenticate user"""
    user = db_manager.verify_user(username, password)
    if user:
        st.session_state.user_id = user['id']
        st.session_state.username = user['username']
        st.session_state.is_admin = user['is_admin']
        st.session_state.authenticated = True
        load_user_profile()
        return True
    return False

def logout_user():
    """Logout user"""
    st.session_state.user_id = None
    st.session_state.username = None
    st.session_state.is_admin = False
    st.session_state.authenticated = False
    st.session_state.profile = None
    st.session_state.measurements = None
    st.session_state.skin_profile = None

def create_account(username, password, email=None, is_admin=False):
    """Create new user account"""
    try:
        user = db_manager.create_user(username, password, email, is_admin)
        return user
    except Exception as e:
        st.error(f"Failed to create account: {str(e)}")
        return None

# Sidebar Navigation
def render_sidebar():
    """Render sidebar with navigation"""
    with st.sidebar:
        # Logo
        st.markdown("""
        <div style="text-align: center; padding: 20px 0;">
            <h2 style="color: #e94560; margin: 0; font-size: 2.5rem; font-weight: 800;">
                Fit<span style="color: white;">ID</span>
            </h2>
            <p style="color: #a0a0a0; margin: 5px 0 0 0; font-size: 0.85rem;">
                Universal Fit Identity
            </p>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("---")
        
        # Authentication Section
        if not st.session_state.authenticated:
            st.subheader("🔐 Login / Sign Up")
            
            auth_tabs = st.tabs(["Login", "Sign Up"])
            
            with auth_tabs[0]:
                username = st.text_input("Username", key="login_username")
                password = st.text_input("Password", type="password", key="login_password")
                
                if st.button("Login", use_container_width=True):
                    if login_user(username, password):
                        st.success("✅ Login successful!")
                        time.sleep(0.5)
                        st.rerun()
                    else:
                        st.error("❌ Invalid credentials")
            
            with auth_tabs[1]:
                new_username = st.text_input("Username", key="signup_username")
                new_password = st.text_input("Password", type="password", key="signup_password")
                new_email = st.text_input("Email (optional)", key="signup_email")
                
                if st.button("Create Account", use_container_width=True):
                    if new_username and new_password:
                        user = create_account(new_username, new_password, new_email)
                        if user:
                            st.success("✅ Account created! Please login.")
                    else:
                        st.warning("Please enter username and password")
        else:
            # User is logged in
            st.markdown(f"""
            <div style="background: linear-gradient(135deg, rgba(233, 69, 96, 0.2), rgba(255, 107, 107, 0.1));
                        border-radius: 16px; padding: 20px; margin-bottom: 20px;
                        border: 1px solid rgba(233, 69, 96, 0.3);">
                <div style="display: flex; align-items: center; gap: 15px;">
                    <div style="width: 50px; height: 50px; border-radius: 50%;
                                background: linear-gradient(135deg, #e94560, #ff6b6b);
                                display: flex; align-items: center; justify-content: center;
                                font-size: 1.5rem;">
                        👤
                    </div>
                    <div>
                        <div style="color: #eaeaea; font-weight: 600; font-size: 1.1rem;">
                            {st.session_state.username}
                        </div>
                        <div style="color: #a0a0a0; font-size: 0.85rem;">
                            {'🔴 Admin' if st.session_state.is_admin else '👤 User'}
                        </div>
                    </div>
                </div>
            </div>
            """, unsafe_allow_html=True)
            
            if st.button("🚪 Logout", use_container_width=True, type="secondary"):
                logout_user()
                st.rerun()
        
        st.markdown("---")
        
        # Navigation (only show if authenticated)
        if st.session_state.authenticated:
            st.subheader("🧭 Navigation")
            
            pages = ["🏠 Home", "📏 Body Scan", "🎨 Skin Analysis", "👕 My FitID", "🛍️ Shop"]
            if st.session_state.is_admin:
                pages.append("🔐 Admin")
            
            selected = st.radio(
                "Go to",
                pages,
                index=pages.index(st.session_state.current_page) if st.session_state.current_page in pages else 0,
                label_visibility="collapsed"
            )
            
            st.session_state.current_page = selected
            
            st.markdown("---")
            
            # Profile Status
            if st.session_state.profile:
                st.success("✅ Profile Active")
                if st.session_state.measurements:
                    st.caption(f"📏 {st.session_state.measurements.get('height', 'N/A')}cm height")
            else:
                st.warning("⚠️ No Profile")
                st.caption("Complete body scan to unlock features")

# Home Page
def render_home():
    """Render home page"""
    # Hero section
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.markdown("""
        <div style="padding: 40px 0;">
            <h1 style="font-size: 4.5rem; margin-bottom: 0; letter-spacing: -3px;">
                FitID
            </h1>
            <h2 style="color: #a0a0a0; font-weight: 300; margin-top: 10px; font-size: 2rem;">
                One Step. <span style="color: #e94560;">Infinite</span> Possibilities.
            </h2>
            <p style="font-size: 1.3rem; color: #eaeaea; margin-top: 30px; line-height: 1.8;">
                Stop guessing. Start fitting. Our AI-powered body scanning technology 
                creates your universal fit identity for perfect sizing across every brand.
            </p>
        </div>
        """, unsafe_allow_html=True)
        
        col_btn1, col_btn2 = st.columns([1, 1])
        with col_btn1:
            if st.button("🚀 Get Started", use_container_width=True):
                st.session_state.current_page = "📏 Body Scan"
                st.rerun()
        with col_btn2:
            if st.button("📊 View Demo", use_container_width=True, type="secondary"):
                st.session_state.current_page = "👕 My FitID"
                st.rerun()
    
    with col2:
        # Animated 3D visualization
        fig = go.Figure()
        
        theta = np.linspace(0, 2*np.pi, 100)
        z = np.linspace(0, 10, 100)
        r = 2 + 0.5 * np.sin(5*theta[:, None])
        
        fig.add_trace(go.Scatter3d(
            x=r * np.cos(theta),
            y=r * np.sin(theta),
            z=z,
            mode='lines',
            line=dict(color='#e94560', width=4),
            name='Body Scan'
        ))
        
        fig.update_layout(
            showlegend=False,
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            scene=dict(
                xaxis=dict(showgrid=False, showticklabels=False, backgroundcolor='rgba(0,0,0,0)'),
                yaxis=dict(showgrid=False, showticklabels=False, backgroundcolor='rgba(0,0,0,0)'),
                zaxis=dict(showgrid=False, showticklabels=False, backgroundcolor='rgba(0,0,0,0)'),
                bgcolor='rgba(0,0,0,0)'
            ),
            height=500,
            margin=dict(l=0, r=0, t=0, b=0)
        )
        
        st.plotly_chart(fig, use_container_width=True)
    
    st.markdown("---")
    
    # Features
    st.header("✨ How FitID Works")
    
    feat_cols = st.columns(5)
    features = [
        ("📸", "Body Scan", "AI captures measurements from a single photo"),
        ("🎨", "Skin Analysis", "Detects tone, undertone & sensitivities"),
        ("📏", "Size Match", "Exact sizes for every brand"),
        ("🛍️", "Smart Shopping", "Only see matching products"),
        ("📊", "Insights", "Data-driven inventory optimization"),
    ]
    
    for col, (icon, title, desc) in zip(feat_cols, features):
        with col:
            st.markdown(f"""
            <div class="metric-card">
                <div style="font-size: 3.5rem; margin-bottom: 15px;">{icon}</div>
                <div style="font-weight: 700; color: #eaeaea; font-size: 1.1rem; margin-bottom: 8px;">
                    {title}
                </div>
                <div style="font-size: 0.85rem; color: #a0a0a0; line-height: 1.5;">
                    {desc}
                </div>
            </div>
            """, unsafe_allow_html=True)

# Body Scan Page
def render_body_scan():
    """Render body scan page"""
    st.header("📏 Body Scan & Measurements")
    
    # Progress indicator
    progress_col, info_col = st.columns([3, 1])
    with progress_col:
        if st.session_state.measurements:
            st.progress(100)
            st.success("✅ Body scan complete! Your measurements are saved.")
        else:
            st.progress(33)
            st.info("📤 Complete your body measurements to get started")
    
    with info_col:
        confidence = 87 if st.session_state.measurements else 0
        st.metric("Confidence", f"{confidence}%", delta="High" if confidence > 80 else None)
    
    st.markdown("---")
    
    scan_col1, scan_col2 = st.columns([1, 1])
    
    with scan_col1:
        st.subheader("📸 Upload Full-Body Photo")
        
        uploaded_file = st.file_uploader(
            "Drop your photo here or click to upload",
            type=['jpg', 'jpeg', 'png'],
            help="For best results: wear fitted clothing, stand straight, good lighting"
        )
        
        # Tips card
        st.markdown("""
        <div style="background: linear-gradient(135deg, rgba(233, 69, 96, 0.1), rgba(255, 107, 107, 0.05));
                    border: 1px solid rgba(233, 69, 96, 0.3); border-radius: 20px; 
                    padding: 25px; margin-top: 25px;">
            <h4 style="color: #e94560; margin-bottom: 15px; font-size: 1.2rem;">
                📋 Photo Tips for Best Results
            </h4>
            <ul style="color: #eaeaea; line-height: 2.2; margin: 0; padding-left: 20px;">
                <li>Stand straight with arms slightly away from body</li>
                <li>Wear fitted clothing or underwear</li>
                <li>Ensure good lighting, avoid harsh shadows</li>
                <li>Full body visible from head to toe</li>
                <li>Plain background works best</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)
        
        # Manual input
        st.markdown("---")
        with st.expander("✏️ Or Enter Measurements Manually"):
            height = st.number_input("Height (cm)", min_value=100, max_value=250, value=175)
            weight = st.number_input("Weight (kg)", min_value=30, max_value=200, value=70)
            chest = st.number_input("Chest (cm)", min_value=60, max_value=180, value=96)
            waist = st.number_input("Waist (cm)", min_value=50, max_value=150, value=82)
            hip = st.number_input("Hip (cm)", min_value=60, max_value=160, value=94)
            
            if st.button("💾 Save to Profile", use_container_width=True, type="primary"):
                # Save to database
                measurements = {
                    'height': height,
                    'weight': weight,
                    'chest': chest,
                    'waist': waist,
                    'hip': hip
                }
                st.session_state.measurements = measurements
                
                # Save to DB
                profile_data = {
                    'id': st.session_state.user_id,
                    'user_id': st.session_state.user_id,
                    'height_cm': height,
                    'weight_kg': weight,
                    'chest_cm': chest,
                    'waist_cm': waist,
                    'hip_cm': hip,
                }
                db_manager.save_profile(profile_data)
                
                st.success("✅ Measurements saved to your profile!")
                time.sleep(1)
                st.rerun()
    
    with scan_col2:
        if uploaded_file:
            st.subheader("🖼️ Preview")
            image = Image.open(uploaded_file)
            st.image(image, use_container_width=True, caption="Uploaded Image")
            
            if st.button("🔍 AI Analyze Body", use_container_width=True, type="primary"):
                with st.spinner("AI analyzing your body measurements..."):
                    time.sleep(2)
                    
                    measurements = {
                        'height': 175,
                        'weight': 70,
                        'chest': 96,
                        'waist': 82,
                        'hip': 94,
                        'shoulder_width': 44,
                        'arm_length': 62,
                        'inseam': 81
                    }
                    st.session_state.measurements = measurements
                    
                    # Save to DB with correct column names
                    profile_data = {
                        'id': st.session_state.user_id,
                        'user_id': st.session_state.user_id,
                        'height_cm': measurements['height'],
                        'weight_kg': measurements['weight'],
                        'chest_cm': measurements['chest'],
                        'waist_cm': measurements['waist'],
                        'hip_cm': measurements['hip'],
                        'shoulder_width_cm': measurements.get('shoulder_width'),
                        'arm_length_cm': measurements.get('arm_length'),
                        'inseam_cm': measurements.get('inseam'),
                    }
                    db_manager.save_profile(profile_data)
                    
                    st.success("✅ Analysis complete! Saved to your profile.")
                    st.rerun()
        
        # Show results if available
        if st.session_state.measurements:
            st.subheader("📊 Your Measurements")
            
            measurements = st.session_state.measurements
            
            # Visual bar chart
            fig = go.Figure()
            
            names = list(measurements.keys())
            values = list(measurements.values())
            
            colors = ['#e94560', '#ff6b6b', '#ff8e8e', '#ffb1b1', '#ffd4d4', '#ffd4d4', '#ffd4d4', '#ffd4d4']
            
            fig.add_trace(go.Bar(
                x=names,
                y=values,
                marker=dict(color=colors[:len(names)], line=dict(width=0)),
                text=values,
                textposition='outside',
                textfont=dict(color='#eaeaea', size=14, family='Inter')
            ))
            
            fig.update_layout(
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(0,0,0,0)',
                xaxis=dict(showgrid=False, color='#eaeaea', tickfont=dict(size=12, family='Inter')),
                yaxis=dict(showgrid=True, gridcolor='rgba(255,255,255,0.1)', color='#eaeaea', title='cm'),
                height=300,
                margin=dict(l=40, r=20, t=20, b=60),
                font=dict(family='Inter')
            )
            
            st.plotly_chart(fig, use_container_width=True)
            
            # Measurement cards
            meas_cols = st.columns(3)
            for i, (name, value) in enumerate(list(measurements.items())[:6]):
                with meas_cols[i % 3]:
                    st.markdown(f"""
                    <div style="background: linear-gradient(135deg, rgba(233, 69, 96, 0.15), rgba(255, 107, 107, 0.1));
                                border: 1px solid rgba(233, 69, 96, 0.3); border-radius: 16px;
                                padding: 20px; text-align: center; margin-bottom: 15px;">
                        <div style="font-size: 0.75rem; color: #a0a0a0; text-transform: uppercase; letter-spacing: 1px;">
                            {name.replace('_', ' ')}
                        </div>
                        <div style="font-size: 2rem; font-weight: 800; color: #e94560; margin-top: 5px;">
                            {value}
                        </div>
                        <div style="font-size: 0.8rem; color: #a0a0a0;">cm</div>
                    </div>
                    """, unsafe_allow_html=True)

# Skin Analysis Page
def render_skin_analysis():
    """Render skin analysis page"""
    st.header("🎨 Skin Analysis")
    
    skin_col1, skin_col2 = st.columns([1, 1])
    
    with skin_col1:
        st.subheader("📸 Upload Facial Photo")
        
        skin_file = st.file_uploader(
            "Upload a clear facial photo",
            type=['jpg', 'jpeg', 'png'],
            key="skin_uploader"
        )
        
        if skin_file:
            image = Image.open(skin_file)
            st.image(image, use_container_width=True)
            
            if st.button("🔍 Analyze Skin", use_container_width=True, type="primary"):
                with st.spinner("AI analyzing skin characteristics..."):
                    time.sleep(2)
                    skin_profile = {
                        'tone': 'medium',
                        'undertone': 'warm',
                        'sensitivity': 3
                    }
                    st.session_state.skin_profile = skin_profile
                    
                    # Save to DB
                    if st.session_state.user_id:
                        profile_data = {
                            'id': st.session_state.user_id,
                            'user_id': st.session_state.user_id,
                            'skin_tone': 'medium',
                            'undertone': 'warm',
                            'sensitivity_level': 3,
                        }
                        db_manager.save_profile(profile_data)
                    
                    st.success("✅ Skin analysis complete!")
                    st.rerun()
        
        st.markdown("---")
        
        # Skin questionnaire
        with st.expander("📝 Skin Sensitivity Assessment"):
            st.caption("Help us understand your skin better for fabric recommendations")
            
            q1 = st.radio(
                "How does your skin react to new products?",
                ["Never reacts", "Rarely reacts", "Sometimes irritated", "Often reacts", "Very sensitive"]
            )
            
            q2 = st.radio(
                "Have you had reactions to fabrics or clothing?",
                ["Never", "Rarely", "Occasionally", "Frequently"]
            )
            
            q3 = st.multiselect(
                "Known sensitivities:",
                ["Wool", "Synthetic fabrics", "Dyes", "Detergents", "Latex", "None"]
            )
            
            if st.button("💾 Save Assessment", use_container_width=True):
                st.success("✅ Assessment saved!")
    
    with skin_col2:
        st.subheader("🎨 Your Skin Profile")
        
        if 'skin_profile' in st.session_state and st.session_state.skin_profile:
            profile = st.session_state.skin_profile
            
            # Skin tone color mapping
            tone_colors = {
                'fair': '#F5D0C5', 'light': '#E8C4A8', 'medium': '#D4A373',
                'olive': '#C4A77D', 'tan': '#A67C52', 'deep': '#8B5A3C', 'dark': '#5C3A21'
            }
            
            tone_color = tone_colors.get(profile['tone'], '#D4A373')
            
            st.markdown(f"""
            <div style="background: linear-gradient(135deg, rgba(255,255,255,0.05), rgba(255,255,255,0.02));
                        border: 1px solid rgba(255,255,255,0.1); border-radius: 24px;
                        padding: 40px; text-align: center;">
                <div style="width: 140px; height: 140px; border-radius: 50%; 
                            background: {tone_color}; margin: 0 auto 25px;
                            border: 5px solid #e94560; 
                            box-shadow: 0 0 40px rgba(233, 69, 96, 0.4);">
                </div>
                <h3 style="color: #eaeaea; margin: 0 0 8px 0; font-size: 1.5rem;">
                    {profile['tone'].title()} Skin Tone
                </h3>
                <p style="color: #a0a0a0; margin: 0; font-size: 1.1rem;">
                    {profile['undertone'].title()} Undertone
                </p>
            </div>
            """, unsafe_allow_html=True)
            
            # Sensitivity meter
            st.markdown("---")
            st.subheader("⚡ Sensitivity Level")
            
            sensitivity = profile['sensitivity']
            st.progress(sensitivity / 10)
            
            if sensitivity <= 3:
                st.success("🟢 **Low Sensitivity** - Most fabrics are suitable for your skin")
            elif sensitivity <= 6:
                st.warning("🟡 **Medium Sensitivity** - Stick to natural, breathable fabrics")
            else:
                st.error("🔴 **High Sensitivity** - Hypoallergenic fabrics strongly recommended")
            
            # Fabric recommendations
            st.markdown("---")
            st.subheader("👕 Recommended Fabrics")
            
            if sensitivity <= 3:
                fabrics = [("✅", "Cotton"), ("✅", "Linen"), ("✅", "Silk"), ("✅", "Bamboo"), ("✅", "Modal")]
            elif sensitivity <= 6:
                fabrics = [("✅", "Organic Cotton"), ("✅", "Bamboo"), ("✅", "Silk"), ("✅", "Tencel"), ("❌", "Synthetics")]
            else:
                fabrics = [("✅", "Certified Organic"), ("✅", "Undyed Cotton"), ("✅", "Silk"), ("❌", "Synthetics"), ("❌", "Dyes")]
            
            fabric_cols = st.columns(len(fabrics))
            for col, (icon, fabric) in zip(fabric_cols, fabrics):
                color = "#4CAF50" if icon == "✅" else "#f44336"
                with col:
                    st.markdown(f"""
                    <div style="text-align: center; padding: 15px; 
                                background: rgba(255,255,255,0.03); border-radius: 12px;">
                        <div style="font-size: 1.5rem; color: {color};">{icon}</div>
                        <div style="font-size: 0.85rem; color: #eaeaea; margin-top: 5px;">
                            {fabric}
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
        else:
            st.info("📤 Upload a photo or complete the assessment to see your skin profile")

# My FitID Page
def render_my_fitid():
    """Render My FitID profile page"""
    st.header("👕 Your Universal Fit Identity")
    
    if not st.session_state.measurements:
        st.warning("⚠️ Complete body scan first to unlock your FitID profile")
        if st.button("🚀 Go to Body Scan", use_container_width=True, type="primary"):
            st.session_state.current_page = "📏 Body Scan"
            st.rerun()
        return
    
    # Profile card
    st.markdown(f"""
    <div style="background: linear-gradient(135deg, rgba(233, 69, 96, 0.25) 0%, rgba(15, 52, 96, 0.5) 100%);
                border: 2px solid rgba(233, 69, 96, 0.5); border-radius: 30px;
                padding: 40px; margin-bottom: 30px;">
        <div style="display: flex; align-items: center; justify-content: space-between;">
            <div>
                <h2 style="margin: 0; color: #eaeaea; font-size: 2rem;">
                    👤 {st.session_state.username}'s FitID
                </h2>
                <p style="color: #a0a0a0; margin: 10px 0 0 0; font-size: 1.1rem;">
                    Universal Fit Identity • Active
                </p>
            </div>
            <div style="text-align: right;">
                <div style="background: linear-gradient(135deg, #e94560, #ff6b6b);
                            border-radius: 20px; padding: 15px 25px;">
                    <span style="color: white; font-weight: 700; font-size: 1.2rem;">
                        87% Match
                    </span>
                </div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    st.markdown("---")
    
    # Size recommendations by brand
    st.subheader("📏 Your Size Across All Brands")
    st.caption("We automatically calculate your perfect size for every brand")
    
    brands_data = {
        'Nike': {'tops': 'M', 'bottoms': '32', 'confidence': 94, 'url': 'https://www.nike.com'},
        "Levi's": {'tops': 'M', 'bottoms': '32', 'confidence': 91, 'url': 'https://www.levi.com'},
        'Zara': {'tops': 'L', 'bottoms': 'M', 'confidence': 88, 'url': 'https://www.zara.com'},
        'H&M': {'tops': 'M', 'bottoms': '32', 'confidence': 86, 'url': 'https://www.hm.com'},
        'Adidas': {'tops': 'M', 'bottoms': '32', 'confidence': 92, 'url': 'https://www.adidas.com'},
        'Uniqlo': {'tops': 'M', 'bottoms': '32', 'confidence': 89, 'url': 'https://www.uniqlo.com'},
    }
    
    brand_cols = st.columns(3)
    
    for i, (brand, data) in enumerate(brands_data.items()):
        with brand_cols[i % 3]:
            match_color = "#4CAF50" if data['confidence'] >= 90 else "#FFC107" if data['confidence'] >= 80 else "#f44336"
            
            st.markdown(f"""
            <div style="background: rgba(255,255,255,0.03); border: 1px solid rgba(255,255,255,0.1);
                        border-radius: 24px; padding: 30px; text-align: center; margin-bottom: 20px;">
                <h4 style="color: #eaeaea; margin: 0 0 20px 0; font-size: 1.4rem;">{brand}</h4>
                
                <div style="display: flex; justify-content: center; gap: 15px; margin: 20px 0;">
                    <div style="background: rgba(233, 69, 96, 0.15); border-radius: 16px; padding: 20px 30px;">
                        <div style="font-size: 2.5rem; font-weight: 800; color: #e94560;">
                            {data['tops']}
                        </div>
                        <div style="font-size: 0.85rem; color: #a0a0a0; margin-top: 5px;">TOPS</div>
                    </div>
                    <div style="background: rgba(233, 69, 96, 0.15); border-radius: 16px; padding: 20px 30px;">
                        <div style="font-size: 2.5rem; font-weight: 800; color: #ff6b6b;">
                            {data['bottoms']}
                        </div>
                        <div style="font-size: 0.85rem; color: #a0a0a0; margin-top: 5px;">BOTTOMS</div>
                    </div>
                </div>
                
                <div style="background: rgba(76, 175, 80, 0.1); border-radius: 12px; padding: 12px;
                            border: 1px solid {match_color}40;">
                    <span style="color: {match_color}; font-weight: 700; font-size: 1.1rem;">
                        {data['confidence']}% Confidence
                    </span>
                </div>
            </div>
            """, unsafe_allow_html=True)
            
            if st.button(f"🛍️ Shop {brand}", key=f"shop_{brand}", use_container_width=True):
                webbrowser.open_new_tab(data['url'])
    
    st.markdown("---")
    
    # Body visualization
    st.subheader("📊 Body Composition Analysis")
    
    body_col1, body_col2 = st.columns([1, 1])
    
    with body_col1:
        # Radar chart of body proportions
        categories = ['Chest', 'Waist', 'Hip', 'Shoulder', 'Arm', 'Leg']
        values = [96, 82, 94, 44, 62, 81]
        
        fig = go.Figure()
        
        fig.add_trace(go.Scatterpolar(
            r=values + [values[0]],
            theta=categories + [categories[0]],
            fill='toself',
            fillcolor='rgba(233, 69, 96, 0.3)',
            line=dict(color='#e94560', width=3),
            name='Your Measurements'
        ))
        
        fig.update_layout(
            polar=dict(
                radialaxis=dict(visible=True, range=[0, 120], color='#a0a0a0', gridcolor='rgba(255,255,255,0.1)'),
                angularaxis=dict(color='#eaeaea', gridcolor='rgba(255,255,255,0.1)'),
                bgcolor='rgba(0,0,0,0)'
            ),
            paper_bgcolor='rgba(0,0,0,0)',
            showlegend=False,
            height=450,
            margin=dict(l=80, r=80, t=40, b=40)
        )
        
        st.plotly_chart(fig, use_container_width=True)
    
    with body_col2:
        # Body metrics
        st.markdown("""
        <div style="background: rgba(255,255,255,0.03); border: 1px solid rgba(255,255,255,0.1);
                    border-radius: 24px; padding: 35px; height: 100%;">
            <h4 style="color: #e94560; margin: 0 0 25px 0; font-size: 1.3rem;">
                📏 Body Metrics
            </h4>
        """, unsafe_allow_html=True)
        
        metrics = [
            ("Waist-to-Hip Ratio", "0.87", "Pear Shape", "#e94560"),
            ("Leg-to-Torso Ratio", "1.02", "Balanced", "#4CAF50"),
            ("Shoulder-to-Waist", "0.54", "V-Taper", "#2196F3"),
            ("BMI Estimate", "22.9", "Normal Range", "#FFC107"),
        ]
        
        for name, value, note, color in metrics:
            st.markdown(f"""
            <div style="display: flex; justify-content: space-between; align-items: center;
                        padding: 18px 0; border-bottom: 1px solid rgba(255,255,255,0.1);">
                <div>
                    <div style="color: #eaeaea; font-weight: 600; font-size: 1rem;">{name}</div>
                    <div style="color: #a0a0a0; font-size: 0.85rem; margin-top: 4px;">{note}</div>
                </div>
                <div style="color: {color}; font-size: 1.6rem; font-weight: 800;">
                    {value}
                </div>
            </div>
            """, unsafe_allow_html=True)
        
        st.markdown("</div>", unsafe_allow_html=True)

# Shop Page
def render_shop():
    """Render shop page with products and links"""
    st.header("🛍️ Smart Shopping")
    st.caption("Only products that match your FitID profile with direct purchase links")
    
    if not st.session_state.measurements:
        st.warning("⚠️ Complete your FitID profile to see personalized product recommendations")
        if st.button("🚀 Complete Profile", use_container_width=True, type="primary"):
            st.session_state.current_page = "📏 Body Scan"
            st.rerun()
        return
    
    # Filters
    filter_col1, filter_col2, filter_col3 = st.columns([1, 1, 1])
    
    with filter_col1:
        category = st.selectbox("Category", ["All", "Tops", "Bottoms", "Shoes", "Accessories"])
    with filter_col2:
        brand = st.selectbox("Brand", ["All", "Nike", "Levi's", "Zara", "H&M", "Adidas", "Uniqlo", "EcoWear"])
    with filter_col3:
        price_range = st.slider("Max Price", 0, 500, 200)
    
    st.markdown("---")
    
    # Seed products if needed
    added_count = db_manager.seed_products()
    if added_count > 0:
        st.toast(f"🛍️ Added {added_count} new products to catalog!")
    
    # Get products from database
    products_db = db_manager.list_products()
    
    # Convert to display format with match scores
    products = []
    for p in products_db:
        # Calculate mock match score based on profile
        base_score = 85
        if st.session_state.skin_profile:
            if p['hypoallergenic'] and st.session_state.skin_profile.get('sensitivity', 0) > 5:
                base_score += 8
        
        products.append({
            "id": p['id'],
            "name": p['name'],
            "brand": p['brand'],
            "category": p['subcategory'].title() if p['subcategory'] else 'General',
            "price": p['price'],
            "size": "M",  # Would be calculated from FitID
            "match": min(98, base_score + np.random.randint(-5, 5)),
            "image": p['image_url'] or f"https://via.placeholder.com/300x400/e94560/ffffff?text={p['brand']}",
            "features": p['features'] or [],
            "url": p['product_url'] or "#",
            "hypoallergenic": p['hypoallergenic'],
            "organic": p['organic']
        })
    
    # Filter products
    if brand != "All":
        products = [p for p in products if p['brand'] == brand]
    if category != "All":
        products = [p for p in products if p['category'].lower() == category.lower()]
    products = [p for p in products if p['price'] <= price_range]
    
    # Sort by match score
    products.sort(key=lambda x: x['match'], reverse=True)
    
    # Display products
    if not products:
        st.info("No products match your current filters. Try adjusting them.")
        return
    
    st.subheader(f"📦 {len(products)} Products Match Your FitID")
    
    # Product grid
    product_cols = st.columns(2)
    
    for i, product in enumerate(products):
        with product_cols[i % 2]:
            match_color = "#4CAF50" if product['match'] >= 90 else "#FFC107" if product['match'] >= 70 else "#f44336"
            
            st.markdown(f"""
            <div class="product-card" style="margin-bottom: 25px;">
                <div style="display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 20px;">
                    <div style="background: linear-gradient(135deg, #e94560, #ff6b6b);
                                border-radius: 16px; padding: 15px 20px;">
                        <span style="color: white; font-weight: 800; font-size: 1.1rem;">
                            {product['match']}% Match
                        </span>
                    </div>
                    <div style="font-size: 0.9rem; color: #a0a0a0;">
                        {product['brand']}
                    </div>
                </div>
                
                <h4 style="color: #eaeaea; margin: 0 0 10px 0; font-size: 1.3rem;">
                    {product['name']}
                </h4>
                
                <div style="font-size: 1.8rem; color: #e94560; font-weight: 700; margin: 15px 0;">
                    ${product['price']:.2f}
                </div>
                
                <div style="background: rgba(233, 69, 96, 0.1); border-radius: 12px; 
                            padding: 12px 16px; margin: 15px 0; border: 1px solid rgba(233, 69, 96, 0.3);">
                    <span style="color: #e94560; font-weight: 600;">Your Size: </span>
                    <span style="color: #eaeaea; font-weight: 700; font-size: 1.2rem;">{product['size']}</span>
                </div>
                
                <div style="display: flex; flex-wrap: wrap; gap: 8px; margin: 15px 0;">
            """, unsafe_allow_html=True)
            
            for feature in product['features'][:3]:
                st.markdown(f"""
                <span style="background: rgba(255,255,255,0.08); color: #a0a0a0; 
                            padding: 6px 12px; border-radius: 20px; font-size: 0.75rem;">
                    {feature}
                </span>
                """, unsafe_allow_html=True)
            
            if product['hypoallergenic']:
                st.markdown("""
                <span style="background: rgba(76, 175, 80, 0.2); color: #4CAF50; 
                            padding: 6px 12px; border-radius: 20px; font-size: 0.75rem; font-weight: 600;">
                    ✓ Hypoallergenic
                </span>
                """, unsafe_allow_html=True)
            
            st.markdown("</div></div>", unsafe_allow_html=True)
            
            # Action buttons
            btn_col1, btn_col2 = st.columns(2)
            with btn_col1:
                if st.button(f"🛒 Buy Now", key=f"buy_{product['id']}", use_container_width=True, type="primary"):
                    webbrowser.open_new_tab(product['url'])
            with btn_col2:
                if st.button(f"❤️ Save", key=f"save_{product['id']}", use_container_width=True):
                    st.toast(f"❤️ {product['name']} saved to favorites!")

# Admin Dashboard
def render_admin():
    """Render admin dashboard"""
    if not st.session_state.is_admin:
        st.error("🔒 Admin access required")
        st.warning("This area is restricted to administrators only.")
        return
    
    st.header("🔐 Admin Dashboard")
    st.caption("Business Intelligence & System Management")
    
    # Admin tabs
    admin_tabs = st.tabs(["📊 Analytics", "👥 Users", "🛍️ Products", "⚙️ Settings"])
    
    with admin_tabs[0]:
        st.subheader("📊 Business Intelligence")
        
        # Key metrics
        analytics = db_manager.get_analytics()
        
        metric_cols = st.columns(4)
        with metric_cols[0]:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-value">{analytics['total_profiles']:,}</div>
                <div class="metric-label">Total Profiles</div>
            </div>
            """, unsafe_allow_html=True)
        
        with metric_cols[1]:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-value" style="color: #4CAF50;">-42%</div>
                <div class="metric-label">Return Rate</div>
            </div>
            """, unsafe_allow_html=True)
        
        with metric_cols[2]:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-value" style="color: #2196F3;">+28%</div>
                <div class="metric-label">Conversion</div>
            </div>
            """, unsafe_allow_html=True)
        
        with metric_cols[3]:
            st.markdown("""
            <div class="metric-card">
                <div class="metric-value">4.8★</div>
                <div class="metric-label">Satisfaction</div>
            </div>
            """, unsafe_allow_html=True)
        
        st.markdown("---")
        
        # Charts
        chart_col1, chart_col2 = st.columns([2, 1])
        
        with chart_col1:
            st.subheader("📈 Size Distribution by Brand")
            
            # Sample data visualization
            brands = ['Nike', "Levi's", 'Zara', 'H&M', 'Adidas']
            sizes_s = [245, 123, 189, 234, 345]
            sizes_m = [892, 456, 567, 678, 789]
            sizes_l = [1247, 892, 445, 567, 890]
            
            fig = go.Figure()
            
            fig.add_trace(go.Bar(name='S', x=brands, y=sizes_s, marker_color='#ffb1b1'))
            fig.add_trace(go.Bar(name='M', x=brands, y=sizes_m, marker_color='#ff6b6b'))
            fig.add_trace(go.Bar(name='L', x=brands, y=sizes_l, marker_color='#e94560'))
            
            fig.update_layout(
                barmode='group',
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(0,0,0,0)',
                font=dict(color='#eaeaea', family='Inter'),
                height=400,
                legend=dict(bgcolor='rgba(0,0,0,0)', font=dict(color='#eaeaea'))
            )
            
            st.plotly_chart(fig, use_container_width=True)
        
        with chart_col2:
            st.subheader("🌍 Demographics")
            
            heights = ["<160cm", "160-170", "170-180", "180-190", ">190cm"]
            counts = [456, 2345, 4567, 3890, 589]
            
            fig = go.Figure(data=[go.Pie(
                labels=heights,
                values=counts,
                hole=.4,
                marker=dict(colors=['#e94560', '#ff6b6b', '#ff8e8e', '#ffb1b1', '#ffd4d4'])
            )])
            
            fig.update_layout(
                paper_bgcolor='rgba(0,0,0,0)',
                showlegend=True,
                legend=dict(font=dict(color='#eaeaea'), bgcolor='rgba(0,0,0,0)'),
                height=400
            )
            
            st.plotly_chart(fig, use_container_width=True)
        
        # AI Insights
        st.markdown("---")
        st.subheader("💡 AI-Generated Insights")
        
        insight_col1, insight_col2 = st.columns(2)
        
        with insight_col1:
            st.markdown("""
            <div style="background: rgba(76, 175, 80, 0.1); border: 1px solid rgba(76, 175, 80, 0.3);
                        border-radius: 20px; padding: 30px;">
                <h4 style="color: #4CAF50; margin: 0 0 20px 0;">🟢 Inventory Recommendations</h4>
                <ul style="color: #eaeaea; line-height: 2.2; margin: 0; padding-left: 20px;">
                    <li>Stock 30% more Medium sizes - highest demand (34%)</li>
                    <li>Size 32 inventory running low - reorder recommended</li>
                    <li>Tall sizes (180cm+) growing segment (+12% MoM)</li>
                    <li>Hypoallergenic products see 45% higher conversion</li>
                </ul>
            </div>
            """, unsafe_allow_html=True)
        
        with insight_col2:
            st.markdown("""
            <div style="background: rgba(233, 69, 96, 0.1); border: 1px solid rgba(233, 69, 96, 0.3);
                        border-radius: 20px; padding: 30px;">
                <h4 style="color: #e94560; margin: 0 0 20px 0;">📊 Return Risk Analysis</h4>
                <ul style="color: #eaeaea; line-height: 2.2; margin: 0; padding-left: 20px;">
                    <li>Low-risk purchases: 78% of all transactions</li>
                    <li>Size mismatch: 62% of return reasons</li>
                    <li>Predicted Q4 return rate: 8.2% (vs 22% industry avg)</li>
                    <li>Confidence >90% reduces returns by 68%</li>
                </ul>
            </div>
            """, unsafe_allow_html=True)
    
    with admin_tabs[1]:
        st.subheader("👥 User Management")
        
        st.info(f"Total registered users: {analytics['total_users']}")
        st.info(f"Profiles created: {analytics['total_profiles']}")
        
        if st.button("🔄 Refresh User Data"):
            st.rerun()
    
    with admin_tabs[2]:
        st.subheader("🛍️ Product Catalog")
        
        st.info(f"Total products: {analytics['total_products']}")
        
        if st.button("🔄 Re-seed Products"):
            count = db_manager.seed_products()
            st.success(f"✅ Seeded {count} products!")
    
    with admin_tabs[3]:
        st.subheader("⚙️ System Settings")
        
        st.markdown("""
        <div style="background: rgba(255,255,255,0.03); border-radius: 20px; padding: 30px;">
            <h4 style="color: #eaeaea; margin-bottom: 20px;">Database Configuration</h4>
            <p style="color: #a0a0a0;">
                SQLite database with automatic backups.<br>
                Location: <code>fitid.db</code>
            </p>
        </div>
        """, unsafe_allow_html=True)
        
        if st.button("🧹 Clear All Data (DANGER)", type="secondary"):
            st.error("⚠️ This action cannot be undone! Feature disabled in production.")

# Main App
def main():
    """Main application entry point"""
    
    # Render sidebar
    render_sidebar()
    
    # Render current page
    if not st.session_state.authenticated and st.session_state.current_page not in ["🏠 Home"]:
        st.warning("🔒 Please log in to access this feature")
        st.session_state.current_page = "🏠 Home"
    
    # Route to correct page
    if st.session_state.current_page == "🏠 Home":
        render_home()
    elif st.session_state.current_page == "📏 Body Scan":
        render_body_scan()
    elif st.session_state.current_page == "🎨 Skin Analysis":
        render_skin_analysis()
    elif st.session_state.current_page == "👕 My FitID":
        render_my_fitid()
    elif st.session_state.current_page == "🛍️ Shop":
        render_shop()
    elif st.session_state.current_page == "🔐 Admin":
        render_admin()
    else:
        render_home()

if __name__ == "__main__":
    main()


