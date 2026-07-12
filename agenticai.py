import streamlit as st
import google.generativeai as genai
import os
from dotenv import load_dotenv

# --- LOAD ENVIRONMENT VARIABLES ---
load_dotenv()
api_key = os.getenv("GOOGLE_API_KEY")

# --- GEMINI CONFIGURATION ---
if api_key:
    genai.configure(api_key=api_key)
else:
    st.error("⚠️ GEMINI_API_KEY not found! Please check or add your `.env` file.")

# --- PAGE CONFIGURATION ---
st.set_page_config(page_title="Smart AI Travel Planner", page_icon="🌍", layout="wide")

# Custom CSS for Premium Look
st.markdown("""
    <style>
    .main-title { font-size: 42px; font-weight: bold; color: #1E3A8A; text-align: center; margin-bottom: 5px; }
    .subtitle { font-size: 18px; text-align: center; color: #4B5563; margin-bottom: 30px; }
    </style>
""", unsafe_allow_html=True)

st.markdown('<div class="main-title">🌍 Smart AI Travel Agent</div>', unsafe_allow_html=True)
st.markdown('<div class="subtitle">Discover perfect destinations and chat to refine your plan!</div>', unsafe_allow_html=True)

# --- INITIALIZE SESSION STATE FOR CHAT ---
# Ye variables chat history aur model session ko save rakhenge
if "chat_session" not in st.session_state:
    st.session_state.chat_session = None
if "messages" not in st.session_state:
    st.session_state.messages = []

# --- USER INPUTS (SIDEBAR & MAIN PAGE) ---
st.sidebar.header("🗺️ Trip Details")

# 1. Custom Budget Input (Now a text field)
budget = st.sidebar.text_input(
    "What is your budget (in INR)?", 
    placeholder="e.g., 3000-3500, or 10000",
    help="Enter your exact budget range so we can suggest places accordingly."
)

# 2. Days Slider
days = st.sidebar.slider("How many days is your trip?", min_value=1, max_value=14, value=4)

# Layout Columns for Main Page Inputs
col1, col2 = st.columns(2)

with col1:
    st.markdown("### 📍 Where do you want to go?")
    destination = st.text_input(
        "Enter a specific destination:",
        placeholder="e.g., Goa, Manali... or leave BLANK for suggestions!",
        help="If you are unsure where to go, leave this BLANK! We will suggest places based on your budget."
    )

with col2:
    st.markdown("### ✨ Your Wishes & Mood?")
    interests = st.text_area(
        "What do you want to experience?",
        placeholder="e.g., I want peace, love mountains, trekking, and local food...",
        help="Write your preferences here. You can write in English, Hindi, or Hinglish!"
    )

# --- GENERATE INITIAL PLAN LOGIC ---
if st.button("🚀 Generate My Travel Plan", use_container_width=True):
    if not budget.strip():
        st.warning("⚠️ Please enter your budget so we can plan accordingly!")
    elif not interests.strip() and not destination.strip():
        st.warning("⚠️ Please enter at least your 'Wishes' or a 'Destination' to get started!")
    else:
        with st.spinner("🔄 Calculating costs and designing the best experience for you..."):
            try:
                # Initialize a fresh chat session
                model = genai.GenerativeModel('gemini-2.5-flash')
                st.session_state.chat_session = model.start_chat(history=[])
                st.session_state.messages = [] # Clear previous UI messages
                
                # Logic: Dynamic prompt based on whether destination is provided
                if destination.strip():
                    prompt = f"""
                    You are an elite, friendly, and expert travel agent. 
                    The user wants to visit '{destination}' for {days} days with a total budget of ₹{budget}.
                    User Wishes/Interests: {interests}
                    
                    **CRITICAL INSTRUCTION REGARDING LANGUAGE:** 
                    Analyze the language the user used in their Wishes/Interests. You MUST write your response in the EXACT same language (Hindi, Hinglish, or English).
                    
                    Please provide:
                    1. **Estimated Budget Breakdown**: A realistic calculation showing how ₹{budget} will be spent on Travel, Stay, Food, and Activities. 
                    2. **Day-by-Day Itinerary**: A highly optimized roadmap for {days} days.
                    3. **Smart Travel Hacks**: Tips to stay within the ₹{budget} budget in this specific location.
                    
                    End by asking the user: "What changes would you like in this plan? Should I make it cheaper, add more places, or change the food options?"
                    """
                else:
                    prompt = f"""
                    You are an elite, friendly, and expert travel agent. 
                    The user hasn't decided on a destination yet. They want a {days}-day trip with a strict total budget of ₹{budget}.
                    User Wishes/Interests: {interests}
                    
                    **CRITICAL INSTRUCTION REGARDING LANGUAGE:** 
                    Analyze the language the user used in their Wishes/Interests. You MUST write your response in the EXACT same language (Hindi, Hinglish, or English).
                    
                    Please provide:
                    1. **Top Destination Recommendations**: Suggest 2-3 perfect places that can realistically be covered in ₹{budget} for {days} days. Briefly explain WHY.
                    2. **The Ultimate Choice Plan**: Pick the best single destination out of those and build a detailed day-by-day itinerary.
                    3. **Strict Budget Breakdown**: Show exactly how ₹{budget} will cover Travel (Train/Bus), Stay (Hostel/Hotel), Food, and Activities. Be realistic with Indian pricing!
                    
                    End by asking the user: "How does this look? You can ask me to change the destination, adjust the budget, or modify the itinerary!"
                    """

                # Send the first massive prompt
                response = st.session_state.chat_session.send_message(prompt)
                
                # Save assistant's reply to UI messages
                st.session_state.messages.append({"role": "assistant", "content": response.text})
                
            except Exception as e:
                st.error(f"❌ An error occurred: {e}")

# --- DISPLAY CHAT HISTORY ---
# Ye loop purane saare messages ko screen par render karega
st.markdown("---")
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# --- CONTINUOUS CHAT INTERFACE ---
# Agar chat session start ho chuka hai, toh niche ek chat box dikhao
if st.session_state.chat_session is not None:
    user_chat_input = st.chat_input("Customize your plan (e.g., 'Bhai budget 500 aur kam kar de', 'Mujhe train se nahi jana')")
    
    if user_chat_input:
        # User ka message screen par dikhao
        with st.chat_message("user"):
            st.markdown(user_chat_input)
        
        # User ka message history mein save karo
        st.session_state.messages.append({"role": "user", "content": user_chat_input})
        
        # AI se naya response lo
        with st.chat_message("assistant"):
            with st.spinner("Updating your plan..."):
                try:
                    response = st.session_state.chat_session.send_message(user_chat_input)
                    st.markdown(response.text)
                    # Assistant ka response history mein save karo
                    st.session_state.messages.append({"role": "assistant", "content": response.text})
                except Exception as e:
                    st.error(f"❌ Error updating plan: {e}")