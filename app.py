# app.py

import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import datetime
from utils.db_manager import save_survey_data, fetch_all_data
from llm_analysis import generate_insights 
from typing import Dict, List, Any

# --- CONFIGURATION ---
st.set_page_config(layout="wide", page_title="KITS Campus Wellness Insights")
satisfaction_mapping = {'Very Satisfied': 5, 'Satisfied': 4, 'Neutral': 3, 'Dissatisfied': 2, 'Very Dissatisfied': 1}

# --- DATA ENTRY PAGE (10 Questions) ---

def render_survey_form():
    """Renders the anonymous survey form with 10 questions for KITS."""
    st.header("Anonymouse KITS Wellness Survey 📝")
    st.markdown("Your input is completely anonymous and will be used to improve campus life.")

    with st.form("wellness_survey"):
        st.subheader("I. Academic & Stress")
        academic_stress = st.slider("1. How would you rate your **academic stress**? (1: Low, 5: High)", 1, 5, 3, key="q1")
        future_anxiety = st.slider("2. How often do **future/career anxieties** affect your well-being? (1: Never, 5: Always)", 1, 5, 3, key="q2")
        
        st.subheader("II. Campus Services & Support")
        counselling_satisfaction = st.radio("3. Are you satisfied with the availability/accessibility of **counselling services**?", 
                                         options=["Very Satisfied", "Satisfied", "Neutral", "Dissatisfied", "Very Dissatisfied"], key="q3")
        health_facility_rating = st.slider("4. Rate the quality of the **campus health center/clinic** (1: Poor, 5: Excellent)", 1, 5, 3, key="q4")
        
        st.subheader("III. Residential & Social Life")
        residence_satisfaction = st.slider("5. How satisfied are you with the **quality of your residence/hostel life**? (1: Poor, 5: Excellent)", 1, 5, 3, key="q5")
        social_connection = st.slider("6. How often do you feel **socially isolated** on campus? (1: Never, 5: Very Often)", 1, 5, 3, key="q6")
        
        st.subheader("IV. Lifestyle & Safety")
        sleep_quality = st.slider("7. Rate your average **sleep quality** (1: Poor, 5: Excellent)", 1, 5, 3, key="q7")
        diet_quality = st.radio("8. How would you describe your general **diet/mess food quality**?", 
                                         options=["Excellent", "Good", "Average", "Below Average", "Poor"], key="q8")
        campus_safety_feeling = st.slider("9. How safe do you feel on campus late at night? (1: Unsafe, 5: Very Safe)", 1, 5, 4, key="q9")
        
        st.subheader("V. Open Feedback")
        open_feedback = st.text_area("10. (Optional) Please provide anonymous feedback on any single topic that concerns you most (e.g., specific facility, specific type of stress, etc.).", key="q10")
        
        submitted = st.form_submit_button("Submit Survey for KITS")

        if submitted:
            data = {
                "timestamp": datetime.now().isoformat(),
                "academic_stress": academic_stress,
                "future_anxiety": future_anxiety,
                "counselling_satisfaction": counselling_satisfaction,
                "health_facility_rating": health_facility_rating,
                "residence_satisfaction": residence_satisfaction,
                "social_connection": social_connection,
                "sleep_quality": sleep_quality,
                "diet_quality": diet_quality,
                "campus_safety_feeling": campus_safety_feeling,
                "open_feedback": open_feedback,
            }
            if save_survey_data(data):
                st.success("✅ KITS Survey submitted successfully!")
            else:
                st.error("❌ Submission failed. Check database connection.")

# --- DATA SEGMENTATION LOGIC (FIXED) ---

