import re
from typing import Any

from backend.services.llm_service import generate_llm_answer

from backend.services.place_service import load_places
from backend.services.rag_service import search_knowledge_base


STOP_WORDS = {
    "a",
    "about",
    "an",
    "and",
    "are",
    "at",
    "can",
    "for",
    "from",
    "good",
    "i",
    "in",
    "is",
    "it",
    "learn",
    "me",
    "of",
    "on",
    "place",
    "places",
    "please",
    "show",
    "some",
    "tell",
    "the",
    "to",
    "visit",
    "want",
    "where",
    "which",
    "with",
    "zanzibar",
}


def extract_keywords(question: str) -> set[str]:
    """
    Extract useful words from the tourist's question.
    """

    words = re.findall(r"[a-zA-Z]+", question.lower())

    return {
        word
        for word in words
        if len(word) > 2 and word not in STOP_WORDS
    }


def search_structured_places(
    question: str,
    limit: int = 3,
) -> list[dict[str, Any]]:
    """
    Rank structured places according to words in the tourist's question.
    """

    keywords = extract_keywords(question)
    places = load_places()

    scored_places: list[dict[str, Any]] = []

    for place in places:
        name = str(place.get("name", "")).lower()
        category = str(place.get("category", "")).lower()
        location = str(place.get("location", "")).lower()
        description = str(place.get("description", "")).lower()
        interests = [
            str(interest).lower()
            for interest in place.get("interests", [])
        ]

        score = 0
        matched_keywords: list[str] = []

        for keyword in keywords:
            keyword_score = 0

            if keyword in name:
                keyword_score += 4

            if keyword in category:
                keyword_score += 3

            if keyword in interests:
                keyword_score += 3

            if keyword in location:
                keyword_score += 2

            if keyword in description:
                keyword_score += 1

            if keyword_score > 0:
                score += keyword_score
                matched_keywords.append(keyword)

        if score > 0:
            result = place.copy()
            result["search_score"] = score
            result["matched_keywords"] = sorted(set(matched_keywords))
            scored_places.append(result)

    scored_places.sort(
        key=lambda place: place["search_score"],
        reverse=True,
    )

    return scored_places[:limit]


def detect_language(question: str) -> str:
    """
    Perform simple English or Swahili language detection.
    """

    swahili_words = {
        "bei",
        "chakula",
        "fukwe",
        "fukwe",
        "gharama",
        "historia",
        "karibu",
        "mahali",
        "nataka",
        "nina",
        "nipendekezee",
        "sehemu",
        "tembelea",
        "utamaduni",
        "ya",
        "yako",
    }

    question_words = set(
        re.findall(r"[a-zA-Z]+", question.lower())
    )

    if question_words.intersection(swahili_words):
        return "swahili"

    return "english"


def build_english_answer(
    places: list[dict[str, Any]],
    knowledge_matches: list[dict[str, Any]],
) -> str:
    """
    Create an English answer using retrieved information only.
    """

    answer_parts: list[str] = []

    if knowledge_matches:
        best_document = knowledge_matches[0]

        content = str(best_document.get("content", "")).strip()

        paragraphs = [
            paragraph.strip()
            for paragraph in content.split("\n\n")
            if paragraph.strip()
            and not paragraph.lower().startswith("title:")
            and not paragraph.lower().startswith("source:")
        ]

        if paragraphs:
            answer_parts.append(paragraphs[0])

    if places:
        place_lines = []

        for place in places:
            name = place.get("name", "Unknown place")
            description = place.get(
                "description",
                "No description is currently available.",
            )
            cost = place.get("estimated_cost_tzs")

            if cost is None:
                price_text = (
                    "The exact price is not available in the "
                    "current knowledge base."
                )
            elif cost == 0:
                price_text = (
                    "No entrance cost is currently recorded, "
                    "but other expenses may apply."
                )
            else:
                price_text = f"Recorded estimated cost: TZS {cost:,}."

            place_lines.append(
                f"{name}: {description} {price_text}"
            )

        answer_parts.append(
            "Relevant places:\n- " + "\n- ".join(place_lines)
        )

    if not answer_parts:
        return (
            "I could not find enough verified information in the "
            "current Zanzibar knowledge base. Please try asking about "
            "beaches, history, food, culture, wildlife or Stone Town."
        )

    return "\n\n".join(answer_parts)


def build_swahili_answer(
    places: list[dict[str, Any]],
    knowledge_matches: list[dict[str, Any]],
) -> str:
    """
    Create a basic Swahili answer using retrieved information.
    """

    answer_parts: list[str] = []

    if knowledge_matches:
        best_document = knowledge_matches[0]
        title = best_document.get("title", "Taarifa ya Zanzibar")

        answer_parts.append(
            f"Nimepata taarifa inayohusiana kutoka: {title}."
        )

    if places:
        place_lines = []

        for place in places:
            name = place.get("name", "Sehemu isiyojulikana")
            description = place.get(
                "description",
                "Maelezo hayajapatikana.",
            )
            cost = place.get("estimated_cost_tzs")

            if cost is None:
                price_text = (
                    "Bei kamili haijapatikana kwenye taarifa "
                    "tulizonazo kwa sasa."
                )
            elif cost == 0:
                price_text = (
                    "Hakuna gharama ya kuingia iliyorekodiwa, "
                    "lakini gharama nyingine zinaweza kuwepo."
                )
            else:
                price_text = (
                    f"Makadirio ya gharama yaliyorekodiwa ni "
                    f"TZS {cost:,}."
                )

            place_lines.append(
                f"{name}: {description} {price_text}"
            )

        answer_parts.append(
            "Sehemu zinazohusiana:\n- " + "\n- ".join(place_lines)
        )

    if not answer_parts:
        return (
            "Sijapata taarifa za kutosha zilizothibitishwa kwenye "
            "hifadhidata yetu. Jaribu kuuliza kuhusu fukwe, historia, "
            "chakula, utamaduni, wanyama au Stone Town."
        )

    return "\n\n".join(answer_parts)


def create_chat_response(
    question: str,
) -> dict[str, Any]:
    """
    Search both data sources and generate a grounded chatbot response.
    """

    language = detect_language(question)

    knowledge_matches = search_knowledge_base(
        query=question,
        limit=2,
    )

    places = search_structured_places(
        question=question,
        limit=3,
    )

    llm_answer = generate_llm_answer(
        question=question,
        language=language,
        places=places,
        knowledge_matches=knowledge_matches,
    )

    if llm_answer:
        answer = llm_answer
        answer_method = "llm_rag"
    elif language == "swahili":
        answer = build_swahili_answer(
            places=places,
            knowledge_matches=knowledge_matches,
        )
        answer_method = "local_fallback"
    else:
        answer = build_english_answer(
            places=places,
            knowledge_matches=knowledge_matches,
        )
        answer_method = "local_fallback"

    sources: list[dict[str, Any]] = []

    for match in knowledge_matches:
        sources.append(
            {
                "title": match.get("title"),
                "type": "chromadb",
                "filename": match.get("filename"),
                "source": match.get("source"),
                "distance": match.get("distance"),
            }
        )

    for place in places:
        sources.append(
            {
                "title": place.get("name"),
                "type": "structured_place_data",
                "source": place.get("source"),
            }
        )

    return {
        "question": question,
        "language": language,
        "answer_method": answer_method,
        "answer": answer,
        "sources": sources,
        "retrieval": {
            "knowledge_documents_found": len(knowledge_matches),
            "structured_places_found": len(places),
        },
    }