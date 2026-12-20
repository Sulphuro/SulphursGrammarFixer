"""
AutoPolish text engine. Pure Python, no dependencies.

polish(text, cfg) takes a chat message and returns the cleaned-up version:
  - capitalizes sentences, adds . ? ! at the end (keeps the one you typed)
  - dont -> don't, im -> I'm, a lone "i" -> "I", common typos, a/an, repeated words
  - expands abbreviations (tbh -> to be honest) and forces words like VC / DM into caps
"""

import re
from functools import lru_cache

LETTER = r"[^\W\d_]"
BEFORE = r"(?<![\w'’./&@#-])"
AFTER = r"(?![\w'’/&-]|\.\w)"

# ---------------------------------------------------------------- defaults

DEFAULT_ABBREVIATIONS_TEXT = "\n".join([
    "u=you", "ur=your", "urs=yours", "r=are", "y=why", "ya=you", "pls=please", "plz=please",
    "thx=thanks", "ty=thank you", "tysm=thank you so much", "np=no problem", "yw=you're welcome",
    "mb=my bad", "sry=sorry", "soz=sorry",
    "idk=I don't know", "ion=I don't", "iont=I don't", "ik=I know", "ikr=I know right",
    "idc=I don't care", "ig=I guess", "imo=in my opinion", "imho=in my humble opinion",
    "tbh=to be honest", "ngl=not gonna lie", "icl=I can't lie", "fr=for real", "frfr=for real for real",
    "istg=I swear to God", "ong=on God", "bffr=be for real",
    "rn=right now", "atm=at the moment", "tmrw=tomorrow", "gn=good night", "gm=good morning",
    "ttyl=talk to you later", "cya=see you", "bday=birthday",
    "bc=because", "bcs=because", "cuz=because", "coz=because", "b4=before", "abt=about",
    "tho=though", "doe=though", "thru=through", "w/=with", "w/o=without",
    "omw=on my way", "brb=be right back", "btw=by the way", "fyi=for your information",
    "ppl=people", "msg=message", "convo=conversation", "def=definitely", "obv=obviously",
    "prob=probably", "prolly=probably", "rlly=really", "rly=really", "ofc=of course",
    "wdym=what do you mean", "wym=what you mean", "hbu=how about you", "wbu=what about you",
    "wya=where you at", "wyd=what are you doing", "hru=how are you", "wsg=what's good",
    "sup=what's up", "hmu=hit me up", "lmk=let me know", "irl=in real life", "nvm=never mind",
    "smh=shaking my head", "gtg=got to go", "jk=just kidding", "afk=away from keyboard",
    "ggs=good games", "gl=good luck", "hf=have fun", "gc=group chat", "pfp=profile picture",
    "pov=point of view", "fomo=fear of missing out", "yolo=you only live once",
    "iykyk=if you know you know", "fasho=for sure", "fs=for sure",
    "k=okay", "kk=okay", "alr=alright", "aight=alright", "nd=and", "dat=that", "dis=this",
    "nun=nothing", "sumn=something", "smth=something", "tryna=trying to", "finna=going to",
    "gonna=going to", "wanna=want to", "gotta=got to", "lemme=let me", "gimme=give me",
    "kinda=kind of", "sorta=sort of", "outta=out of", "lotta=lot of", "dunno=don't know",
])

DEFAULT_ALWAYS_CAPS = (
    "vc, dm, pm, pc, tv, ai, gpu, cpu, ram, fps, usb, usa, uk, eu, faq, pdf, url, "
    "html, css, ui, ux, api, vpn, ssd, hdd, ceo, asap, eta, diy, gg, gfx, hcpd, npc, pvp, pve, rpg, fov"
)

BUILTIN_PREFIXES = [":"]   # ":)" and ":joy:" are left alone
BUILTIN_CAPS = ["gfx", "hcpd"]

DEFAULT_CUSTOM_WORDS = "\n".join([
    "dms=DMs", "discord=Discord", "youtube=YouTube", "iphone=iPhone", "github=GitHub",
    "tiktok=TikTok", "ios=iOS", "android=Android", "roblox=Roblox", "robux=Robux",
])

DEFAULTS = {
    "grammar": True,
    "abbreviations": True,
    "capitalize": True,
    "add_punctuation": True,
    "all_caps_exclaim": True,
    "guess_questions": True,
    "contractions": True,
    "fix_i": True,
    "typos": True,
    "fix_articles": True,
    "fix_repeats": True,
    "fix_spacing": True,
    "proper_nouns": True,
    "slang": True,
    "ranks": False,
    "commas": False,
    "abbreviation_list": DEFAULT_ABBREVIATIONS_TEXT,
    "always_caps": DEFAULT_ALWAYS_CAPS,
    "custom_words": DEFAULT_CUSTOM_WORDS,
    "ignore_prefixes": "/, !, ?, $, %, ;, :, .",
}

# ---------------------------------------------------------------- word lists

