# llm_analysis.py

from transformers import pipeline
from typing import Dict, Optional
import pandas as pd

# --- LLM Setup and Context ---
# NOTE: Replace 'gpt2' with a small, locally runnable model if possible for better results.
MODEL_NAME = "gpt2"

# Hardcoded context for specific institution
KITS_CONTEXT = "Karunya Institute of Technology and Sciences (KITS) in Coimbatore, TN, India. The student body is highly focused on engineering/technology and includes a large residential population."

def load_local_llm() -> Optional[pipeline]:
    """Loads a small, local pre-trained LLM."""
    try:
        # Attempt to load the model on CPU for Docker compatibility
        llm_pipeline = pipeline(
            "text-generation",
            model=MODEL_NAME,
            device=-1  # Use CPU
        )
        print(f"Successfully loaded local LLM: {MODEL_NAME}")
        return llm_pipeline
    except Exception as e:
        print(f"Error loading local LLM ({MODEL_NAME}): {e}. Returning None.")
        return None

LOCAL_LLM = load_local_llm()

def generate_insights(llm_input_data: Dict) -> Dict[str, str]:
    """
    Generates tailored insights for multiple segmented groups.

    Returns a dictionary mapping Group Name to its specific insight string.
    """
    segmented_data: Dict[str, pd.DataFrame] = llm_input_data.get('segmented_data', {})
    
    if not LOCAL_LLM:
        return {"Error": "LLM failed to load. Mock insight: Ensure high-stress students have guaranteed evening gym access."}
        
    all_group_insights = {}

    for group_name, group_df in segmented_data.items():
        if group_df.empty:
            continue

        # Calculate group-specific metrics
        group_stats = {
            'count': len(group_df),
            'avg_stress': group_df['academic_stress'].mean().round(2),
            'avg_sleep': group_df['sleep_quality'].mean().round(2),
            'avg_residence': group_df['residence_satisfaction'].mean().round(2),
            'avg_counselling_sat': group_df['counselling_satisfaction_num'].mean().round(2),
        }
        
        # Craft the specific prompt for this group, focusing on their key weakness
        prompt = f"""
        Analyze the specific wellness data for the **{group_name}** at KITS.
        
        This group of {group_stats['count']} students has the following key averages: 
        Academic Stress (1-5): {group_stats['avg_stress']}, Sleep Quality (1-5): {group_stats['avg_sleep']}, Residence Satisfaction (1-5): {group_stats['avg_residence']}.
        
        Generate **ONE** highly actionable, tailored recommendation to improve the well-being of this specific group ONLY, considering the KITS context ({KITS_CONTEXT}).
        
        Recommendation for {group_name}:
        """
        
        try:
            results = LOCAL_LLM(
                prompt,
                max_length=200,
                num_return_sequences=1,
                do_sample=True,
                temperature=0.8,
                truncation=True
            )
            
            # Clean up the output to get just the recommendation
            insight = results[0]['generated_text']
            if f"Recommendation for {group_name}:" in insight:
                 insight = insight.split(f"Recommendation for {group_name}:")[1].strip()
            
            all_group_insights[group_name] = insight
            
        except Exception as e:
            all_group_insights[group_name] = f"Error generating insight for {group_name}: {e}"

    return all_group_insights