class CapitalOneImporter:

    institution = "capital_one"

    def inspect(self, file_path):
        raise NotImplementedError(
            "Capital One importer requires the actual "
            "Capital One export format."
        )