CONTRACTIONS = {
    "dont": "don't", "doesnt": "doesn't", "didnt": "didn't", "cant": "can't", "wont": "won't",
    "isnt": "isn't", "arent": "aren't", "wasnt": "wasn't", "werent": "weren't",
    "hasnt": "hasn't", "havent": "haven't", "hadnt": "hadn't",
    "wouldnt": "wouldn't", "couldnt": "couldn't", "shouldnt": "shouldn't", "mustnt": "mustn't",
    "wouldve": "would've", "couldve": "could've", "shouldve": "should've", "mightve": "might've",
    "im": "I'm", "ive": "I've",
    "youre": "you're", "youve": "you've", "youll": "you'll", "youd": "you'd",
    "theyre": "they're", "theyve": "they've", "theyll": "they'll", "theyd": "they'd",
    "weve": "we've", "hes": "he's", "shes": "she's", "itll": "it'll",
    "thats": "that's", "whats": "what's", "heres": "here's", "theres": "there's",
    "wheres": "where's", "whos": "who's", "hows": "how's",
    "aint": "ain't", "yall": "y'all",
    "dosent": "doesn't", "dident": "didn't", "hed": "he'd",
    "itd": "it'd", "thatll": "that'll", "thatd": "that'd",
    "whatll": "what'll", "whod": "who'd", "wholl": "who'll",
    "therell": "there'll", "mustve": "must've", "mightnt": "mightn't",
    "neednt": "needn't", "oclock": "o'clock", "everythings": "everything's",
    "everyones": "everyone's", "everybodys": "everybody's", "someones": "someone's",
    "somebodys": "somebody's", "nobodys": "nobody's", "anyones": "anyone's",
    "thatve": "that've", "whove": "who've", "whatre": "what're",
    "couldntve": "couldn't've", "wouldntve": "wouldn't've"
}

TYPOS = {
    "teh": "the", "hte": "the", "adn": "and", "taht": "that", "waht": "what", "jsut": "just",
    "abotu": "about", "yuo": "you", "thsi": "this", "wich": "which", "whihc": "which",
    "thier": "their", "becuase": "because", "becasue": "because", "beleive": "believe",
    "recieve": "receive", "recieved": "received", "recieving": "receiving",
    "definately": "definitely", "definitly": "definitely", "seperate": "separate",
    "seperately": "separately", "occured": "occurred", "occurence": "occurrence",
    "untill": "until", "wierd": "weird", "alot": "a lot", "goverment": "government",
    "tommorow": "tomorrow", "tomorow": "tomorrow", "accomodate": "accommodate",
    "neccessary": "necessary", "necesary": "necessary", "existance": "existence",
    "freind": "friend", "freinds": "friends", "publically": "publicly", "realy": "really",
    "rember": "remember", "remeber": "remember", "enviroment": "environment",
    "embarass": "embarrass", "greatful": "grateful", "happend": "happened",
    "independant": "independent", "knowlege": "knowledge", "noticable": "noticeable",
    "oppurtunity": "opportunity", "persistant": "persistent", "priviledge": "privilege",
    "refered": "referred", "succesful": "successful", "sucess": "success",
    "suprise": "surprise", "truely": "truly", "writting": "writing",
}

# These are fine without a full stop at the end of a message
NO_PERIOD_WORDS = {
    "lol", "lmao", "lmfao", "rofl", "xd", "haha", "hahaha", "hehe", "kek", "omg", "wtf", "idk",
    "ty", "thx", "gg", "brb",
}

A_BEFORE_VOWEL = re.compile(r"^(uni|use|usa|uti|eu|one|once|ubiq|ufo|ura)", re.I)
AN_BEFORE_CONSONANT = re.compile(r"^(hour|honest|honou?r|heir)", re.I)
ARTICLE_SKIP = {"is", "are", "was", "were", "and", "or", "in", "on", "at", "as", "it", "if", "to", "of", "a", "an"}

# "you've got it yet" is a question; "it isn't done yet" is not
YET_END = re.compile(r"\byet\W*$", re.I)
NEGATION = re.compile(r"\b(?:not|never|no|none|nothing|nobody|nowhere|nope|nah|\w+n['’]t)\b", re.I)


YOU_KNOW_WHAT = re.compile(r"^you know what\W*$", re.I)


def is_yet_question(plain):
    return (bool(YET_END.search(plain)) and not NEGATION.search(plain)) or bool(YOU_KNOW_WHAT.match(plain.strip()))


QUESTION = re.compile(
    r"^(?:"
    r"(?:what|why|how|who|where)\s+(?:is|are|was|were|do|does|did|can|could|will|would|should|about|happened|else|much|many|long|old|come)\b"
    r"|(?:what's|who's|where's|how's|whose)\b"
    r"|(?:do|does|did|can|could|are|is|was|were|will|would|should)\s+"
    r"(?:you|u|i|we|they|he|she|it|this|that|there|anyone|anybody|everyone|someone|these|those|my|your|the)\b"
    r")",
    re.I,
)

PROPER_NOUNS = re.compile(
    BEFORE + r"(monday|tuesday|wednesday|thursday|friday|saturday|sunday|january|february|april|june|july|"
    r"august|september|october|november|december|english|spanish|french|german|dutch|italian|japanese|"
    r"chinese|korean|russian|portuguese|arabic)" + AFTER,
    re.I,
)

REPEATS = re.compile(
    r"(?<![\w'’])(the|a|an|and|to|of|in|is|it|for|on|with|as|at|be|this|my|you|are|was|we|but|or|if)[ \t]+\1(?![\w'’])",
    re.I,
)

ARTICLES = re.compile(
    r"(?<![\w'’./-])(a|an)([ \t]+)(" + LETTER + r"(?:" + LETTER + r"|['’])+)", re.I
)

