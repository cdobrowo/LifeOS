from typing import Dict, Type


class ImporterRegistry:
    """
    Registry for institution-specific importers.
    """

    def __init__(self):
        self._importers: Dict[str, Type] = {}

    def register(
        self,
        institution: str,
        importer_class: Type,
    ):
        self._importers[
            institution.lower()
        ] = importer_class

    def get(
        self,
        institution: str,
    ):
        return self._importers.get(
            institution.lower()
        )

    def institutions(self):
        return sorted(
            self._importers.keys()
        )