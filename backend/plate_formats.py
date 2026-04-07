"""
Global license-plate format database.
Covers 60+ countries across all continents with:
  - Compiled regex pattern
  - Script family (latin / arabic / cyrillic / cjk / devanagari / mixed)
  - Continent / sub-region
  - Example plates
  - OCR character-correction rules (position-aware)

Used by pipeline.py for:
  1. Plate text validation
  2. Automatic region / country inference
  3. Position-aware OCR mistake correction
"""
from __future__ import annotations
import re
from dataclasses import dataclass, field
from typing import List, Optional, Dict


# ── Dataclasses ───────────────────────────────────────────────────────────────

@dataclass
class PlateFormat:
    country_code: str          # ISO 3166-1 alpha-2
    country_name: str
    continent:    str
    pattern:      str          # raw regex (will be compiled)
    script:       str          # latin | arabic | cyrillic | cjk | devanagari | mixed
    examples:     List[str]    = field(default_factory=list)
    notes:        str          = ""
    _compiled:    Optional[re.Pattern] = field(default=None, repr=False, init=False)

    def match(self, text: str) -> bool:
        if self._compiled is None:
            self._compiled = re.compile(self.pattern)
        return bool(self._compiled.match(text))


# ── OCR correction rules ──────────────────────────────────────────────────────
# Applied AFTER scrubbing to alphanumeric only.
# Key = (script, expected_char_type)  →  Value = {wrong: correct}

LATIN_NUM_CORRECTIONS:   Dict[str, str] = {"O": "0", "I": "1", "S": "5", "B": "8", "G": "6", "Z": "2", "Q": "0"}
LATIN_ALPHA_CORRECTIONS: Dict[str, str] = {"0": "O", "1": "I", "5": "S", "8": "B", "6": "G", "2": "Z"}
ARABIC_NUM_CORRECTIONS:  Dict[str, str] = {}   # Arabic numerals handled by dedicated OCR
CYRILLIC_CORRECTIONS:    Dict[str, str] = {}   # handled by paddle multilang

SCRIPT_CORRECTIONS = {
    "latin":      (LATIN_ALPHA_CORRECTIONS, LATIN_NUM_CORRECTIONS),
    "arabic":     ({}, ARABIC_NUM_CORRECTIONS),
    "cyrillic":   (CYRILLIC_CORRECTIONS, {}),
    "cjk":        ({}, {}),
    "devanagari": ({}, {}),
    "mixed":      (LATIN_ALPHA_CORRECTIONS, LATIN_NUM_CORRECTIONS),
}


# ── Global plate catalogue ────────────────────────────────────────────────────
# Regex notes:
#   All patterns match CLEANED text (A-Z0-9 only, spaces/hyphens stripped).
#   Patterns are best-effort; real plates vary by state/era/category.

