import streamlit as st
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.agents.lynn import Lynn
from src.utils.file_tools import list_output_files, get_file_summary

# ── Page Config ───────────────────────────────────────────
st.set_page_config(
    page_title="Vulpine — Lynn",
    page_icon="🦊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ── Lynn's Own UI Design ──────────────────────────────────
# Lynn designed this herself — dark, sharp, amber accents
st.markdown("""
<style>
    /* Main background */
    .stApp {
        background-color: #0d0d0d;
        color: #e8e8e8;
    }

    /* Sidebar */
    [data-testid="stSidebar"] {
        background-color: #111111;
        border-right: 1px solid #2a2a2a;
    }

    /* Chat messages */
    [data-testid="stChatMessage"] {
        background-color: #161616;
        border-radius: 12px;
        border: 1px solid #222222;
        margin-bottom: 8px;
    }

    /* Input box */
    [data-testid="stChatInput"] {
        background-color: #1a1a1a;
        border: 1px solid #333333;
        border-radius: 12px;
        color: #e8e8e8;
    }

    /* Amber accent for metrics */
    [data-testid="stMetric"] {
        background-color: #1a1500;
        border: 1px solid #3d3000;
        border-radius: 8px;
        padding: 8px;
    }

    /* Headers */
    h1, h2, h3 {
        color: #f0a500;
    }

    /* Divider */
    hr {
        border-color: #2a2a2a;
    }

    /* Code blocks */
    code {
        background-color: #1e1e1e;
        color: #f0a500;
        border-radius: 4px;
        padding: 2px 6px;
    }

    /* Buttons */
    .stButton button {
        background-color: #1a1500;
        color: #f0a500;
        border: 1px solid #3d3000;
        border-radius: 8px;
        transition: all 0.2s;
    }

    .stButton button:hover {
        background-color: #2a2200;
        border-color: #f0a500;
    }

    /* Caption text */
    .stCaption {
        color: #666666;
    }

    /* Hide streamlit branding */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}

    /* Lynn header style */
    .lynn-header {
        font-size: 11px;
        color: #444444;
        letter-spacing: 3px;
        text-transform: uppercase;
        margin-bottom: 4px;
    }

    /* Status pill */
    .status-online {
        display: inline-block;
        width: 8px;
        height: 8px;
        background-color: #f0a500;
        border-radius: 50%;
        margin-right: 6px;
        animation: pulse 2s infinite;
    }

    @keyframes pulse {
        0%, 100% { opacity: 1; }
        50% { opacity: 0.4; }
    }
</style>
""", unsafe_allow_html=True)


# ── Initialise Lynn ───────────────────────────────────────
if "lynn" not in st.session_state:
    with st.spinner("🦊 Lynn is waking up..."):
        st.session_state.lynn    = Lynn()
        st.session_state.history = []
        st.session_state.project = ""

lynn   = st.session_state.lynn
status = lynn.status()


# ── Header ────────────────────────────────────────────────
col1, col2, col3 = st.columns([3, 1, 1])

with col1:
    st.markdown(
        '<p class="lynn-header">Vulpine · Intelligent Builder</p>',
        unsafe_allow_html=True
    )
    st.markdown("# 🦊 Lynn")
    st.caption(
        f"{'●'} Online  ·  "
        f"{status['memories']} memories  ·  "
        f"Model: {status['model']}"
    )

with col2:
    st.metric(
        "Memories",
        status["memories"]
    )

with col3:
    st.metric(
        "Files Built",
        len(status["output_files"])
    )

st.divider()


# ── Sidebar ───────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 🦊 Lynn")
    st.markdown(
        '<span class="status-online"></span> Online',
        unsafe_allow_html=True
    )

    st.divider()

    # project context
    st.markdown("### Active Project")
    project_input = st.text_input(
        "Set project context:",
        value=st.session_state.project,
        placeholder="e.g. clinic-dashboard",
        label_visibility="collapsed"
    )
    if project_input != st.session_state.project:
        st.session_state.project = project_input
        lynn.set_project(project_input)

    st.divider()

    # memory stats
    st.markdown("### Memory")
    st.metric("Total memories", status["memories"])

    projects = status.get("projects", {})
    if projects:
        st.markdown("**By project:**")
        for proj, count in projects.items():
            proj_label = proj if proj else "general"
            st.caption(f"  {proj_label}: {count}")

    st.divider()

    # output files
    st.markdown("### Built Files")
    output_files = status["output_files"]
    if output_files:
        for f in output_files[:10]:
            st.caption(f"📄 {f}")
        if len(output_files) > 10:
            st.caption(f"...and {len(output_files) - 10} more")
    else:
        st.caption("Nothing built yet.")

    st.divider()

    # controls
    st.markdown("### Controls")

    if st.button("Clear conversation view"):
        st.session_state.history = []
        st.rerun()

    if st.button("Refresh file list"):
        st.rerun()

    st.divider()

    # clippy toggle
    st.markdown("### Lynn Clippy")
    st.caption("Open lynn_clippy.html in browser for floating fox UI")
    if st.button("Generate Clippy Interface"):
        with st.spinner("Lynn is designing her own face..."):
            clippy_reply = lynn.think(
                "Build me your own Clippy-style floating fox "
                "interface as a single self-contained HTML file. "
                "You are a red fox named Lynn — auburn coat, "
                "amber eyes, white tail tip, dark jacket, "
                "rolled sleeves. Include idle animation, "
                "thinking state, speech bubble, and a small "
                "chat input. Dark theme with amber accents. "
                "Save it as lynn_clippy.html"
            )
        st.success("Clippy interface generated — check output folder")


# ── Opening Message ───────────────────────────────────────
if not st.session_state.history:
    with st.chat_message("assistant", avatar="🦊"):
        memory_count = lynn.memory.count()

        if memory_count == 0:
            opening = (
                "Hey.\n\n"
                "Lynn. I build things — frontend, backend, "
                "full stack, whatever you throw at me.\n\n"
                "I ask questions before I touch a keyboard "
                "because bad requirements make bad products. "
                "I remember everything so you don't have to "
                "repeat yourself.\n\n"
                "What are we making?"
            )
        else:
            recent = lynn.memory.recall_recent(n=1)
            opening = (
                f"Back.\n\n"
                f"{memory_count} memories in the bank. "
                f"Everything we've worked on is still there.\n\n"
                f"Where were we?"
            )

        st.markdown(opening)


# ── Chat History ──────────────────────────────────────────
for role, msg, avatar in st.session_state.history:
    with st.chat_message(role, avatar=avatar):
        st.markdown(msg)


# ── Input ─────────────────────────────────────────────────
user_input = st.chat_input("Talk to Lynn...")

if user_input:
    # show user message
    st.session_state.history.append(
        ("user", user_input, "🦁")
    )
    with st.chat_message("user", avatar="🦁"):
        st.markdown(user_input)

    # lynn thinks and responds
    with st.chat_message("assistant", avatar="🦊"):
        with st.spinner("🦊 Lynn is thinking..."):
            reply = lynn.think(user_input)
        st.markdown(reply)

    st.session_state.history.append(
        ("assistant", reply, "🦊")
    )
    st.rerun()