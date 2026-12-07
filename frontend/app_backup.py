import streamlit as st
import requests

# =====================================================
# CONFIGURATION
# =====================================================

API_URL = "http://127.0.0.1:8000/api/chat"

st.set_page_config(
    page_title="TravelMate | AI Travel Companion",
    page_icon="✈️",
    layout="wide",
    initial_sidebar_state="expanded"
)


# =====================================================
# HTML RENDER HELPER
# =====================================================

def render_html(content):
    clean_content = "\n".join(
        line.lstrip() for line in content.splitlines()
    )

    st.markdown(
        clean_content,
        unsafe_allow_html=True
    )


# =====================================================
# CUSTOM CSS
# =====================================================

render_html("""
<style>
.stApp {
    background: #F5F7FA;
    color: #172B4D;
    font-family: 'Segoe UI', sans-serif;
}

#MainMenu, footer, header {
    visibility: hidden;
}

.block-container {
    max-width: 1350px;
    padding: 2rem 3rem 3rem 3rem;
}

/* SIDEBAR */

[data-testid="stSidebar"] {
    background: #102A43 !important;
    border-right: 1px solid #29465F;
}

[data-testid="stSidebar"] > div {
    background: #102A43 !important;
}

[data-testid="stSidebar"] p,
[data-testid="stSidebar"] span,
[data-testid="stSidebar"] label {
    color: #EAF2F8;
}

[data-testid="stSidebar"] .stButton > button {
    background: #1D4567 !important;
    color: #FFFFFF !important;
    border: 1px solid #345B78 !important;
    border-radius: 11px !important;
    min-height: 45px;
    font-weight: 600 !important;
    text-align: left !important;
}

[data-testid="stSidebar"] .stButton > button p,
[data-testid="stSidebar"] .stButton > button span {
    color: #FFFFFF !important;
}

[data-testid="stSidebar"] .stButton > button:hover {
    background: #276678 !important;
    border-color: #4FD1C5 !important;
}

[data-testid="stSidebar"] hr {
    border-color: #345B78 !important;
}

/* LOGO */

.logo {
    font-size: 29px;
    font-weight: 800;
    color: #FFFFFF;
    letter-spacing: -1px;
}

.logo span {
    color: #4FD1C5;
}

.logo-caption {
    color: #A9C0D3;
    font-size: 10px;
    letter-spacing: 2px;
}

/* HERO */

.hero {
    background: linear-gradient(120deg, #102A43, #1D4567);
    border-radius: 23px;
    padding: 42px;
    margin-bottom: 30px;
    box-shadow: 0 12px 30px rgba(16, 42, 67, 0.12);
}

.hero-tag {
    display: inline-block;
    background: rgba(79, 209, 197, 0.15);
    color: #7DE8DF;
    border: 1px solid rgba(79, 209, 197, 0.35);
    border-radius: 30px;
    padding: 8px 15px;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 1px;
}

.hero h1 {
    color: #FFFFFF !important;
    font-size: 39px;
    font-weight: 800;
    line-height: 1.2;
    margin: 20px 0 12px 0;
}

.hero p {
    color: #D9EAF7 !important;
    font-size: 15px;
    line-height: 1.7;
}

/* HEADINGS */

.section-heading {
    color: #102A43;
    font-size: 23px;
    font-weight: 800;
    margin-top: 32px;
    margin-bottom: 17px;
}

.section-subtitle {
    color: #627D98;
    font-size: 13px;
    margin-bottom: 20px;
}

/* FEATURE CARDS */

.info-card {
    background: #FFFFFF;
    border: 1px solid #E5EAF0;
    border-radius: 16px;
    padding: 20px;
    min-height: 115px;
    box-shadow: 0 5px 18px rgba(16, 42, 67, 0.04);
}

.info-card h3 {
    color: #102A43;
    font-size: 19px;
    margin-bottom: 7px;
}

.info-card p {
    color: #627D98;
    font-size: 12px;
}

/* DESTINATION CARDS */

.destination-card {
    background: #FFFFFF;
    border: 1px solid #E5EAF0;
    border-radius: 17px;
    padding: 21px;
    min-height: 175px;
    box-shadow: 0 5px 18px rgba(16, 42, 67, 0.05);
}

.destination-icon {
    font-size: 38px;
    margin-bottom: 15px;
}

.destination-card h3 {
    color: #102A43;
    font-size: 19px;
    font-weight: 750;
}

.destination-card p {
    color: #627D98;
    font-size: 12px;
}

/* BUTTONS */

.stButton > button {
    background: #FFFFFF;
    color: #102A43;
    border: 1px solid #D9E2EC;
    border-radius: 11px;
    min-height: 44px;
    font-weight: 600;
    transition: 0.2s;
}

.stButton > button:hover {
    background: #E6FFFA;
    color: #116466;
    border-color: #38B2AC;
}

/* CHAT */

[data-testid="stChatMessage"] {
    background: #FFFFFF;
    border: 1px solid #E5EAF0;
    border-radius: 16px;
    padding: 16px;
    margin-bottom: 13px;
}

[data-testid="stChatInput"] {
    border-radius: 15px;
}

/* FOOTER */

.footer {
    text-align: center;
    padding: 25px 10px;
    color: #829AB1;
    font-size: 12px;
}

/* MOBILE */

@media (max-width: 768px) {
    .block-container {
        padding: 1rem;
    }

    .hero {
        padding: 25px;
    }

    .hero h1 {
        font-size: 29px;
    }
}
</style>
""")


