import os
import json
import streamlit as st
import pandas as pd
import google.generativeai as genai
from dotenv import load_dotenv
from PyPDF2 import PdfReader

# ---------------------------
# PAGE CONFIG
# ---------------------------
st.set_page_config(
    page_title="AI Resume Analyzer",
    page_icon="📄",
    layout="wide"
)

# ---------------------------
# LOAD ENV
# ---------------------------
load_dotenv()

api_key = os.getenv("GOOGLE_API_KEY")

if not api_key:
    st.error("Google API Key Not Found")
    st.stop()

genai.configure(api_key=api_key)

model = genai.GenerativeModel("gemini-2.5-flash")

# ---------------------------
# SESSION STATE INITIALIZATION
# ---------------------------
if "analysis_data" not in st.session_state:
    st.session_state.analysis_data = None
if "resume_text" not in st.session_state:
    st.session_state.resume_text = ""
if "job_req" not in st.session_state:
    st.session_state.job_req = ""
if "interview_questions" not in st.session_state:
    st.session_state.interview_questions = []
if "current_q_index" not in st.session_state:
    st.session_state.current_q_index = 0
if "user_answers" not in st.session_state:
    st.session_state.user_answers = []
if "interview_completed" not in st.session_state:
    st.session_state.interview_completed = False
if "interview_feedback" not in st.session_state:
    st.session_state.interview_feedback = None

# ---------------------------
# CUSTOM CSS
# ---------------------------
st.markdown("""
<style>
.main{
    background:#F8F9FA;
}
h1{
    color:#0066cc;
    text-align:center;
}
.stButton>button{
    width:100%;
    height:50px;
    background:#0066cc;
    color:white;
    border-radius:10px;
    border:none;
    font-size:18px;
    font-weight:bold;
}
.stButton>button:hover{
    background:#0050a5;
}
</style>
""", unsafe_allow_html=True)

# ---------------------------
# TITLE
# ---------------------------
st.title("📄 AI Resume Analyzer & Interview Prep")
st.write("Analyze Resume and Simulate Interview using Gemini AI")

# ---------------------------
# HELPER FUNCTIONS
# ---------------------------
def extract_resume_text(uploaded_file):
    text = ""
    try:
        reader = PdfReader(uploaded_file)
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"
    except Exception as e:
        st.error(f"Error Reading PDF : {e}")
    return text

def analyze_resume(resume_text, job_requirement):
    prompt = f"""
You are an expert ATS Resume Analyzer.
Compare the Resume and Job Requirement.
Return ONLY JSON.
Format:
{{
"name":"",
"ats_score":0,
"matched_skills":[],
"missing_skills":[],
"strengths":[],
"weaknesses":[],
"suggestions":[]
}}

Resume:
{resume_text}

Job Requirement:
{job_requirement}
"""
    response = model.generate_content(prompt)
    return response.text

def generate_interview_questions(resume_text, job_requirement):
    prompt = f"""
You are an expert technical recruiter and interviewer. Based on the candidate's resume and the job requirements below, generate exactly 15 technical and behavioral interview questions. 
Return ONLY a JSON list of strings. Do not include formatting like markdown.

Format:
[
  "Question 1",
  "Question 2",
  ...
]

Resume:
{resume_text}

Job Requirement:
{job_requirement}
"""
    response = model.generate_content(prompt)
    return response.text

def evaluate_interview(q_and_a_data):
    prompt = f"""
You are an expert hiring manager. The candidate has just completed an interview with 15 questions. 
Here are the questions and their answers in JSON format:
{json.dumps(q_and_a_data)}

Evaluate their overall performance. Provide:
1. Overall Impression
2. Strengths highlighted in the interview
3. Areas for Improvement
4. Final Hiring Recommendation (Hire, Strong Hire, No Hire)

Format the response in clean, readable Markdown.
"""
    response = model.generate_content(prompt)
    return response.text

def clean_json(response_text):
    text = response_text.strip()
    text = text.replace("```json", "")
    text = text.replace("```", "")
    return text.strip()

