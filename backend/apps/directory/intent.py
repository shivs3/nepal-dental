"""
Turn "best dental implant clinic near Patan under NPR 50,000" into filters.

Rules over the site's own treatment and location names, so results are
predictable, need no outside service, and grow as editors add aliases.
"""
import re
from dataclasses import dataclass, field

NEPALI_DIGITS = str.maketrans('०१२३४५६७८९', '0123456789')
MONEY = r'(?:npr|nrs|rs|रु)?\.?\s*(\d[\d,]*(?:\.\d+)?)\s*(k|thousand|lakhs?|हजार|लाख)?\b'
CEILING = r'(?:under|below|less than|within|up ?to|max(?:imum)?|budget(?: of)?)'

FLAGS = [
    ('open_now', r'\bopen now\b|\bopen today\b|अहिले खुला'),
    ('emergency', r'\bemergency\b|\burgent\b|आपतकालीन'),
    ('weekend', r'\bweekends?\b|\bsaturdays?\b|शनिबार'),
    ('verified', r'\bverified\b'),
]
SORTS = [
    ('lowest_price', r'\bcheap(?:est)?\b|\baffordable\b|\blow(?:est)? (?:cost|price)\b|सस्तो'),
    ('rating', r'\bbest\b|\btop(?:[ -]rated)?\b|\bhighest rated\b|राम्रो|उत्कृष्ट'),
    ('most_reviewed', r'\bmost reviewed\b|\bpopular\b'),
]
STOPWORDS = {
    'find', 'show', 'me', 'a', 'an', 'the', 'in', 'at', 'near', 'nearby', 'around', 'for', 'of', 'to', 'with', 'and',
    'i', 'need', 'want', 'looking', 'clinic', 'clinics', 'dental', 'dentist', 'dentists', 'doctor', 'hospital',
    'treatment', 'price', 'prices', 'cost', 'costs', 'please', 'is', 'are', 'which', 'where', 'my', 'that', 'offer',
    'offers', 'offering', 'nepal', 'teeth', 'tooth', 'who', 'does', 'do', 'can', 'get', 'good', 'service', 'services',
    'दन्त', 'क्लिनिक', 'नेपाल', 'मा', 'को', 'दाँत', 'डाक्टर',
}


@dataclass
class Intent:
    treatment: object = None
    location: object = None
    near: bool = False
    near_me: bool = False
    price_min: int = None
    price_max: int = None
    sort: str = ''
    flags: list = field(default_factory=list)
    text: str = ''

    @property
    def understood(self):
        return bool(
            self.treatment or self.location or self.near_me or self.price_max or self.price_min or self.sort or self.flags
        )


def _amount(number, suffix):
    value = float(number.replace(',', ''))
    suffix = (suffix or '').rstrip('s')
    return int(value * {'k': 1e3, 'thousand': 1e3, 'हजार': 1e3, 'lakh': 1e5, 'लाख': 1e5}.get(suffix, 1))


def _names(obj):
    return [n.lower() for n in [obj.name, obj.name_ne, *(obj.aliases or [])] if n]


def _find(text, objects):
    """The object whose longest name appears in the text, and the text without that name."""
    options = sorted(((n, o) for o in objects for n in _names(o)), key=lambda item: -len(item[0]))
    for name, obj in options:
        # Nepali attaches case endings to the noun, so only English names need a closing boundary.
        pattern = rf'(?<!\w){re.escape(name)}' + (r'(?:e?s)?(?!\w)' if name.isascii() else r'\w*')
        match = re.search(pattern, text)
        if match:
            return obj, text[:match.start()] + ' ' + text[match.end():], match.start()
    return None, text, None


def parse(query, treatments, locations):
    intent = Intent()
    text = ' '.join(str(query or '')[:200].translate(NEPALI_DIGITS).lower().split())

    between = re.search(rf'(?:between|from)\s+{MONEY}\s*(?:and|to|-)\s*{MONEY}', text)
    ceiling = re.search(rf'{CEILING}\s+{MONEY}', text) or re.search(rf'{MONEY}\s*(?:भन्दा कम|सम्म)', text)
    if between:
        low, high = _amount(*between.group(1, 2)), _amount(*between.group(3, 4))
        intent.price_min, intent.price_max = min(low, high), max(low, high)
        text = text.replace(between.group(0), ' ')
    elif ceiling:
        intent.price_max = _amount(*ceiling.group(1, 2))
        text = text.replace(ceiling.group(0), ' ')

    near_me = re.search(r'\b(?:near(?:est)?|close)(?: to)? me\b|\bnearby\b|\bnearest\b|नजिकै?', text)
    if near_me:
        intent.near_me = True
        text = text.replace(near_me.group(0), ' ')

    for key, pattern in FLAGS:
        text, count = re.subn(pattern, ' ', text)
        if count:
            intent.flags.append(key)
    for key, pattern in SORTS:
        text, count = re.subn(pattern, ' ', text)
        if count and not intent.sort:
            intent.sort = key

    intent.location, text, start = _find(text, locations)
    if intent.location:
        intent.near = bool(re.search(r'\b(?:near|around|close to)\s*$', text[:start]))
        intent.near_me = False
    intent.treatment, text, _ = _find(text, treatments)

    intent.text = ' '.join(w for w in re.findall(r"[\w']+", text) if w not in STOPWORDS)
    return intent
