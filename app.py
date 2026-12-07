import streamlit as st
from helpdesk import ask

st.set_page_config(
    page_title="NFIT Campus Help Desk",
    page_icon="🎓",
    layout="centered",
)

st.title("🎓 NFIT Campus Help Desk")
st.caption("Northfield Institute of Technology • Official Policy, Fee & Examination Assistant")

with st.sidebar:
    st.subheader("📚 Knowledge Base")
    st.markdown(
        """
        - **Academic Regulations (R2024)** *(May 2024)*
        - **Fee & Refund Policy 2026-27** *(Apr 2026)*
        - **Circular AC-07/2026** — Attendance *(Jun 2026)*
        - **Circular EX-03/2026** — Exams *(Nov 2026)*
        """
    )
    st.divider()
    st.subheader("💡 Quick Demo Questions")
    demo_questions = [
        "What is the minimum attendance needed to write end-semester exams?",
        "If I withdraw in the 3rd week of classes, how much tuition fee do I get back?",
        "How much does a photocopy of an answer script cost and how do I apply?",
        "My CGPA is 8.2. What is that as a percentage?",
        "Will I get attendance condonation if I apply?",
        "What is the Dean's phone number?",
    ]
    for q in demo_questions:
        if st.button(q, use_container_width=True):
            st.session_state["pending_prompt"] = q

    if st.button("🗑️ Clear Chat", use_container_width=True):
        st.session_state["messages"] = []
        st.rerun()

if "messages" not in st.session_state:
    st.session_state["messages"] = [
        {
            "role": "assistant",
            "content": "Hi! Ask me anything about NFIT B.Tech academic regulations, attendance rules, exam schedules, or fees and refunds.",
            "sources": [],
            "dont_know": False,
        }
    ]

for msg in st.session_state["messages"]:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg["role"] == "assistant":
            if msg.get("dont_know"):
                st.warning("Out of scope / Cannot verify from official documents (`dont_know: true`)")
            elif msg.get("sources"):
                badges = " • ".join(f"`{s['doc']}` (Page {s['page']})" for s in msg["sources"])
                st.caption(f"📄 **Sources:** {badges}")

user_prompt = st.chat_input("Ask a question about NFIT rules, fees, or exams...")
if "pending_prompt" in st.session_state:
    user_prompt = st.session_state.pop("pending_prompt")

if user_prompt:
    st.session_state["messages"].append({"role": "user", "content": user_prompt})
    with st.chat_message("user"):
        st.markdown(user_prompt)

    with st.chat_message("assistant"):
        with st.spinner("Checking NFIT regulations and circulars..."):
            result = ask(user_prompt)

        st.markdown(result["answer"])
        if result["dont_know"]:
            st.warning("Out of scope / Cannot verify from official documents (`dont_know: true`)")
        elif result["sources"]:
            badges = " • ".join(f"`{s['doc']}` (Page {s['page']})" for s in result["sources"])
            st.caption(f"📄 **Sources:** {badges}")

    st.session_state["messages"].append(
        {
            "role": "assistant",
            "content": result["answer"],
            "sources": result["sources"],
            "dont_know": result["dont_know"],
        }
    )