"""FractionPulse content bank.

Single source of truth for every diagnostic item, remediation item, misconception
label and piece of bilingual (English / Tamil) feedback. Answer keys
(``correct``) and misconception mappings (``misconception``) live ONLY here and
are stripped by :func:`public_question` before anything is sent to a browser.

Tamil terms follow standard middle-school usage:
பின்னங்கள் = Fractions, தொகுதி = Numerator, பகுதி = Denominator,
சமான பின்னம் = Equivalent Fraction.
"""

from __future__ import annotations

from typing import Any

# ---------------------------------------------------------------------------
# Misconceptions
# ---------------------------------------------------------------------------

MISCONCEPTIONS: dict[str, dict[str, str]] = {
    "ADD_NUM_DENOM": {
        "label_en": "Adds numerators and denominators separately",
        "label_ta": "தொகுதிகளையும் பகுதிகளையும் தனித்தனியே கூட்டுதல்",
        "feedback_en": (
            "It looks like you added the numerators together and the denominators "
            "together. Fractions can only be added directly when the pieces are the same size."
        ),
        "feedback_ta": (
            "நீங்கள் தொகுதிகளைத் தனியாகவும் பகுதிகளைத் தனியாகவும் கூட்டியுள்ளீர்கள் போலத் "
            "தெரிகிறது. துண்டுகள் ஒரே அளவில் இருந்தால் மட்டுமே பின்னங்களை நேரடியாகக் கூட்ட முடியும்."
        ),
    },
    "LARGER_DENOM_LARGER_FRAC": {
        "label_en": "Thinks a larger denominator means a larger fraction",
        "label_ta": "பெரிய பகுதி என்றால் பெரிய பின்னம் என்று நினைத்தல்",
        "feedback_en": (
            "A bigger denominator means the whole is cut into more pieces, so each "
            "piece is smaller, not bigger."
        ),
        "feedback_ta": (
            "பெரிய பகுதி என்றால் முழுமை அதிகத் துண்டுகளாகப் பிரிக்கப்படுகிறது. அதனால் "
            "ஒவ்வொரு துண்டும் பெரியதாக அல்ல, சிறியதாகவே ஆகிறது."
        ),
    },
    "IGNORE_COMMON_DENOM": {
        "label_en": "Adds numerators without a common denominator",
        "label_ta": "பொதுப் பகுதி காணாமல் தொகுதிகளை மட்டும் கூட்டுதல்",
        "feedback_en": (
            "You added the numerators but kept a denominator that doesn't fit both "
            "fractions. Rewrite both fractions with a common denominator first."
        ),
        "feedback_ta": (
            "நீங்கள் தொகுதிகளைக் கூட்டினீர்கள்; ஆனால் இரு பின்னங்களுக்கும் பொருந்தாத "
            "பகுதியை அப்படியே வைத்துக்கொண்டீர்கள். முதலில் இரண்டையும் பொதுப் பகுதி கொண்டு மாற்றி எழுதுங்கள்."
        ),
    },
    "WHOLE_NUM_BIAS_EQUIV": {
        "label_en": "Adds the same number to top and bottom for an equivalent fraction",
        "label_ta": "சமான பின்னம் பெற தொகுதிக்கும் பகுதிக்கும் ஒரே எண்ணைக் கூட்டுதல்",
        "feedback_en": (
            "Adding the same number to the numerator and denominator changes the "
            "fraction's size. To keep it equal, multiply both by the same number."
        ),
        "feedback_ta": (
            "தொகுதிக்கும் பகுதிக்கும் ஒரே எண்ணைக் கூட்டினால் பின்னத்தின் மதிப்பு மாறிவிடும். "
            "மதிப்பு மாறாமல் இருக்க, இரண்டையும் ஒரே எண்ணால் பெருக்குங்கள்."
        ),
    },
    "INVERT_PART_WHOLE": {
        "label_en": "Writes shaded-to-unshaded instead of part-to-whole",
        "label_ta": "மொத்தப் பாகங்களுக்குப் பதிலாக நிழலிடப்படாத பாகங்களைப் பகுதியாக எழுதுதல்",
        "feedback_en": (
            "You compared the shaded parts with the unshaded parts. A fraction compares "
            "the shaded parts with all of the equal parts."
        ),
        "feedback_ta": (
            "நீங்கள் நிழலிடப்பட்ட பாகங்களை நிழலிடப்படாத பாகங்களுடன் ஒப்பிட்டீர்கள். பின்னம், "
            "நிழலிடப்பட்ட பாகங்களை மொத்தச் சம பாகங்கள் அனைத்துடனும் ஒப்பிடுகிறது."
        ),
    },
}

