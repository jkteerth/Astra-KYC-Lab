"""Rule-based understanding for Kannada, Hindi, English and code-mixed speech.

No model and no key needed. Everything works on the text the speech recogniser
gives back, which may be native script (ಹೌದು, हाँ), romanised (houdu, haan) or a
mix ("haan, 21 MG Road").
"""

import re

KN_RANGE = ("ಀ", "೿")
DEVA_RANGE = ("ऀ", "ॿ")
_INDIC_DIGITS = str.maketrans("೦೧೨೩೪೫೬೭೮೯०१२३४५६७८९", "01234567890123456789")
_SPLIT = re.compile(r"[\s,.;:!?।|\"'()\[\]/\\\-–—]+")


def normalise(text: str) -> str:
    text = (text or "").translate(_INDIC_DIGITS).replace("‌", "").replace("‍", "")
    return text.strip().lower()


def tokens(text: str) -> list[str]:
    t = normalise(text).replace("’", "'")
    return [w.strip("'") for w in _SPLIT.split(t) if w.strip("'")]


def _is_kn(tok: str) -> bool:
    return any(KN_RANGE[0] <= c <= KN_RANGE[1] for c in tok)


# ---------------------------------------------------------------- yes / no
YES = {
    # English
    "yes", "yeah", "yea", "yep", "yup", "ya", "yah", "correct", "right", "sure", "ok", "okay",
    "fine", "absolutely", "definitely", "continue", "proceed", "alright", "true", "exactly",
    "certainly", "ahead", "course", "yess", "yesh", "haanji",
    # Hindi
    "हाँ", "हां", "हा", "हाँजी", "हांजी", "जी", "सही", "ठीक", "बिल्कुल", "बिलकुल", "चलिए", "जरूर", "ज़रूर",
    "haan", "han", "haa", "haanji", "hanji", "ji", "jee", "sahi", "theek", "thik", "bilkul", "chaliye", "zaroor",
    # Kannada
    "ಹೌದು", "ಹೌದ್", "ಹೌದೌದು", "ಹೂಂ", "ಹೂ", "ಹುಂ", "ಹಾ", "ಹಾಂ", "ಹಾಂಜಿ", "ಸರಿ", "ಸರಿಯಿದೆ", "ಸರಿಯಾಗಿದೆ", "ಓಕೆ", "ಖಂಡಿತ", "ಮುಂದುವರಿಸಿ",
    "houdu", "haudu", "howdu", "hodu", "hoon", "hu", "sari", "sariyide", "sariyagide", "khanditha", "munduvarisi",
}
NO = {
    "no", "nope", "nah", "not", "wrong", "incorrect", "never", "don't", "dont", "stop", "cancel",
    "नहीं", "नही", "ना", "न", "गलत", "ग़लत", "मत", "nahi", "nahin", "nai", "na", "galat", "mat",
    "ಇಲ್ಲ", "ಇಲ್ಲಾ", "ಇಲ್ಲಪ್ಪ", "ಇಲ್ಲರೀ", "ಇಲ್ರಿ", "ಬೇಡ", "ಬೇಡಾ", "ತಪ್ಪು", "ಸರಿಯಿಲ್ಲ",
    "illa", "illaa", "illappa", "ilri", "beda", "bedaa", "thappu", "tappu", "sariyilla",
}
_KN_ALL = {"ಎಲ್ಲ", "ಎಲ್ಲಾ", "ಎಲ್ಲವೂ"}  # "all", which also ends in ಲ್ಲ


def _is_no(tok: str) -> bool:
    if tok in NO:
        return True
    # Kannada negation is usually a suffix: ಸರಿಯಿಲ್ಲ, ಗೊತ್ತಿಲ್ಲ, ಹೊಂದುತ್ತಿಲ್ಲ
    return _is_kn(tok) and tok not in _KN_ALL and tok.endswith("ಿಲ್ಲ")