PLATE_DB: List[PlateFormat] = [

    # ── ASIA ──────────────────────────────────────────────────────────────────

    PlateFormat("IN", "India",         "Asia",
        r"^[A-Z]{2}\d{1,2}[A-Z]{1,3}\d{3,4}$", "latin",
        ["KA01AB1234", "DL3CAB9012", "MH02CD5678"],
        "State code + district + series + number"),

    PlateFormat("CN", "China",         "Asia",
        r"^[\u4e00-\u9fff][A-Z][A-Z0-9]{5}$", "cjk",
        ["京A12345", "沪B67890"],
        "Province hanzi + letter + 5 chars"),

    PlateFormat("JP", "Japan",         "Asia",
        r"^[\u3040-\u30ff\u4e00-\u9fff]{1,4}\d{1,4}[あ-ん]\d{2,4}$", "cjk",
        [],
        "Regional kana + number + hiragana + sequence"),

    PlateFormat("KR", "South Korea",   "Asia",
        r"^\d{2,3}[가-힣][A-Z0-9]{4}$", "mixed",
        ["12가3456"],
        "Numbers + hangul + alphanumeric"),

    PlateFormat("TH", "Thailand",      "Asia",
        r"^[ก-ฮ]{1,2}\d{4}$|^[A-Z]{1,2}\d{4}$", "mixed",
        ["กข1234"],
        "Thai consonants or Latin + 4 digits"),

    PlateFormat("VN", "Vietnam",       "Asia",
        r"^\d{2}[A-Z]{1,2}\d{4,5}$|^\d{2}[A-Z]\d{5}$", "latin",
        ["29A12345"],
        "Province code + letter + digits"),

    PlateFormat("ID", "Indonesia",     "Asia",
        r"^[A-Z]{1,2}\d{1,4}[A-Z]{1,3}$", "latin",
        ["B1234XYZ", "AB1234CD"],
        "Province code + digits + series"),

    PlateFormat("MY", "Malaysia",      "Asia",
        r"^[A-Z]{1,3}\d{1,4}[A-Z]{0,2}$", "latin",
        ["ABC1234", "W1234"],
        "Letter prefix + digits + optional suffix"),

    PlateFormat("SG", "Singapore",     "Asia",
        r"^[A-Z]{1,3}\d{1,4}[A-Z]$", "latin",
        ["SBA1234A", "SKA1Z"],
        "Class + number + checksum letter"),

    PlateFormat("PK", "Pakistan",      "Asia",
        r"^[A-Z]{3}\d{3,4}$|^[A-Z]{2}\d{4}$", "latin",
        ["LEA1234", "LEA123"],
        "City/region code + digits"),

    PlateFormat("BD", "Bangladesh",    "Asia",
        r"^[A-Z]{2,3}[A-Z]\d{4}$", "latin",
        ["DHAB1234"],
        "District + class + digits"),

    PlateFormat("LK", "Sri Lanka",     "Asia",
        r"^[A-Z]{2,3}\d{4}$", "latin",
        ["CAA1234"],
        "Province + digits"),

    PlateFormat("AE", "UAE",           "Asia",
        r"^[A-Z0-9]{1,2}\d{1,5}$", "arabic",
        [],
        "Emirate code + number; also Arabic-numeral variants"),

    PlateFormat("SA", "Saudi Arabia",  "Asia",
        r"^[A-Z]{3}\d{4}$", "arabic",
        [],
        "3 Latin/Arabic letters + 4 digits"),

    PlateFormat("IL", "Israel",        "Asia",
        r"^\d{2,3}-\d{2,3}-\d{2,3}$|^\d{7,8}$", "mixed",
        ["12-345-67"],
        "Groups of digits"),

    PlateFormat("TR", "Turkey",        "Asia",
        r"^\d{2}[A-Z]{1,3}\d{2,4}$", "latin",
        ["06AK1234", "34ABC12"],
        "Province code + letters + digits"),

    # ── EUROPE ────────────────────────────────────────────────────────────────

    PlateFormat("GB", "United Kingdom","Europe",
        r"^[A-Z]{2}\d{2}[A-Z]{3}$", "latin",
        ["AB12CDE", "SW61EAB"],
        "Area + age + random; post-2001 format"),

    PlateFormat("DE", "Germany",       "Europe",
        r"^[A-ZÄÖÜ]{1,3}[A-Z]{1,2}\d{1,4}[HE]?$", "latin",
        ["BAB1234", "MUCXY23"],
        "District + letters + digits + optional historic H"),

    PlateFormat("FR", "France",        "Europe",
        r"^[A-Z]{2}\d{3}[A-Z]{2}$", "latin",
        ["AB123CD"],
        "Post-2009 national format"),

    PlateFormat("IT", "Italy",         "Europe",
        r"^[A-Z]{2}\d{3}[A-Z]{2}$", "latin",
        ["AB123CD"],
        "Same structure as France"),

    PlateFormat("ES", "Spain",         "Europe",
        r"^\d{4}[A-Z]{3}$|^[A-Z]{1,2}\d{4}[A-Z]{2}$", "latin",
        ["1234ABC", "AB1234CD"],
        "National (2000+) or older provincial"),

    PlateFormat("PT", "Portugal",      "Europe",
        r"^[A-Z]{2}\d{2}[A-Z]{2}$|^\d{2}[A-Z]{2}\d{2}$", "latin",
        ["AB12CD", "12AB34"],
        "Various era formats"),

    PlateFormat("NL", "Netherlands",   "Europe",
        r"^[A-Z]{2}\d{2}[A-Z]{2}$|^\d{2}[A-Z]{3}\d$|^[A-Z]{2}\d{3}[A-Z]$", "latin",
        ["AB12CD", "12ABC3"],
        "Dutch sidecodes; multiple series"),

    PlateFormat("BE", "Belgium",       "Europe",
        r"^[1-9]-[A-Z]{3}-\d{3}$|^[A-Z]{3}-\d{3}$", "latin",
        ["1ABC123", "ABC123"],
        "New (1-AAA-000) or old (AAA-000)"),

    PlateFormat("CH", "Switzerland",   "Europe",
        r"^[A-Z]{2}\d{1,6}$", "latin",
        ["ZH12345", "GE9876"],
        "Canton code + digits"),

    PlateFormat("AT", "Austria",       "Europe",
        r"^[A-ZÄÖÜ]{1,3}\d{1,5}[A-Z]{1,2}$", "latin",
        ["W12345B"],
        "District + digits + letters"),

    PlateFormat("SE", "Sweden",        "Europe",
        r"^[A-Z]{3}\d{2}[A-Z0-9]$", "latin",
        ["ABC12D"],
        "3 letters + 2 digits + 1 alphanumeric"),

    PlateFormat("NO", "Norway",        "Europe",
        r"^[A-Z]{2}\d{5}$", "latin",
        ["AB12345"],
        "2 letters + 5 digits"),

    PlateFormat("DK", "Denmark",       "Europe",
        r"^[A-Z]{2}\d{5}$", "latin",
        ["AB12345"],
        "Same as Norway"),

    PlateFormat("FI", "Finland",       "Europe",
        r"^[A-Z]{2,3}-\d{1,3}$|^[A-Z]{2,3}\d{1,3}$", "latin",
        ["ABC123"],
        "Letters + digits"),

    PlateFormat("PL", "Poland",        "Europe",
        r"^[A-Z]{1,3}\d{4,5}$|^[A-Z]{2,3}[A-Z0-9]{4,5}$", "latin",
        ["WA12345", "KR12BC3"],
        "Province + district code + digits"),

    PlateFormat("CZ", "Czech Rep.",    "Europe",
        r"^\d[A-Z]\d[A-Z]{4}$|^[A-Z]\d[A-Z]\d{4}$", "latin",
        ["1A2BCDE"],
        "Mixed alphanumeric"),

    PlateFormat("RO", "Romania",       "Europe",
        r"^[A-Z]{1,2}\d{2}[A-Z]{3}$", "latin",
        ["B12ABC", "AB12XYZ"],
        "County + digits + letters"),

    PlateFormat("RU", "Russia",        "Europe",
        r"^[АВЕКМНОРСТУХ]\d{3}[АВЕКМНОРСТУХ]{2}\d{2,3}$", "cyrillic",
        ["А123ВС77"],
        "Cyrillic letters + 3 digits + 2 Cyrillic + region"),

    PlateFormat("UA", "Ukraine",       "Europe",
        r"^[A-ZА-Я]{2}\d{4}[A-ZА-Я]{2}$", "cyrillic",
        ["AA1234BB"],
        "2 letters + 4 digits + 2 letters"),

    PlateFormat("GR", "Greece",        "Europe",
        r"^[A-Z]{3}\d{4}$", "latin",
        ["ABC1234"],
        "3 letters + 4 digits"),

    PlateFormat("HU", "Hungary",       "Europe",
        r"^[A-Z]{3}-\d{3}$|^[A-Z]{3}\d{3}$", "latin",
        ["ABC123"],
        "3 letters + 3 digits"),

    # ── AMERICAS ──────────────────────────────────────────────────────────────

    PlateFormat("US", "United States", "Americas",
        r"^[A-Z0-9]{2,8}$", "latin",
        ["ABC1234", "7ABC234", "ABCD123"],
        "Varies widely by state — 2-8 alphanumeric"),

    PlateFormat("CA", "Canada",        "Americas",
        r"^[A-Z]{1,4}\d{1,4}$|^[A-Z0-9]{4,7}$", "latin",
        ["ABC1234", "ABCD123"],
        "Province-dependent; generally alphanumeric"),

    PlateFormat("MX", "Mexico",        "Americas",
        r"^[A-Z]{3}-\d{3}-[A-Z]$|^[A-Z]{2}\d{4}[A-Z]{2}$", "latin",
        ["ABC123D", "AB1234CD"],
        "Federal + state formats"),

    PlateFormat("BR", "Brazil",        "Americas",
        r"^[A-Z]{3}\d{4}$|^[A-Z]{3}\d[A-Z]\d{2}$", "latin",
        ["ABC1234", "ABC1D23"],
        "Old (ABC1234) or Mercosur (ABC1D23)"),

    PlateFormat("AR", "Argentina",     "Americas",
        r"^[A-Z]{2}\d{3}[A-Z]{2}$|^[A-Z]{3}\d{3}$", "latin",
        ["AB123CD", "ABC123"],
        "Old (ABC123) or Mercosur (AB123CD)"),

    PlateFormat("CL", "Chile",         "Americas",
        r"^[A-Z]{2}[A-Z0-9]\d{2}[A-Z0-9]{2}$|^[A-Z]{2}\d{4}$", "latin",
        ["AB1234", "ABCD12"],
        "Various formats"),

    PlateFormat("CO", "Colombia",      "Americas",
        r"^[A-Z]{3}\d{3}$", "latin",
        ["ABC123"],
        "3 letters + 3 digits"),

    PlateFormat("PE", "Peru",          "Americas",
        r"^[A-Z]{3}\d{3}$|^[A-Z]\d{5}$", "latin",
        ["ABC123"],
        "Letters + digits"),

    # ── AFRICA ────────────────────────────────────────────────────────────────

    PlateFormat("ZA", "South Africa",  "Africa",
        r"^[A-Z]{2,3}\d{2,3}[A-Z]{2}$|^[A-Z]{3}\d{3}[A-Z]{2}$", "latin",
        ["CA123456"],
        "Province code + digits + letters"),

    PlateFormat("NG", "Nigeria",       "Africa",
        r"^[A-Z]{2}\d{3}[A-Z]{3}$", "latin",
        ["AB123CDE"],
        "State code + digits + letters"),

    PlateFormat("KE", "Kenya",         "Africa",
        r"^K[A-Z]{2}\d{3}[A-Z]$", "latin",
        ["KAA123A"],
        "K + province + sequence"),

    PlateFormat("EG", "Egypt",         "Africa",
        r"^\d{1,4}[A-Z]{2,3}\d{0,2}$", "arabic",
        [],
        "Arabic script plates; transliterated here"),

    PlateFormat("GH", "Ghana",         "Africa",
        r"^[A-Z]{2}-\d{4}-\d{2}$|^[A-Z]{2}\d{4}\d{2}$", "latin",
        ["GR123456"],
        "Region + digits + year"),

    PlateFormat("MA", "Morocco",       "Africa",
        r"^\d{1,5}-[A-Z]\d{1,2}-\d{2}$|^\d{5,7}$", "arabic",
        [],
        "Arabic/French bilingual plates"),

    # ── OCEANIA ───────────────────────────────────────────────────────────────

    PlateFormat("AU", "Australia",     "Oceania",
        r"^[A-Z0-9]{2,3}\d{2,3}[A-Z0-9]{2}$|^[A-Z]{3}\d{3}$", "latin",
        ["ABC123", "AB12CD"],
        "State-dependent; typically 6 chars"),

    PlateFormat("NZ", "New Zealand",   "Oceania",
        r"^[A-Z]{2,3}\d{3,4}$|^[A-Z0-9]{6}$", "latin",
        ["ABC123", "AB1234"],
        "Letter prefix + digits"),

    # ── MIDDLE EAST (additional) ──────────────────────────────────────────────

    PlateFormat("IR", "Iran",          "Asia",
        r"^\d{2}[A-Z]\d{3}\d{2}$", "arabic",
        [],
        "Digits + Persian letter + digits + 2-digit region"),

    PlateFormat("IQ", "Iraq",          "Asia",
        r"^\d{4,5}$|^[A-Z]{2}\d{4,5}$", "arabic",
        [],
        "Province + digits; bilingual"),

    PlateFormat("JO", "Jordan",        "Asia",
        r"^\d{2}[A-Z]\d{4}$", "arabic",
        [],
        "Digits + letter + digits"),

    PlateFormat("KW", "Kuwait",        "Asia",
        r"^\d{1,5}[A-Z]{1,3}$|^[A-Z]{1,3}\d{1,5}$", "arabic",
        [],
        "Arabic + numeric sequences"),
]

