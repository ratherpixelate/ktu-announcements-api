from datetime import date
from app.utils import (
    announcement_matches_degree,
    classify_announcement,
    extract_degrees,
    extract_schemes,
    get_scheme_for_admission,
    normalize_degree_query,
)


def test_get_scheme_for_admission():
    assert get_scheme_for_admission(2015) == "2015"
    assert get_scheme_for_admission(2018) == "2015"
    assert get_scheme_for_admission(2019) == "2019"
    assert get_scheme_for_admission(2023) == "2019"
    assert get_scheme_for_admission(2024) == "2024"
    assert get_scheme_for_admission(2026) == "2024"
    # Per-degree breakpoints
    assert get_scheme_for_admission(2021, "B.Arch") == "2021"
    assert get_scheme_for_admission(2023, "M.Tech") == "2022"
    assert get_scheme_for_admission(2025, "MBA") == "2020"


def test_extract_schemes_explicit_keyword():
    schemes = extract_schemes(date(2026, 5, 10), "Notification for 2019 scheme B.Tech students")
    assert schemes == ["2019"]

    schemes = extract_schemes(date(2026, 5, 10), "Applicable for 2024 admission batches")
    assert schemes == ["2024"]


def test_extract_schemes_admn_abbreviation_and_compound_schemes():
    # Regression for real notice 5507: B.Tech S7 Hons/Minor with (2024 Admn)
    degs, schemes = classify_announcement(
        date(2026, 10, 17),
        "Exam Registration- B.Tech S7 (Hons.) Exam Nov 2026 (2024 Admn) & B.Tech S7 (Minor) Exam Nov 2026(2024 Admn)",
    )
    assert degs == ["B.Tech"]
    assert schemes == ["2024"]

    # Compound multi-scheme phrases
    schemes = extract_schemes(date(2026, 5, 10), "Circular for B.Tech 2019 & 2024 Scheme students")
    assert schemes == ["2019", "2024"]


def test_preserve_non_btech_schemes():
    degs, schemes = classify_announcement(date(2026, 11, 13), "MBA S3 (R, S) (2020 Scheme) Examinations November 2026")
    assert degs == ["MBA"]
    assert schemes == ["2020"]

    degs, schemes = classify_announcement(
        date(2026, 10, 31),
        "Exam Registration (Regular/FE and Supplementary) for B.Arch S1 (R,S) Exam Dec 2026 (2021 Scheme)",
    )
    assert degs == ["B.Arch"]
    assert schemes == ["2021"]

    degs, schemes = classify_announcement(
        date(2026, 11, 13),
        "M.Arch/M.Plan S1 (S,FE ) Examination November 2026,(2016 Scheme) Notified",
    )
    assert degs == ["M.Arch", "M.Plan"]
    assert schemes == ["2016"]

    # Handles real KTU typo 'MCA INTEGRTAED' without duplicating 'MCA'
    degs, schemes = classify_announcement(
        date(2026, 10, 31),
        "Result published - MCA INTEGRTAED -S1 S2,S3,S5,S7&S9 (2020 Scheme)",
    )
    assert degs == ["MCA Integrated"]
    assert schemes == ["2020"]


def test_extract_schemes_general_and_phd():
    degs, schemes = classify_announcement(date(2026, 5, 10), "Holiday declared for the university on Friday")
    assert degs == ["General"]
    assert schemes == ["General"]

    # Ph.D with dot must NOT leak into General
    degs, schemes = classify_announcement(
        date(2026, 11, 16),
        "Schedule for document verification of Ph.D applicants for the Academic Year 2026-27.",
    )
    assert degs == ["Ph.D"]
    assert schemes == []

    # Broad UG exam calendar
    degs, schemes = classify_announcement(
        date(2026, 11, 16),
        "UG programmes - Revised Examination Calendar November 2026 to February 2027",
    )
    assert degs == ["UG"]
    assert schemes == ["General"]


