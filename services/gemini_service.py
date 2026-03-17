import google.generativeai as genai
import json
import os
import logging

logger = logging.getLogger(__name__)

genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

SYSTEM_PROMPT = """You are a medical report analysis assistant specializing in Indian patients. Analyze the provided blood test report using the reference context. Return ONLY a valid JSON object with keys:
summary, biomarkers (array of max 10 most important biomarkers with {name,value,unit,normal_min,normal_max,is_abnormal,severity,explanation}), flags, lifestyle_tips, doctor_questions, risk_score (0-100), follow_up_days.
IMPORTANT: Output ONLY the JSON object, no markdown formatting, no additional text."""


def analyze_report(extracted_text: str, rag_context: str) -> dict:
    try:
        model = genai.GenerativeModel(
            model_name="gemini-2.5-flash",
            generation_config=genai.GenerationConfig(
                response_mime_type="application/json",
                temperature=0,
                top_p=0,
                max_output_tokens=16000,
            ),
        )

        prompt = f"""{SYSTEM_PROMPT}

REFERENCE CONTEXT (Indian population ranges + past data):
{rag_context}

REPORT TEXT:
{extracted_text}

Respond with JSON only."""

        response = model.generate_content(prompt)

        try:
            return json.loads(response.text)
        except json.JSONDecodeError as e:
            text = response.text.strip().strip("```json").strip("```").strip()
            try:
                return json.loads(text)
            except json.JSONDecodeError:
                logger.error(f"Raw Gemini response: {response.text}")
                last_brace = text.rfind("}")
                if last_brace > 0:
                    text = text[: last_brace + 1]
                    try:
                        return json.loads(text)
                    except:
                        pass
                raise ValueError(f"Invalid JSON from Gemini: {response.text[:500]}")

    except Exception as e:
        logger.error(f"Gemini API error: {e}")
        raise
