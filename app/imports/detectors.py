from pathlib import Path


SUPPORTED_INSTITUTIONS = (
    "capital_one",
    "advia",
    "webull",
    "vanguard",
    "transamerica",
    "coinbase",
)


def detect_institution(
    file_path: Path,
) -> str:
    """
    Determine the likely financial institution from
    the filename.

    This is intentionally conservative.

    We will add content-based detection after we have
    the actual export files.
    """

    filename = file_path.name.lower()

    if "capital" in filename:
        return "capital_one"

    if "advia" in filename:
        return "advia"

    if "webull" in filename:
        return "webull"

    if "vanguard" in filename:
        return "vanguard"

    if "transamerica" in filename:
        return "transamerica"

    if "coinbase" in filename:
        return "coinbase"

    raise ValueError(
        f"Unable to determine institution "
        f"from filename: {file_path.name}"
    )