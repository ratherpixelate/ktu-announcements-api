import math
import re
from datetime import date

KNOWN_SCHEMES = [2015, 2019, 2024]

# Per-degree official scheme breakpoints (for admission-year inference) and semester bounds
DEGREE_CONFIG: dict[str, dict] = {
    "B.Tech": {"schemes": [2015, 2019, 2024], "max_sem": 8},
    "M.Tech": {"schemes": [2015, 2022], "max_sem": 4},
    "B.Arch": {"schemes": [2016, 2021], "max_sem": 10},
    "M.Arch": {"schemes": [2016, 2022], "max_sem": 4},
    "M.Plan": {"schemes": [2016, 2022], "max_sem": 4},
    "B.Des": {"schemes": [2019, 2024], "max_sem": 8},
    "M.Des": {"schemes": [2019, 2022, 2024], "max_sem": 4},
    "BHMCT": {"schemes": [2019, 2024], "max_sem": 8},
    "BCA": {"schemes": [2024], "max_sem": 8},
    "BBA": {"schemes": [2024], "max_sem": 8},
    "MBA": {"schemes": [2016, 2020], "max_sem": 4},
    "MCA": {"schemes": [2016, 2020], "max_sem": 4},
    "MCA Integrated": {"schemes": [2016, 2020], "max_sem": 10},
    "Ph.D": {"schemes": [], "max_sem": 0},
}

UG_DEGREES = {"B.Tech", "B.Arch", "B.Des", "BHMCT", "BCA", "BBA"}
PG_DEGREES = {"M.Tech", "M.Arch", "M.Plan", "M.Des", "MBA", "MCA", "MCA Integrated"}

# Alias map for user-supplied ?degree= query values
DEGREE_QUERY_ALIASES: dict[str, str] = {
    "btech": "B.Tech",
    "b.tech": "B.Tech",
    "mtech": "M.Tech",
    "m.tech": "M.Tech",
    "barch": "B.Arch",
    "b.arch": "B.Arch",
    "march": "M.Arch",
    "m.arch": "M.Arch",
    "mplan": "M.Plan",
    "m.plan": "M.Plan",
    "bdes": "B.Des",
    "b.des": "B.Des",
    "mdes": "M.Des",
    "m.des": "M.Des",
    "bhmct": "BHMCT",
    "bca": "BCA",
    "bba": "BBA",
    "mba": "MBA",
    "mca": "MCA",
    "mcaintegrated": "MCA Integrated",
    "phd": "Ph.D",
    "ph.d": "Ph.D",
    "ug": "UG",
    "pg": "PG",
    "general": "General",
}

# Pre-compiled normalization & extraction patterns
_DOT_SPACE_RE = re.compile(r"\b(b|m|ph)\.\s+(tech|arch|plan|des|d)\b")
_WHITESPACE_RE = re.compile(r"\s+")

_MCA_INT_RE = re.compile(r"\bmca\s+integr[a-z]*\b")
_DEGREE_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("B.Tech", re.compile(r"\bb\.?\s*tech\b")),
    ("M.Tech", re.compile(r"\bm\.?\s*tech\b")),
    ("B.Arch", re.compile(r"\bb\.?\s*arch\b")),
    ("M.Arch", re.compile(r"\bm\.?\s*arch\b")),
    ("M.Plan", re.compile(r"\bm\.?\s*plan\b")),
    ("B.Des", re.compile(r"\bb\.?\s*des\b")),
    ("M.Des", re.compile(r"\bm\.?\s*des\b")),
    ("BHMCT", re.compile(r"\bb\.?\s*h\.?\s*m\.?\s*c\.?\s*t\b")),
    ("BCA", re.compile(r"\bb\.?\s*c\.?\s*a\b")),
    ("BBA", re.compile(r"\bb\.?\s*b\.?\s*a\b")),
    ("MBA", re.compile(r"\bm\.?\s*b\.?\s*a\b")),
    ("MCA", re.compile(r"\bm\.?\s*c\.?\s*a\b")),
    ("Ph.D", re.compile(r"\bph\.?\s*d\b")),
]

