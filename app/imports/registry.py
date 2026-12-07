from typing import Dict, Type

from imports.importers.advia import AdviaImporter
from imports.importers.capital_one import CapitalOneImporter
from imports.importers.generic import GenericCsvImporter


class ImporterRegistry:
    """
    Registry for institution-specific importers.

    Importers are tried in registration order, so specific formats are
    registered before the generic fallback.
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

    def detect(self, headers):
        """Return the importer class whose format matches these CSV headers."""

        for importer_class in self._importers.values():
            if importer_class.matches(headers):
                return importer_class

        return None


def default_registry() -> ImporterRegistry:
    registry = ImporterRegistry()
    registry.register("capital_one", CapitalOneImporter)
    registry.register("advia", AdviaImporter)
    registry.register("other", GenericCsvImporter)
    return registry


# Institutions with a working importer (the generic one aside).
SUPPORTED_INSTITUTIONS = ("capital_one", "advia")
