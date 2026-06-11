import streamlit as st
import project1_loan, project2_hospital, project3_helpdesk

st.set_page_config(page_title="Slide Code Finder", page_icon="📑",
                   layout="centered")

PROJECTS = {
    "1️⃣ Loan Risk Analysis":            project1_loan.SLIDES,
    "2️⃣ Hospital Management":           project2_hospital.SLIDES,
    "3️⃣ AI IT Helpdesk Bot":            project3_helpdesk.SLIDES,
}

st.title("📑 Slide → Code Finder")
st.caption("Pick a project, type a slide number, get its SQL + Python code")

project_name = st.selectbox("Project (PPT)", list(PROJECTS.keys()))
slides = PROJECTS[project_name]
total = max(slides.keys())

slide_no = st.number_input(f"Slide number (1 – {total})",
                           min_value=1, max_value=total, value=1, step=1)

if st.button("Show Code", type="primary", use_container_width=True):
    st.session_state.show = True

if st.session_state.get("show"):
    slide = slides.get(int(slide_no))
    if slide is None:
        st.error(f"Slide {slide_no} not found. This project has {total} slides.")
    else:
        st.subheader(f"Slide {int(slide_no)} — {slide['title']}")

        tab_sql, tab_py = st.tabs(["🗄️ SQL", "🐍 Python"])
        with tab_sql:
            st.code(slide["sql"], language="sql")
        with tab_py:
            st.code(slide["python"], language="python")

        c1, c2 = st.columns(2)
        if int(slide_no) > 1:
            if c1.button("⬅️ Previous slide", use_container_width=True):
                st.session_state.show = True
        if int(slide_no) < total:
            if c2.button("Next slide ➡️", use_container_width=True):
                st.session_state.show = True

st.divider()
st.caption("Projects: Loan Risk Analysis (32 slides) · "
           "Hospital Management (55 slides) · AI IT Helpdesk Bot (21 slides)")