# Attachment filenames often omit spaces (e.g. "B.TechS5(Minor)...")
_FILENAME_DEGREE_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("MCA Integrated", re.compile(r"mca\s*integr[a-z]*")),
    ("B.Tech", re.compile(r"b\.?\s*tech")),
    ("M.Tech", re.compile(r"m\.?\s*tech")),
    ("B.Arch", re.compile(r"b\.?\s*arch")),
    ("M.Arch", re.compile(r"m\.?\s*arch")),
    ("M.Plan", re.compile(r"m\.?\s*plan")),
    ("B.Des", re.compile(r"b\.?\s*des")),
    ("M.Des", re.compile(r"m\.?\s*des")),
    ("BHMCT", re.compile(r"bhmct")),
    ("BCA", re.compile(r"bca")),
    ("BBA", re.compile(r"bba")),
    ("MBA", re.compile(r"mba")),
    ("MCA", re.compile(r"mca")),
    ("Ph.D", re.compile(r"ph\.?d")),
]

_INTER_COLLEGE_RE = re.compile(r"\binter[\s-]+college\s+transfer\b")
_UG_BROAD_RE = re.compile(r"\bug\s+program(?:me)?s?\b|\bunder\s*graduate\b")
_PG_BROAD_RE = re.compile(r"\bpg\s+program(?:me)?s?\b|\bpost\s*graduate\b")

_SCHEME_PHRASE_RE = re.compile(r"((?:20\d{2}(?:\s*(?:,|&|and|/)\s*)?)+)\s*schemes?\b")
_ADMN_PHRASE_RE = re.compile(r"((?:20\d{2}(?:\s*(?:,|&|and|/)\s*)?)+)\s*(?:admissions?|admn\.?|batch(?:es)?)\b")
_YEAR_RE = re.compile(r"20\d{2}")
_FILE_SCHEME_RE = re.compile(r"\(?(20\d{2})\s*sch(?:eme)?\)?")

_SEMESTER_TOKEN_RE = re.compile(r"\bs(10|[1-9])\b")
_SPELLED_SEM_RE = re.compile(r"\b(?:odd|even)\s+semester\b")

_REGULAR_CUE_RE = re.compile(
    r"\bregular\b|\(\s*r\s*(?:,|\s|/|\))|\br\s*/\s*s\b|"
    r"\bminor\b|\bhon(?:s|ours)\b|\bclass\s+completion\b|\bjury\s+evaluation\b|"
    r"\binter[\s-]+college\s+transfer\b"
)
_SUPP_BLOCKER_RE = re.compile(
    r"\b(?:supplementary|supply|mercy\s+chance|special\s+exam)\b|"
    r"\(\s*(?:s|fe)(?:\s*,\s*fe)?\s*\)|\bfor\s+s\s*/\s*fe\b"
)
_PART_TIME_RE = re.compile(r"\bpart[\s-]*time\b|\(\s*pt\s*\)")

_AY_RE = re.compile(r"\b(?:ay|academic\s+year)\b\s*(\d{4})\s*-\s*(\d{2,4})")
_DATED_PHRASE_RE = re.compile(r"\bdated\s+\d{1,2}\s+[a-z]+\s+20\d{2}\b")
_MONTH_MAP = {
    "jan": 1, "january": 1,
    "feb": 2, "february": 2,
    "mar": 3, "march": 3,
    "apr": 4, "april": 4,
    "may": 5,
    "jun": 6, "june": 6,
    "jul": 7, "july": 7,
    "aug": 8, "august": 8,
    "sep": 9, "sept": 9, "september": 9,
    "oct": 10, "october": 10,
    "nov": 11, "november": 11,
    "dec": 12, "december": 12,
}
_MONTH_YEAR_RE = re.compile(
    r"\b(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|"
    r"jul(?:y)?|aug(?:ust)?|sep(?:t|tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
    r"\s*,?\s*(20\d{2})\b"
)