MISCONCEPTION_CODES: list[str] = list(MISCONCEPTIONS.keys())

BAR_LABELS = {
    "selected": {"en": "Your answer", "ta": "உங்கள் விடை"},
    "correct": {"en": "Correct answer", "ta": "சரியான விடை"},
}

# ---------------------------------------------------------------------------
# Diagnostic items (asked in order)
# Every item: 4 options, exactly 1 correct, primary distractor -> target code.
# ---------------------------------------------------------------------------

DIAGNOSTIC_QUESTIONS: list[dict[str, Any]] = [
    {
        "id": "D1",
        "target_misconception": "ADD_NUM_DENOM",
        "skill_en": "Adding fractions with different denominators",
        "skill_ta": "வெவ்வேறு பகுதிகள் கொண்ட பின்னங்களைக் கூட்டுதல்",
        "prompt_en": "What is 1/2 + 1/3?",
        "prompt_ta": "1/2 + 1/3 இன் மதிப்பு என்ன?",
        "hint_en": "Make the denominators the same before you add.",
        "hint_ta": "கூட்டுவதற்கு முன் இரண்டு பகுதிகளையும் ஒன்றாக்குங்கள்.",
        "explain_en": "1/2 = 3/6 and 1/3 = 2/6, so 1/2 + 1/3 = 5/6.",
        "explain_ta": "1/2 = 3/6, 1/3 = 2/6. எனவே 1/2 + 1/3 = 5/6.",
        "figure": None,
        "options": [
            {"id": "A", "value": [5, 6], "correct": True, "misconception": None},
            {"id": "B", "value": [2, 5], "correct": False, "misconception": "ADD_NUM_DENOM"},
            {"id": "C", "value": [2, 3], "correct": False, "misconception": "IGNORE_COMMON_DENOM"},
            {"id": "D", "value": [2, 6], "correct": False, "misconception": "IGNORE_COMMON_DENOM"},
        ],
    },
    {
        "id": "D2",
        "target_misconception": "LARGER_DENOM_LARGER_FRAC",
        "skill_en": "Comparing unit fractions",
        "skill_ta": "அலகுப் பின்னங்களை ஒப்பிடுதல்",
        "prompt_en": "Which fraction is the largest?",
        "prompt_ta": "இவற்றில் மிகப் பெரிய பின்னம் எது?",
        "hint_en": (
            "The denominator tells you how many pieces the whole is cut into. "
            "More pieces means smaller pieces."
        ),
        "hint_ta": (
            "முழுமை எத்தனை துண்டுகளாகப் பிரிக்கப்பட்டது என்பதைப் பகுதி காட்டுகிறது. "
            "துண்டுகள் அதிகமானால், ஒவ்வொரு துண்டும் சிறியதாகும்."
        ),
        "explain_en": "1/3 is the largest because the whole is cut into the fewest pieces.",
        "explain_ta": "முழுமை மிகக் குறைந்த துண்டுகளாகப் பிரிக்கப்பட்டுள்ளதால் 1/3 மிகப் பெரியது.",
        "figure": None,
        "options": [
            {"id": "A", "value": [1, 8], "correct": False, "misconception": "LARGER_DENOM_LARGER_FRAC"},
            {"id": "B", "value": [1, 3], "correct": True, "misconception": None},
            {"id": "C", "value": [1, 6], "correct": False, "misconception": "LARGER_DENOM_LARGER_FRAC"},
            {"id": "D", "value": [1, 4], "correct": False, "misconception": "LARGER_DENOM_LARGER_FRAC"},
        ],
    },
    {
        "id": "D3",
        "target_misconception": "IGNORE_COMMON_DENOM",
        "skill_en": "Adding with a common denominator",
        "skill_ta": "பொதுப் பகுதி கண்டு பின்னங்களைக் கூட்டுதல்",
        "prompt_en": "What is 1/2 + 1/4?",
        "prompt_ta": "1/2 + 1/4 இன் மதிப்பு என்ன?",
        "hint_en": "Can you rewrite 1/2 as a fraction with denominator 4?",
        "hint_ta": "1/2 ஐப் பகுதி 4 கொண்ட பின்னமாக மாற்றி எழுத முடியுமா?",
        "explain_en": "1/2 = 2/4, so 1/2 + 1/4 = 2/4 + 1/4 = 3/4.",
        "explain_ta": "1/2 = 2/4. எனவே 1/2 + 1/4 = 2/4 + 1/4 = 3/4.",
        "figure": None,
        "options": [
            {"id": "A", "value": [2, 4], "correct": False, "misconception": "IGNORE_COMMON_DENOM"},
            {"id": "B", "value": [2, 6], "correct": False, "misconception": "ADD_NUM_DENOM"},
            {"id": "C", "value": [3, 4], "correct": True, "misconception": None},
            {"id": "D", "value": [2, 2], "correct": False, "misconception": "IGNORE_COMMON_DENOM"},
        ],
    },
    {
        "id": "D4",
        "target_misconception": "WHOLE_NUM_BIAS_EQUIV",
        "skill_en": "Recognising equivalent fractions",
        "skill_ta": "சமான பின்னங்களைக் கண்டறிதல்",
        "prompt_en": "Which fraction is equivalent to 1/2?",
        "prompt_ta": "1/2 இன் சமான பின்னம் எது?",
        "hint_en": "Multiply the numerator and the denominator by the same number.",
        "hint_ta": "தொகுதியையும் பகுதியையும் ஒரே எண்ணால் பெருக்குங்கள்.",
        "explain_en": "Multiply the numerator and denominator of 1/2 by 3 to get 3/6.",
        "explain_ta": "1/2 இன் தொகுதியையும் பகுதியையும் 3 ஆல் பெருக்கினால் 3/6 கிடைக்கும்.",
        "figure": None,
        "options": [
            {"id": "A", "value": [2, 3], "correct": False, "misconception": "WHOLE_NUM_BIAS_EQUIV"},
            {"id": "B", "value": [3, 4], "correct": False, "misconception": "WHOLE_NUM_BIAS_EQUIV"},
            {"id": "C", "value": [4, 5], "correct": False, "misconception": "WHOLE_NUM_BIAS_EQUIV"},
            {"id": "D", "value": [3, 6], "correct": True, "misconception": None},
        ],
    },
    {
        "id": "D5",
        "target_misconception": "INVERT_PART_WHOLE",
        "skill_en": "Writing a fraction from a picture",
        "skill_ta": "படத்திலிருந்து பின்னத்தை எழுதுதல்",
        "prompt_en": "This bar has 5 equal parts and 2 are shaded. What fraction of the bar is shaded?",
        "prompt_ta": (
            "இந்தப் பட்டையில் 5 சம பாகங்கள் உள்ளன; அவற்றில் 2 நிழலிடப்பட்டுள்ளன. "
            "பட்டையின் எந்தப் பின்னம் நிழலிடப்பட்டுள்ளது?"
        ),
        "hint_en": "The denominator counts all of the equal parts, not just the unshaded ones.",
        "hint_ta": "பகுதி, எல்லாச் சம பாகங்களையும் எண்ணுகிறது; நிழலிடப்படாதவற்றை மட்டும் அல்ல.",
        "explain_en": "2 parts are shaded out of 5 equal parts in all, so the fraction is 2/5.",
        "explain_ta": "மொத்தம் 5 சம பாகங்களில் 2 நிழலிடப்பட்டுள்ளன. எனவே பின்னம் 2/5.",
        "figure": {"parts": 5, "shaded": 2},
        "options": [
            {"id": "A", "value": [2, 3], "correct": False, "misconception": "INVERT_PART_WHOLE"},
            {"id": "B", "value": [2, 5], "correct": True, "misconception": None},
            {"id": "C", "value": [3, 2], "correct": False, "misconception": "INVERT_PART_WHOLE"},
            {"id": "D", "value": [3, 5], "correct": False, "misconception": "INVERT_PART_WHOLE"},
        ],
    },
]

