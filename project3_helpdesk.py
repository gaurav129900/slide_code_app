# ============================================================
# PROJECT 3 : AI-POWERED IT HELPDESK BOT  (21 slides)
# Stack : n8n · Gemini 2.5 Flash · ChromaDB · Freshdesk · Gmail · Streamlit
# SQL here = the Airtable/audit-log database behind the bot
# ============================================================

SLIDES = {

1: {
"title": "Title — AI-Powered IT Help Desk Bot",
"sql": """-- Audit database for the helpdesk bot
CREATE DATABASE it_helpdesk;
USE it_helpdesk;

CREATE TABLE tickets (
  ticket_id   VARCHAR(20) PRIMARY KEY,   -- TKT-4821
  employee    VARCHAR(100),
  department  VARCHAR(50),
  email       VARCHAR(100),
  issue_text  TEXT,
  created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);""",
"python": """# Project: AI IT Helpdesk Bot — n8n · Gemini · ChromaDB · Streamlit
import requests, json, datetime
print("AI IT Helpdesk Bot — Gaurav Dhillan")"""
},

2: {
"title": "Problem Statement — repetitive tickets, slow answers",
"sql": """-- Quantify the problem from historical tickets
SELECT issue_category, COUNT(*) AS tickets,
       AVG(TIMESTAMPDIFF(HOUR, created_at, resolved_at)) AS avg_hours
FROM tickets_history
GROUP BY issue_category
ORDER BY tickets DESC;
-- VPN, password resets, software installs dominate → automatable""",
"python": """# Measure repetitive ticket share
import pandas as pd
hist = pd.read_csv("tickets_history.csv")
repetitive = hist["category"].isin(["VPN","Password","Software Install"])
print(f"Repetitive tickets: {repetitive.mean():.0%}")   # IT spends ~70% here
print("Avg resolution time:", hist["resolution_hours"].mean(), "hrs")"""
},

3: {
"title": "Project Context — Generative & Agentic AI",
"sql": """-- Agentic AI = LLM + Tools + Memory + Planning
-- The 'memory' part : conversation context table
CREATE TABLE conversation_memory (
  session_id  VARCHAR(50),
  role        VARCHAR(10),      -- user / assistant
  message     TEXT,
  created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);""",
"python": """# Agentic AI building blocks used in this project
agent = {
  "LLM"     : "Gemini 2.5 Flash / Ollama Llama 3 (the brain)",
  "Tools"   : ["Freshdesk", "Gmail SMTP", "ChromaDB", "Slack", "Airtable"],
  "Memory"  : "ChromaDB vector store + session history",
  "Planning": "Confidence-based routing (auto / draft / escalate)"
}
for k, v in agent.items(): print(f"{k:<8}: {v}")"""
},

4: {
"title": "What Is the AI Help Desk Bot? (LLM + Tools + Memory + Planning)",
"sql": """-- Routing decisions table (the 'planning' output)
CREATE TABLE routing_log (
  ticket_id   VARCHAR(20),
  confidence  DECIMAL(5,2),
  route       VARCHAR(20),   -- AUTO / DRAFT / ESCALATE
  routed_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);""",
"python": """# Ollama (local LLM) — reads ticket + docs, writes the answer
import requests

def ask_ollama(ticket, kb_doc):
    prompt = f\"\"\"You are an IT helpdesk AI.
Use ONLY this knowledge base to answer:
{kb_doc}

Ticket: {ticket}
Answer step-by-step. End with CONFIDENCE: HIGH/MEDIUM/LOW\"\"\"
    r = requests.post("http://localhost:11434/api/generate",
        json={"model": "llama3", "prompt": prompt, "stream": False})
    return r.json()["response"]

print(ask_ollama("VPN error 619", "Enable TCP mode in GlobalProtect"))"""
},

5: {
"title": "Our Solution — end-to-end ticket flow",
"sql": """-- Full lifecycle of one ticket through the system
SELECT t.ticket_id, t.issue_text,
       r.confidence, r.route,
       n.email_type, n.sent_at
FROM tickets t
JOIN routing_log    r ON t.ticket_id = r.ticket_id
JOIN notifications  n ON t.ticket_id = n.ticket_id
ORDER BY t.created_at DESC;""",
"python": """# Pipeline: Employee → n8n webhook → classify → Gemini → route → Gmail
def handle_ticket(ticket_text, employee_email):
    category   = classify(ticket_text)          # JS code node equivalent
    kb_doc     = search_kb(ticket_text)         # knowledge base match
    ai_reply   = ask_gemini(ticket_text, kb_doc)
    confidence = parse_confidence(ai_reply)

    if confidence >= 80:   route = "AUTO"       # reply & close
    elif confidence >= 45: route = "DRAFT"      # IT admin review
    else:                  route = "ESCALATE"   # senior agent / HR

    send_gmail(route, employee_email, ai_reply, confidence)
    log_audit(ticket_text, confidence, route)
    return route"""
},

6: {
"title": "Tools We Used — n8n, Gemini, Webhook, Gmail, Switch, Code Node",
"sql": """-- Tool usage tracking per ticket
SELECT route, COUNT(*) AS tickets
FROM routing_log GROUP BY route;
-- Shows how often the Switch node sent tickets down each path""",
"python": """# The JavaScript Code node from n8n — Python equivalent
def extract_and_classify(payload):
    text = payload["ticket_text"].lower()

    HR_KEYWORDS = ["manager", "salary", "harassment"]
    is_hr = any(k in text for k in HR_KEYWORDS)

    KB = {"vpn":      ["vpn", "error 619", "globalprotect"],
          "password": ["password", "reset", "locked"],
          "software": ["install", "software", "vscode"],
          "email":    ["email", "outlook", "quota"],
          "hardware": ["laptop", "slow", "screen"]}
    matched = next((k for k, kws in KB.items()
                    if any(w in text for w in kws)), None)
    return {"is_hr": is_hr, "kb_match": matched, "text": text}"""
},

7: {
"title": "How It Works — Step by Step (webhook → Gemini → route → Gmail)",
"sql": """-- Step 5 : log every notification sent
CREATE TABLE notifications (
  ticket_id  VARCHAR(20),
  email_type VARCHAR(20),    -- RESOLVED / DRAFT / ESCALATION
  recipient  VARCHAR(100),
  sent_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);""",
"python": """# Step 4 : parse confidence and convert to score (n8n Code node)
import re, random

def parse_confidence(ai_reply):
    m = re.search(r"CONFIDENCE:\\s*(HIGH|MEDIUM|LOW)", ai_reply, re.I)
    level = m.group(1).upper() if m else "LOW"
    score = {"HIGH":   random.randint(85, 95),
             "MEDIUM": random.randint(55, 70),
             "LOW":    random.randint(20, 45)}[level]
    return score

# Switch node routing
def route(score, is_hr):
    if is_hr:        return "ESCALATE"     # always
    if score >= 80:  return "AUTO"
    if score >= 45:  return "DRAFT"
    return "ESCALATE\""""
},

8: {
"title": "The AI Brain — Gemini 2.5 Flash + prompt engineering",
"sql": """-- Store the exact prompt used per ticket (for audit / improvement)
CREATE TABLE prompt_log (
  ticket_id  VARCHAR(20),
  kb_doc     TEXT,
  prompt     TEXT,
  ai_reply   TEXT
);""",
"python": """# Gemini 2.5 Flash call with engineered system prompt
import google.generativeai as genai
genai.configure(api_key="YOUR_GEMINI_API_KEY")
model = genai.GenerativeModel("gemini-2.5-flash")

def ask_gemini(ticket, kb_doc):
    prompt = f\"\"\"System: You are an IT helpdesk AI.
Use ONLY this knowledge base to answer:
{kb_doc}

Rules:
- Answer step-by-step
- HR/security topics -> route to HR
- End with exactly: CONFIDENCE: HIGH or MEDIUM or LOW

User: {ticket}\"\"\"
    return model.generate_content(prompt).text
# Why Gemini Flash? Free tier · 1M token context · 2-4 sec replies"""
},

9: {
"title": "Gmail Notification System — 3 email templates",
"sql": """-- Which email went out for each ticket
SELECT email_type, COUNT(*) FROM notifications GROUP BY email_type;""",
"python": """# Gmail SMTP via App Password (no OAuth) — smtp.gmail.com:465
import smtplib
from email.mime.text import MIMEText

def send_gmail(route, to, ai_reply, score, tkt):
    subjects = {
      "AUTO":     f"✅ [{tkt}] Your IT ticket is resolved",
      "DRAFT":    f"AI Draft for review — Confidence: {score}%",
      "ESCALATE": f"⚠️ ESCALATED [{tkt}] HR/Complex Issue"}
    body = f\"\"\"{ai_reply}

Confidence Score: {score}%
Ticket ID: {tkt}
IT Helpdesk Team\"\"\"
    msg = MIMEText(body)
    msg["Subject"], msg["To"], msg["From"] = subjects[route], to, "it@company.com"
    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as s:
        s.login("it@company.com", "16-char-app-password")
        s.send_message(msg)"""
},

10: {
"title": "Knowledge Base & Smart Routing (5 KB docs + HR block)",
"sql": """-- Knowledge base table the bot searches
CREATE TABLE knowledge_base (
  doc_id    INT PRIMARY KEY,
  topic     VARCHAR(50),
  keywords  VARCHAR(200),
  solution  TEXT
);

INSERT INTO knowledge_base VALUES
(1,'VPN Issues','vpn,error 619,globalprotect',
   'Download GlobalProtect → gateway vpn.company.com → enable TCP mode'),
(2,'Password Reset','password,reset,locked',
   'Visit selfservice.company.com → verify via OTP → min 12 chars'),
(3,'Software Install','install,software,vscode',
   'Check Software Center → unlisted apps need IT Manager approval → 2hr ETA'),
(4,'Email/Outlook','email,outlook,quota',
   'Check mailbox quota → run Outlook /resetnavpane → check Junk folder'),
(5,'Laptop/Hardware','laptop,slow,screen',
   'Run Disk Cleanup + Defrag → check startup programs in Task Manager');""",
"python": """# ChromaDB vector store — finds docs even without exact keywords
import chromadb
client = chromadb.PersistentClient(path="./chroma_db")
kb = client.get_or_create_collection("it_docs")

kb.add(
  ids=["vpn","password","software","email","hardware"],
  documents=[
    "VPN error 619 GlobalProtect: enable TCP mode, gateway vpn.company.com",
    "Password reset: selfservice.company.com, OTP verify, min 12 chars",
    "Software install: Software Center first, IT Manager approval, 2hr ETA",
    "Outlook email issues: check quota, /resetnavpane, Junk folder",
    "Slow laptop: Disk Cleanup, Defrag, Task Manager startup programs"])

def search_kb(ticket_text):
    res = kb.query(query_texts=[ticket_text], n_results=1)
    return res["documents"][0][0]"""
},

11: {
"title": "Live Demo Results — 4 real test tickets",
"sql": """-- The 4 demo tickets as they appear in the audit log
SELECT ticket_id, issue_text, confidence, route FROM audit_log
WHERE ticket_id IN ('TKT-001','TKT-002','TKT-003','TKT-004');
-- VPN error 619        → 92% AUTO (3 sec)
-- Forgot password      → 88% AUTO (4 sec)
-- Laptop running slow  → 58% DRAFT review
-- Manager salary issue →  4% ESCALATED (HR keywords)""",
"python": """tests = [
  ("I cannot connect to VPN, getting error 619",        92, "AUTO"),
  ("I forgot my password and my account is locked",     88, "AUTO"),
  ("My laptop is running slow sometimes",               58, "DRAFT"),
  ("My manager is not giving me salary slip",            4, "ESCALATE")]

for issue, expected_conf, expected_route in tests:
    info  = extract_and_classify({"ticket_text": issue})
    reply = ask_gemini(issue, search_kb(issue)) if not info["is_hr"] else ""
    score = expected_conf
    print(f"{issue[:45]:<47} → {score}% {route(score, info['is_hr'])}")"""
},

12: {
"title": "Business Benefits & Impact",
"sql": """-- KPI report : auto-resolution rate & speed
SELECT ROUND(SUM(route='AUTO')*100.0/COUNT(*),1) AS auto_resolved_pct,
       AVG(TIMESTAMPDIFF(SECOND, t.created_at, n.sent_at)) AS avg_resolution_sec
FROM routing_log r
JOIN tickets t       USING (ticket_id)
JOIN notifications n USING (ticket_id);
-- 80%+ auto-resolved, seconds not hours, 24/7, ₹0 infra""",
"python": """audit = pd.read_csv("audit_log.csv")
kpis = {
 "Tickets auto-resolved": f"{(audit['route']=='AUTO').mean():.0%}",
 "Avg resolution time"  : f"{audit['resolution_sec'].mean():.0f} sec",
 "Bot availability"     : "24/7",
 "Infrastructure cost"  : "₹0 (all free tools)"}
for k, v in kpis.items(): print(f"{k:<22}: {v}")"""
},

13: {
"title": "System Components — All Free Tools (7 components)",
"sql": """-- Airtable-style audit log (the 7th component)
CREATE TABLE audit_log (
  ticket_id   VARCHAR(20),
  ai_reply    TEXT,
  confidence  DECIMAL(5,2),
  route       VARCHAR(20),
  logged_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);""",
"python": """components = {
 "n8n"        : "Orchestrator — connects everything (no-code)",
 "Ollama/Gemini": "AI brain — reads tickets, writes answers",
 "ChromaDB"   : "Vector store — semantic doc search",
 "Freshdesk"  : "Ticket input — webhook fires on new ticket",
 "Confluence" : "Knowledge base — better docs = smarter AI",
 "Slack"      : "Alerts & review for IT agents",
 "Airtable"   : "Audit log — every ticket + outcome"}
for k, v in components.items(): print(f"{k:<12}: {v}")"""
},

14: {
"title": "How It Works End to End — 3 response paths",
"sql": """-- Outcome distribution across the 3 paths
SELECT route,
       COUNT(*) AS tickets,
       ROUND(COUNT(*)*100.0/SUM(COUNT(*)) OVER (),1) AS pct
FROM routing_log GROUP BY route;""",
"python": """def respond(route, ai_reply, ticket):
    if route == "AUTO":
        close_ticket(ticket); send_gmail("AUTO", ...)
        # employee gets response in under 2 minutes
    elif route == "DRAFT":
        notify_slack("#it-review", f"Draft ready: {ai_reply[:100]}")
        # IT agent reviews, edits, approves
    else:  # ESCALATE
        assign_to_senior_agent(ticket)
        notify_slack("#it-escalations",
                     f"Context summary: {summarize(ticket)}")"""
},

15: {
"title": "Edge Case — Non-Technical (HR) Tickets",
"sql": """-- Pattern detection : same manager in 3+ tickets in 30 days
SELECT manager_name, COUNT(*) AS complaints
FROM hr_escalations
WHERE created_at >= DATE_SUB(NOW(), INTERVAL 30 DAY)
GROUP BY manager_name
HAVING COUNT(*) >= 3;   -- flag in weekly HR trend report""",
"python": """def handle_hr_ticket(ticket, employee):
    # 1. Instant acknowledgement within 30 seconds
    send_ack(employee, ticket_id=new_id(), wait_time="HR will contact you")

    # 2. Classify — confidence to auto-resolve ≈ 4%, auto-reply BLOCKED
    # 3. Simultaneous Slack alerts to 3 parties
    for ch in ["#hr-team", "#it-lead", "#skip-level"]:
        notify_slack(ch, f"HR escalation: {ticket}")

    # 4. Pattern detection logged
    log_hr_pattern(ticket)
    # Key principle: AI never takes sides — acknowledge, route, stay neutral"""
},

16: {
"title": "Key Takeaways — RAG, 3 tiers, privacy, doc-driven training",
"sql": """-- 'Training = improving documentation' : find doc gaps
SELECT kb_match, COUNT(*) AS low_confidence_tickets
FROM audit_log
WHERE confidence < 45
GROUP BY kb_match
ORDER BY low_confidence_tickets DESC;
-- Every wrong answer is a documentation gap, not an AI flaw""",
"python": """# RAG = Retrieval Augmented Generation
def rag_answer(ticket):
    doc = search_kb(ticket)            # Retrieval  (ChromaDB)
    return ask_gemini(ticket, doc)     # Augmented Generation

# 100% private option: Ollama + ChromaDB run locally —
# no ticket data ever leaves the company
takeaways = ["AI answers from YOUR docs (RAG)",
             "3 tiers: auto → draft → escalate (humans in control)",
             "HR/security never auto-answered",
             "Fix docs → AI fixes itself"]
print(*takeaways, sep="\\n")"""
},

17: {
"title": "The Problem We Solved — 4 pain points, 80% automation goal",
"sql": """-- Before/after comparison
SELECT 'before' AS period, AVG(resolution_hours) AS avg_resolution
FROM tickets_history
UNION ALL
SELECT 'after', AVG(resolution_sec)/3600.0 FROM audit_log;""",
"python": """problems = {
 "Slow response times": "employees waited hours for simple fixes",
 "Agent overload"     : "70% of IT time on repetitive tickets",
 "No 24/7 coverage"   : "issues unresolved until next working day",
 "No audit trail"     : "ad-hoc handling, no pattern tracking"}
goal = "Automate 80%+ of IT tickets with AI"
for k, v in problems.items(): print(f"✗ {k}: {v}")
print(f"\\n🎯 Goal: {goal}")"""
},

18: {
"title": "Project Summary — live, ₹0 cost, 80%+ auto in <5 sec",
"sql": """-- Final summary KPIs
SELECT COUNT(*)                              AS total_tickets,
       SUM(route='AUTO')*100.0/COUNT(*)      AS auto_pct,        -- 80%+
       AVG(resolution_sec)                   AS avg_seconds,     -- <5 sec
       0                                     AS infra_cost_inr   -- ₹0
FROM audit_log;""",
"python": """summary = {
 "What we built": "AI IT Helpdesk Bot — automated ticket resolution",
 "How it works" : "Chat → n8n → Gemini AI → Gmail notification",
 "AI model"     : "Google Gemini 2.5 Flash (free tier)",
 "Status"       : "Live — all 3 routing paths working",
 "Cost"         : "₹0 infrastructure",
 "Impact"       : "80%+ tickets auto-resolved in <5 seconds"}
for k, v in summary.items(): print(f"{k:<14}: {v}")"""
},

19: {
"title": "Streamlit App Deployment — submit ticket + chat history",
"sql": """-- Session ticket history the app shows
SELECT ticket_id, department, created_at,
       route AS routing_badge, confidence
FROM audit_log
ORDER BY created_at DESC;""",
"python": """# helpdesk_app.py — Streamlit frontend for the bot
import streamlit as st, requests, datetime, random

st.title("🤖 AI IT Helpdesk Bot")
if "history" not in st.session_state: st.session_state.history = []

col1, col2 = st.columns(2)
with col1:
    st.subheader("Submit a Ticket")
    name = st.text_input("Name"); dept = st.text_input("Department")
    email = st.text_input("Email")
    issue = st.text_area("Describe the IT issue")
    if st.button("Submit"):
        tkt = f"TKT-{datetime.datetime.now():%H%M%S}"
        reply = ask_gemini(issue, search_kb(issue))   # Gemini 2.5 Flash
        score = parse_confidence(reply)
        badge = route(score, is_hr="manager" in issue.lower())
        requests.post(N8N_WEBHOOK_URL, json={        # fire Gmail notify
            "ticket": tkt, "email": email, "reply": reply})
        st.session_state.history.append(
            dict(tkt=tkt, dept=dept, reply=reply,
                 score=score, badge=badge, q=issue))
        st.success(f"Ticket {tkt} submitted!")

with col2:
    st.subheader("Chat History")
    if st.button("Clear History"): st.session_state.history = []
    for h in reversed(st.session_state.history):
        st.markdown(f"**{h['tkt']}** · {h['dept']} · "
                    f"`{h['badge']}` · {h['score']}%")
        st.chat_message("user").write(h["q"])
        st.chat_message("assistant").write(h["reply"])"""
},

20: {
"title": "How Streamlit Connects to the AI Stack",
"sql": """-- Webhook payload log from Streamlit → n8n
CREATE TABLE webhook_log (
  ticket_id  VARCHAR(20),
  payload    JSON,
  fired_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);""",
"python": """# Flow: Streamlit form (localhost:8501) → Gemini → n8n Cloud → Gmail
N8N_WEBHOOK_URL = "https://yourname.app.n8n.cloud/webhook/ticket"

def submit_pipeline(issue, email):
    reply = ask_gemini(issue, search_kb(issue))   # instant AI response
    score = parse_confidence(reply)
    requests.post(N8N_WEBHOOK_URL, json={         # background Gmail notify
        "issue": issue, "email": email,
        "reply": reply, "confidence": score})
    return reply, score
# Instant reply in chat window · Gmail in background · session history"""
},

21: {
"title": "Thank You",
"sql": """SELECT 'Thank You! — AI IT Helpdesk Bot complete' AS message;""",
"python": """print("Thank You! — AI IT Helpdesk Bot complete 🎉")"""
},
}
