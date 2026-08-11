"""Grounded assistant business logic."""
from sqlalchemy.orm import Session

from app.ai.provider import AIRequest, get_ai_provider
from app.repositories.attraction_repository import AttractionRepository

SYSTEM_INSTRUCTION = """You are JAHAZI, a Zanzibar tourism assistant.
Use only the verified attraction context supplied by the backend.
Do not invent prices, opening hours, availability, travel times, or sources.
If the supplied context does not answer the question, say the information is not available.
Keep the answer practical and concise."""


def _attraction_context(item) -> dict:
    return {
        "id": str(item.id),
        "name": item.name,
        "category": item.category,
        "area": item.area,
        "description": item.description or item.short_description,
        "price_band": item.price_band,
        "opening_info": item.opening_info,
        "source_name": item.source_name,
        "source_url": item.source_url,
    }


async def answer_question(db: Session, question: str, limit: int = 5) -> dict:
    repository = AttractionRepository(db)
    items, _ = repository.list_active(
        page=1,
        page_size=limit,
        search=question,
    )
    if not items:
        items, _ = repository.list_active(page=1, page_size=limit)

    context = [_attraction_context(item) for item in items]
    provider = get_ai_provider()
    response = await provider.generate(
        AIRequest(
            prompt=question,
            system_instruction=SYSTEM_INSTRUCTION,
            context=context,
        )
    )
    return {
        "answer": response.content,
        "provider": response.provider,
        "model": response.model,
        "success": response.success,
        "sources": [
            {
                "id": item["id"],
                "name": item["name"],
                "source_name": item["source_name"],
                "source_url": item["source_url"],
            }
            for item in context
        ],
        "error_code": response.error_code,
    }
