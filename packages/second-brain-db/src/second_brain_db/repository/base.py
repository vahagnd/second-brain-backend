"""Generic repository with the CRUD methods shared by every table."""

from pydantic import BaseModel
from sqlalchemy import Select, select
from sqlalchemy.orm import Session

from second_brain_db.db.models import Base


class BaseRepository[ModelT: Base, CreateSchemaT: BaseModel, UpdateSchemaT: BaseModel]:
    """CRUD for one ORM model.

    Subclasses set ``model`` and add their table-specific queries. The ``**filters`` accepted by the read and
    delete methods are equality conditions on model columns; a filter whose value is ``None`` is skipped, so
    ``get_all(user_id=None)`` returns every row while ``get_all(user_id=5)`` returns only that user's rows.
    """

    model: type[ModelT]

    def __init__(self, session: Session) -> None:
        """Initialize the repository with a SQLAlchemy session."""
        self.session = session

    def _select(self, **filters: object) -> Select[tuple[ModelT]]:
        """Build a ``SELECT`` on the model with the non-``None`` equality filters applied."""
        stmt = select(self.model)
        for column, value in filters.items():
            if value is not None:
                stmt = stmt.where(getattr(self.model, column) == value)
        return stmt

    def _save(self, obj: ModelT) -> ModelT:
        """Commit pending changes and return ``obj`` refreshed from the database."""
        self.session.commit()
        self.session.refresh(obj)
        return obj

    def add(self, data: CreateSchemaT) -> ModelT:
        """
        Insert a new row.

        Parameters
        ----------
        data : CreateSchemaT
            Column values for the new row.

        Returns
        -------
        ModelT
            The persisted row, refreshed from the database.
        """
        obj = self.model(**data.model_dump())
        self.session.add(obj)
        return self._save(obj)

    def get_all(self, **filters: object) -> list[ModelT]:
        """
        Get all rows matching the filters, newest first.

        Parameters
        ----------
        **filters : object
            Equality filters on model columns; ``None`` values are ignored.

        Returns
        -------
        list[ModelT]
            Matching rows ordered by ``created_at`` descending.
        """
        stmt = self._select(**filters).order_by(self.model.created_at.desc())
        result = self.session.execute(stmt)
        return list(result.scalars().all())

    def get_one_or_none(self, obj_id: int, **filters: object) -> ModelT | None:
        """
        Get a row by ID.

        Parameters
        ----------
        obj_id : int
            Primary key of the row.
        **filters : object
            Extra equality filters (e.g. an owner); ``None`` values are ignored.

        Returns
        -------
        ModelT | None
            The row, or None if it doesn't exist or doesn't match the filters.
        """
        stmt = self._select(id=obj_id, **filters)
        result = self.session.execute(stmt)
        return result.scalars().first()

    def update(self, obj_id: int, data: UpdateSchemaT, **filters: object) -> ModelT | None:
        """
        Update a row's fields.

        Parameters
        ----------
        obj_id : int
            Primary key of the row.
        data : UpdateSchemaT
            New values; fields left as ``None`` are not changed.
        **filters : object
            Extra equality filters; ``None`` values are ignored.

        Returns
        -------
        ModelT | None
            The updated row, or None if it doesn't exist or doesn't match the filters.
        """
        obj = self.get_one_or_none(obj_id, **filters)
        if obj is None:
            return None
        for field, value in data.model_dump(exclude_none=True).items():
            setattr(obj, field, value)
        return self._save(obj)

    def delete(self, obj_id: int, **filters: object) -> bool:
        """
        Delete a row by ID.

        Parameters
        ----------
        obj_id : int
            Primary key of the row.
        **filters : object
            Extra equality filters; ``None`` values are ignored.

        Returns
        -------
        bool
            True if a row was deleted, False if it doesn't exist or doesn't match the filters.
        """
        obj = self.get_one_or_none(obj_id, **filters)
        if obj is None:
            return False
        self.session.delete(obj)
        self.session.commit()
        return True