def yes_no(text: str) -> str | None:
    """'yes', 'no' or None. A negation anywhere wins ('sahi nahi', 'ಸರಿ ಇಲ್ಲ')."""
    toks = tokens(text)
    if any(_is_no(t) for t in toks):
        return "no"
    if any(t in YES for t in toks):
        return "yes"
    return None


# ---------------------------------------------------------------- human handoff
HUMAN = {
    "agent", "human", "manager", "officer", "executive", "representative", "operator",
    "इंसान", "व्यक्ति", "आदमी", "एजेंट", "अधिकारी", "मैनेजर", "insaan", "insan", "vyakti", "aadmi",
    "manushya", "manushyaru", "sibbandi", "adhikari",
}
_HUMAN_KN_PREFIX = ("ಮನುಷ್ಯ", "ಸಿಬ್ಬಂದಿ", "ಅಧಿಕಾರಿ", "ಏಜೆಂಟ್", "ಮ್ಯಾನೇಜರ್")


_HUMAN_WEAK = {"person", "someone", "somebody", "staff", "people"}
_HUMAN_VERBS = {"talk", "speak", "connect", "transfer", "want", "need", "real", "actual", "give", "put"}


def wants_human(text: str) -> bool:
    toks = tokens(text)
    if "customer" in toks and "care" in toks:
        return True
    if any(t in HUMAN or t.startswith(_HUMAN_KN_PREFIX) for t in toks):
        return True
    # "person" alone is too common ("yes, I am the right person"); require a request verb
    return any(t in _HUMAN_WEAK for t in toks) and any(t in _HUMAN_VERBS for t in toks)


# ---------------------------------------------------------------- "say that again?"
_REPEAT = {
    "repeat", "again", "pardon", "what", "sorry", "hello", "hallo", "hey", "huh", "come",
    "क्या", "दोबारा", "फिर", "हैलो", "हेलो", "हलो", "kya", "dobara", "phir", "fir",
    "ಏನು", "ಏನಂದ್ರಿ", "ಏನ್", "ಮತ್ತೊಮ್ಮೆ", "ಮತ್ತೆ", "ಹಲೋ", "enu", "enandri", "matte", "mattomme",
}


def wants_repeat(text: str) -> bool:
    """Short 'what? / say again / hello?' with no answer content."""
    toks = tokens(text)
    return 0 < len(toks) <= 5 and any(t in _REPEAT for t in toks) and yes_no(text) is None         and not parse_numbers(text)


def same_as_record(text: str, value: str) -> bool:
    """Customer repeated the value on record instead of saying yes ('Ramesh Kumar')."""
    heard = set(tokens(text))
    want = [t for t in tokens(value) if len(t) > 1]
    if not want or yes_no(text) == "no":
        return False
    return sum(t in heard for t in want) / len(want) >= 0.7


# ---------------------------------------------------------------- language
_LANG_WORDS = {
    "en": {"english", "इंग्लिश", "अंग्रेज़ी", "अंग्रेजी", "ಇಂಗ್ಲಿಷ್", "ಇಂಗ್ಲೀಷ್", "angrezi"},
    "hi": {"hindi", "हिंदी", "हिन्दी", "ಹಿಂದಿ", "ಹಿಂದಿಯಲ್ಲಿ"},
    "kn": {"kannada", "kannadalli", "कन्नड़", "कन्नड", "ಕನ್ನಡ", "ಕನ್ನಡದಲ್ಲಿ"},
}
_HI_HINTS = {"haan", "nahi", "nahin", "sahi", "theek", "thik", "mera", "meri", "hai", "hain",
             "bilkul", "galat", "kya", "aap", "mujhe", "naam", "pata", "haanji"}
_KN_HINTS = {"houdu", "haudu", "howdu", "illa", "beda", "sari", "nanna", "namma", "hesaru",
             "vilasa", "heli", "gottilla", "tappu", "thappu", "sariyide", "sariyilla"}
