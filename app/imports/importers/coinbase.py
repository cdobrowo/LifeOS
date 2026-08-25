class CoinbaseImporter:

    institution = "coinbase"

    def inspect(self, file_path):
        raise NotImplementedError(
            "Coinbase importer requires the actual "
            "Coinbase export format."
        )