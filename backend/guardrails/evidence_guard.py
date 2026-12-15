
import re


CITATION_PATTERN = re.compile(r"\[([A-Za-z0-9_-]+)\]")


def validate_citations(
    output: str,
    valid_source_ids: list[str],
    require_citations: bool = True,
) -> dict:
    cited = CITATION_PATTERN.findall(output)
    valid = set(valid_source_ids)

    invalid_ids = sorted(set(cited) - valid)
    missing = require_citations and len(cited) == 0

    return {
        "allowed": not invalid_ids and not missing,
        "cited_source_ids": sorted(set(cited)),
        "invalid_source_ids": invalid_ids,
        "missing_citations": missing,
    }