_EN_COMMON = {"yes", "my", "is", "the", "name", "address", "correct", "it", "i", "am", "that's",
              "that", "this", "please", "right", "wrong", "date", "birth", "you", "speak", "can",
              "okay", "sure", "what", "of", "and"}


def requested_lang(text: str) -> str | None:
    """Explicit 'speak in Hindi' style request (short utterances only)."""
    toks = tokens(text)
    if not toks or len(toks) > 7:
        return None
    for lang, words in _LANG_WORDS.items():
        if any(t in words or t.startswith("ಕನ್ನಡ") and lang == "kn" for t in toks):
            return lang
    return None


def detect_lang(text: str) -> str | None:
    """Best guess of the language a reply is in, or None if unsure."""
    t = normalise(text)
    kn = sum(KN_RANGE[0] <= c <= KN_RANGE[1] for c in t)
    hi = sum(DEVA_RANGE[0] <= c <= DEVA_RANGE[1] for c in t)
    if kn >= 2 and kn >= hi:
        return "kn"
    if hi >= 2:
        return "hi"
    toks = tokens(t)
    kn_h = sum(tok in _KN_HINTS for tok in toks)
    hi_h = sum(tok in _HI_HINTS for tok in toks)
    if kn_h > hi_h:
        return "kn"
    if hi_h > kn_h:
        return "hi"
    words = [tok for tok in toks if tok.isalpha()]
    if len(words) >= 3 and sum(w in _EN_COMMON for w in words) >= 2:
        return "en"
    return None