# ── Look-up helpers ───────────────────────────────────────────────────────────

_BY_CODE:      Dict[str, PlateFormat] = {p.country_code: p for p in PLATE_DB}
_BY_CONTINENT: Dict[str, List[PlateFormat]] = {}
for _p in PLATE_DB:
    _BY_CONTINENT.setdefault(_p.continent, []).append(_p)


def get_by_code(code: str) -> Optional[PlateFormat]:
    return _BY_CODE.get(code.upper())


def detect_country(cleaned_text: str) -> Optional[PlateFormat]:
    """
    Try to infer which country's plate this text belongs to.
    Returns the first matching PlateFormat or None.
    Confidence is implicit: specificity of the regex determines quality.
    """
    for fmt in PLATE_DB:
        if fmt.match(cleaned_text):
            return fmt
    return None


def validate_plate(cleaned_text: str) -> tuple[bool, Optional[PlateFormat], float]:
    """
    Returns (is_valid, matched_format, confidence_bonus).
    confidence_bonus is added to OCR confidence when plate is validly formatted.
    """
    fmt = detect_country(cleaned_text)
    if fmt:
        return True, fmt, 0.12
    # Soft pass: >=5 chars, all alphanum
    if len(cleaned_text) >= 5:
        return False, None, 0.0
    return False, None, 0.0