def normalize_text(text: str) -> str:
    """Lowercase and normalize spacing around KTU degree abbreviations."""
    lowered = text.lower()
    lowered = _DOT_SPACE_RE.sub(r"\1.\2", lowered)
    return _WHITESPACE_RE.sub(" ", lowered).strip()


def normalize_degree_query(raw_degree: str) -> str:
    """Normalize a user-supplied ?degree= query string to its canonical tag."""
    compact = re.sub(r"[\s_-]+", "", raw_degree.strip().lower())
    return DEGREE_QUERY_ALIASES.get(compact, raw_degree.strip())


def announcement_matches_degree(
    ann_degrees: list[str],
    target_degree: str,
    include_general: bool = True,
) -> bool:
    """Check whether an announcement's degrees satisfy a normalized degree filter."""
    canonical = normalize_degree_query(target_degree)
    if canonical in ann_degrees:
        return True
    if canonical == "MCA" and "MCA Integrated" in ann_degrees:
        return True
    if canonical in UG_DEGREES and "UG" in ann_degrees:
        return True
    if canonical in PG_DEGREES and "PG" in ann_degrees:
        return True
    if include_general and "General" in ann_degrees:
        return True
    return False


def get_scheme_for_admission(adm_year: int, degree: str | None = None) -> str:
    """Find the highest official scheme <= admission year for a degree (defaults to B.Tech)."""
    cfg = DEGREE_CONFIG.get(degree or "B.Tech", DEGREE_CONFIG["B.Tech"])
    schemes = cfg["schemes"] or KNOWN_SCHEMES
    valid_schemes = [s for s in schemes if s <= adm_year]
    return str(max(valid_schemes)) if valid_schemes else str(min(schemes))


def extract_degrees(
    text: str,
    attachment_names: list[str] | None = None,
    _norm_text: str | None = None,
) -> list[str]:
    """Identify canonical KTU programmes/degrees referenced by an announcement."""
    norm = _norm_text if _norm_text is not None else normalize_text(text)
    found: list[str] = []

    has_mca_int = bool(_MCA_INT_RE.search(norm))
    if has_mca_int:
        found.append("MCA Integrated")
        # Strip integrated spans before testing standalone MCA to avoid duplicate tags
        scan_text = _MCA_INT_RE.sub(" ", norm)
    else:
        scan_text = norm

    for name, pattern in _DEGREE_PATTERNS:
        if pattern.search(scan_text) and name not in found:
            found.append(name)

    if not found and _INTER_COLLEGE_RE.search(norm):
        found.append("B.Tech")

    if not found and attachment_names:
        joined_files = " ".join(attachment_names).lower()
        for name, pattern in _FILENAME_DEGREE_PATTERNS:
            if name == "MCA" and "MCA Integrated" in found:
                continue
            if pattern.search(joined_files) and name not in found:
                found.append(name)

    if found:
        return found

    if _UG_BROAD_RE.search(norm):
        return ["UG"]
    if _PG_BROAD_RE.search(norm):
        return ["PG"]

    if not _SEMESTER_TOKEN_RE.search(norm) and not _SPELLED_SEM_RE.search(norm):
        return ["General"]

    return []


def _extract_exam_month_year(norm_text: str) -> tuple[int, int] | None:
    """Extract (year, month) from exam timing mentions while ignoring circular 'dated' stamps."""
    cleaned = _DATED_PHRASE_RE.sub(" ", norm_text)
    matches = _MONTH_YEAR_RE.findall(cleaned)
    if not matches:
        return None
    month_str, year_str = matches[-1]
    return int(year_str), _MONTH_MAP[month_str]


def _pick_primary_degree(degrees: list[str]) -> str | None:
    """Pick the most specific degree to guide scheme breakpoints and semester limits."""
    for deg in degrees:
        if deg in DEGREE_CONFIG:
            return deg
    return None


