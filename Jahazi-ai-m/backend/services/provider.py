import os
from typing import Any

from dotenv import load_dotenv
from google import genai
from google.genai import types


load_dotenv()


def get_gemini_client() -> genai.Client | None:
    """
    Create a Gemini client only when a valid API key is available.
    """

    api_key = os.getenv("GEMINI_API_KEY", "").strip()

    if not api_key or api_key == "YOUR_GEMINI_API_KEY":
        return None

    return genai.Client(api_key=api_key)


def build_context(
    places: list[dict[str, Any]],
    knowledge_matches: list[dict[str, Any]],
) -> str:
    """
    Convert retrieved tourism information into controlled context.
    """

    context_sections: list[str] = []

    if knowledge_matches:
        document_sections: list[str] = []

        for match in knowledge_matches:
            document_sections.append(
                "\n".join(
                    [
                        f"Document title: {match.get('title')}",
                        f"Source: {match.get('source')}",
                        f"Content: {match.get('content')}",
                    ]
                )
            )

        context_sections.append(
            "LONG-FORM TOURISM DOCUMENTS:\n\n"
            + "\n\n---\n\n".join(document_sections)
        )

    if places:
        place_sections: list[str] = []

        for place in places:
            cost = place.get("estimated_cost_tzs")

            if cost is None:
                cost_text = "Unknown. Do not estimate or invent."
            elif cost == 0:
                cost_text = (
                    "No entrance cost is currently recorded. "
                    "Other expenses may still apply."
                )
            else:
                cost_text = f"TZS {cost:,}"

            place_sections.append(
                "\n".join(
                    [
                        f"Name: {place.get('name')}",
                        f"Category: {place.get('category')}",
                        f"Location: {place.get('location')}",
                        f"Description: {place.get('description')}",
                        f"Budget level: {place.get('budget_level')}",
                        f"Estimated cost: {cost_text}",
                        "Interests: "
                        + ", ".join(place.get("interests", [])),
                        f"Source: {place.get('source')}",
                    ]
                )
            )

        context_sections.append(
            "STRUCTURED PLACE RECORDS:\n\n"
            + "\n\n---\n\n".join(place_sections)
        )

    return "\n\n====================\n\n".join(context_sections)


def generate_llm_answer(
    question: str,
    language: str,
    places: list[dict[str, Any]],
    knowledge_matches: list[dict[str, Any]],
) -> str | None:
    """
    Generate a grounded answer using Gemini.

    Returns None when the API key is missing or Gemini fails.
    """

    client = get_gemini_client()

    if client is None:
        return None

    context = build_context(
        places=places,
        knowledge_matches=knowledge_matches,
    )

    if not context:
        return None

    model = os.getenv(
        "GEMINI_MODEL",
        "gemini-3.1-flash-lite-preview",
    ).strip()

    language_instruction = (
        "Respond in clear and natural Swahili."
        if language == "swahili"
        else "Respond in clear and natural English."
    )

    system_instruction = f"""
You are Jahazi, a Zanzibar tourism assistant.

Use only the retrieved Zanzibar information supplied in the prompt.

Rules:
1. Do not invent facts.
2. Do not invent prices, opening hours, travel times, websites or availability.
3. When a fact or price is missing, say that it is not available in the current knowledge base.
4. Recommend only places appearing in the retrieved information.
5. Keep the answer practical, friendly and concise.
6. Do not claim that information is current unless the retrieved context explicitly says so.
7. {language_instruction}
8. Do not create a separate source list because the backend returns sources separately.
""".strip()

    prompt = f"""
TOURIST QUESTION:
{question}

RETRIEVED ZANZIBAR INFORMATION:
{context}

Write the final grounded answer.
""".strip()

    try:
        response = client.models.generate_content(
            model=model,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                temperature=0.2,
            ),
        )

        if not response.text:
            return None

        answer = response.text.strip()

        return answer or None

    except Exception as error:
        print(f"Gemini request failed: {error}")
        return None