def segment_data(df: pd.DataFrame) -> Dict[str, pd.DataFrame]:
    """Segments the DataFrame into multiple target groups, ensuring all valid surveys are classified."""
    if df.empty:
        return {}
    
    # Initialize groups
    groups = {
        'High-Stress Academic Group': pd.DataFrame(),
        'Fatigue & Burnout Group': pd.DataFrame(),
        'Residential-Needs Group': pd.DataFrame(),
    }
    
    # 1. High-Stress Academic Group (High stress, but managing sleep)
    groups['High-Stress Academic Group'] = df[
        (df['academic_stress'] >= 4) & (df['sleep_quality'] >= 4)
    ].copy()
    
    # 2. Fatigue & Burnout Group (High stress, poor sleep)
    groups['Fatigue & Burnout Group'] = df[
        (df['academic_stress'] >= 4) & (df['sleep_quality'] <= 2)
    ].copy()
    
    # 3. Residential-Needs Group (Low hostel satisfaction)
    groups['Residential-Needs Group'] = df[
        (df['residence_satisfaction'] <= 2)
    ].copy()
    
    # 4. General Wellness Group (Capture ALL remaining students - FIX APPLIED HERE)
    
    # Identify all indices that were already included in the specific, high-priority groups
    included_indices = set()
    for name, g_df in groups.items():
        included_indices.update(g_df.index)
                       
    # Group 4: General Wellness Group (Capture ALL remaining students)
    groups['General Wellness Group'] = df[~df.index.isin(included_indices)].copy()
    
    # Final check: Filter out any empty groups before returning
    return {k: v for k, v in groups.items() if not v.empty}


# --- DATA AGGREGATION AND ANALYSIS ---

def aggregate_data(df: pd.DataFrame):
    """Performs overall aggregation and segments the data for LLM."""
    if df.empty:
        return None, None
        
    # Convert categorical satisfaction to numeric for average calculation and LLM prompt
    df['counselling_satisfaction_num'] = df['counselling_satisfaction'].map(satisfaction_mapping)
    
    # 1. Overall Quantitative Summary
    quantitative_summary = {
        'count': len(df),
        'avg_academic_stress': df['academic_stress'].mean().round(2),
        'avg_sleep_quality': df['sleep_quality'].mean().round(2),
        'avg_residence_satisfaction': df['residence_satisfaction'].mean().round(2),
    }

    # 2. Segmented Data for LLM
    segmented_data_dfs = segment_data(df)

    # Ensure segmented DFs have the numeric column for LLM logic 
    for name, s_df in segmented_data_dfs.items():
        if 'counselling_satisfaction_num' not in s_df.columns:
             s_df['counselling_satisfaction_num'] = s_df['counselling_satisfaction'].map(satisfaction_mapping)
        segmented_data_dfs[name] = s_df.copy()

    llm_input_data = {
        'general_stats': quantitative_summary,
        'segmented_data': segmented_data_dfs
    }

    return quantitative_summary, llm_input_data

