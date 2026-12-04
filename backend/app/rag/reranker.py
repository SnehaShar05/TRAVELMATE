
import re


# ==========================================
# QUERY INTENT DETECTION
# ==========================================

INTENT_PATTERNS = {
    "attraction_search": [
        r"\b(attraction|attractions)\b",
        r"\b(monument|monuments)\b",
        r"\b(historical place|historical places)\b",
        r"\b(historic place|historic places)\b",
        r"\b(places to visit|place to visit)\b",
        r"\b(sightseeing|tourist spots|tourist places)\b",
        r"\b(things to see|must see)\b",
    ],

    "culture_search": [
        r"\b(cultural experience|cultural experiences)\b",
        r"\b(culture|traditions)\b",
        r"\b(local experience|local experiences)\b",
        r"\b(local food|street food|food walk|food walks)\b",
        r"\b(festivals|local lifestyle)\b",
    ],

    "transport_search": [
        r"\b(transport|transportation)\b",
        r"\b(road conditions|traffic|parking)\b",
        r"\b(metro|bus|taxi|taxis|cab|cabs)\b",
        r"\b(getting around|how to travel|commute)\b",
    ],

    "safety_search": [
        r"\b(safety|safe|security|precautions|scams)\b",
        r"\b(travel tips|safety tips)\b",
    ],

    "weather_search": [
        r"\b(weather|climate|temperature|rainfall)\b",
        r"\b(best season|best time of year)\b",
    ],
}


def detect_query_intent(query: str) -> str:
    """
    Detect the main intent of a travel query.
    """

    query = query.lower()

    for intent, patterns in INTENT_PATTERNS.items():
        for pattern in patterns:
            if re.search(pattern, query):
                return intent

    return "general_search"


# ==========================================
# TEXT AND METADATA HELPERS
# ==========================================

def get_chunk_text(result: dict) -> str:
    return str(result.get("text", "")).lower()


def get_document_type(result: dict) -> str:
    """
    Read document_type from top-level metadata
    or nested metadata.
    """

    metadata = result.get("metadata", {})

    return str(
        result.get("document_type")
        or metadata.get("document_type")
        or ""
    ).lower()


def contains_any(text: str, keywords: list[str]) -> bool:
    return any(keyword in text for keyword in keywords)


# ==========================================
# RELEVANCE ADJUSTMENT
# ==========================================

def calculate_relevance_multiplier(
    intent: str,
    result: dict
) -> float:
    """
    Calculate a multiplier based on query intent
    and retrieved chunk content.

    The original RRF score is preserved.
    """

    text = get_chunk_text(result)
    document_type = get_document_type(result)

    multiplier = 1.0
    
    # --------------------------------------
    # ATTRACTION SEARCH
    # --------------------------------------

    if intent == "attraction_search":

        has_attraction_record = (
            "attraction:" in text
            or (
                "place id:" in text
                and "category:" in text
            )
        )

        # Actual attraction information gets priority.
        if document_type == "travel_directory":
            multiplier *= 1.20
        else:
            # Reduce generic city overview information.
            multiplier *= 0.80

        # Strong preference for actual attraction records.
        if has_attraction_record:
            multiplier *= 1.50

        # Additional preference for historical attractions.
        if contains_any(text, [
            "historical monument",
            "historic monument",
            "heritage site",
            "unesco world heritage",
            "historic stepwell",
            "fort-palace",
        ]):
            multiplier *= 1.20

        # Penalise unrelated travel logistics.
        if contains_any(text, [
            "road conditions:",
            "transport option:",
            "taxi service:",
            "bus service:",
            "metro service:",
            "parking:",
            "general safety information:",
        ]):
            multiplier *= 0.55


    # --------------------------------------
    # CULTURE SEARCH
    # --------------------------------------

    elif intent == "culture_search":

        if contains_any(text, [
            "cultural experiences:",
            "culture and traditions:",
            "local experiences:",
            "local food",
            "street food",
            "food experience",
            "festivals",
            "traditional",
            "handicrafts",
        ]):
            multiplier *= 1.40

        if contains_any(text, [
            "road conditions:",
            "transport option:",
            "parking:",
            "entry fee:",
        ]):
            multiplier *= 0.75

    # --------------------------------------
    # TRANSPORT SEARCH
    # --------------------------------------

    elif intent == "transport_search":

        if contains_any(text, [
            "road conditions:",
            "transport option:",
            "metro",
            "bus service",
            "taxi",
            "parking:",
            "transportation",
        ]):
            multiplier *= 1.40

        if "attraction:" in text:
            multiplier *= 0.75

    # --------------------------------------
    # SAFETY SEARCH
    # --------------------------------------

    elif intent == "safety_search":

        if contains_any(text, [
            "general safety information:",
            "safety tips",
            "important considerations:",
            "weather-related precautions:",
            "emergency",
            "scams",
        ]):
            multiplier *= 1.40

    # --------------------------------------
    # WEATHER SEARCH
    # --------------------------------------

    elif intent == "weather_search":

        if contains_any(text, [
            "weather",
            "climate",
            "temperature",
            "rainfall",
            "best time to visit:",
            "weather-related precautions:",
        ]):
            multiplier *= 1.40

    return multiplier


# ==========================================
# RERANKING
# ==========================================

def rerank_results(
    query: str,
    results: list[dict]
) -> list[dict]:
    """
    Rerank hybrid search results using query intent.

    The original RRF score is not overwritten.
    """

    if not results:
        return []

    intent = detect_query_intent(query)

    reranked_results = []

    for result in results:

        updated_result = result.copy()

        original_score = float(
            result.get("rrf_score", result.get("score", 0.0))
        )

        multiplier = calculate_relevance_multiplier(
            intent,
            result
        )

        updated_result["rerank_multiplier"] = multiplier
        updated_result["rerank_score"] = (
            original_score * multiplier
        )
        updated_result["query_intent"] = intent

        reranked_results.append(updated_result)

    reranked_results.sort(
        key=lambda item: item["rerank_score"],
        reverse=True
    )

    return reranked_results