# ---------------------------------------------------------------- numbers
_UNITS = {
    "zero": 0, "oh": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
    "seven": 7, "eight": 8, "nine": 9,
    "first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5, "sixth": 6, "seventh": 7,
    "eighth": 8, "ninth": 9,
    # Hindi
    "शून्य": 0, "एक": 1, "दो": 2, "तीन": 3, "चार": 4, "पांच": 5, "पाँच": 5, "छह": 6, "छः": 6, "छे": 6,
    "सात": 7, "आठ": 8, "नौ": 9, "shunya": 0, "ek": 1, "teen": 3, "char": 4, "chaar": 4,
    "paanch": 5, "panch": 5, "chhe": 6, "chhah": 6, "saat": 7, "aath": 8, "nau": 9,
    # Kannada
    "ಸೊನ್ನೆ": 0, "ಒಂದು": 1, "ಎರಡು": 2, "ಮೂರು": 3, "ನಾಲ್ಕು": 4, "ಐದು": 5, "ಆರು": 6, "ಏಳು": 7,
    "ಎಂಟು": 8, "ಒಂಬತ್ತು": 9, "sonne": 0, "ondu": 1, "eradu": 2, "mooru": 3, "muru": 3,
    "naalku": 4, "nalku": 4, "aidu": 5, "aaru": 6, "elu": 7, "yelu": 7, "entu": 8, "yentu": 8,
    "ombattu": 9, "ombathu": 9,
}
_TEENS = {
    "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15,
    "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19,
    "tenth": 10, "eleventh": 11, "twelfth": 12, "thirteenth": 13, "fourteenth": 14,
    "fifteenth": 15, "sixteenth": 16, "seventeenth": 17, "eighteenth": 18, "nineteenth": 19,
    "दस": 10, "उन्नीस": 19, "das": 10, "unnees": 19, "unnis": 19, "ಹತ್ತು": 10, "hattu": 10,
    # Hindi 11-31 (irregular, so listed whole)
    "ग्यारह": 11, "बारह": 12, "तेरह": 13, "चौदह": 14, "पंद्रह": 15, "पन्द्रह": 15, "सोलह": 16,
    "सत्रह": 17, "अठारह": 18, "इक्कीस": 21, "बाईस": 22, "तेईस": 23, "चौबीस": 24, "पच्चीस": 25,
    "छब्बीस": 26, "सत्ताईस": 27, "अट्ठाईस": 28, "उनतीस": 29, "इकतीस": 31,
    "gyarah": 11, "barah": 12, "baarah": 12, "terah": 13, "chaudah": 14, "pandrah": 15,
    "solah": 16, "satrah": 17, "atharah": 18, "ikkees": 21, "baees": 22, "teis": 23,
    "chaubees": 24, "pachees": 25, "chhabbees": 26, "sattaees": 27, "atthaees": 28,
    "untees": 29, "iktees": 31,
    # Kannada 11-31
    "ಹನ್ನೊಂದು": 11, "ಹನ್ನೆರಡು": 12, "ಹದಿಮೂರು": 13, "ಹದಿನಾಲ್ಕು": 14, "ಹದಿನೈದು": 15,
    "ಹದಿನಾರು": 16, "ಹದಿನೇಳು": 17, "ಹದಿನೆಂಟು": 18, "ಹತ್ತೊಂಬತ್ತು": 19, "ಇಪ್ಪತ್ತೊಂದು": 21,
    "ಇಪ್ಪತ್ತೆರಡು": 22, "ಇಪ್ಪತ್ಮೂರು": 23, "ಇಪ್ಪತ್ತಮೂರು": 23, "ಇಪ್ಪತ್ನಾಲ್ಕು": 24, "ಇಪ್ಪತ್ತೈದು": 25,
    "ಇಪ್ಪತ್ತಾರು": 26, "ಇಪ್ಪತ್ತೇಳು": 27, "ಇಪ್ಪತ್ತೆಂಟು": 28, "ಇಪ್ಪತ್ತೊಂಬತ್ತು": 29, "ಮೂವತ್ತೊಂದು": 31,
    "hannondu": 11, "hanneradu": 12, "hadimooru": 13, "hadinalku": 14, "hadinaalku": 14,
    "hadinaidu": 15, "hadinaaru": 16, "hadinelu": 17, "hadinentu": 18, "hattombattu": 19,
    "ippattondu": 21, "ippatteradu": 22, "ippattaidu": 25, "moovattondu": 31,
}
_TENS = {
    "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70,
    "eighty": 80, "ninety": 90, "twentieth": 20, "thirtieth": 30,
    "बीस": 20, "तीस": 30, "चालीस": 40, "पचास": 50, "साठ": 60, "सत्तर": 70, "अस्सी": 80, "नब्बे": 90,
    "bees": 20, "tees": 30, "pachaas": 50, "saath": 60, "sattar": 70, "assi": 80, "nabbe": 90,
    "ಇಪ್ಪತ್ತು": 20, "ಮೂವತ್ತು": 30, "ippattu": 20, "moovattu": 30,
}
_SCALES = {"hundred": 100, "thousand": 1000, "सौ": 100, "हज़ार": 1000, "हजार": 1000,
           "sau": 100, "hazaar": 1000, "hazar": 1000}
_ORD_SUFFIX = re.compile(r"^(\d+)(st|nd|rd|th)$")