def _compute_cohort_schemes(
    norm_text: str,
    publish_date: date,
    primary_degree: str | None,
) -> list[str]:
    """Compute scheme(s) for regular multi-semester notices using AY, exam date, or publish date."""
    max_sem = DEGREE_CONFIG[primary_degree]["max_sem"] if primary_degree else 8
    if max_sem == 0:
        return []

    raw_sems = [int(s) for s in _SEMESTER_TOKEN_RE.findall(norm_text)]
    sems = list(dict.fromkeys(s for s in raw_sems if 1 <= s <= max_sem))
    if not sems:
        return []

    ay_match = _AY_RE.search(norm_text)
    ay_start_override = int(ay_match.group(1)) if ay_match else None

    if ay_start_override is None:
        exam_ym = _extract_exam_month_year(norm_text)
        ref_year, ref_month = exam_ym if exam_ym else (publish_date.year, publish_date.month)
    else:
        ref_year, ref_month = publish_date.year, publish_date.month

    schemes: set[str] = set()
    for sem in sems:
        if ay_start_override is not None:
            start_year = ay_start_override
        elif sem % 2 != 0:  # Odd semester (Jul-Dec -> same AY start year; Jan-Jun -> previous)
            start_year = ref_year - 1 if ref_month <= 6 else ref_year
        else:  # Even semester (belongs to AY starting ref_year - 1)
            start_year = ref_year - 1

        year_of_study = math.ceil(sem / 2)
        admission_year = start_year - year_of_study + 1
        schemes.add(get_scheme_for_admission(admission_year, primary_degree))

    return sorted(schemes)


def classify_announcement(
    publish_date: date,
    text: str,
    attachment_names: list[str] | None = None,
) -> tuple[list[str], list[str]]:
    """Classify an announcement into (degrees, schemes) via a multi-stage rule pipeline."""
    norm = normalize_text(text)
    degrees = extract_degrees(text, attachment_names=attachment_names, _norm_text=norm)
    primary_degree = _pick_primary_degree(degrees)

    # STAGE 1: Explicit Scheme / Admission Cues (including compound lists & Admn abbreviations)
    explicit_schemes: set[str] = set()
    for phrase in _SCHEME_PHRASE_RE.findall(norm):
        for year in _YEAR_RE.findall(phrase):
            explicit_schemes.add(year)

    for phrase in _ADMN_PHRASE_RE.findall(norm):
        for year in _YEAR_RE.findall(phrase):
            explicit_schemes.add(get_scheme_for_admission(int(year), primary_degree))

    if not explicit_schemes and attachment_names:
        joined_files = " ".join(attachment_names).lower()
        for year in _FILE_SCHEME_RE.findall(joined_files):
            explicit_schemes.add(year)

    if explicit_schemes:
        return degrees, sorted(explicit_schemes)

    # STAGE 2: Broad / Non-Scheme Notices
    if degrees == ["General"]:
        return degrees, ["General"]

    if degrees in (["UG"], ["PG"]) and not _SEMESTER_TOKEN_RE.search(norm):
        return degrees, ["General"]

    if primary_degree == "Ph.D" or (set(degrees) == {"Ph.D", "M.Tech"} and "phd" in norm.replace(".", "")):
        return degrees, []

    # STAGE 3: Modality Check (Allow Regular/Active Academic events; block Supplementary-only/PT)
    has_regular = bool(_REGULAR_CUE_RE.search(norm))
    has_supp_blocker = bool(_SUPP_BLOCKER_RE.search(norm))
    has_pt_blocker = bool(_PART_TIME_RE.search(norm)) and (primary_degree in (None, "B.Tech"))

    if has_pt_blocker:
        return degrees, []
    if has_supp_blocker and not has_regular:
        return degrees, []

    # STAGE 4: Multi-Semester Cohort Math
    if primary_degree or _INTER_COLLEGE_RE.search(norm):
        schemes = _compute_cohort_schemes(norm, publish_date, primary_degree)
        return degrees, schemes

    return degrees, []


def extract_schemes(
    publish_date: date,
    text: str,
    attachment_names: list[str] | None = None,
) -> list[str]:
    """Infer applicable KTU scheme year(s) for an announcement."""
    _, schemes = classify_announcement(publish_date, text, attachment_names=attachment_names)
    return schemes