ABBREVIATION_BEFORE = re.compile(r"(?:^|[\s(])(?:e\.g|i\.e|vs|dr|mr|mrs|ms|st)$", re.I)

PROTECTED = re.compile(r"(?:https?://|www\.)\S+|@\w+|:\w{2,}:")

# ---------------------------------------------------------------- helpers


def _word_regex(keys):
    return re.compile(r"(?<![\w'’])(" + "|".join(re.escape(k) for k in keys) + r")(?![\w'’])", re.I)


CONTRACTION_RE = _word_regex(CONTRACTIONS)
# "its" -> "it's" only when the next word shows it means "it is" / "it has" (its a, its not, its been...)
# ambiguous words (ill / id / lets) are only fixed when the next word makes the meaning clear
CONTEXT_RULES = [
    (re.compile(r"(?<![\w'’])(id)(?=\s+(?:like|love|say|rather|be|have|never|prefer|want|think|guess|imagine|suggest|appreciate|probably|definitely|hate|need|take|give|just|also|always|still)(?![\w'’]))", re.I), "I'd"),
    (re.compile(r"(?<![\w'’])(lets)(?=\s+(?:do|see|get|try|make|not|just|play|talk|start|be|take|keep|all|hope|say|meet|chat|pretend|move|begin|stop|fix|think|figure|win|party|hang|check|look|run|finish|continue|order|eat|watch|go(?!\s+of\b))(?![\w'’]))", re.I), "let's"),
]
ITS_RE = re.compile(r"(?<![\w'’])(its)(?=\s+(?:\d|a|an|the|not|so|very|too|really|pretty|quite|just|still|also|only|always|never|now|been|got|going|gonna|getting|being|coming|doing|like|okay|ok|fine|good|bad|great|true|false|time|late|early|over|done|here|there|what|how|why|who|because|my|your|our|their|his|her|all|nice|cool|crazy|weird|hard|easy|fun|funny|worth|ridiculous|insane|me|you|us|him|them)(?![\w'’]))", re.I)
TYPO_RE = _word_regex(TYPOS)


@lru_cache(maxsize=32)
def parse_pairs(text):
    """'a=b' per line (commas also work) -> {'a': 'b'}"""
    out = {}
    for part in re.split(r"[\n\r]+", text or ""):
        i = part.find("=")
        if i < 1:
            continue
        key, value = part[:i].strip().lower(), part[i + 1:].strip()
        if key and value:
            out[key] = value
    return out


@lru_cache(maxsize=32)
def parse_list(text):
    return tuple(w.strip().lower() for w in re.split(r"[,\n]", text or "") if w.strip())


@lru_cache(maxsize=64)
def _pair_regex(keys):
    ordered = sorted(keys, key=len, reverse=True)
    return re.compile(BEFORE + "(" + "|".join(re.escape(k) for k in ordered) + ")" + AFTER, re.I)


def match_case(src, repl):
    if repl.startswith("I'"):
        # "IM" in all caps could mean something else, leave it
        return src if (len(src) > 1 and src == src.upper()) else repl
    if len(src) > 1 and src == src.upper():
        return repl.upper()
    if src[:1] != src[:1].lower():
        return repl[:1].upper() + repl[1:]
    return repl


def _cap(pre, word):
    # leave iPhone, eBay, camelCase alone
    if not word[:1].islower() or any(ch.isupper() for ch in word[1:]):
        return pre + word
    return pre + word[0].upper() + word[1:]


def expand_abbreviations(text, cfg):
    table = parse_pairs(cfg["abbreviation_list"])
    if not table:
        table = parse_pairs(DEFAULT_ABBREVIATIONS_TEXT)

    def repl(m):
        s = m.group(0)
        if len(s) == 2 and s == s.upper():  # MB, PM... probably a real acronym
            return s
        return match_case(s, table.get(s.lower(), s))

    return _pair_regex(tuple(table)).sub(repl, text)


# ---------------------------------------------------------------- slang + smart grammar (beta)
# BEGIN-BETA
SLANG = {"js": "just", "ima": "I'm going to", "sum": "something", "em": "them", "smt": "something",
         "yh": "yeah", "ye": "yeah", "gng": "gang", "d2": "D2", "whatevs": "whatever", "lwk": "low-key", "till": "until", "til": "until", "wsp": "What's poppin'", "ez": "easy",
         "asw": "as well", "cause": "because", "cgs": "congrats", "lowk": "low-key", "yea": "yeah", "etc": "etcetera", "lyk": "let you know", "tbf": "to be fair", "rip": "R.I.P.", "boutta": "about to", "ykw": "you know what", "apps": "applications", "p-ops": "Police Operations Staff", "pd": "Police Department"}
SLANG_RE = re.compile(r"(?<![\w'’./@#-])(" + "|".join(re.escape(k) for k in sorted(SLANG, key=len, reverse=True)) + r")(?![\w'’/-]|\.\w)", re.I)
SLANG_EXACT = {"p-ops", "pd"}   # always written exactly as given, whatever case they were typed in
SLANG_KEEP_CAPS = {"js", "sum", "em", "ye", "ez"}
# "cause" is slang for "because", but also a real word ("the cause of", "will cause problems", "a good cause")
CAUSE_PREV = {"the", "a", "an", "this", "that", "these", "those", "my", "your", "his", "her", "its", "their", "our", "no", "any",
              "every", "root", "main", "major", "primary", "underlying", "common", "good", "great", "worthy", "lost", "real",
              "true", "probable", "likely", "possible", "another", "same", "only", "one", "first", "final", "ultimate",
              "direct", "indirect", "which", "what", "whats", "will", "would", "could", "can", "cant", "cannot", "might",
              "may", "shall", "should", "must", "to", "not", "dont", "doesnt", "didnt", "wont", "wouldnt", "couldnt",
              "shouldnt", "thatll", "that'll", "itll", "it'll", "also"}