# ---------------------------------------------------------------------------
# Remediation items (exactly one per misconception code)
# ---------------------------------------------------------------------------

REMEDIATION_QUESTIONS: dict[str, dict[str, Any]] = {
    "ADD_NUM_DENOM": {
        "id": "R_ADD_NUM_DENOM",
        "skill_en": "Adding same-size pieces",
        "skill_ta": "ஒரே அளவுத் துண்டுகளைக் கூட்டுதல்",
        "prompt_en": "Both pieces are quarters. What is 1/4 + 1/4?",
        "prompt_ta": "இரண்டு துண்டுகளும் கால் பங்குகள். 1/4 + 1/4 இன் மதிப்பு என்ன?",
        "hint_en": "Count the quarters. Does the size of each piece change when you put them together?",
        "hint_ta": "கால் பங்குகளை எண்ணுங்கள். சேர்க்கும்போது ஒவ்வொரு துண்டின் அளவும் மாறுமா?",
        "explain_en": "Two quarters make 2/4. The pieces are still quarters, so the denominator stays 4.",
        "explain_ta": "இரண்டு கால் பங்குகள் சேர்ந்தால் 2/4. துண்டுகள் இன்னும் கால் பங்குகளே; அதனால் பகுதி 4 ஆகவே இருக்கும்.",
        "figure": None,
        "options": [
            {"id": "A", "value": [2, 8], "correct": False},
            {"id": "B", "value": [2, 4], "correct": True},
            {"id": "C", "value": [1, 8], "correct": False},
        ],
    },
    "LARGER_DENOM_LARGER_FRAC": {
        "id": "R_LARGER_DENOM_LARGER_FRAC",
        "skill_en": "Comparing piece sizes",
        "skill_ta": "துண்டுகளின் அளவை ஒப்பிடுதல்",
        "prompt_en": (
            "One pizza is cut into 4 equal slices. An identical pizza is cut into 8 equal "
            "slices. Which single slice is bigger?"
        ),
        "prompt_ta": (
            "ஒரு பீட்சா 4 சம துண்டுகளாக வெட்டப்பட்டுள்ளது. அதே அளவுள்ள இன்னொரு பீட்சா "
            "8 சம துண்டுகளாக வெட்டப்பட்டுள்ளது. எந்த ஒரு துண்டு பெரியது?"
        ),
        "hint_en": "Imagine sharing one pizza with 4 friends, then with 8 friends.",
        "hint_ta": "ஒரு பீட்சாவை 4 நண்பர்களுடன் பகிர்வதையும், 8 நண்பர்களுடன் பகிர்வதையும் கற்பனை செய்யுங்கள்.",
        "explain_en": "Cutting into fewer pieces gives bigger pieces, so 1/4 is bigger than 1/8.",
        "explain_ta": "குறைவான துண்டுகளாக வெட்டினால் துண்டுகள் பெரியதாகும். எனவே 1/8 ஐ விட 1/4 பெரியது.",
        "figure": None,
        "options": [
            {"id": "A", "value": [1, 4], "correct": True},
            {"id": "B", "value": [1, 8], "correct": False},
            {
                "id": "C",
                "value": None,
                "text_en": "Both slices are the same size",
                "text_ta": "இரண்டு துண்டுகளும் ஒரே அளவு",
                "correct": False,
            },
        ],
    },
    "IGNORE_COMMON_DENOM": {
        "id": "R_IGNORE_COMMON_DENOM",
        "skill_en": "Finding a common denominator",
        "skill_ta": "பொதுப் பகுதி காணுதல்",
        "prompt_en": "To add 1/3 + 1/6, first rewrite 1/3 with denominator 6. What do you get?",
        "prompt_ta": "1/3 + 1/6 ஐக் கூட்ட, முதலில் 1/3 ஐப் பகுதி 6 கொண்ட பின்னமாக மாற்றுங்கள். என்ன கிடைக்கும்?",
        "hint_en": "What do you multiply 3 by to get 6? Do the same to the numerator.",
        "hint_ta": "3 ஐ எதால் பெருக்கினால் 6 கிடைக்கும்? அதே எண்ணால் தொகுதியையும் பெருக்குங்கள்.",
        "explain_en": "Multiply the numerator and denominator by 2: 1/3 = 2/6. Then 2/6 + 1/6 = 3/6.",
        "explain_ta": "தொகுதியையும் பகுதியையும் 2 ஆல் பெருக்கினால் 1/3 = 2/6. பிறகு 2/6 + 1/6 = 3/6.",
        "figure": None,
        "options": [
            {"id": "A", "value": [1, 6], "correct": False},
            {"id": "B", "value": [3, 6], "correct": False},
            {"id": "C", "value": [2, 6], "correct": True},
        ],
    },
    "WHOLE_NUM_BIAS_EQUIV": {
        "id": "R_WHOLE_NUM_BIAS_EQUIV",
        "skill_en": "Making equivalent fractions by multiplying",
        "skill_ta": "பெருக்கல் மூலம் சமான பின்னம் உருவாக்குதல்",
        "prompt_en": "Multiply the numerator and denominator of 2/3 by 2. Which equivalent fraction do you get?",
        "prompt_ta": "2/3 இன் தொகுதியையும் பகுதியையும் 2 ஆல் பெருக்குங்கள். கிடைக்கும் சமான பின்னம் எது?",
        "hint_en": "Work out 2 × 2 for the top and 3 × 2 for the bottom.",
        "hint_ta": "மேலே 2 × 2, கீழே 3 × 2 என்று கணக்கிடுங்கள்.",
        "explain_en": "2/3 = 4/6. Multiplying keeps the size the same; adding 1 or 2 to both would not.",
        "explain_ta": "2/3 = 4/6. பெருக்கினால் மதிப்பு மாறாது; இரண்டிற்கும் 1 அல்லது 2 ஐக் கூட்டினால் மதிப்பு மாறிவிடும்.",
        "figure": None,
        "options": [
            {"id": "A", "value": [4, 5], "correct": False},
            {"id": "B", "value": [4, 6], "correct": True},
            {"id": "C", "value": [3, 4], "correct": False},
        ],
    },
    "INVERT_PART_WHOLE": {
        "id": "R_INVERT_PART_WHOLE",
        "skill_en": "Counting all the equal parts",
        "skill_ta": "எல்லாச் சம பாகங்களையும் எண்ணுதல்",
        "prompt_en": "This bar has 4 equal parts and 1 is shaded. What fraction of the bar is shaded?",
        "prompt_ta": "இந்தப் பட்டையில் 4 சம பாகங்கள் உள்ளன; அவற்றில் 1 நிழலிடப்பட்டுள்ளது. பட்டையின் எந்தப் பின்னம் நிழலிடப்பட்டுள்ளது?",
        "hint_en": "The denominator is the total number of equal parts.",
        "hint_ta": "பகுதி என்பது மொத்தச் சம பாகங்களின் எண்ணிக்கை.",
        "explain_en": "1 shaded part out of 4 parts in all is 1/4.",
        "explain_ta": "மொத்தம் 4 பாகங்களில் 1 நிழலிடப்பட்டுள்ளது. எனவே பின்னம் 1/4.",
        "figure": {"parts": 4, "shaded": 1},
        "options": [
            {"id": "A", "value": [1, 3], "correct": False},
            {"id": "B", "value": [3, 4], "correct": False},
            {"id": "C", "value": [1, 4], "correct": True},
        ],
    },
}

