class WebullImporter:

    institution = "webull"

    def inspect(self, file_path):
        raise NotImplementedError(
            "Webull importer requires the actual "
            "Webull export format."
        )