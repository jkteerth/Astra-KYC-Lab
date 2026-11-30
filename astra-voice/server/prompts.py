"""Agent lines in English, Hindi and Kannada.

Each Hindi/Kannada line has a native-script version (shown as a caption and spoken
by a native voice) and a romanised version. The romanised one is spoken by an
Indian-English voice when the browser has no Hindi/Kannada voice installed, so
the demo still sounds right on any machine with no keys set.
"""

LANGS = ("en", "hi", "kn")
LANG_NAMES = {"en": "English", "hi": "Hindi", "kn": "Kannada"}
SPEECH_LOCALES = {"en": "en-IN", "hi": "hi-IN", "kn": "kn-IN"}

# key -> lang -> (native, roman). English uses the same text for both.
P: dict = {
    "greeting": {
        "en": ("Hello {name}, this is Astra, the voice assistant from {business}.",) * 2,
        "hi": ("नमस्ते {name} जी, मैं {business} की ओर से Astra बोल रही हूँ।",
               "Namaste {name} ji, main {business} ki or se Astra bol rahi hoon."),
        "kn": ("ನಮಸ್ಕಾರ {name} ಅವರೇ, ನಾನು {business} ಕಡೆಯಿಂದ Astra ಮಾತನಾಡುತ್ತಿದ್ದೇನೆ.",
               "Namaskara {name} avare, naanu {business} kadeyinda Astra maatanaaduttiddene."),
    },
    "consent_ask": {
        "en": ("This call is recorded for KYC purposes. Can we continue? Please say yes or no.",) * 2,
        "hi": ("यह कॉल KYC के लिए रिकॉर्ड की जा रही है। क्या हम आगे बढ़ें? कृपया हाँ या ना बोलिए।",
               "Yeh call KYC ke liye record ki ja rahi hai. Kya hum aage badhein? Kripya haan ya na boliye."),
        "kn": ("ಈ ಕರೆಯನ್ನು KYC ಉದ್ದೇಶಕ್ಕಾಗಿ ರೆಕಾರ್ಡ್ ಮಾಡಲಾಗುತ್ತಿದೆ. ಮುಂದುವರಿಸೋಣವೇ? ದಯವಿಟ್ಟು ಹೌದು ಅಥವಾ ಇಲ್ಲ ಎಂದು ಹೇಳಿ.",
               "Ee kareyannu KYC uddeshakkaagi record maadalaaguttide. Munduvarisonave? Dayavittu houdu athava illa endu heli."),
    },
    "yesno_only": {
        "en": ("Please just say yes, or no.",) * 2,
        "hi": ("कृपया सिर्फ़ हाँ या ना बोलिए।", "Kripya sirf haan ya na boliye."),
        "kn": ("ದಯವಿಟ್ಟು ಹೌದು ಅಥವಾ ಇಲ್ಲ ಎಂದು ಮಾತ್ರ ಹೇಳಿ.", "Dayavittu houdu athava illa endu maatra heli."),
    },
    "refused": {
        "en": ("No problem, we will not continue. Thank you for your time. Goodbye.",) * 2,
        "hi": ("कोई बात नहीं, हम आगे नहीं बढ़ेंगे। आपके समय के लिए धन्यवाद। नमस्ते।",
               "Koi baat nahin, hum aage nahin badhenge. Aapke samay ke liye dhanyavaad. Namaste."),
        "kn": ("ಪರವಾಗಿಲ್ಲ, ನಾವು ಮುಂದುವರಿಸುವುದಿಲ್ಲ. ನಿಮ್ಮ ಸಮಯಕ್ಕೆ ಧನ್ಯವಾದಗಳು.",
               "Paravaagilla, naavu munduvarisuvudilla. Nimma samayakke dhanyavaadagalu."),
    },
    "thanks": {
        "en": ("Thank you.",) * 2,
        "hi": ("धन्यवाद।", "Dhanyavaad."),
        "kn": ("ಧನ್ಯವಾದಗಳು.", "Dhanyavaadagalu."),
    },
    "dob_ask": {
        "en": ("To confirm it is you, please tell me your date of birth.",) * 2,
        "hi": ("पहचान के लिए कृपया अपनी जन्म तिथि बताइए।", "Pehchaan ke liye kripya apni janm tithi bataiye."),
        "kn": ("ನಿಮ್ಮ ಗುರುತಿಗಾಗಿ, ದಯವಿಟ್ಟು ನಿಮ್ಮ ಹುಟ್ಟಿದ ದಿನಾಂಕ ಹೇಳಿ.",
               "Nimma gurutigaagi, dayavittu nimma huttida dinaanka heli."),
    },
    "dob_rephrase": {
        "en": ("Please say your date of birth like this: 15 March 1990.",) * 2,
        "hi": ("अपनी जन्म तिथि ऐसे बताइए: 15 मार्च 1990।", "Apni janm tithi aise bataiye: 15 March 1990."),
        "kn": ("ನಿಮ್ಮ ಹುಟ್ಟಿದ ದಿನಾಂಕವನ್ನು ಹೀಗೆ ಹೇಳಿ: 15 ಮಾರ್ಚ್ 1990.",
               "Nimma huttida dinaankavannu heege heli: 15 March 1990."),
    },
    "dob_options": {
        "en": ("Please say only the numbers: day, then month, then year.",) * 2,
        "hi": ("कृपया सिर्फ़ अंक बोलिए: दिन, फिर महीना, फिर साल।", "Kripya sirf ank boliye: din, phir mahina, phir saal."),
        "kn": ("ದಯವಿಟ್ಟು ಸಂಖ್ಯೆಗಳನ್ನು ಮಾತ್ರ ಹೇಳಿ: ದಿನ, ತಿಂಗಳು, ನಂತರ ವರ್ಷ.",
               "Dayavittu sankhyegalannu maatra heli: dina, tingalu, nantara varsha."),
    },
    "heard": {
        "en": ("I heard {value}.",) * 2,
        "hi": ("मैंने सुना {value}।", "Maine suna {value}."),
        "kn": ("ನಾನು ಕೇಳಿದ್ದು {value}.", "Naanu keliddu {value}."),
    },
    "match": {
        "en": ("That matches our records.",) * 2,
        "hi": ("यह हमारे रिकॉर्ड से मेल खाता है।", "Yeh hamare record se mel khaata hai."),
        "kn": ("ಇದು ನಮ್ಮ ದಾಖಲೆಗೆ ಹೊಂದುತ್ತದೆ.", "Idu namma daakhalege honduttade."),
    },
    "no_match": {
        "en": ("That does not match our records.",) * 2,
        "hi": ("यह हमारे रिकॉर्ड से मेल नहीं खाता।", "Yeh hamare record se mel nahin khaata."),
        "kn": ("ಇದು ನಮ್ಮ ದಾಖಲೆಗೆ ಹೊಂದುತ್ತಿಲ್ಲ.", "Idu namma daakhalege honduttilla."),
    },
    "pan_ask": {
        "en": ("Please tell me the last four digits of your PAN card.",) * 2,
        "hi": ("कृपया अपने PAN कार्ड के आख़िरी चार अंक बताइए।", "Kripya apne PAN card ke aakhri chaar ank bataiye."),
        "kn": ("ದಯವಿಟ್ಟು ನಿಮ್ಮ PAN ಕಾರ್ಡ್‌ನ ಕೊನೆಯ ನಾಲ್ಕು ಅಂಕೆಗಳನ್ನು ಹೇಳಿ.",
               "Dayavittu nimma PAN card na koneya naalku ankegalannu heli."),
    },
    "pan_rephrase": {
        "en": ("Please say the four numbers of your PAN card, one by one.",) * 2,
        "hi": ("कृपया PAN कार्ड के चार अंक एक-एक करके बोलिए।", "Kripya PAN card ke chaar ank ek ek karke boliye."),
        "kn": ("ದಯವಿಟ್ಟು PAN ಕಾರ್ಡ್‌ನ ನಾಲ್ಕು ಅಂಕೆಗಳನ್ನು ಒಂದೊಂದಾಗಿ ಹೇಳಿ.",
               "Dayavittu PAN card na naalku ankegalannu ondondaagi heli."),
    },
    "pan_options": {
        "en": ("Say only four digits, for example: 1, 2, 3, 4.",) * 2,
        "hi": ("सिर्फ़ चार अंक बोलिए, जैसे: 1, 2, 3, 4।", "Sirf chaar ank boliye, jaise: 1, 2, 3, 4."),
        "kn": ("ನಾಲ್ಕು ಅಂಕೆಗಳನ್ನು ಮಾತ್ರ ಹೇಳಿ, ಉದಾಹರಣೆಗೆ: 1, 2, 3, 4.",
               "Naalku ankegalannu maatra heli, udaaharanege: 1, 2, 3, 4."),
    },
    "verify_failed": {
        "en": ("Sorry, I could not verify your identity. A staff member from {business} will call you back. Goodbye.",) * 2,
        "hi": ("माफ़ कीजिए, हम आपकी पहचान की पुष्टि नहीं कर पाए। {business} से एक कर्मचारी आपको वापस कॉल करेंगे। नमस्ते।",
               "Maaf kijiye, hum aapki pehchaan ki pushti nahin kar paaye. {business} se ek karmachaari aapko wapas call karenge. Namaste."),
        "kn": ("ಕ್ಷಮಿಸಿ, ನಿಮ್ಮ ಗುರುತನ್ನು ದೃಢೀಕರಿಸಲು ಆಗಲಿಲ್ಲ. {business} ನಿಂದ ಸಿಬ್ಬಂದಿಯೊಬ್ಬರು ನಿಮಗೆ ಮತ್ತೆ ಕರೆ ಮಾಡುತ್ತಾರೆ.",
               "Kshamisi, nimma gurutannu dhrudheekarisalu aagalilla. {business} ninda sibbandiyobbaru nimage matte kare maaduttaare."),
    },
    "confirm_name": {
        "en": ("Your name in our records is {value}. Is this correct?",) * 2,
        "hi": ("हमारे रिकॉर्ड में आपका नाम {value} है। क्या यह सही है?", "Hamare record mein aapka naam {value} hai. Kya yeh sahi hai?"),
        "kn": ("ನಮ್ಮ ದಾಖಲೆಯಲ್ಲಿ ನಿಮ್ಮ ಹೆಸರು {value}. ಇದು ಸರಿಯೇ?", "Namma daakhaleyalli nimma hesaru {value}. Idu sariye?"),
    },
    "confirm_address": {
        "en": ("Your address in our records is {value}. Is this correct?",) * 2,
        "hi": ("हमारे रिकॉर्ड में आपका पता {value} है। क्या यह सही है?", "Hamare record mein aapka pata {value} hai. Kya yeh sahi hai?"),
        "kn": ("ನಮ್ಮ ದಾಖಲೆಯಲ್ಲಿ ನಿಮ್ಮ ವಿಳಾಸ {value}. ಇದು ಸರಿಯೇ?", "Namma daakhaleyalli nimma vilaasa {value}. Idu sariye?"),
    },
    "ask_correct_name": {
        "en": ("Okay. Please tell me your correct name.",) * 2,
        "hi": ("ठीक है। कृपया अपना सही नाम बताइए।", "Theek hai. Kripya apna sahi naam bataiye."),
        "kn": ("ಸರಿ. ದಯವಿಟ್ಟು ನಿಮ್ಮ ಸರಿಯಾದ ಹೆಸರು ಹೇಳಿ.", "Sari. Dayavittu nimma sariyaada hesaru heli."),
    },
    "ask_correct_address": {
        "en": ("Okay. Please tell me your correct address.",) * 2,
        "hi": ("ठीक है। कृपया अपना सही पता बताइए।", "Theek hai. Kripya apna sahi pata bataiye."),
        "kn": ("ಸರಿ. ದಯವಿಟ್ಟು ನಿಮ್ಮ ಸರಿಯಾದ ವಿಳಾಸ ಹೇಳಿ.", "Sari. Dayavittu nimma sariyaada vilaasa heli."),
    },
    "correction_repeat": {
        "en": ("I heard: {value}. Is that correct?",) * 2,
        "hi": ("मैंने सुना: {value}। क्या यह सही है?", "Maine suna: {value}. Kya yeh sahi hai?"),
        "kn": ("ನಾನು ಕೇಳಿದ್ದು: {value}. ಇದು ಸರಿಯೇ?", "Naanu keliddu: {value}. Idu sariye?"),
    },
    "correction_saved": {
        "en": ("Thank you, I have noted this for our staff to update.",) * 2,
        "hi": ("धन्यवाद, मैंने यह बदलाव हमारे स्टाफ़ के लिए नोट कर लिया है।",
               "Dhanyavaad, maine yeh badlaav hamare staff ke liye note kar liya hai."),
        "kn": ("ಧನ್ಯವಾದಗಳು, ಈ ಬದಲಾವಣೆಯನ್ನು ನಮ್ಮ ಸಿಬ್ಬಂದಿಗಾಗಿ ಗುರುತು ಮಾಡಿಕೊಂಡಿದ್ದೇನೆ.",
               "Dhanyavaadagalu, ee badalaavaneyannu namma sibbandigaagi gurutu maadikondiddene."),
    },
    "closing_ok": {
        "en": ("All your details are confirmed. Thank you, {name}. Have a good day. Goodbye.",) * 2,
        "hi": ("आपकी सारी जानकारी की पुष्टि हो गई है। धन्यवाद {name} जी, आपका दिन शुभ हो। नमस्ते।",
               "Aapki saari jaankari ki pushti ho gayi hai. Dhanyavaad {name} ji, aapka din shubh ho. Namaste."),
        "kn": ("ನಿಮ್ಮ ಎಲ್ಲಾ ವಿವರಗಳು ದೃಢೀಕರಿಸಲ್ಪಟ್ಟಿವೆ. ಧನ್ಯವಾದಗಳು {name} ಅವರೇ. ಶುಭ ದಿನ.",
               "Nimma ella vivaragalu dhrudheekarisalpattive. Dhanyavaadagalu {name} avare. Shubha dina."),
    },
    "closing_corrections": {
        "en": ("Thank you, {name}. Your details are confirmed, and our staff will check your correction. Goodbye.",) * 2,
        "hi": ("धन्यवाद {name} जी। आपकी जानकारी की पुष्टि हो गई है और आपका बदलाव हमारा स्टाफ़ जाँचेगा। नमस्ते।",
               "Dhanyavaad {name} ji. Aapki jaankari ki pushti ho gayi hai aur aapka badlaav hamara staff jaanchega. Namaste."),
        "kn": ("ಧನ್ಯವಾದಗಳು {name} ಅವರೇ. ನಿಮ್ಮ ವಿವರಗಳು ದೃಢೀಕರಿಸಲ್ಪಟ್ಟಿವೆ, ನಿಮ್ಮ ಬದಲಾವಣೆಯನ್ನು ನಮ್ಮ ಸಿಬ್ಬಂದಿ ಪರಿಶೀಲಿಸುತ್ತಾರೆ.",
               "Dhanyavaadagalu {name} avare. Nimma vivaragalu dhrudheekarisalpattive, nimma badalaavaneyannu namma sibbandi parisheelisuttaare."),
    },
    "handoff": {
        "en": ("Sure. I will ask a staff member from {business} to call you. Thank you. Goodbye.",) * 2,
        "hi": ("ज़रूर। मैं {business} के एक कर्मचारी को आपको कॉल करने के लिए कहूँगी। धन्यवाद, नमस्ते।",
               "Zaroor. Main {business} ke ek karmachaari ko aapko call karne ke liye kahungi. Dhanyavaad, namaste."),
        "kn": ("ಖಂಡಿತ. {business} ನ ಸಿಬ್ಬಂದಿಯೊಬ್ಬರು ನಿಮಗೆ ಕರೆ ಮಾಡುತ್ತಾರೆ. ಧನ್ಯವಾದಗಳು.",
               "Khanditha. {business} na sibbandiyobbaru nimage kare maaduttaare. Dhanyavaadagalu."),
    },
    "too_many": {
        "en": ("Sorry, I am having trouble understanding. A staff member will call you back. Goodbye.",) * 2,
        "hi": ("माफ़ कीजिए, मुझे समझने में दिक्कत हो रही है। एक कर्मचारी आपको वापस कॉल करेंगे। नमस्ते।",
               "Maaf kijiye, mujhe samajhne mein dikkat ho rahi hai. Ek karmachaari aapko wapas call karenge. Namaste."),
        "kn": ("ಕ್ಷಮಿಸಿ, ನನಗೆ ಅರ್ಥಮಾಡಿಕೊಳ್ಳಲು ಕಷ್ಟವಾಗುತ್ತಿದೆ. ಸಿಬ್ಬಂದಿಯೊಬ್ಬರು ನಿಮಗೆ ಮತ್ತೆ ಕರೆ ಮಾಡುತ್ತಾರೆ.",
               "Kshamisi, nanage arthamaadikollalu kashtavaaguttide. Sibbandiyobbaru nimage matte kare maaduttaare."),
    },
    "sorry_hear": {
        "en": ("Sorry, I couldn't hear you. Could you say that again?",) * 2,
        "hi": ("माफ़ कीजिए, आपकी आवाज़ नहीं आई। क्या आप फिर से बोल सकते हैं?",
               "Maaf kijiye, aapki awaaz nahin aayi. Kya aap phir se bol sakte hain?"),
        "kn": ("ಕ್ಷಮಿಸಿ, ನಿಮ್ಮ ಧ್ವನಿ ಕೇಳಿಸಲಿಲ್ಲ. ದಯವಿಟ್ಟು ಮತ್ತೊಮ್ಮೆ ಹೇಳುತ್ತೀರಾ?",
               "Kshamisi, nimma dhwani kelisalilla. Dayavittu mattomme helutteera?"),
    },
    "no_answer_end": {
        "en": ("I still can't hear you. We will call you again later. Goodbye.",) * 2,
        "hi": ("अभी भी आवाज़ नहीं आ रही। हम आपको बाद में फिर कॉल करेंगे। नमस्ते।",
               "Abhi bhi awaaz nahin aa rahi. Hum aapko baad mein phir call karenge. Namaste."),
        "kn": ("ಇನ್ನೂ ನಿಮ್ಮ ಧ್ವನಿ ಕೇಳಿಸುತ್ತಿಲ್ಲ. ನಾವು ನಂತರ ಮತ್ತೆ ಕರೆ ಮಾಡುತ್ತೇವೆ.",
               "Innoo nimma dhwani kelisuttilla. Naavu nantara matte kare maadutteve."),
    },
    "unclear": {
        "en": ("Sorry, I didn't understand.",) * 2,
        "hi": ("माफ़ कीजिए, मैं समझ नहीं पाई।", "Maaf kijiye, main samajh nahin paayi."),
        "kn": ("ಕ್ಷಮಿಸಿ, ನನಗೆ ಅರ್ಥವಾಗಲಿಲ್ಲ.", "Kshamisi, nanage arthavaagalilla."),
    },
    "lang_switched": {
        "en": ("Sure, let's continue in English.",) * 2,
        "hi": ("ठीक है, हिंदी में बात करते हैं।", "Theek hai, Hindi mein baat karte hain."),
        "kn": ("ಸರಿ, ಕನ್ನಡದಲ್ಲಿ ಮಾತನಾಡೋಣ.", "Sari, Kannadadalli maatanaadona."),
    },
}

