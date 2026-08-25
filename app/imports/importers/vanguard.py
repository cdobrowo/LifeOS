class VanguardImporter:

    institution = "vanguard"

    def inspect(self, file_path):
        raise NotImplementedError(
            "Vanguard importer requires the actual "
            "Vanguard export format."
        )