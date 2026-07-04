from fastapi import FastAPI
import google.generativeai as genai
from dotenv import load_dotenv
import os
import json
from fastapi import Request
from fastapi.templating import Jinja2Templates
from fastapi.responses import FileResponse
import pandas as pd
from fastapi import Request
from fastapi.responses import HTMLResponse

from lead_extractor import extract_lead

from database import engine, SessionLocal, Base
from models import Lead
from pydantic import BaseModel

from simple_rag import search_brochure

# -----------------------------
# Load Environment Variables
# -----------------------------
load_dotenv()

genai.configure(
    api_key=os.getenv("GEMINI_API_KEY")
)

model = genai.GenerativeModel("gemini-2.5-flash")

# -----------------------------
# Load Institute Knowledge
# -----------------------------
with open("knowledge.json", "r") as f:
    knowledge = json.load(f)

# -----------------------------
# FastAPI App
# -----------------------------
app = FastAPI()

templates = Jinja2Templates(directory="templates")

# -----------------------------
# Create Database Tables
# -----------------------------
Base.metadata.create_all(bind=engine)

# -----------------------------
# Chat Memory
# -----------------------------
chat_memory = {}

# -----------------------------
# Lead Model
# -----------------------------
class LeadRequest(BaseModel):
    name: str
    phone: str
    email: str
    course: str

# -----------------------------
# Home Route
# -----------------------------
@app.get("/")
def home():
    return {
        "message": "AI Admission Assistant Running"
    }

# -----------------------------
# Chat Route (Step 10 Included)
# -----------------------------
@app.get("/chat")
def chat(user_id: str, question: str):

    # Create memory for new users
    if user_id not in chat_memory:
        chat_memory[user_id] = []

    # Save user message
    chat_memory[user_id].append(
        f"Student: {question}"
    )

    # -----------------------------
    # Lead Intent Detection
    # -----------------------------
    lead_words = [
        "admission",
        "join",
        "enroll",
        "interested",
        "call me",
        "contact me",
        "counselling"
    ]

    if any(word in question.lower() for word in lead_words):
        return {
            "answer": """
Great!

Please provide:

Name
Phone Number
Email
Course Interested
"""
        }

    # -----------------------------
    # Auto Lead Extraction
    # -----------------------------
    lead_data = extract_lead(question)

    if lead_data["phone"] and lead_data["email"]:

        db = SessionLocal()

        new_lead = Lead(
            name=lead_data.get("name", "Unknown"),
            phone=lead_data["phone"],
            email=lead_data["email"],
            course=lead_data.get("course", "Unknown")
        )

        db.add(new_lead)
        db.commit()
        db.close()

        return {
            "answer": "Thank you. Your details have been saved. Our counselling team will contact you soon."
        }

    # -----------------------------
    # RAG Search
    # -----------------------------
    relevant_context = search_brochure(question)

    print("\n========== RAG RESULT ==========")
    print(relevant_context)
    print("================================\n")

    # Conversation History
    history = "\n".join(
        chat_memory[user_id]
    )

    # -----------------------------
    # Gemini Prompt
    # -----------------------------
    prompt = f"""
You are a professional coaching institute admission counselor.

Conversation History:
{history}

Institute Information:
{knowledge}

Relevant Brochure Information:
{relevant_context}

Instructions:
1. Use brochure information first.
2. Use institute information second.
3. Keep answers short and clear.
4. If information is unavailable say:
   "Please contact the institute."

Student Question:
{question}
"""

    response = model.generate_content(prompt)

    answer = response.text

    chat_memory[user_id].append(
        f"Assistant: {answer}"
    )

    return {
        "answer": answer
    }

# -----------------------------
# Save Lead
# -----------------------------
@app.post("/lead")
def save_lead(lead: LeadRequest):

    db = SessionLocal()

    new_lead = Lead(
        name=lead.name,
        phone=lead.phone,
        email=lead.email,
        course=lead.course
    )

    db.add(new_lead)
    db.commit()

    db.close()

    return {
        "message": "Lead Saved Successfully"
    }


# -----------------------------
# Dashboard
# -----------------------------
@app.get("/dashboard")
def dashboard(request: Request):

    db = SessionLocal()

    leads = db.query(Lead).all()

    db.close()

    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={"leads": leads}
    )


# -----------------------------
# Export Leads
# -----------------------------
@app.get("/export")
def export_leads():

    db = SessionLocal()

    leads = db.query(Lead).all()

    data = []

    for lead in leads:
        data.append({
            "ID": lead.id,
            "Name": lead.name,
            "Phone": lead.phone,
            "Email": lead.email,
            "Course": lead.course
        })

    db.close()

    df = pd.DataFrame(data)

    df.to_csv(
        "leads_export.csv",
        index=False
    )

    return FileResponse(
        "leads_export.csv",
        filename="leads_export.csv"
    )
@app.get("/chat-ui", response_class=HTMLResponse)
def chat_ui(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="chat.html"
    )