MONTHS = {
    "en": ["January", "February", "March", "April", "May", "June", "July",
           "August", "September", "October", "November", "December"],
    "hi": ["जनवरी", "फ़रवरी", "मार्च", "अप्रैल", "मई", "जून", "जुलाई",
           "अगस्त", "सितंबर", "अक्टूबर", "नवंबर", "दिसंबर"],
    "kn": ["ಜನವರಿ", "ಫೆಬ್ರವರಿ", "ಮಾರ್ಚ್", "ಏಪ್ರಿಲ್", "ಮೇ", "ಜೂನ್", "ಜುಲೈ",
           "ಆಗಸ್ಟ್", "ಸೆಪ್ಟೆಂಬರ್", "ಅಕ್ಟೋಬರ್", "ನವೆಂಬರ್", "ಡಿಸೆಂಬರ್"],
}


def line(key: str, lang: str, **kw) -> dict:
    """Return {'text', 'roman', 'en'} for one prompt key, with values filled in.

    `value` may be a dict {lang: str, 'roman': str} for language-aware values
    such as dates; plain strings are used as-is.
    """
    lang = lang if lang in LANGS else "en"
    native, roman = P[key][lang]
    en = P[key]["en"][0]
    v = kw.pop("value", "")
    if isinstance(v, dict):
        v_native, v_roman, v_en = v.get(lang, v["en"]), v.get("roman", v["en"]), v["en"]
    else:
        v_native = v_roman = v_en = v
    return {
        "text": native.format(value=v_native, **kw),
        "roman": roman.format(value=v_roman, **kw),
        "en": en.format(value=v_en, **kw),
    }


def join(*parts: dict) -> dict:
    """Concatenate several `line()` results into one utterance."""
    return {k: " ".join(p[k] for p in parts) for k in ("text", "roman", "en")}


def format_date(day: int, month: int, year: int) -> dict:
    """Language-aware spoken date, e.g. {'en': '15 March 1990', 'kn': '15 ಮಾರ್ಚ್ 1990'}."""
    out = {lang: f"{day} {MONTHS[lang][month - 1]} {year}" for lang in LANGS}
    out["roman"] = out["en"]
    return out
