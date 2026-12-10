"""Catálogo operacional publicado pelo backend."""

from typing import TypeAlias


DTO_Catalog: TypeAlias = dict[str, dict[str, str | int | float]]