# =====================================================
# SESSION STATE
# =====================================================

if "messages" not in st.session_state:
    st.session_state.messages = []

if "conversations" not in st.session_state:
    st.session_state.conversations = []

if "pending_query" not in st.session_state:
    st.session_state.pending_query = None


# =====================================================
# HELPER FUNCTIONS
# =====================================================

def new_chat():
    if st.session_state.messages:
        st.session_state.conversations.append(
            st.session_state.messages.copy()
        )

    st.session_state.messages = []
    st.session_state.pending_query = None


def show_sources(sources):

    if not sources:
        return

    # Group chunks by document and city
    grouped_sources = {}

    for source in sources:

        filename = source.get("source", "Unknown")
        city = source.get("city") or "Not specified"

        key = (filename, city)

        if key not in grouped_sources:
            grouped_sources[key] = []

        chunk_id = source.get("chunk_id")

        if chunk_id and chunk_id not in grouped_sources[key]:
            grouped_sources[key].append(chunk_id)

    # Display grouped sources
    with st.expander("📚 View Knowledge Sources"):

        for index, ((filename, city), chunks) in enumerate(
            grouped_sources.items(), 1
        ):

            st.markdown(f"**Source {index}: {filename}**")

            st.caption(f"City: {city}")

            st.caption(
                f"Retrieved Chunks: {len(chunks)}"
            )

            if chunks:
                st.caption(
                    "Chunk IDs: " + ", ".join(chunks)
                )

            st.divider()

def send_message(query):

    query = query.strip()

    if not query:
        return

    st.session_state.messages.append({
        "role": "user",
        "content": query
    })

    with st.chat_message("assistant", avatar="✈️"):

        with st.spinner("TravelMate is planning your journey..."):

            try:
                response = requests.post(
                    API_URL,
                    json={"query": query},
                    timeout=90
                )

                response.raise_for_status()

                data = response.json()

                # Get AI-generated answer
                answer = data.get(
                    "answer",
                    "Sorry, I couldn't generate an answer."
                )

                sources = data.get("sources", [])

                # Validate answer
                if not isinstance(answer, str) or not answer.strip():
                    answer = "Sorry, I couldn't generate an answer."

                # Validate sources
                if not isinstance(sources, list):
                    sources = []

                st.markdown(answer)

                show_sources(sources)

                st.session_state.messages.append({
                    "role": "assistant",
                    "content": answer,
                    "sources": sources
                })

            except requests.exceptions.ConnectionError:

                st.error(
                    "Unable to connect to TravelMate server. "
                    "Please start the backend."
                )

            except requests.exceptions.Timeout:

                st.error(
                    "The request took too long. Please try again."
                )

            except requests.exceptions.HTTPError as error:

                st.error(f"TravelMate API Error: {error}")

            except Exception as error:

                st.error(f"Something went wrong: {error}")


# =====================================================
# SIDEBAR
# =====================================================

with st.sidebar:

    render_html("""
    <div class="logo">✈ Travel<span>Mate</span></div>

    <div class="logo-caption">
        YOUR INTELLIGENT TRAVEL COMPANION
    </div>
    """)

    st.divider()

    if st.button(
        "＋  New Conversation",
        use_container_width=True
    ):
        new_chat()
        st.rerun()

    render_html("""
    <p style="color:#7DE8DF;font-size:11px;
    font-weight:800;letter-spacing:2px;">DISCOVER</p>
    """)

    if st.button(
        "🌍  Explore Destinations",
        use_container_width=True
    ):
        st.session_state.pending_query = None
        st.rerun()

    if st.button(
        "💬  AI Travel Assistant",
        use_container_width=True
    ):
        st.session_state.pending_query = None
        st.rerun()

    render_html("""
    <p style="color:#7DE8DF;font-size:11px;
    font-weight:800;letter-spacing:2px;margin-top:25px;">
    YOUR WORKSPACE
    </p>
    """)

    st.caption("RECENT CONVERSATIONS")

    if st.session_state.conversations:

        for index, conversation in enumerate(
            reversed(st.session_state.conversations[-5:])
        ):

            if conversation:

                title = conversation[0]["content"][:24]

                if st.button(
                    f"💭 {title}",
                    key=f"history_{index}",
                    use_container_width=True
                ):
                    st.session_state.messages = conversation.copy()
                    st.rerun()

    else:
        st.caption("Your conversations will appear here.")

    st.divider()

    render_html("""
    <div style="
        background:#1D4567;
        border:1px solid #345B78;
        padding:18px;
        border-radius:14px;
    ">
        <p style="color:#7DE8DF;font-weight:800;">
            ✦ TRAVEL SMARTER
        </p>

        <p style="color:#EAF2F8;font-size:12px;line-height:1.6;">
            Discover destinations, plan itineraries
            and explore the world with AI.
        </p>
    </div>
    """)

    render_html("""
    <p style="color:#829AB1;font-size:10px;
    margin-top:30px;text-align:center;">
        TRAVELMATE • AI TRAVEL PLANNER
    </p>
    """)