def render_analysis_dashboard(df: pd.DataFrame, quantitative_summary: dict, llm_input_data: dict):
    """Displays charts and LLM-generated segmented insights."""
    st.header("KITS Health Insights Dashboard 📈")
    
    # 1. Key Metrics (Overall Campus Health)
    st.subheader("Key Overall Wellness Metrics")
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Surveys", quantitative_summary.get('count', 0))
    col2.metric("Avg. Academic Stress (1-5)", quantitative_summary.get('avg_academic_stress', 'N/A'))
    col3.metric("Avg. Sleep Quality (1-5)", quantitative_summary.get('avg_sleep_quality', 'N/A'))
    col4.metric("Avg. Residence Satisfaction (1-5)", quantitative_summary.get('avg_residence_satisfaction', 'N/A'))

    st.markdown("---")
    
    # 2. LLM Targeted Insights Section
    st.subheader("💡 Targeted Group Insights for KITS Improvement")
    
    if not llm_input_data.get('segmented_data'):
        st.info("No data is currently segmented. Submit more surveys to form meaningful groups!")
    else:
        # NOTE: Using rule-based insights for stability
        with st.spinner("Retrieving personalized recommendations..."):
            all_group_insights = generate_insights(llm_input_data)
        
        if "Error" in all_group_insights:
             st.error(all_group_insights["Error"])
        else:
            # Display each group insight in its own expanding section
            for group_name, insight in all_group_insights.items():
                
                # Use the actual count from the segmented dataframe
                group_df = llm_input_data['segmented_data'].get(group_name)
                count = len(group_df) if group_df is not None else 0
                
                with st.expander(f"Recommendation for: **{group_name}** ({count} Students)"):
                    st.markdown(f"**Targeted Insight:** {insight}")
                
    st.markdown("---")

    # 3. Data Visualization (Charts)
    st.subheader("Data Visualization")
    
    # Chart 1: Academic Stress vs. Residence Satisfaction (Scatter)
    fig_scatter = px.scatter(df, x='academic_stress', y='residence_satisfaction', 
                             title='Academic Stress vs. Residence Satisfaction',
                             color='counselling_satisfaction', 
                             color_discrete_sequence=px.colors.qualitative.T10)
    st.plotly_chart(fig_scatter, use_container_width=True)

    # Chart 2: Diet Quality Breakdown (Bar) - FIX APPLIED
    diet_counts_df = df['diet_quality'].value_counts().reset_index()
    # Explicitly rename columns to match Plotly's required inputs
    diet_counts_df.columns = ['Diet Quality Rating', 'Count']
    
    fig_diet = px.bar(diet_counts_df, 
                      x='Diet Quality Rating', y='Count', 
                      title='Mess/Diet Quality Feedback',
                      color_discrete_sequence=['#5da5da'])
    st.plotly_chart(fig_diet, use_container_width=True)
    
    # Enhanced Charts:
    
    st.markdown("---")
    colA, colB = st.columns(2)
    
    # Chart 3: Overall Stress Distribution (Histogram)
    with colA:
        fig_stress_hist = px.histogram(df, x='academic_stress', 
                                       title='Distribution of Academic Stress Scores (1-5)',
                                       color_discrete_sequence=['#ff97ff'])
        fig_stress_hist.update_layout(xaxis={'categoryorder':'array', 'categoryarray': [1, 2, 3, 4, 5]})
        st.plotly_chart(fig_stress_hist, use_container_width=True)
        
    # Chart 4: Counselling Service Satisfaction (Pie Chart)
    with colB:
        fig_service_pie = px.pie(df, names='counselling_satisfaction', 
                                 title='Counselling Service Satisfaction Breakdown',
                                 hole=.3, 
                                 color_discrete_sequence=px.colors.qualitative.Pastel)
        st.plotly_chart(fig_service_pie, use_container_width=True)


# --- MAIN APP LOGIC ---

def main():
    st.title("Karunya Institute of Technology and Sciences Wellness System")
    
    st.sidebar.header("KITS Wellness System") 
    page = st.sidebar.radio("Navigation", ["Submit Survey", "View Dashboard"])

    if page == "Submit Survey":
        render_survey_form()
    
    elif page == "View Dashboard":
        raw_data = fetch_all_data()
        if not raw_data:
            st.warning("No survey data found yet. Please submit a few surveys first to generate insights.")
            return

        df = pd.DataFrame(raw_data)
        
        # Ensure numeric columns are correct and handle potential NaNs
        numeric_cols = ['academic_stress', 'future_anxiety', 'health_facility_rating', 
                        'residence_satisfaction', 'social_connection', 'sleep_quality', 'campus_safety_feeling']
        for col in numeric_cols:
             # Coerce errors: convert non-numeric to NaN
             df[col] = pd.to_numeric(df[col], errors='coerce')
        
        # Fill NaN values with a neutral default (3) for numeric fields to maximize grouping/plotting success
        # This prevents surveys with missing data from being dropped entirely.
        df[numeric_cols] = df[numeric_cols].fillna(3)

        # Aggregate and Render
        quantitative_summary, llm_input_data = aggregate_data(df)
        render_analysis_dashboard(df, quantitative_summary, llm_input_data)
        
if __name__ == '__main__':
    main()