def parse_numbers(text: str) -> list[str]:
    """All numbers in the text, in order, as digit strings.

    Handles digits ('15', '0123', '15th'), English words incl. years ('nineteen ninety
    five', 'two thousand five'), basic Hindi/Kannada number words, and digit-by-digit
    speech ('one two three four' -> ['1','2','3','4']).
    """
    out: list[str] = []
    cur: int | None = None

    def flush():
        nonlocal cur
        if cur is not None:
            out.append(str(cur))
            cur = None

    for tok in tokens(text):
        m = _ORD_SUFFIX.match(tok)
        if m:
            tok = m.group(1)
        if tok.isdigit():
            flush()
            out.append(tok)
        elif tok in _SCALES:
            cur = (cur or 1) * _SCALES[tok]
        elif tok in _TENS:
            if cur is not None and cur >= 100 and cur % 100 == 0:
                cur += _TENS[tok]
            else:
                flush()
                cur = _TENS[tok]
        elif tok in _UNITS or tok in _TEENS:
            v = _UNITS[tok] if tok in _UNITS else _TEENS[tok]
            if cur is not None and v < 10 and cur >= 20 and cur % 10 == 0 and cur % 100 != 0:
                cur += v  # twenty + one
            elif cur is not None and cur >= 100 and cur % 100 == 0:
                cur += v  # nineteen hundred + five
            else:
                flush()
                cur = v
        elif tok == "and" and cur is not None and cur >= 100:
            continue
        else:
            flush()
    flush()

    # "nineteen ninety" -> 1990, "twenty twenty" -> 2020
    merged: list[str] = []
    i = 0
    while i < len(out):
        a = out[i]
        b = out[i + 1] if i + 1 < len(out) else None
        if a in ("19", "20") and b is not None and len(b) == 2 and 10 <= int(b) <= 99:
            merged.append(a + b)
            i += 2
        else:
            merged.append(a)
            i += 1
    return merged


def digit_string(text: str) -> str:
    return "".join(parse_numbers(text))


# ---------------------------------------------------------------- dates
_MONTH_WORDS: dict[str, int] = {}
for _i, _names in enumerate([
    ["january", "jan", "जनवरी", "ಜನವರಿ"],
    ["february", "feb", "फरवरी", "फ़रवरी", "ಫೆಬ್ರವರಿ", "ಫೆಬ್ರುವರಿ"],
    ["march", "mar", "मार्च", "ಮಾರ್ಚ್", "ಮಾರ್ಚ"],
    ["april", "apr", "अप्रैल", "ಏಪ್ರಿಲ್"],
    ["may", "मई", "ಮೇ"],
    ["june", "jun", "जून", "ಜೂನ್"],
    ["july", "jul", "जुलाई", "ಜುಲೈ"],
    ["august", "aug", "अगस्त", "ಆಗಸ್ಟ್", "ಆಗಸ್ಟ"],
    ["september", "sep", "sept", "सितंबर", "सितम्बर", "ಸೆಪ್ಟೆಂಬರ್"],
    ["october", "oct", "अक्टूबर", "अक्तूबर", "ಅಕ್ಟೋಬರ್"],
    ["november", "nov", "नवंबर", "नवम्बर", "ನವೆಂಬರ್"],
    ["december", "dec", "दिसंबर", "दिसम्बर", "ಡಿಸೆಂಬರ್"],
], start=1):
    for _n in _names:
        _MONTH_WORDS[_n] = _i


def find_month(text: str) -> int | None:
    for tok in tokens(text):
        if tok in _MONTH_WORDS:
            return _MONTH_WORDS[tok]
        if _is_kn(tok) or any(DEVA_RANGE[0] <= c <= DEVA_RANGE[1] for c in tok):
            # Kannada/Hindi add case endings: ಮಾರ್ಚ್‌ನಲ್ಲಿ
            for name, idx in _MONTH_WORDS.items():
                if len(name) >= 3 and not name.isascii() and tok.startswith(name):
                    return idx
    return None


def _compact_date(digits: str) -> list[str] | None:
    """'15031990' -> ['15','03','1990']; '19900315' -> ['15','03','1990']."""
    if len(digits) != 8:
        return None
    if 1900 <= int(digits[4:]) <= 2035:
        return [digits[:2], digits[2:4], digits[4:]]
    if 1900 <= int(digits[:4]) <= 2035:
        return [digits[6:], digits[4:6], digits[:4]]
    return None


def _expand_year(yy: int) -> int:
    """78 -> 1978, 05 -> 2005 (customers are adults, so at least ~15 years old)."""
    from datetime import date
    return 2000 + yy if 2000 + yy <= date.today().year - 15 else 1900 + yy


