"""A small, inspectable headline baseline for gold-market relevance."""

import re
import unicodedata
from dataclasses import dataclass
from enum import StrEnum

RULE_VERSION = "g05-headline-v1"


class Relevance(StrEnum):
    """Routing labels are separate from claim verification."""

    DIRECT = "DIRECT"
    INDIRECT = "INDIRECT"
    UNRELATED = "UNRELATED"
    NEEDS_REVIEW = "NEEDS_REVIEW"


@dataclass(frozen=True, slots=True)
class Finding:
    """A deterministic category, reason and optional claimed policy direction."""

    relevance: Relevance
    kind: str
    entity: str | None
    reason: str
    policy_claim: str | None = None


def normalize_headline(title: str) -> str:
    """Fold accents and Turkish dotted/dotless I before matching whole words."""
    characters = unicodedata.normalize("NFKD", title.casefold()).replace("ı", "i")
    plain = "".join(c for c in characters if not unicodedata.combining(c))
    return " ".join(re.findall(r"[^\W_]+", plain))


BANKS = {
    "fed": r"\b(?:fed|fomc|federal reserve|abd merkez bankasi)\b",
    "ecb": r"\b(?:ecb|european central bank|avrupa merkez bankasi)\b",
    "boe": r"\b(?:boe|bank of england|ingiltere merkez bankasi)\b",
    "tcmb": r"\b(?:tcmb|turkiye cumhuriyet merkez bankasi)\b",
    "pboc": r"\b(?:pboc|people s bank of china|cin merkez bankasi)\b",
}
NEGATIVE = r"\b(?:gold awards?|gold medals?|golden globes?|gold trophy|altin (?:madalya\w*|odul(?:u|leri)?))\b"
RESERVES = r"\b(?:gold reserves?|gold purchases?|gold sales?|(?:buy|buys|bought) (?:physical )?gold|altin rezerv\w*|altin alim\w*|altin satis\w*)\b"
GOLD_MARKET = r"\b(?:spot gold|gold (?:futures|prices?|etfs?|bullion)|xau usd|gram altin|altin fiyat\w*)\b"
RATES = r"\b(?:fomc statement|monetary policy|policy rates?|interest rates?|rate (?:decision|cut|hike|hold)|(?:cuts?|raises?|holds?) rates?|faiz\w*|para politikasi)\b"
UNCERTAIN = r"\b(?:unconfirmed|rumou?rs?|alleged|may|could|spekulasyon|iddia\w*|soylenti\w*|dogrulanmadi)\b"
INFLATION = r"\b(?:us cpi|us inflation|consumer price index|us pce|abd enflasyon\w*|abd tufe)\b"
CLAIMS = {
    "cut": r"\b(?:cuts? rates?|lowers? (?:its )?(?:interest |policy )?rates?|faiz\w* indir\w*)\b",
    "hike": r"\b(?:raises? rates?|hikes? rates?|faiz\w* artir\w*)\b",
    "hold": r"\b(?:holds? rates?|keeps? rates? unchanged|faiz\w* sabit\w*)\b",
}


def classify(title: str, *, fed_origin: bool = False) -> Finding:
    """Classify headlines while leaving ambiguous or unsupported topics for review."""
    text = normalize_headline(title)
    banks = [bank for bank, pattern in BANKS.items() if re.search(pattern, text)]
    entity = banks[0] if len(banks) == 1 else ("fed" if not banks and fed_origin else None)
    reserves = bool(re.search(RESERVES, text))
    gold_market = bool(re.search(GOLD_MARKET, text))
    rate_event = bool(entity and re.search(RATES, text))
    projections = bool(entity == "fed" and re.search(r"\beconomic projections\b", text))
    minutes = bool(entity == "fed" and re.search(r"\bminutes\b", text) and "open market committee" in text)
    inflation = bool(re.search(INFLATION, text))
    if re.search(NEGATIVE, text):
        if reserves or gold_market or rate_event or inflation:
            return Finding(Relevance.NEEDS_REVIEW, "other", entity, "mixed_gold_context")
        return Finding(Relevance.UNRELATED, "other", None, "award_or_medal")

    if reserves or gold_market:
        kind = "gold_reserves" if reserves else "gold_market"
        if re.search(UNCERTAIN, text):
            return Finding(Relevance.NEEDS_REVIEW, kind, entity, "unconfirmed_claim")
        return Finding(Relevance.DIRECT, kind, entity, "physical_gold" if reserves else "gold_market_reference")

    if rate_event or projections or minutes:
        kind = "policy_minutes" if minutes else "policy_projections" if projections else "rate_policy"
        if re.search(UNCERTAIN, text):
            return Finding(Relevance.NEEDS_REVIEW, kind, entity, "unconfirmed_claim")
        claims = [claim for claim, pattern in CLAIMS.items() if re.search(pattern, text)]
        if len(claims) > 1:
            return Finding(Relevance.NEEDS_REVIEW, kind, entity, "ambiguous_policy_claim")
        return Finding(Relevance.INDIRECT, kind, entity, "central_bank_policy", claims[0] if claims else None)

    if inflation and not re.search(UNCERTAIN, text):
        return Finding(Relevance.INDIRECT, "inflation", "us", "us_inflation_context")

    return Finding(Relevance.NEEDS_REVIEW, "other", entity, "insufficient_headline_context")