TOTAL_DIAGNOSTIC = len(DIAGNOSTIC_QUESTIONS)

_DIAG_BY_ID = {q["id"]: q for q in DIAGNOSTIC_QUESTIONS}
_REM_BY_ID = {q["id"]: q for q in REMEDIATION_QUESTIONS.values()}

# Keys allowed to leave the server for a question / option.
_PUBLIC_QUESTION_KEYS = ("id", "skill_en", "skill_ta", "prompt_en", "prompt_ta", "hint_en", "hint_ta", "figure")
_PUBLIC_OPTION_KEYS = ("id", "value", "text_en", "text_ta")


def get_question(question_id: str) -> dict[str, Any] | None:
    return _DIAG_BY_ID.get(question_id) or _REM_BY_ID.get(question_id)


def find_option(question: dict[str, Any], option_id: str) -> dict[str, Any] | None:
    return next((o for o in question["options"] if o["id"] == option_id), None)


def correct_option(question: dict[str, Any]) -> dict[str, Any]:
    return next(o for o in question["options"] if o["correct"])


def public_question(question: dict[str, Any], stage: str, index: int) -> dict[str, Any]:
    """Return a sanitized copy safe to send to the browser (no answer keys)."""
    payload = {k: question.get(k) for k in _PUBLIC_QUESTION_KEYS}
    payload["stage"] = stage
    payload["index"] = index
    payload["total"] = TOTAL_DIAGNOSTIC
    payload["options"] = [
        {k: opt[k] for k in _PUBLIC_OPTION_KEYS if k in opt} for opt in question["options"]
    ]
    return payload


def misconception_labels(code: str) -> dict[str, str]:
    m = MISCONCEPTIONS[code]
    return {"code": code, "label_en": m["label_en"], "label_ta": m["label_ta"]}
