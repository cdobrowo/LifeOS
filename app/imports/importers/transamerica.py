class TransamericaImporter:

    institution = "transamerica"

    def inspect(self, file_path):
        raise NotImplementedError(
            "Transamerica importer requires the actual "
            "Transamerica export format."
        )