# =====================================================
# MAIN HERO
# =====================================================

render_html("""
<div class="hero">

    <div class="hero-tag">
        ✦ YOUR AI-POWERED TRAVEL COMPANION
    </div>

    <h1>
        Where would you like<br>
        to go next?
    </h1>

    <p>
        Discover amazing destinations, create memorable journeys
        <br>
        and plan your next adventure with TravelMate.
    </p>

</div>
""")


# =====================================================
# FEATURE CARDS
# =====================================================

render_html("""
<div class="section-heading">Your Travel Experience</div>
""")

col1, col2, col3 = st.columns(3)

with col1:

    render_html("""
    <div class="info-card">
        <h3>🌍 Explore</h3>
        <p>Discover exciting destinations around you.</p>
    </div>
    """)

with col2:

    render_html("""
    <div class="info-card">
        <h3>🧭 Discover</h3>
        <p>Find attractions, culture and local experiences.</p>
    </div>
    """)

with col3:

    render_html("""
    <div class="info-card">
        <h3>✈️ Plan</h3>
        <p>Get travel information for your next adventure.</p>
    </div>
    """)


# =====================================================
# DESTINATIONS - DELHI AND JAIPUR ONLY
# =====================================================

render_html("""
<div class="section-heading">Explore Our Destinations</div>

<div class="section-subtitle">
    Discover the beauty, culture and heritage of Delhi and Jaipur.
</div>
""")

destinations = [
    {
        "city": "Delhi",
        "description": "Explore historical monuments, culture and food.",
        "image": "https://images.unsplash.com/photo-1587474260584-136574528ed5?w=900",
        "prompt": "Best historical places to visit in Delhi"
    },
    {
        "city": "Jaipur",
        "description": "Discover royal palaces, forts and Rajasthani culture.",
        "image": "https://images.unsplash.com/photo-1599661046827-dacff0c0f09a?w=900",
        "prompt": "Plan a trip to Jaipur"
    }
]

cols = st.columns(2)

for col, destination in zip(cols, destinations):

    with col:

        st.image(
            destination["image"],
            use_container_width=True
        )

        render_html(f"""
        <div class="destination-card">
            <h3>{destination['city']}</h3>
            <p>{destination['description']}</p>
        </div>
        """)

        if st.button(
            f"Explore {destination['city']} →",
            key=f"destination_{destination['city']}",
            use_container_width=True
        ):

            st.session_state.pending_query = destination["prompt"]
            st.rerun()


# =====================================================
# SUGGESTED PROMPTS
# =====================================================

render_html("""
<div class="section-heading">Need Some Inspiration?</div>
""")

prompts = [
    "Best historical places to visit in Delhi",
    "What are the famous attractions in Delhi?",
    "What are the must-visit places in Jaipur?",
    "Tell me about Jaipur's forts and palaces"
]

prompt_cols = st.columns(2)

for index, prompt in enumerate(prompts):

    with prompt_cols[index % 2]:

        if st.button(
            f"✦  {prompt}",
            key=f"prompt_{index}",
            use_container_width=True
        ):

            st.session_state.pending_query = prompt
            st.rerun()


# =====================================================
# CHAT ASSISTANT
# =====================================================

st.divider()

render_html("""
<div class="section-heading">💬 Your Travel Assistant</div>

<div class="section-subtitle">
    Ask questions and let TravelMate help you discover your next journey.
</div>
""")


# Display previous messages

for message in st.session_state.messages:

    avatar = "🧑" if message["role"] == "user" else "✈️"

    with st.chat_message(message["role"], avatar=avatar):

        st.markdown(message["content"])

        if message.get("sources"):
            show_sources(message["sources"])


# Handle selected destination or suggested prompt

if st.session_state.pending_query:

    pending = st.session_state.pending_query

    st.session_state.pending_query = None

    with st.chat_message("user", avatar="🧑"):
        st.markdown(pending)

    send_message(pending)

    st.rerun()


# Chat input

user_query = st.chat_input(
    "Ask anything about your next adventure..."
)

if user_query:

    with st.chat_message("user", avatar="🧑"):
        st.markdown(user_query)

    send_message(user_query)

    st.rerun()


# =====================================================
# FOOTER
# =====================================================

st.divider()

render_html("""
<div class="footer">

    <div style="font-size:22px;">✈️</div>

    <p>Made for explorers, dreamers and travellers.</p>

    <p style="font-size:10px;letter-spacing:1px;">
        TRAVELMATE • AI-POWERED INTELLIGENT TRAVEL PLANNING ASSISTANT
    </p>

</div>
""")