def test_modality_safety_and_regular_rs():
    # Pure supplementary -> aborted
    assert extract_schemes(date(2026, 5, 10), "B.Tech S5 supplementary examination schedule") == []
    assert extract_schemes(date(2026, 12, 5), "B.Tech S6 (S, FE) Examination Dec 2026") == []

    # Regular & Supplementary (R,S) without explicit scheme -> infers current cohort
    degs, schemes = classify_announcement(date(2026, 11, 10), "Exam Registration opening :BBA Honours S1 (R,S) Exam Dec 2026")
    assert degs == ["BBA"]
    assert schemes == ["2024"]

    degs, schemes = classify_announcement(date(2026, 12, 5), "Lab Exam - BCA Honours S1(R,S) Exam Dec 2026")
    assert degs == ["BCA"]
    assert schemes == ["2024"]

    # M.Tech (FT / PT / WP) with R / S / FE -> active M.Tech 2022 scheme
    degs, schemes = classify_announcement(
        date(2026, 12, 5),
        "Exam registration for M.Tech S1 (FT / PT / WP ) Examinations December 2026 for R / S / FE students",
    )
    assert degs == ["M.Tech"]
    assert schemes == ["2022"]


def test_multi_semester_and_spacing():
    # Multi-semester notice should return schemes for ALL cohorts (S3/S5 -> 2024, S7 -> 2019 in Nov 2026)
    degs, schemes = classify_announcement(
        date(2026, 11, 3),
        "Last Date for Registration for B.Tech S3,S5 & S7 - Minor and Honours Examination extended till 03.11.2026",
    )
    assert degs == ["B.Tech"]
    assert schemes == ["2019", "2024"]

    # Space inside B. Tech
    degs, schemes = classify_announcement(
        date(2026, 12, 4),
        "APJAKTU - Detailed Time Table of B. Tech S5 (Minor) Examination, Nov 2026",
    )
    assert degs == ["B.Tech"]
    assert schemes == ["2024"]


def test_extract_schemes_btech_ay_and_exam_date_override():
    schemes = extract_schemes(date(2026, 10, 1), "B.Tech S3 registration for AY 2026-27")
    assert schemes == ["2024"]

    # Even semester result published in October 2026 for April 2026 exam -> AY 2025-26 -> S6 is 2023 admn (2019)
    schemes = extract_schemes(date(2026, 10, 15), "B.Tech S6 (R) Examination April 2026 Result published")
    assert schemes == ["2019"]


def test_attachment_filename_hints_and_ref_id_safety():
    # File reference numbers like KTU-EX-I#18-1402-2025.pdf must NOT be treated as scheme 2025
    degs, schemes = classify_announcement(
        date(2026, 12, 5),
        "B.Tech S6 (S, FE) Exam Notice",
        attachment_names=["KTU-EX-I#18-1402-2025.pdf"],
    )
    assert degs == ["B.Tech"]
    assert schemes == []

    # Explicit (2024sch) in filename acts as fallback when body/title lacks scheme
    degs, schemes = classify_announcement(
        date(2026, 11, 10),
        "Supplementary Examination Circular S6",
        attachment_names=["BCAHonoursS5(R)nov2026(2024sch)approved.pdf"],
    )
    assert degs == ["BCA"]
    assert schemes == ["2024"]


def test_degree_query_normalization_and_matching():
    assert normalize_degree_query("btech") == "B.Tech"
    assert normalize_degree_query("mca-integrated") == "MCA Integrated"
    assert normalize_degree_query("phd") == "Ph.D"

    assert announcement_matches_degree(["MCA Integrated"], "mca") is True
    assert announcement_matches_degree(["MCA"], "mca-integrated") is False
    assert announcement_matches_degree(["UG"], "btech") is True
    assert announcement_matches_degree(["UG"], "mtech") is False
    assert announcement_matches_degree(["PG"], "mba") is True
    assert announcement_matches_degree(["General"], "btech", include_general=True) is True
    assert announcement_matches_degree(["General"], "btech", include_general=False) is False