RIP_NEXT = {"current", "currents", "tide", "tides", "protocol", "routing", "version"}   # only capital RIP is "rest in peace"
CAUSE_NEXT = {"and", "effect", "effects", "for", "behind"}
SUM_PREV = {"the", "a", "an", "this", "that", "their", "its", "his", "her", "my", "our", "your", "large", "small",
            "whole", "total", "full", "same", "exact", "huge", "tidy", "round", "lump", "one", "no"}
SUM_NEXT = {"of", "up", "total", "is", "was", "are", "were", "to", "from", "over", "and"}
ILL_PREV = {"feel", "feels", "felt", "feeling", "am", "is", "are", "was", "were", "be", "been", "being", "get", "gets", "got", "getting", "become", "becomes", "became", "fall", "falls", "fell", "so", "very", "too", "really", "look", "looks", "looked", "seem", "seems", "seemed", "sound", "sounds", "quite", "pretty", "mentally", "terminally", "critically", "seriously", "gravely", "deathly", "the", "an", "his", "her", "their", "my", "your", "our", "he", "she", "they", "we", "you", "it", "who", "that", "how", "i'm", "im", "he's", "she's", "it's", "they're", "we're", "you're"}
ILL_NEXT = {"person", "people", "health", "effects", "fortune", "omen", "wind", "feeling", "feelings", "will", "treatment", "at", "ease"}
ILL_RE = re.compile(r"(?<![\w'’])ill(?![\w'’])", re.I)
EM_NEXT = {"dash", "dashes", "space", "spaces"}
TILL_PREV = {"the", "a", "an", "cash", "to", "my", "your", "our", "their", "his", "her", "this", "that"}
JS_NEXT = {"is", "was", "are", "has", "file", "files", "code", "framework", "library", "project", "error", "script", "scripts", "bundle", "module", "runtime"}


def _prev_word(s, pos):
    m = re.search(r"([\w'’]+)\W*$", s[:pos])
    return m.group(1).lower() if m else ""


def _next_word(s, pos):
    m = re.match(r"\W*([\w'’]+)", s[pos:])
    return m.group(1).lower() if m else ""


def fix_ill(text):
    """ill -> I'll, except when it clearly means sick (feel ill, an ill person)."""
    def rep(m):
        if _prev_word(text, m.start()) in ILL_PREV or _next_word(text, m.end()) in ILL_NEXT:
            return m.group(0)
        return match_case(m.group(0), "I'll")
    return ILL_RE.sub(rep, text)

# police ranks (roleplay) - only when the Police ranks switch is on
# Any capitalization works ("sgt", "Sgt", "SGT"), except CoP, which only counts when written exactly "CoP".
# Short ones that are also normal words (con, com, ac, dc, po, rec, col, maj, ins) only convert in
# capitals, or after a cue like "a con", "was a con", "ex rec" so "pros and cons" or "the ac" are left alone.
RANKS = {"REC": "Recruit", "PO": "Police Officer", "CON": "Constable", "CPL": "Corporal", "SGT": "Sergeant",
         "LT": "Lieutenant", "CPT": "Captain", "MAJ": "Major", "COL": "Colonel", "CDR": "Commander",
         "D/COM": "Deputy Commissioner", "COM": "Commissioner", "SUPT": "Superintendent",
         "CR": "Chief Rank", "CRS": "Chief Ranks", "C/SUPT": "Chief Superintendent", "CSUPT": "Chief Superintendent", "D/INS": "Deputy Inspector",
         "INS": "Inspector", "C/INS": "Chief Inspector", "CINS": "Chief Inspector", "DC": "Deputy Chief",
         "AC": "Assistant Chief", "COP": "Chief of Police"}
RANK_RE = re.compile(r"(?<![\w'’/.@-])(" + "|".join(re.escape(k) for k in sorted(RANKS, key=len, reverse=True)) + r")(?![\w'’/@-]|\.\w)", re.I)
RANK_AMBIGUOUS = {"AC", "DC", "PO", "CON", "COM", "INS", "REC", "COL", "MAJ"}   # also real words/abbreviations
RANK_CUES = {"a", "an", "as", "ex", "former", "new", "acting", "became", "become", "promoted", "called", "named",
             "was", "were", "am", "im", "i'm", "i’m", "youre", "you're", "you’re", "ur", "hes", "he's", "he’s",
             "shes", "she's", "she’s", "we're", "we’re", "theyre", "they're", "they’re"}
RANK_SKIP_NEXT = {"PO": {"box", "boxes"}, "AC": {"unit", "units", "current", "adapter", "power", "repair", "vent", "system"},
                  "DC": {"comics", "universe", "metro", "area"}, "CON": {"artist", "artists", "man", "men", "game", "job", "trick", "queso"},
                  "INS": {"and"}, "REC": {"center", "centre", "room", "league", "hall", "field", "team"}}


