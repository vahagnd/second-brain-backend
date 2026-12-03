from collections.abc import Sequence
from typing import Any

SORT_KEY = {
    "id": lambda note: note.id,
    "content": lambda note: note.content,
    "created_at": lambda note: note.created_at,
    "updated_at": lambda note: note.updated_at,
    "search": lambda note: getattr(note, "score", 0),
}


def sort_and_paginate[T: Any](
    items: Sequence[T],
    sort_by: str,
    order_by: str,
    page: int,
    limit: int,
) -> tuple[list[T], int]:
    """Sort a list of notes and return the requested page together with the total count.

    Parameters
    ----------
    items : Sequence[T]
        Full list of notes (ORM notes or response models) to sort and paginate.
    sort_by : str
        Attribute to sort by. Allowed values: id, content, created_at, updated_at, search (relevance score).
    order_by : str
        Sort direction: "asc" or "desc".
    page : int
        1-based page number.
    limit : int
        Number of items per page.

    Returns
    -------
    tuple[list[T], int]
        Paginated list of notes and the total count before pagination.
    """
    key_fn = SORT_KEY.get(sort_by, SORT_KEY["id"])
    reverse = order_by == "desc"
    sorted_items = sorted(items, key=key_fn, reverse=reverse)
    total = len(sorted_items)
    offset = (page - 1) * limit
    return sorted_items[offset : offset + limit], total
