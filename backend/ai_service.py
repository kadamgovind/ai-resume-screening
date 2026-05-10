from openai import OpenAI
import json

client = OpenAI()

# ---------------------------
# Safe JSON
# ---------------------------
def safe_json_parse(text):
    try:
        return json.loads(text)
    except:
        return {"raw": text}


# ---------------------------
# Resume Analysis
# ---------------------------
def ai_resume_analysis(resume_text, job_desc):
    prompt = f"""
    You are an expert HR.

    Resume:
    {resume_text}

    Job:
    {job_desc}

    Return JSON:
    {{
        "match_score": 0-100,
        "strengths": [],
        "weaknesses": [],
        "missing_skills": [],
        "decision": "Select/Reject/Maybe"
    }}
    """

    res = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3
    )

    return safe_json_parse(res.choices[0].message.content)


# ---------------------------
# Interview Questions
# ---------------------------
def generate_questions(resume_text, job_desc):
    prompt = f"""
    Generate 5 interview questions.

    Resume: {resume_text}
    Job: {job_desc}
    """

    res = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}]
    )

    return res.choices[0].message.content


# ---------------------------
# AI Chatbot
# ---------------------------
def ai_chatbot(user_query):
    res = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "You are a career assistant AI."},
            {"role": "user", "content": user_query}
        ]
    )

    return res.choices[0].message.content


# ---------------------------
# Resume Builder
# ---------------------------
def build_resume(user_info, job_desc):
    prompt = f"""
    Create a professional resume for this job.

    Candidate Info:
    {user_info}

    Job Description:
    {job_desc}
    """

    res = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}]
    )

    return res.choices[0].message.content