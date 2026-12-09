"""Rule-based language understanding used in offline mode and as a fallback when the LLM call fails."""
import re

from ..state import CATEGORIES

_OTHER = r"forgot (my )?password|password reset|reset (my )?password|account (is )?(locked|disabled)|locked out|permission|access rights|router|access point|firewall|new (laptop|device|computer)|enroll|phishing|security incident"
_AUTH = r"authenticat|incorrect (user|pass)|certificate|802\.1x|keeps? asking (me )?to sign in|login loop|sign[- ]?in (was )?rejected|credentials"
_NOINET = r"no internet|internet (is )?(not|isn'?t) working|websites?.*(not|won'?t|doesn'?t|can'?t).*(load|open)|pages? (time|timing) out|limited connectivity|connected (to wifi |to the wifi )?but|can'?t (browse|reach)|nothing loads"
_SLOW = r"slow|laggy|\blag\b|buffer|freez|drop|disconnect|unstable|intermittent|cuts? out|keeps? (going|cutting)"
_CONNECT = r"(can'?t|cannot|can not|unable to|won'?t|not able to|fail(s|ed)? to) (connect|join|get on)|not (showing|appearing|listed|visible)|won'?t join|no wifi|network not found|doesn'?t show up"


def classify(text: str):
    t = text.lower()
    for cat, pat in (("other", _OTHER), ("auth", _AUTH), ("no_internet", _NOINET), ("slow", _SLOW), ("connect", _CONNECT)):
        if re.search(pat, t):
            return cat
    return None


_DEVICE = re.compile(r"\b(windows( ?\d+)?|macbook( (air|pro))?|mac( ?os)?|iphone|ipad|android|pixel|samsung|chromebook|linux|ubuntu|thinkpad|dell|surface|laptop|phone|tablet|desktop|workstation)\b", re.I)
_LOC = re.compile(
    r"\b((on|at|in|near|from) (the |my )?(\w+ ){0,3}(floor|building|office|room|lobby|cafeteria|wing|area|desk|campus|site|hq|kitchen|lab)\b|(\d+(st|nd|rd|th)|first|second|third|fourth|fifth) floor|floor \d+|building \w+|conference room \w+|working from (the )?\w+ office)",
    re.I)
_START = re.compile(r"(since [\w :]+?(?=[.,;]|$| and )|started [\w :]+?(?=[.,;]|$| and )|\b\d+ (minutes?|hours?|days?|weeks?) ago|this (morning|afternoon)|yesterday|today|last (night|week)|earlier today)", re.I)
_ERR = re.compile(r"(?:error(?: message)?(?: says| reads| is|:)?|says|saying|message(?: is|:)?)\s*[\"“']([^\"”']+)[\"”']|[\"“]([^\"”]{6,80})[\"”]", re.I)
_UNKNOWN = re.compile(r"\b(i )?(don'?t know|dunno|not sure|no idea|idk|unsure)\b", re.I)

_OTHERS_YES = re.compile(
    r"(everyone|everybody|coworkers|co-workers|colleagues|others|several (people|of us|employees)|multiple (people|employees)|my team|whole (floor|team|office)|people (near|around|nearby|next to)|neighbou?rs|other (people|employees))[^.?!]{0,60}(also|same|too|affected|having|lost|down|can'?t|cannot|same problem|issues?|problems?)|(also|same)[^.?!]{0,30}(coworkers|colleagues|people|others)|(others|they|coworkers|colleagues|people) (are )?(also|having|seeing)|^(yes|yeah|yep|yup|they do|they are|several|a few|many)\b", re.I)
_OTHERS_NO = re.compile(r"(only|just) (me|my (laptop|device|phone|computer))|nobody else|no ?one else|(others|colleagues|coworkers|everyone else|people)( are| is)? (fine|ok|okay|working|not affected|unaffected)|^(no|nope|nah|just me|only me)\b|not that i know", re.I)


def parse_yes_no(text: str):
    t = text.strip()
    if _OTHERS_NO.search(t):
        return False
    if _OTHERS_YES.search(t):
        return True
    return None