def fix_ranks(text):
    def rep(m):
        k = m.group(1)
        u = k.upper()
        if u == "COP":
            return "Chief of Police" if k == "CoP" else k   # cop / COP / Cop are just cops
        ambiguous = u in RANK_AMBIGUOUS
        ls = text.rfind("\n", 0, m.start()) + 1
        le = text.find("\n", m.end())
        line = text[ls:le if le >= 0 else len(text)]
        alone = re.fullmatch(r"\s*(?:[*\-•>]|\d+[.)])?\s*" + re.escape(k) + r"\s*[.,!?:;]*\s*", line) is not None
        if ambiguous and not alone:
            if _next_word(text, m.end()) in RANK_SKIP_NEXT.get(u, ()):
                return k
            if k != u and _prev_word(text, m.start()) not in RANK_CUES:
                return k
        start = max(text.rfind(ch, 0, m.start()) for ch in ".!?\n")
        ends = [i for i in (text.find(ch, m.end()) for ch in ".!?\n") if i >= 0]
        sentence = text[start + 1:min(ends) if ends else len(text)]
        shouting = len(re.findall(r"[A-Za-z]", sentence)) >= 4 and sentence == sentence.upper()
        if shouting and ambiguous:
            return k   # "I LOVE MY AC" is not "Assistant Chief"
        return RANKS[u].upper() if shouting else RANKS[u]
    return RANK_RE.sub(rep, text)


VETCON_RE = re.compile(r"(?<![\w'’./@#-])vet\s*/?\s*con(?![\w'’/-]|\.\w)", re.I)


def fix_slang(text):
    text = VETCON_RE.sub("VET/CON", text)   # vet con / vetcon / vet/con

    def rep(m):
        w = m.group(1)
        k = w.lower()
        if len(w) > 1 and w == w.upper() and k in SLANG_KEEP_CAPS:
            return w
        prev, nxt = _prev_word(text, m.start()), _next_word(text, m.end())
        if k == "sum" and (prev in SUM_PREV or nxt in SUM_NEXT or re.match(r"\s*\d", text[m.end():])):
            return w
        if k == "em" and (nxt in EM_NEXT or re.search(r"\d\s*$", text[:m.start()])):
            return w
        if k in ("till", "til") and prev in TILL_PREV:
            return w
        if k == "js" and nxt in JS_NEXT:
            return w
        if k == "ye" and nxt in ("olde", "of"):
            return w
        if k == "yea" and (nxt == "nay" or prev == "nay" or re.match(r"\s+or\s+nay\b", text[m.end():], re.I)):
            return w   # "yea or nay"
        if k == "rip" and (w != "RIP" or nxt in RIP_NEXT):
            return w
        if k == "cause":
            if prev in CAUSE_PREV or nxt in CAUSE_NEXT:
                return w
            if nxt == "of" and re.search(r"(?:^|[.!?\n])\s*$", text[:m.start()]):
                return w   # "Cause of death ..." at the start of a sentence is the noun
        if k in SLANG_EXACT:
            return SLANG[k]
        return match_case(w, SLANG[k])
    text = SLANG_RE.sub(rep, text)
    text = re.sub(r"R\.I\.P\.(?=[,!?;:])", "R.I.P", text)   # RIP! -> R.I.P!
    return re.sub(r"R\.I\.P\.\.(?!\.)", "R.I.P.", text)     # RIP. -> R.I.P.


_B = r"(?<![\w'’])"
_E = r"(?![\w'’])"
_TO_VERBS = ("go|be|get|see|do|have|leave|say|know|tell|try|make|take|stop|wait|work|eat|sleep|run|play|buy|pay|find|"
             "ask|hear|check|fix|use|call|come|talk|give|keep|move|start|finish|learn|study|write|read|clean|show|"
             "watch|help|think|admit|stay|figure|win|lose|change|look|let|put|bring|send|text|meet|remember|worry|"
             "choose|decide|focus")

# (pattern, template)  - {1} is the first group; flags: ignore case + multiline
BETA_SWAPS = [
    (_B + r"(should|could|would|must|might)[ \t]+of" + _E, "{1}'ve"),
    (_B + r"your[ \t]+(welcome|going|gonna|not|so|very|getting|coming|always|never|just|still|really|already|a|an|the|such)" + _E, "you're {1}"),
    (_B + r"your[ \t]+(right|wrong)(?=[ \t]*(?:[.,!?]|$)|[ \t]+(?:about|again|as|but|and|so|that|because|though|too|on)" + _E + ")", "you're {1}"),
    (_B + r"their[ \t]+(is|are|was|were)" + _E, "there {1}"),
    (_B + r"(?:their|there)[ \t]+(going|gonna|being|doing|getting|coming|not)" + _E, "they're {1}"),
    (_B + r"(more|less|rather|other|better|worse|bigger|smaller|faster|slower|higher|lower|older|younger|easier|harder|"
          r"larger|longer|shorter|cheaper|stronger|taller|louder|greater)[ \t]+then" + _E, "{1} than"),
    (_B + r"(he|she|it)[ \t]+don'?t" + _E, "{1} doesn't"),
    (_B + r"(you|we|they)[ \t]+was" + _E, "{1} were"),
    (_B + r"me[ \t]+to(?=[ \t]*(?:[.!?]|$))", "me too"),
    (_B + r"irregardless" + _E, "regardless"),
    (_B + r"supposably" + _E, "supposedly"),
    (_B + r"expresso" + _E, "espresso"),
    (_B + r"could[ \t]+care[ \t]+less" + _E, "couldn't care less"),
    (_B + r"for[ \t]+all[ \t]+intensive[ \t]+purposes" + _E, "for all intents and purposes"),
    (_B + r"nip[ \t]+it[ \t]+in[ \t]+the[ \t]+butt" + _E, "nip it in the bud"),
    (_B + r"who's[ \t]+(car|phone|house|book|turn|fault|idea|bag|dog|cat|name|team|account|server|channel|room|game)" + _E, "whose {1}"),
    (_B + r"there[ \t]+is[ \t]+(a[ \t]+few|a[ \t]+couple|many|several|two|three|four|five|lots[ \t]+of)" + _E, "there are {1}"),
    (_B + r"there[ \t]+was[ \t]+(a[ \t]+few|a[ \t]+couple|many|several|two|three|four|five|lots[ \t]+of)" + _E, "there were {1}"),
    (_B + r"(everyone|everybody|everything|nobody|nothing)[ \t]+are" + _E, "{1} is"),
    (_B + r"(everyone|everybody|everything|nobody|nothing)[ \t]+were" + _E, "{1} was"),
]
BETA_SWAPS = [(re.compile(p, re.I | re.M), t) for p, t in BETA_SWAPS]