def parse_response(response_text):
    try:
        cleaned = clean_json(response_text)
        data = json.loads(cleaned)
        return data
    except Exception as e:
        st.error("Unable to Parse Gemini Response")
        st.code(response_text)
        return None

def reset_interview():
    st.session_state.interview_questions = []
    st.session_state.current_q_index = 0
    st.session_state.user_answers = []
    st.session_state.interview_completed = False
    st.session_state.interview_feedback = None

# ---------------------------
# SIDEBAR
# ---------------------------
st.sidebar.title("Upload Resume")

resume = st.sidebar.file_uploader(
    "Choose Resume PDF",
    type=["pdf"]
)

requirement = ""

if resume is not None:
    st.sidebar.success("Resume Uploaded Successfully")
    requirement = st.sidebar.text_area(
        "Paste Job Requirement",
        height=220,
        placeholder="""Example: Need Python Developer..."""
    )

analyze = st.sidebar.button("Analyze Resume")

# ---------------------------
# MAIN SCREEN: HEADER
# ---------------------------
col1, col2 = st.columns(2)
with col1:
    st.subheader("Resume")
    if resume:
        st.success(resume.name)
    else:
        st.info("Upload Resume")

with col2:
    st.subheader("Job Requirement")
    if requirement:
        st.write(requirement)
    else:
        st.info("Paste Requirement")

# ---------------------------
# TRIGGER ANALYSIS
# ---------------------------
if analyze:
    if resume is None:
        st.warning("Please Upload Resume")
        st.stop()
    if requirement.strip() == "":
        st.warning("Please Enter Job Requirement")
        st.stop()
        
    with st.spinner("Reading Resume..."):
        resume_text = extract_resume_text(resume)
        
    if resume_text.strip() == "":
        st.error("Resume is Empty")
        st.stop()

    with st.spinner("Gemini AI is Analyzing Resume..."):
        result = analyze_resume(resume_text, requirement)
        data = parse_response(result)
        
        if data:
            st.session_state.analysis_data = data
            st.session_state.resume_text = resume_text
            st.session_state.job_req = requirement
            # Reset interview state in case they hit analyze again
            reset_interview()
        else:
            st.error("Analysis Failed. Please Try Again.")
            st.stop()