def extract_intake(text: str, asking=None) -> dict:
    """Pull whatever intake fields are present in one employee message."""
    out = {}
    cat = classify(text)
    if cat:
        out["category"] = cat
    m = _DEVICE.findall(text)
    if m:
        words = []
        for g in _DEVICE.finditer(text):
            w = g.group(0)
            if w.lower() not in [x.lower() for x in words]:
                words.append(w)
        generic = {"laptop", "phone", "tablet", "desktop", "workstation"}
        if any(w.lower() not in generic for w in words):  # "phone" alone is not enough; ask for the OS/model
            out["device_os"] = " ".join(words)
    lm = _LOC.search(text)
    if lm:
        out["location"] = lm.group(0).strip()
    sm = _START.search(text)
    if sm:
        out["started"] = sm.group(0).strip()
    em = _ERR.search(text)
    if em:
        out["error_message"] = (em.group(1) or em.group(2)).strip()
    yn = parse_yes_no(text) if (asking == "others_affected" or re.search(r"coworker|colleague|others|everyone|nobody else|only me|team|people", text, re.I)) else None
    if yn is not None:
        out["others_affected"] = yn
    return out


def apply_asked_fallback(out: dict, text: str, asking):
    """If the employee answered the question we just asked but nothing parsed, store their raw answer."""
    if not asking or asking in out:
        return out
    if asking == "category":
        out["category"] = out.get("category") or _pick_category_by_number(text) or "other"
    elif asking == "others_affected":
        out["others_affected"] = "unknown"
    elif _UNKNOWN.search(text) and len(text.split()) <= 6:
        out[asking] = "unknown"
    else:
        out[asking] = text.strip()[:200]
    return out


def _pick_category_by_number(text: str):
    m = re.search(r"\b([1-4])\b", text)
    if m:
        return CATEGORIES[int(m.group(1)) - 1]
    return None


_HUMAN = re.compile(r"(talk|speak) to (a |an )?(person|human|technician|someone|agent)|real person|create (a )?ticket|open (a )?ticket|escalate|give up|call (it|someone)|need (a )?technician", re.I)
_NEG = re.compile(r"\b(still|nope|nah|not working|not work|didn'?t|doesn'?t|isn'?t|wasn'?t|same (issue|problem|error)|nothing (changed|happened)|no (change|luck|difference|improvement)|worse|failed|did not|does not)\b|^\s*no\b", re.I)
_OK = re.compile(r"\b(works?|working|worked|fixed|resolved|solved|connected|back online|back up|all good|better now|is up|loads? now|that did it)\b|^\s*(yes|yeah|yep|yup|ok|okay)\b", re.I)
_CANT = re.compile(r"can'?t find|cannot find|don'?t know how|not sure how|\bskip\b|unable to|can'?t do|don'?t have|no access|not allowed|don'?t see (the|that|an? )", re.I)


def classify_reply(text: str) -> str:
    """Interpret an answer to 'did that step fix it?'. Returns one of:
    others_affected | wants_human | not_resolved | resolved | cannot_do | unclear"""
    t = text.strip()
    if re.search(r"(everyone|everybody|coworkers|colleagues|others|several people|whole (floor|team))[^.?!]{0,40}(also|same|too|affected|having|lost|down|can'?t)", t, re.I) and not _OTHERS_NO.search(t):
        return "others_affected"
    if _HUMAN.search(t):
        return "wants_human"
    if _CANT.search(t):
        return "cannot_do"
    if _NEG.search(t):
        return "not_resolved"
    if _OK.search(t):
        return "resolved"
    return "unclear"


_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+")


def extract_contact(text: str) -> dict:
    out = {}
    em = _EMAIL.search(text)
    if em:
        out["email"] = em.group(0)
    rest = _EMAIL.sub(" ", text)
    rest = re.sub(r"(?i)\b(my name is|i am|i'm|this is|name|email|e-mail|and|my|is)\b[:,]?", " ", rest)
    rest = re.sub(r"[^A-Za-z.'\- ]", " ", rest).strip()
    words = rest.split()
    if re.fullmatch(r"(?i)(yes|no|nope|yeah|ok|okay|skip|thanks|thank you)", rest.strip()):
        words = []
    if 1 <= len(words) <= 5:
        out["name"] = " ".join(w.capitalize() if w.islower() else w for w in words)
    return out
