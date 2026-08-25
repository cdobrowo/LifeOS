class AdviaImporter:

    institution = "advia"

    def inspect(self, file_path):
        raise NotImplementedError(
            "Advia importer requires the actual "
            "Advia export format."
        )