AUX = {"have", "has", "had", "would", "could", "should", "might", "must", "will", "can", "do", "does", "did",
       "shall", "may"}
PERFECT_RE = re.compile(_B + r"(I|we|you|they|he|she)[ \t]+(seen|been)" + _E, re.I)
GOT_RE = re.compile(
    _B + r"(I|we|you|they|he|she)[ \t]+got[ \t]+(it|this|that|them|nothing|something|everything|enough|no|plenty|"
    r"a[ \t]+lot|a[ \t]+way|a[ \t]+feeling|a[ \t]+problem|a[ \t]+question|an[ \t]+idea|a[ \t]+plan|a[ \t]+point|"
    r"to[ \t]+(?:" + _TO_VERBS + "))" + _E, re.I)
PAST_MARKERS = re.compile(r"(?<![\w'’])(yesterday|ago|last|earlier|then|when|after|before|once|from)(?![\w'’])", re.I)
GOT_NEXT_SKIP = {"wrong", "right", "back", "from", "off", "out", "away", "down", "in"}

INTRO = {"however", "anyway", "anyways", "honestly", "actually", "basically", "obviously", "unfortunately", "luckily",
         "fortunately", "meanwhile", "personally", "seriously", "sadly", "hopefully", "clearly", "ultimately", "overall",
         "otherwise", "therefore", "thus", "instead", "finally", "firstly", "secondly", "thirdly", "hey", "hi", "hello"}
INTRO_SUBJ = {"yeah", "yes", "yep", "nah", "nope", "no", "okay", "ok", "well", "sure", "sorry", "thanks"}
SUBJ_START = {"i", "i'm", "i've", "i'll", "i'd", "we", "we're", "we've", "we'll", "you", "you're", "you've", "you'll",
              "he", "he's", "she", "she's", "they", "they're", "they've", "it", "it's", "that", "that's", "this",
              "there", "there's", "let's", "my"}
VOCATIVE = {"guys", "everyone", "everybody", "man", "bro", "dude", "mate", "bruh", "folks", "fam"}
SUBORDINATORS = {"if", "when", "while", "although", "though", "since", "after", "before", "once", "unless",
                 "whenever", "because", "until"}
NOM = {"i", "we", "he", "she", "they"}
NOM_NEEDS_AUX = {"you", "it"}
AUX_NEXT = {"will", "would", "can", "could", "should", "might", "must", "may", "shall", "need", "have", "had", "are",
            "were", "do", "don't", "can't", "won't", "'ll"}
COMPLEMENT_PREV = {"say", "said", "says", "think", "thought", "know", "knew", "hope", "believe", "feel", "felt",
                   "guess", "wish", "bet", "see", "saw", "realize", "mean", "means", "show", "shows", "remember",
                   "understand", "understood", "wonder", "wondered", "that", "whether", "how", "why", "what", "who",
                   "where", "which", "and", "but", "or", "than", "because", "if", "when", "while", "to", "of", "is",
                   "was", "are", "were", "be", "been"}
TELL_VERBS = {"told", "tell", "tells", "asked", "ask", "showed", "show", "promise", "promised", "convinced",
              "assure", "assured"}
RUNON_ADV = {"now", "later", "today", "tonight", "tomorrow", "yesterday", "anyway", "anyways", "again"}
RUNON_SUBJ = {"i", "we", "he", "she", "they"}
BUT_PREV_SKIP = {"nothing", "anything", "everything", "all", "anyone", "everyone", "nobody", "none"}
SO_PREV_SKIP = {"just", "only", "not", "even", "and", "or", "but", "so", "such", "said", "say", "says", "think", "thought",
                "guess", "hope", "believe", "know", "knew", "told"}
BUT_NEXT = {"i", "we", "you", "he", "she", "they", "it", "there", "this", "that", "my", "your", "the", "our", "his",
            "her", "their", "a", "an", "now"}
SO_NEXT = {"i", "we", "he", "she", "they", "it", "there", "you"}
PURPOSE_AUX = {"could", "can", "would", "might", "may", "will"}
TOKEN_RE = re.compile(r"[\w'’]+|[^\w\s]")


