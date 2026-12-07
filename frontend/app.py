
import streamlit as st
import requests
import uuid

API_URL = "http://127.0.0.1:8000/api/query"

st.set_page_config(
    page_title="TravelMate | AI Travel Companion",
    page_icon="✈️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ================= CSS =================

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&display=swap');

.stApp {
    background: linear-gradient(135deg, #F7F8FC 0%, #EEF4FA 100%);
    color: #23344D;
    font-family: 'DM Sans', sans-serif;
}

#MainMenu, footer, header {
    visibility: hidden;
}

.block-container {
    max-width: 1400px;
    padding: 2rem 3rem 3rem;
}

/* SIDEBAR */

[data-testid="stSidebar"],
[data-testid="stSidebar"] > div {
    background: linear-gradient(180deg, #142D4E 0%, #1B4161 100%) !important;
}

[data-testid="stSidebar"] p,
[data-testid="stSidebar"] span,
[data-testid="stSidebar"] label {
    color: #E8F1FA;
}

[data-testid="stSidebar"] .stButton > button {
    background: rgba(255,255,255,0.08) !important;
    color: #F3F7FC !important;
    border: 1px solid rgba(255,255,255,0.10) !important;
    border-radius: 12px !important;
    min-height: 45px;
    font-weight: 600;
    transition: all 0.2s ease;
}

[data-testid="stSidebar"] .stButton > button:hover {
    background: #287D85 !important;
    border-color: #69D7CB !important;
    transform: translateX(3px);
}

.logo {
    font-size: 30px;
    font-weight: 800;
    color: white;
    padding: 10px 0;
    letter-spacing: -1px;
}

.logo span {
    color: #68DDD0;
}

.sidebar-label {
    color: #9DB8CF !important;
    font-size: 11px;
    font-weight: 800;
    letter-spacing: 1.5px;
    margin-top: 18px;
}

/* HERO */

.hero {
    background: linear-gradient(120deg, #142D4E 0%, #245879 65%, #287D85 100%);
    border-radius: 25px;
    padding: 48px;
    margin-bottom: 32px;
    box-shadow: 0 14px 35px rgba(25, 62, 91, 0.16);
    position: relative;
    overflow: hidden;
}

.hero-tag {
    color: #80E5D8;
    font-size: 12px;
    font-weight: 800;
    letter-spacing: 2px;
    margin-bottom: 15px;
}

.hero h1 {
    color: white !important;
    font-size: 42px;
    font-weight: 800;
    line-height: 1.2;
}

.hero p {
    color: #E0EDF7 !important;
    font-size: 15px;
    margin-top: 12px;
}

/* HEADINGS */

.section-heading {
    color: #193653;
    font-size: 25px;
    font-weight: 800;
    margin: 34px 0 18px;
    letter-spacing: -0.5px;
}

.section-subtitle {
    color: #71849A;
    font-size: 14px;
    margin-bottom: 20px;
}

/* CARDS */

.info-card, .destination-card {
    background: rgba(255,255,255,0.92);
    border: 1px solid #E2EAF2;
    border-radius: 19px;
    padding: 23px;
    margin-bottom: 15px;
    box-shadow: 0 5px 18px rgba(31, 65, 97, 0.045);
    transition: all 0.25s ease;
}

.info-card:hover, .destination-card:hover {
    transform: translateY(-4px);
    box-shadow: 0 12px 25px rgba(31, 65, 97, 0.10);
    border-color: #A7DDD7;
}

.info-card {
    min-height: 125px;
}

.destination-card {
    min-height: 110px;
}

.info-card h3, .destination-card h3 {
    color: #193653;
    font-size: 19px;
    font-weight: 800;
}

.info-card p, .destination-card p {
    color: #71849A;
    font-size: 13px;
}

/* BUTTONS */

.stButton > button {
    background: white;
    color: #244766;
    border: 1px solid #D9E5EF;
    border-radius: 12px;
    min-height: 45px;
    font-weight: 700;
    transition: all 0.2s ease;
}

.stButton > button:hover {
    background: #E5F8F5;
    color: #167477;
    border-color: #58C7BB;
}

/* CHAT */

[data-testid="stChatMessage"] {
    background: rgba(255,255,255,0.94);
    border: 1px solid #E1EAF1;
    border-radius: 18px;
    padding: 18px;
    margin-bottom: 14px;
    box-shadow: 0 4px 15px rgba(31,65,97,0.04);
}

[data-testid="stChatInput"] {
    border-radius: 16px;
}

/* IMAGES */

[data-testid="stImage"] img {
    border-radius: 18px;
}

/* FOOTER */

.footer {
    text-align: center;
    padding: 28px;
    color: #8194A8;
    font-size: 12px;
}

hr {
    border-color: #DCE6EF;
}

</style>
""", unsafe_allow_html=True)


# ================= SESSION STATE =================

if "current_page" not in st.session_state:
    st.session_state.current_page = "Home"

if "messages" not in st.session_state:
    st.session_state.messages = []

if "conversations" not in st.session_state:
    st.session_state.conversations = []

if "pending_query" not in st.session_state:
    st.session_state.pending_query = None

if "active_conversation_id" not in st.session_state:
    st.session_state.active_conversation_id = None


# ================= CONVERSATION MANAGEMENT =================

def save_current_conversation():

    if not st.session_state.messages:
        return

    conversation_id = st.session_state.active_conversation_id

    if conversation_id is None:

        conversation_id = str(uuid.uuid4())

        first_question = next(
            (
                message["content"]
                for message in st.session_state.messages
                if message["role"] == "user"
            ),
            "New Conversation"
        )

        st.session_state.conversations.append({
            "id": conversation_id,
            "title": first_question[:35],
            "messages": st.session_state.messages.copy()
        })

        st.session_state.active_conversation_id = conversation_id

    else:

        for conversation in st.session_state.conversations:

            if conversation["id"] == conversation_id:

                conversation["messages"] = (
                    st.session_state.messages.copy()
                )

                break


def load_conversation(conversation_id):

    for conversation in st.session_state.conversations:

        if conversation["id"] == conversation_id:

            st.session_state.messages = (
                conversation["messages"].copy()
            )

            st.session_state.active_conversation_id = conversation_id
            st.session_state.current_page = "Assistant"

            st.rerun()


# ================= NAVIGATION =================

def navigate(page):

    st.session_state.current_page = page
    st.rerun()


def new_chat():

    st.session_state.messages = []
    st.session_state.pending_query = None
    st.session_state.active_conversation_id = None
    st.session_state.current_page = "Assistant"

    st.rerun()


# ================= SOURCES =================

def show_sources(sources):

    if not sources:
        return

    grouped = {}

    for item in sources:

        key = (
            item.get("source", "Unknown"),
            item.get("city", "Unknown")
        )

        grouped.setdefault(key, [])

    with st.expander("📚 View Knowledge Sources"):

        for index, ((filename, city), _) in enumerate(
            grouped.items(), 1
        ):

            st.markdown(f"**Source {index}: {filename}**")
            st.caption(f"📍 City: {city}")
            st.divider()


# ================= CHAT FUNCTION =================

def send_message(query):

    query = query.strip()

    if not query:
        return

    st.session_state.messages.append({
        "role": "user",
        "content": query
    })

    history = [
        {
            "role": message["role"],
            "content": message["content"][:2000],
        }
        for message in st.session_state.messages[:-1]
        if message.get("role") in ("user", "assistant")
        and isinstance(message.get("content"), str)
    ][-8:]

    # Save immediately after first user message
    save_current_conversation()

    with st.chat_message("assistant", avatar="✈️"):

        with st.spinner("TravelMate is planning your journey..."):

            try:

                response = requests.post(
                    API_URL,
                    json={"query": query, "history": history},
                    timeout=180
                )

                response.raise_for_status()

                data = response.json()

                answer = data.get("answer", "")
                sources = data.get("sources", [])

                if not isinstance(answer, str) or not answer.strip():

                    answer = (
                        "Sorry, I couldn't generate an answer. "
                        "Please try again."
                    )

                if not isinstance(sources, list):
                    sources = []

                st.markdown(answer)

                show_sources(sources)

                st.session_state.messages.append({
                    "role": "assistant",
                    "content": answer,
                    "sources": sources
                })

                # Update conversation after AI response
                save_current_conversation()

            except requests.exceptions.ConnectionError:

                error_message = (
                    "Backend is not running. Please start FastAPI."
                )

                st.error(error_message)

            except requests.exceptions.Timeout:

                st.error("Request timed out. Please try again.")

            except requests.exceptions.HTTPError as error:

                st.error(f"API Error: {error}")

            except Exception as error:

                st.error(f"Something went wrong: {error}")


# ================= CHAT PAGE =================

def render_chat():

    st.markdown(
        '<div class="section-heading">💬 Your Travel Assistant</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="section-subtitle">Ask TravelMate anything about destinations, attractions, food and travel plans.</div>',
        unsafe_allow_html=True
    )
    
    if not st.session_state.messages:

        st.markdown("### ✨ Try asking me...")

        suggestions = [
            "🏛️ Tell me about Delhi.",
            "🌤️ What is the best time to visit Delhi?",
            "🏰 Tell me about Jaipur.",
            "🌸 What is the best time to visit Jaipur?"
        ]

        col1, col2 = st.columns(2)

        for index, question in enumerate(suggestions):

            with col1 if index % 2 == 0 else col2:

                if st.button(
                    question,
                    key=f"suggestion_{index}",
                    use_container_width=True
                ):

                    st.session_state.pending_query = question
                    st.rerun()


    for message in st.session_state.messages:

        avatar = "🧑" if message["role"] == "user" else "✈️"

        with st.chat_message(message["role"], avatar=avatar):

            st.markdown(message["content"])

            if message.get("sources"):
                show_sources(message["sources"])

    if st.session_state.pending_query:

        pending = st.session_state.pending_query
        st.session_state.pending_query = None

        send_message(pending)
        st.rerun()

    query = st.chat_input(
        "Ask anything about your next adventure..."
    )

    if query:

        send_message(query)
        st.rerun()


# ================= SIDEBAR =================

with st.sidebar:

    st.markdown(
        '<div class="logo">✈ Travel<span>Mate</span></div>',
        unsafe_allow_html=True
    )

    st.caption("YOUR AI TRAVEL COMPANION")

    st.divider()

    if st.button("🏠  Home", use_container_width=True):
        navigate("Home")

    if st.button("🌍  Explore Destinations", use_container_width=True):
        navigate("Explore")

    if st.button("💬  AI Travel Assistant", use_container_width=True):
        navigate("Assistant")

    st.divider()

    if st.button("＋  New Conversation", use_container_width=True):
        new_chat()

    st.markdown(
        '<div class="sidebar-label">RECENT CONVERSATIONS</div>',
        unsafe_allow_html=True
    )

    recent_conversations = list(
        reversed(st.session_state.conversations[-8:])
    )

    if not recent_conversations:

        st.caption("Your conversations will appear here.")

    else:

        for conversation in recent_conversations:

            title = conversation["title"]

            if st.button(
                f"💭  {title}",
                key=f"history_{conversation['id']}",
                use_container_width=True
            ):

                load_conversation(conversation["id"])


# ================= HOME PAGE =================

if st.session_state.current_page == "Home":

    st.markdown("""
    <div class="hero">
        <div class="hero-tag">✦ YOUR AI-POWERED TRAVEL COMPANION</div>
        <h1>Where would you like<br>to go next?</h1>
        <p>Discover beautiful destinations, explore new experiences and plan your next adventure with TravelMate.</p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown(
        '<div class="section-heading">Your Travel Experience</div>',
        unsafe_allow_html=True
    )

    c1, c2, c3 = st.columns(3)

    with c1:

        st.markdown("""
        <div class="info-card">
            <h3>🌍 Explore</h3>
            <p>Discover exciting destinations and hidden gems.</p>
        </div>
        """, unsafe_allow_html=True)

    with c2:

        st.markdown("""
        <div class="info-card">
            <h3>🧭 Discover</h3>
            <p>Find attractions, local food and culture.</p>
        </div>
        """, unsafe_allow_html=True)

    with c3:

        st.markdown("""
        <div class="info-card">
            <h3>✈️ Plan</h3>
            <p>Create memorable travel experiences.</p>
        </div>
        """, unsafe_allow_html=True)

    st.markdown(
        '<div class="section-heading">Explore Our Destinations</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="section-subtitle">Discover the charm of two incredible Indian cities.</div>',
        unsafe_allow_html=True
    )

    col1, col2 = st.columns(2)

    with col1:

        st.image(
            "https://images.unsplash.com/photo-1587474260584-136574528ed5?w=900",
            use_container_width=True
        )

        st.markdown("""
        <div class="destination-card">
            <h3>🏛️ Delhi</h3>
            <p>Explore historical monuments, vibrant markets, local food and rich culture.</p>
        </div>
        """, unsafe_allow_html=True)

        if st.button("Explore Delhi →", use_container_width=True):
            navigate("Delhi")

    with col2:

        st.image(
            "https://images.unsplash.com/photo-1599661046827-dacff0c0f09a?w=900",
            use_container_width=True
        )

        st.markdown("""
        <div class="destination-card">
            <h3>🏰 Jaipur</h3>
            <p>Experience royal palaces, magnificent forts and colourful Rajasthani culture.</p>
        </div>
        """, unsafe_allow_html=True)

        if st.button("Explore Jaipur →", use_container_width=True):
            navigate("Jaipur")


# ================= EXPLORE PAGE =================

elif st.session_state.current_page == "Explore":

    st.markdown("""
    <div class="hero">
        <div class="hero-tag">✦ DISCOVER INDIA</div>
        <h1>Explore Destinations</h1>
        <p>Choose your favourite city and discover its attractions.</p>
    </div>
    """, unsafe_allow_html=True)

    col1, col2 = st.columns(2)

    with col1:

        st.image(
            "https://images.unsplash.com/photo-1587474260584-136574528ed5?w=900",
            use_container_width=True
        )

        st.markdown(
            '<div class="destination-card"><h3>🏛️ Delhi</h3><p>History, heritage and amazing street food.</p></div>',
            unsafe_allow_html=True
        )

        if st.button("Discover Delhi →", use_container_width=True):
            navigate("Delhi")

    with col2:

        st.image(
            "https://images.unsplash.com/photo-1599661046827-dacff0c0f09a?w=900",
            use_container_width=True
        )

        st.markdown(
            '<div class="destination-card"><h3>🏰 Jaipur</h3><p>Royal architecture and colourful markets.</p></div>',
            unsafe_allow_html=True
        )

        if st.button("Discover Jaipur →", use_container_width=True):
            navigate("Jaipur")


# ================= CITY PAGES =================

elif st.session_state.current_page in ("Delhi", "Jaipur"):

    city = st.session_state.current_page

    if city == "Delhi":

        image = "https://images.unsplash.com/photo-1587474260584-136574528ed5?w=1200"

        highlights = [
            "Humayun's Tomb",
            "India Gate",
            "Lodhi Gardens",
            "Old Delhi",
            "Lotus Temple",
            "Dilli Haat"
        ]

        prompt = (
            "Suggest the best tourist places and "
            "a one-day itinerary for Delhi."
        )

        description = (
            "Discover the perfect blend of history, "
            "culture, monuments and delicious food."
        )

    else:

        image = "https://images.unsplash.com/photo-1599661046827-dacff0c0f09a?w=1200"

        highlights = [
            "Amber Fort",
            "Hawa Mahal",
            "City Palace",
            "Jantar Mantar",
            "Jaipur Markets",
            "Nahargarh Fort"
        ]

        prompt = (
            "Suggest the best tourist places and "
            "a one-day itinerary for Jaipur."
        )

        description = (
            "Experience royal palaces, beautiful forts "
            "and the colourful culture of Rajasthan."
        )

    st.image(image, use_container_width=True)

    st.markdown(
        f"""
        <div class="hero">
            <div class="hero-tag">✦ DESTINATION SPOTLIGHT</div>
            <h1>{city}</h1>
            <p>{description}</p>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="section-heading">📍 Destination Highlights</div>',
        unsafe_allow_html=True
    )

    col1, col2 = st.columns(2)

    for index, place in enumerate(highlights):

        with col1 if index % 2 == 0 else col2:

            st.markdown(
                f"""
                <div class="info-card">
                    <h3>📍 {place}</h3>
                    <p>Discover more about this destination with TravelMate.</p>
                </div>
                """,
                unsafe_allow_html=True
            )

    st.write("")

    if st.button(
        f"✨ Explore {city} with AI",
        use_container_width=True
    ):

        st.session_state.pending_query = prompt
        navigate("Assistant")

    if st.button("← Back to Destinations", use_container_width=True):
        navigate("Explore")


# ================= AI ASSISTANT =================

elif st.session_state.current_page == "Assistant":

    st.markdown("""
    <div class="hero">
        <div class="hero-tag">✦ YOUR PERSONAL TRAVEL PLANNER</div>
        <h1>AI Travel Assistant</h1>
        <p>Ask questions about Delhi, Jaipur, attractions, food and travel itineraries.</p>
    </div>
    """, unsafe_allow_html=True)

    render_chat()


# ================= FOOTER =================

st.divider()

st.markdown("""
<div class="footer">
    ✈️
    <p>Made for explorers, dreamers and travellers.</p>
    <p>TRAVELMATE • AI-POWERED INTELLIGENT TRAVEL PLANNING ASSISTANT</p>
</div>
""", unsafe_allow_html=True)