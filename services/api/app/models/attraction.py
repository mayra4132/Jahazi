"""Compatibility import for the canonical Attraction model.

The project defines domain models in :mod:`app.models`. Keeping this module as a
re-export avoids a second SQLAlchemy mapping for the same ``attractions`` table.
"""

from app.models import Attraction

__all__ = ["Attraction"]