def apply_corrections(text: str, fmt: Optional[PlateFormat]) -> str:
    """
    Advanced OCR error correction.
    If the text already matches a format (fmt is set), we return it.
    If not, we generate positional permutations for common OCR mistakes
    (e.g. Z<->2, O<->0, B<->8, G<->6) and try to find a valid format.
    """
    if fmt is not None:
        return text

    # Common Bidirectional OCR Mistakes
    AMBIGS = {
        'O': ['O', '0'], '0': ['0', 'O'],
        'I': ['I', '1'], '1': ['1', 'I'],
        'Z': ['Z', '2'], '2': ['2', 'Z'],
        'S': ['S', '5'], '5': ['5', 'S'],
        'B': ['B', '8'], '8': ['8', 'B'],
        'G': ['G', '6'], '6': ['6', 'G'],
        'A': ['A', '4'], '4': ['4', 'A'],
    }

    # Find indices of ambiguous characters (cap at 6 to avoid permutation explosion, max 2^6 = 64 tests)
    ambig_indices = [i for i, ch in enumerate(text) if ch in AMBIGS][:6]
    
    if not ambig_indices:
        return text

    import itertools
    # Generate substitution lists for the ambiguous positions
    options = [AMBIGS[text[i]] for i in ambig_indices]
    
    for combo in itertools.product(*options):
        candidate = list(text)
        for idx, sub_char in zip(ambig_indices, combo):
            candidate[idx] = sub_char
        cand_str = "".join(candidate)
        
        # Does this permutation match ANY known format?
        if detect_country(cand_str) is not None:
            return cand_str

    # If no permutations matched a format, apply naive fallback
    # First 2 usually letters, last 4 usually numbers
    alpha_corr = {"0": "O", "1": "I", "5": "S", "8": "B", "6": "G", "2": "Z", "4": "A"}
    num_corr   = {"O": "0", "I": "1", "S": "5", "B": "8", "G": "6", "Z": "2", "A": "4"}
    
    result = list(text)
    n = len(result)
    for i, ch in enumerate(result):
        if i < 2:
            result[i] = alpha_corr.get(ch, ch)
        elif i >= n - 4:
            result[i] = num_corr.get(ch, ch)
            
    # Try one last validation check on naive fallback
    naive_str = "".join(result)
    if detect_country(naive_str) is not None:
        return naive_str

    return text


# ── Continental aggregates (for analytics) ───────────────────────────────────

CONTINENTS = list(_BY_CONTINENT.keys())

def continent_codes(continent: str) -> List[str]:
    return [p.country_code for p in _BY_CONTINENT.get(continent, [])]