def check_dob(text: str, expected_iso: str) -> tuple[str, dict | str | None]:
    """Compare a spoken date of birth to 'YYYY-MM-DD', accepting any order.

    Returns (result, heard) where result is 'match', 'mismatch' or 'unclear'
    and heard is what we understood (for repeating back).
    """
    from .prompts import format_date

    ey, em, ed = (int(x) for x in expected_iso.split("-"))
    nums = parse_numbers(text)
    month = find_month(text)

    if month is None:
        single = [n for n in nums if len(n) == 1]
        if len(nums) == 1 and len(nums[0]) == 8:
            nums = _compact_date(nums[0]) or nums
        elif len(single) == len(nums) and len(nums) == 8:
            nums = _compact_date("".join(nums)) or nums

    ints = [int(n) for n in nums]
    years = [n for n in ints if 1900 <= n <= 2035]
    if not years:
        # two-digit year, always spoken last: "12 June 78", "12 06 78"
        if (month is not None and len(ints) == 2) or (month is None and len(ints) == 3):
            if 0 <= ints[-1] <= 99 and all(1 <= n <= 31 for n in ints[:-1]):
                ints[-1] = _expand_year(ints[-1])
                nums = [str(n) for n in ints]
                years = [ints[-1]]
    if not years:
        return "unclear", " ".join(nums) or None
    if len(years) > 1:
        return "unclear", " ".join(nums)  # several years: refuse to guess
    year = years[0]
    rest = list(ints)
    rest.remove(year)

    # Security: exactly one candidate date. Listing many numbers must not
    # brute-force a match, so extra numbers make the answer unclear.
    if month is not None:
        if len(rest) != 1 or not 1 <= rest[0] <= 31:
            return "unclear", None
        day = rest[0]
        ok = (year, month, day) == (ey, em, ed)
        return ("match" if ok else "mismatch"), format_date(day, month, year)

    if len(rest) != 2:
        return "unclear", " ".join(nums)
    a, b = rest
    # Spoken day/month order varies, so accept DD MM or MM DD (only these two readings).
    ok = year == ey and ((a, b) == (ed, em) or (a, b) == (em, ed))
    if ok:
        return "match", format_date(ed, em, ey)
    d, m = (b, a) if a <= 12 < b else (a, b)
    heard = format_date(d, m, year) if 1 <= m <= 12 and 1 <= d <= 31 else " ".join(nums)
    return "mismatch", heard


def check_pan_last4(text: str, expected: str) -> tuple[str, str | None]:
    digits = digit_string(text)
    if len(digits) != 4:  # exactly four digits; no guessing from longer strings
        return "unclear", (" ".join(digits) or None)
    got = digits
    return ("match" if got == expected else "mismatch"), " ".join(got)


# ---------------------------------------------------------------- corrections
_LEAD_FILLERS = YES | NO | {
    "it's", "its", "it", "is", "the", "actually", "my", "name", "address", "correct", "should",
    "be", "write", "please", "sorry", "i", "am", "and", "but", "that", "this",
    "मेरा", "मेरी", "नाम", "पता", "है", "सही", "वो", "यह", "mera", "meri", "naam", "pata", "hai",
    "ನನ್ನ", "ಹೆಸರು", "ವಿಳಾಸ", "ಸರಿಯಾದ", "nanna", "hesaru", "vilasa",
}


_TRAIL_FILLERS = {"है", "हैं", "hai", "hain", "ಆಗಿದೆ", "ಇದೆ", "ide", "aagide", "please", "only", "ಅಷ್ಟೇ"}


def correction_content(text: str) -> str:
    """Strip leading 'No, it's ...' style words, keeping the corrected value."""
    words = (text or "").split()
    while words and normalise(words[0]).strip(",.!?।") in _LEAD_FILLERS:
        words.pop(0)
    while words and normalise(words[-1]).strip(",.!?।") in _TRAIL_FILLERS:
        words.pop()
    return " ".join(words).strip(" ,.!?।")
