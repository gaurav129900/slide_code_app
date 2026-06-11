# 📑 Slide → Code Finder

A Streamlit app for your phone. Pick one of your 3 project PPTs, type a slide
number, and get the SQL + Python code for that slide.

## Files
- `app.py` — the Streamlit app
- `project1_loan.py` — Loan Risk Analysis (32 slides)
- `project2_hospital.py` — Hospital Management & Efficiency (55 slides)
- `project3_helpdesk.py` — AI IT Helpdesk Bot (21 slides)
- `requirements.txt`

## Run on laptop (test)
```
pip install streamlit
streamlit run app.py
```

## Get it on your PHONE (free, ~5 minutes)
1. Create a GitHub account (if you don't have one) → github.com
2. Create a new repository (e.g. `slide-code-app`) and upload these 5 files
3. Go to **share.streamlit.io** → sign in with GitHub → "Create app"
4. Pick your repo, set main file to `app.py`, click **Deploy**
5. Open the app URL in your phone browser
6. In Chrome/Safari: menu → **Add to Home Screen** → now it opens like a
   normal phone app 📱

## How slide numbers work
- Project 1 & 2 numbers match your PowerPoint slides exactly.
- Project 3 was a Keynote (.key) file — slide numbering follows the slide
  order extracted from it (1 = title, 2 = Problem Statement, ...). If any
  number looks one off, just check the slide before/after.