# ---------------------------
# DISPLAY RESULTS & INTERVIEW
# ---------------------------
if st.session_state.analysis_data:
    data = st.session_state.analysis_data
    
    st.success("Analysis Completed Successfully")

    name = data.get("name", "Unknown")
    ats = data.get("ats_score", 0)
    matched = data.get("matched_skills", [])
    missing = data.get("missing_skills", [])
    strengths = data.get("strengths", [])
    weaknesses = data.get("weaknesses", [])
    suggestions = data.get("suggestions", [])

    st.divider()
    st.header("Candidate Details")
    st.write("### 👤 Name :", name)
    st.write("### 🎯 ATS Score :", f"{ats}/100")
    st.progress(int(ats))
    st.divider()

    left, right = st.columns(2)
    with left:
        st.subheader("Matched Skills")
        if len(matched) > 0:
            df = pd.DataFrame({"Skills": matched})
            st.dataframe(df, use_container_width=True)
        else:
            st.info("No Matched Skills Found")

    with right:
        st.subheader("Missing Skills")
        if len(missing) > 0:
            df2 = pd.DataFrame({"Skills": missing})
            st.dataframe(df2, use_container_width=True)
        else:
            st.success("No Missing Skills")

    st.divider()
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Strengths")
        if len(strengths):
            for item in strengths:
                st.success(item)
        else:
            st.info("No Strengths Returned")

    with col2:
        st.subheader("Weaknesses")
        if len(weaknesses):
            for item in weaknesses:
                st.error(item)
        else:
            st.success("No Weaknesses Returned")

    st.divider()

    # ---------------------------
    # INTERVIEW SECTION (TRIGGERED IF ATS > 85)
    # ---------------------------
    if ats > 85:
        st.header("🎙️ Live Interview Simulation")
        st.write("Congratulations! Your ATS score is high enough to trigger the interview stage. Please answer the 15 questions below.")

        # 1. Generate Questions if we haven't already
        if not st.session_state.interview_questions:
            with st.spinner("Generating 15 Tailored Interview Questions..."):
                raw_qs = generate_interview_questions(st.session_state.resume_text, st.session_state.job_req)
                parsed_qs = parse_response(raw_qs)
                if parsed_qs and isinstance(parsed_qs, list):
                    # Ensure we only take 15 if Gemini returned more
                    st.session_state.interview_questions = parsed_qs[:15]
                else:
                    st.error("Failed to generate questions. Please re-analyze the resume.")
                    st.stop()
        
        # 2. Conduct the Interview
        if not st.session_state.interview_completed:
            idx = st.session_state.current_q_index
            total_qs = len(st.session_state.interview_questions)
            
            st.subheader(f"Question {idx + 1} of {total_qs}")
            current_question = st.session_state.interview_questions[idx]
            st.info(current_question)
            
            # Use st.form to capture the answer without immediately refreshing on every keystroke
            with st.form(key=f"interview_form_{idx}"):
                answer = st.text_area("Your Answer:", height=150)
                submit_answer = st.form_submit_button("Submit & Next")
                
                if submit_answer:
                    if answer.strip() == "":
                        st.warning("Please provide an answer before moving to the next question.")
                    else:
                        # Save the Q&A pair
                        st.session_state.user_answers.append({
                            "Question": current_question,
                            "Answer": answer
                        })
                        
                        # Move to next question or complete
                        st.session_state.current_q_index += 1
                        if st.session_state.current_q_index >= total_qs:
                            st.session_state.interview_completed = True
                        
                        st.rerun()
        
        # 3. Evaluate and Show Results
        else:
            st.success("🎉 Interview Completed! Analyzing your responses...")
            
            if not st.session_state.interview_feedback:
                with st.spinner("Evaluating your interview performance..."):
                    st.session_state.interview_feedback = evaluate_interview(st.session_state.user_answers)
            
            st.write(st.session_state.interview_feedback)

            # Option to review answers
            with st.expander("Review Your Q&A"):
                for i, qa in enumerate(st.session_state.user_answers):
                    st.write(f"**Q{i+1}: {qa['Question']}**")
                    st.write(f"A: {qa['Answer']}")
                    st.divider()

    else:
        st.info(f"Your ATS score is {ats}/100. (Score must be > 85 to unlock the interview simulator).")

    st.divider()

    # ---------------------------
    # RESUME IMPROVEMENT SUGGESTIONS
    # ---------------------------
    st.subheader("💡 Resume Improvement Suggestions")
    if len(suggestions):
        for i, item in enumerate(suggestions, start=1):
            st.write(f"{i}. {item}")
    else:
        st.info("No Suggestions Returned")
    st.divider()

    # ---------------------------
    # FINAL REPORT CARD & DOWNLOAD
    # ---------------------------
    st.subheader("📊 Resume Summary")
    total_matched = len(matched)
    total_missing = len(missing)
    summary = pd.DataFrame({
        "Category": ["Candidate Name", "ATS Score", "Matched Skills", "Missing Skills"],
        "Value": [name, f"{ats}/100", total_matched, total_missing]
    })
    st.dataframe(summary, use_container_width=True, hide_index=True)
    st.divider()

    report = pd.DataFrame({
        "Matched Skills": pd.Series(matched),
        "Missing Skills": pd.Series(missing),
        "Strengths": pd.Series(strengths),
        "Weaknesses": pd.Series(weaknesses),
        "Suggestions": pd.Series(suggestions)
    })
    csv = report.to_csv(index=False).encode("utf-8")
    
    st.download_button(
        label="📥 Download Report",
        data=csv,
        file_name="resume_analysis_report.csv",
        mime="text/csv"
    )