def _is_word(t):
    return bool(re.match(r"[\w'’]", t))


def _base(w):
    return re.split(r"['’]", w.lower())[0]


def _case_first(src, out):
    return out[:1].upper() + out[1:] if src[:1].isupper() else out


def _swap_sentence(s):
    for rx, tmpl in BETA_SWAPS:
        s = rx.sub(lambda m, t=tmpl: _case_first(m.group(0), re.sub(r"\{1\}", m.group(1) if m.lastindex else "", t)), s)

    def perfect(m):
        if _prev_word(s, m.start()) in AUX:
            return m.group(0)
        who = m.group(1)
        return who + ("'s " if who.lower() in ("he", "she") else "'ve ") + m.group(2)
    s = PERFECT_RE.sub(perfect, s)

    def got(m):
        if _prev_word(s, m.start()) in AUX or PAST_MARKERS.search(s) or _next_word(s, m.end()) in GOT_NEXT_SKIP:
            return m.group(0)
        who = m.group(1)
        return who + ("'s got " if who.lower() in ("he", "she") else "'ve got ") + m.group(2)
    return GOT_RE.sub(got, s)


def _commas_sentence(s):
    toks = list(TOKEN_RE.finditer(s))
    n = len(toks)
    words = [t.group(0).lower() for t in toks]
    isw = [_is_word(t.group(0)) for t in toks]
    f = next((i for i in range(n) if isw[i]), None)
    if f is None:
        return s
    ins = set()  # a comma goes right after token i

    def run(i, j):  # tokens i..j-1 are all words
        return all(isw[k] for k in range(i, j))

    # 1. intro words / yes / okay / well ...
    if f + 1 < n and isw[f + 1]:
        w, nxt = words[f], words[f + 1]
        if w in ("hey", "hi", "hello") and nxt in VOCATIVE:
            if f + 2 < n and isw[f + 2]:
                ins.add(f + 1)
        elif w in INTRO and not (w in ("hey", "hi", "hello") and nxt == "there"):
            ins.add(f)
        elif w in INTRO_SUBJ and nxt in SUBJ_START:
            ins.add(f)
        elif w == "thanks" and nxt in VOCATIVE:
            ins.add(f)
        elif w == "thank" and nxt == "you" and f + 2 < n and words[f + 2] in VOCATIVE:
            ins.add(f + 1)

    # 2. "If you come I will go" -> "If you come, I will go"
    if words[f] in SUBORDINATORS:
        for j in range(f + 3, n):
            if not isw[j]:
                break
            b = _base(words[j])
            ok = b in NOM or (b in NOM_NEEDS_AUX and j + 1 < n and words[j + 1] in AUX_NEXT)
            if not ok:
                continue
            if words[j - 1] in COMPLEMENT_PREV or (j - 2 >= f and words[j - 2] in TELL_VERBS):
                continue
            ins.add(j - 1)
            break

    # 3. "updated it now I got it" -> "updated it now, I got it"
    for k in range(f + 2, n - 1):
        if words[k] in RUNON_ADV and isw[k - 1] and isw[k - 2] and isw[k + 1] and _base(words[k + 1]) in RUNON_SUBJ:
            ins.add(k)

    # 4. ", but" / ", so"
    for k in range(f + 2, n - 1):
        if words[k] == "but" and run(k - 2, k) and isw[k + 1] and _base(words[k + 1]) in BUT_NEXT:
            if words[k - 1] in BUT_PREV_SKIP or any(words[i] == "not" and words[i + 1] == "only" for i in range(f, k - 1)):
                continue
            ins.add(k - 1)
        elif words[k] == "so" and run(k - 2, k) and isw[k + 1] and _base(words[k + 1]) in SO_NEXT:
            if words[k - 1] in SO_PREV_SKIP or (k + 2 < n and words[k + 2] in PURPOSE_AUX):
                continue
            ins.add(k - 1)

    out = s
    for i in sorted(ins, reverse=True):
        end = toks[i].end()
        if end < len(out) and out[end] == ",":
            continue
        out = out[:end] + "," + out[end:]
    return out


def smart_grammar(text):
    parts = re.split(r"([.!?]+[ \t]+|\n)", text)
    for i in range(0, len(parts), 2):
        loud = len(re.findall(r"[A-Za-z]", parts[i])) >= 3 and parts[i] == parts[i].upper()
        parts[i] = _commas_sentence(parts[i] if loud else _swap_sentence(parts[i]))
    return "".join(parts)
# END-BETA


def fix_words(text, c):
    if c["fix_spacing"]:
        text = re.sub(r"(\S)[ \t]{2,}", r"\1 ", text)
        text = re.sub(r",(?=" + LETTER + ")", ", ", text)

    custom = parse_pairs(c["custom_words"])
    if custom:
        text = _pair_regex(tuple(custom)).sub(lambda m: custom.get(m.group(0).lower(), m.group(0)), text)
    caps = parse_list(c["always_caps"])
    caps = tuple(caps) + tuple(w for w in BUILTIN_CAPS if w not in caps)   # new ones reach people who saved their own list too
    if caps:
        text = _pair_regex(caps).sub(lambda m: m.group(0).upper(), text)

    if c["typos"]:
        text = TYPO_RE.sub(lambda m: match_case(m.group(0), TYPOS[m.group(0).lower()]), text)
    if c["slang"]:
        text = fix_slang(text)
    if c["ranks"]:
        text = fix_ranks(text)
    if c["contractions"]:
        text = CONTRACTION_RE.sub(lambda m: match_case(m.group(0), CONTRACTIONS[m.group(0).lower()]), text)
        text = ITS_RE.sub(lambda m: match_case(m.group(0), "it's"), text)
        text = fix_ill(text)
        for _re, _repl in CONTEXT_RULES:
            text = _re.sub(lambda m, r=_repl: match_case(m.group(0), r), text)
    if c["fix_i"]:
        text = re.sub(r"(?<![\w.'’-])i(?![\w-]|\.\w)", "I", text)
    if c["fix_repeats"]:
        text = REPEATS.sub(r"\1", text)
    if c["fix_articles"]:
        def art(m):
            a, ws, word = m.group(1), m.group(2), m.group(3)
            if a not in ("a", "an", "A", "An"):
                return m.group(0)
            if word != word.lower() or word in ARTICLE_SKIP:
                return m.group(0)
            needs_an = bool(AN_BEFORE_CONSONANT.match(word)) or (
                word[0] in "aeiou" and not A_BEFORE_VOWEL.match(word)
            )
            if needs_an and a.lower() == "a":
                return ("An" if a == "A" else "an") + ws + word
            if not needs_an and a.lower() == "an":
                return ("A" if a == "An" else "a") + ws + word
            return m.group(0)
        text = ARTICLES.sub(art, text)
    if c["proper_nouns"]:
        text = PROPER_NOUNS.sub(lambda m: m.group(0)[0].upper() + m.group(0)[1:], text)
    if c["commas"]:
        text = smart_grammar(text)
    return text


def fix_line(line, c):
    body = line.strip()
    if not body:
        return line

    if c["capitalize"]:
        body = re.sub(
            r"^([*_~|\"'(\[]*)(" + LETTER + r"[\w'’]*)",
            lambda m: _cap(m.group(1), m.group(2)),
            body,
            count=1,
        )

        def after_end(m):
            end, pre, word = m.group(1), m.group(2), m.group(3)
            before = body[: m.start()]
            if end[0] == "." and before.endswith("."):  # "wait... what"
                return m.group(0)
            if end[0] == "." and ABBREVIATION_BEFORE.search(before):  # "e.g. this"
                return m.group(0)
            return end + _cap(pre, word)

        body = re.sub(
            r"([.!?][\"')\]*_~|]*\s+)([*_~|\"'(\[]*)(" + LETTER + r"[\w'’]*)",
            after_end,
            body,
        )

    if c["add_punctuation"] or c["all_caps_exclaim"] or c["guess_questions"]:
        m = re.match(r"^([\s\S]*?)([*_~|\"')\]]*)$", body)
        core, tail = m.group(1), m.group(2)
        # "poppin'" / "goin'": that apostrophe belongs to the word, not to a closing quote
        if tail.startswith("'") and re.search(r"[A-Za-z]in$", core, re.I):
            core, tail = core + "'", tail[1:]
        if core and (core[-1].isalnum() or re.search(r"in'$", core, re.I)):
            last_word = re.search(r"[\w']+$", core)
            if not (last_word and last_word.group(0).lower() in NO_PERIOD_WORDS):
                last_sentence = re.split(r"[.!?]\s+", core)[-1]
                plain = re.sub(r"^[*_~|\"'(\[\s]+", "", last_sentence)
                letters = re.findall(LETTER, last_sentence)
                all_caps = len(letters) >= 3 and last_sentence == last_sentence.upper()
                words = plain.split()
                if all_caps and len(words) == 1:
                    only = re.sub(r"[^\w]", "", words[0]).lower()
                    if only in parse_list(c["always_caps"]) or only in BUILTIN_CAPS or only == "vetcon":  # "DM", "ASAP" are not shouting
                        all_caps = False

                punct = ""
                if c["guess_questions"] and (QUESTION.match(plain) or is_yet_question(plain)):
                    punct = "?"
                elif all_caps and c["all_caps_exclaim"]:
                    punct = "!"
                elif c["add_punctuation"]:
                    punct = "."
                body = core + tail + punct if re.search(r"[)\]]", tail) else core + punct + tail

    return body


def polish(text, cfg=None):
    c = dict(DEFAULTS)
    if cfg:
        c.update({k: cfg[k] for k in DEFAULTS if k in cfg})
    if not (c["grammar"] or c["abbreviations"]):
        return text

    stripped = text.lstrip()
    prefixes = [p.strip() for p in re.split(r"[,\n]", c["ignore_prefixes"]) if p.strip()]
    prefixes += [p for p in BUILTIN_PREFIXES if p not in prefixes]   # also for people who saved their own list
    if any(stripped.startswith(p) for p in prefixes):
        return text

    stash = []

    def hide(m):
        stash.append(m.group(0))
        return "\x01%d\x02" % (len(stash) - 1)

    out = PROTECTED.sub(hide, text.strip())
    if c["abbreviations"]:
        out = expand_abbreviations(out, c)
    if c["grammar"]:
        out = fix_words(out, c)
        out = "\n".join(fix_line(line, c) for line in out.split("\n"))
    return re.sub(r"\x01(\d+)\x02", lambda m: stash[int(m.group(1))], out)


if __name__ == "__main__":
    import sys
    print(polish(" ".join(sys.argv[1:]) or "i dont know what teh problem is"))
