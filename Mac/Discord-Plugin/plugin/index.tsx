/*
 * Sulphur's Grammar Fixer - a Vencord userplugin
 *
 * Cleans up your messages at the moment you send (or edit) them, never while typing.
 * Two buttons are added to the chat bar so you can switch things on and off quickly:
 *   [Aa]  = grammar cleanup        [BTW] = abbreviation expansion
 * (a slash through the icon means it's switched off)
 *
 * Grammar cleanup:
 *  - Capitalizes sentences, adds ending punctuation (keeps your ? and !)
 *  - ALL CAPS sentences get "!", questions like "what is that" get "?"
 *  - dont -> don't, im -> I'm, lone "i" -> "I", common typos
 *  - Words like VC / DM / GPU always in caps, plus your own spellings (youtube -> YouTube)
 *  - Days, months and languages get capitalized
 *  - a/an fixing, "the the" -> "the", double spaces, "hello,world" -> "hello, world"
 *  - Optional commas
 *
 * Abbreviations: u -> you, tbh -> to be honest, etc. (fully editable list in the settings)
 *
 * Code blocks, inline code, links, mentions and emoji are never touched.
 *
 * Install: Vencord/src/userplugins/autoPolish/index.tsx   (delete the old index.ts!) then pnpm build
 */

import { ChatBarButton, ChatBarButtonFactory } from "@api/ChatButtons";
import { definePluginSettings } from "@api/Settings";
import { ModalCloseButton, ModalContent, ModalHeader, ModalRoot, ModalSize, openModal } from "@utils/modal";
import definePlugin, { OptionType } from "@utils/types";
import { ReactDOM, useEffect, useRef, useState } from "@webpack/common";

// ---------- settings ----------

const DEFAULT_ABBREVIATIONS = [
    // basics
    "u=you", "ur=your", "urs=yours", "r=are", "y=why", "ya=you", "pls=please", "plz=please",
    "thx=thanks", "ty=thank you", "tysm=thank you so much", "np=no problem", "yw=you're welcome",
    "mb=my bad", "sry=sorry", "soz=sorry",
    // opinions / feelings
    "idk=I don't know", "ion=I don't", "iont=I don't", "ik=I know", "ikr=I know right",
    "idc=I don't care", "ig=I guess", "imo=in my opinion", "imho=in my humble opinion",
    "tbh=to be honest", "ngl=not gonna lie", "icl=I can't lie", "fr=for real", "frfr=for real for real",
    "istg=I swear to God", "ong=on God", "bffr=be for real", "wtf=what the fuck", "stfu=shut the fuck up",
    "bs=bullshit", "shyt=shit", "sht=shit", "btch=bitch", "mf=motherfucker",
    // time
    "rn=right now", "atm=at the moment", "tmrw=tomorrow", "gn=good night", "gm=good morning",
    "ttyl=talk to you later", "cya=see you", "bday=birthday",
    // because / before / etc
    "bc=because", "bcs=because", "cuz=because", "coz=because", "b4=before", "abt=about",
    "tho=though", "doe=though", "thru=through", "w/=with", "w/o=without",
    // chat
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
    // short slang
    "k=okay", "kk=okay", "alr=alright", "aight=alright", "nd=and", "dat=that", "dis=this",
    "nun=nothing", "sumn=something", "smth=something", "tryna=trying to", "finna=going to",
    "gonna=going to", "wanna=want to", "gotta=got to", "lemme=let me", "gimme=give me",
    "kinda=kind of", "sorta=sort of", "outta=out of", "lotta=lot of", "dunno=don't know"
].join(",");

const DEFAULT_ALWAYS_CAPS = "vc,dm,pm,pc,tv,ai,gpu,cpu,ram,fps,usb,usa,uk,eu,faq,pdf,url,html,css,ui,ux,api,vpn,ssd,hdd,ceo,asap,eta,diy,gg,gfx,hcpd,npc,pvp,pve,rpg,fov";
const BUILTIN_PREFIXES = [":"]; // also applies to people who saved their own list: ":)" and ":joy:" are left alone
const BUILTIN_CAPS = ["gfx", "hcpd"]; // new ones reach people who saved their own list too
const DEFAULT_CUSTOM_WORDS = "dms=DMs,discord=Discord,youtube=YouTube,iphone=iPhone,github=GitHub,javascript=JavaScript,tiktok=TikTok,ios=iOS,android=Android";

const VERSION = "1.0.11"; // the release build rewrites this from the tag (tools/stamp_version.py)
const REPO = "Sulphuro/SulphursGrammarFixer";
const RELEASES_URL = `https://github.com/${REPO}/releases/latest`;
const DISCORD_INVITE = "https://discord.gg/2WvEp8CCYE";
const DISCORD_PATH = "M20.317 4.3698a19.7913 19.7913 0 00-4.8851-1.5152.0741.0741 0 00-.0785.0371c-.211.3753-.4447.8648-.6083 1.2495-1.8447-.2762-3.68-.2762-5.4868 0-.1636-.3933-.4058-.8742-.6177-1.2495a.077.077 0 00-.0785-.037 19.7363 19.7363 0 00-4.8852 1.515.0699.0699 0 00-.0321.0277C.5334 9.0458-.319 13.5799.0992 18.0578a.0824.0824 0 00.0312.0561c2.0528 1.5076 4.0413 2.4228 5.9929 3.0294a.0777.0777 0 00.0842-.0276c.4616-.6304.8731-1.2952 1.226-1.9942a.076.076 0 00-.0416-.1057c-.6528-.2476-1.2743-.5495-1.8722-.8923a.077.077 0 01-.0076-.1277c.1258-.0943.2517-.1923.3718-.2914a.0743.0743 0 01.0776-.0105c3.9278 1.7933 8.18 1.7933 12.0614 0a.0739.0739 0 01.0785.0095c.1202.099.246.1981.3728.2924a.077.077 0 01-.0066.1276 12.2986 12.2986 0 01-1.873.8914.0766.0766 0 00-.0407.1067c.3604.698.7719 1.3628 1.225 1.9932a.076.076 0 00.0842.0286c1.961-.6067 3.9495-1.5219 6.0023-3.0294a.077.077 0 00.0313-.0552c.5004-5.177-.8382-9.6739-3.5485-13.6604a.061.061 0 00-.0312-.0286zM8.02 15.3312c-1.1825 0-2.1569-1.0857-2.1569-2.419 0-1.3332.9555-2.4189 2.157-2.4189 1.2108 0 2.1757 1.0952 2.1568 2.419 0 1.3332-.9555 2.4189-2.1569 2.4189zm7.9748 0c-1.1825 0-2.1569-1.0857-2.1569-2.419 0-1.3332.9554-2.4189 2.1569-2.4189 1.2108 0 2.1757 1.0952 2.1568 2.419 0 1.3332-.946 2.4189-2.1568 2.4189Z";

const settings = definePluginSettings({
    discordButton: {
        type: OptionType.COMPONENT,
        component: () => <DiscordSettingsButton />
    },
    hideDiscordPrompt: {
        type: OptionType.BOOLEAN,
        description: "Don't show the Discord invite pop-up when Discord starts",
        default: false,
        hidden: true
    },
    checkUpdates: {
        type: OptionType.BOOLEAN,
        description: "Check for a newer version when Discord starts and tell me about it",
        default: true
    },
    skippedVersion: {
        type: OptionType.STRING,
        description: "Version the update pop-up was dismissed for",
        default: "",
        hidden: true
    },
    grammarEnabled: {
        type: OptionType.BOOLEAN,
        description: "Master switch for grammar cleanup (also the [Aa] button in the chat bar)",
        default: true
    },
    abbreviationsEnabled: {
        type: OptionType.BOOLEAN,
        description: "Master switch for abbreviation expansion (also the [BTW] button in the chat bar)",
        default: true
    },
    effects: {
        type: OptionType.BOOLEAN,
        description: "Play an animation (burst, ring, ON/OFF pop) when you click the chat bar buttons",
        default: true
    },
    sounds: {
        type: OptionType.BOOLEAN,
        description: "Play a sound effect when you click the chat bar buttons",
        default: true
    },
    hoverMenu: {
        type: OptionType.BOOLEAN,
        description: "Show one chat bar icon that pops out the buttons when you hover it (off = three separate buttons)",
        default: true
    },
    volume: {
        type: OptionType.SLIDER,
        description: "Sound effect volume",
        markers: [0, 25, 50, 75, 100],
        default: 60,
        stickToMarkers: false
    },
    capitalize: {
        type: OptionType.BOOLEAN,
        description: "Capitalize the first letter of each sentence",
        default: true
    },
    addPeriod: {
        type: OptionType.BOOLEAN,
        description: "Add a period at the end of lines that have no ending punctuation",
        default: true
    },
    allCapsExclaim: {
        type: OptionType.BOOLEAN,
        description: "End ALL CAPS sentences with ! instead of .",
        default: true
    },
    guessQuestions: {
        type: OptionType.BOOLEAN,
        description: "End obvious questions (\"what is that\", \"do you know\") with ? instead of .",
        default: true
    },
    contractions: {
        type: OptionType.BOOLEAN,
        description: "Turn dont into don't, im into I'm, its a into it's a, etc.",
        default: true
    },
    fixI: {
        type: OptionType.BOOLEAN,
        description: "Turn a lone \"i\" into \"I\"",
        default: true
    },
    typos: {
        type: OptionType.BOOLEAN,
        description: "Fix common typos (teh -> the, recieve -> receive, ...)",
        default: true
    },
    fixArticles: {
        type: OptionType.BOOLEAN,
        description: "Fix a/an (a apple -> an apple)",
        default: true
    },
    fixRepeats: {
        type: OptionType.BOOLEAN,
        description: "Remove accidental repeated words (the the -> the)",
        default: true
    },
    fixSpacing: {
        type: OptionType.BOOLEAN,
        description: "Collapse double spaces and add a space after commas (hello,world -> hello, world)",
        default: true
    },
    properNouns: {
        type: OptionType.BOOLEAN,
        description: "Capitalize days, months and languages (monday -> Monday)",
        default: true
    },
    slang: {
        type: OptionType.BOOLEAN,
        description: "Expand slang (js -> just, ima -> I'm going to, yh -> yeah, lwk -> low-key, d2 -> D2)",
        default: true
    },
    ranks: {
        type: OptionType.BOOLEAN,
        description: "Police ranks (roleplay): SGT -> Sergeant, LT -> Lieutenant, CoP -> Chief of Police ... (any case; CoP only as CoP)",
        default: false
    },
    commas: {
        type: OptionType.BOOLEAN,
        description: "Beta: smart grammar. Adds commas (intro words, \"but\", \"so\", \"If you come, I will go\") and fixes common mistakes (should of, your welcome, I got it -> I've got it)",
        default: false
    },
    alwaysCaps: {
        type: OptionType.STRING,
        description: "Words that should ALWAYS be ALL CAPS (comma separated)",
        default: DEFAULT_ALWAYS_CAPS
    },
    customWords: {
        type: OptionType.STRING,
        description: "Words that should ALWAYS be written a certain way. Format: typed=Result, comma separated",
        default: DEFAULT_CUSTOM_WORDS
    },
    abbreviationList: {
        type: OptionType.STRING,
        description: "Abbreviations to expand when the [BTW] button is on. Format: abbr=full text, comma separated",
        default: DEFAULT_ABBREVIATIONS
    },
    ignorePrefixes: {
        type: OptionType.STRING,
        description: "Messages starting with one of these (comma separated) are left alone, e.g. bot commands",
        default: "!,?,$,%,;,:,/,."
    },
    debug: {
        type: OptionType.BOOLEAN,
        description: "Log what Sulphur's Grammar Fixer does to each message in the console (Ctrl+Shift+I)",
        default: false
    }
});

// ---------- word lists ----------

const CONTRACTIONS: Record<string, string> = {
    dont: "don't", doesnt: "doesn't", didnt: "didn't", cant: "can't", wont: "won't",
    isnt: "isn't", arent: "aren't", wasnt: "wasn't", werent: "weren't",
    hasnt: "hasn't", havent: "haven't", hadnt: "hadn't",
    wouldnt: "wouldn't", couldnt: "couldn't", shouldnt: "shouldn't", mustnt: "mustn't",
    wouldve: "would've", couldve: "could've", shouldve: "should've", mightve: "might've",
    im: "I'm", ive: "I've",
    youre: "you're", youve: "you've", youll: "you'll", youd: "you'd",
    theyre: "they're", theyve: "they've", theyll: "they'll", theyd: "they'd",
    weve: "we've", hes: "he's", shes: "she's", itll: "it'll",
    thats: "that's", whats: "what's", heres: "here's", theres: "there's",
    wheres: "where's", whos: "who's", hows: "how's",
    aint: "ain't", yall: "y'all",
    dosent: "doesn't", dident: "didn't", hed: "he'd", itd: "it'd",
    thatll: "that'll", thatd: "that'd", whatll: "what'll", whod: "who'd",
    wholl: "who'll", therell: "there'll", mustve: "must've", mightnt: "mightn't",
    neednt: "needn't", oclock: "o'clock", everythings: "everything's", everyones: "everyone's",
    everybodys: "everybody's", someones: "someone's", somebodys: "somebody's", nobodys: "nobody's",
    anyones: "anyone's", thatve: "that've", whove: "who've", whatre: "what're",
    couldntve: "couldn't've", wouldntve: "wouldn't've"
};

const TYPOS: Record<string, string> = {
    teh: "the", hte: "the", adn: "and", taht: "that", waht: "what", jsut: "just",
    abotu: "about", yuo: "you", thsi: "this", wich: "which", whihc: "which",
    thier: "their", becuase: "because", becasue: "because", beleive: "believe",
    recieve: "receive", recieved: "received", recieving: "receiving",
    definately: "definitely", definitly: "definitely", seperate: "separate",
    seperately: "separately", occured: "occurred", occurence: "occurrence",
    untill: "until", wierd: "weird", alot: "a lot", goverment: "government",
    tommorow: "tomorrow", tomorow: "tomorrow", accomodate: "accommodate",
    neccessary: "necessary", necesary: "necessary", existance: "existence",
    freind: "friend", freinds: "friends", publically: "publicly", realy: "really",
    rember: "remember", remeber: "remember", enviroment: "environment",
    embarass: "embarrass", greatful: "grateful", happend: "happened",
    independant: "independent", knowlege: "knowledge", noticable: "noticeable",
    oppurtunity: "opportunity", persistant: "persistent", priviledge: "privilege",
    refered: "referred", succesful: "successful", sucess: "success",
    suprise: "surprise", truely: "truly", writting: "writing"
};

const NO_PERIOD_WORDS = new Set([
    "lol", "lmao", "lmfao", "rofl", "xd", "haha", "hahaha", "hehe", "kek", "omg", "wtf", "idk", "ty", "thx", "gg", "brb"
]);

const INTRO_WORDS = [
    "however", "anyway", "honestly", "actually", "basically", "obviously",
    "unfortunately", "luckily", "meanwhile", "personally", "hey", "hi", "hello"
];

// "you've got it yet" is a question; "it isn't done yet" is not
const YET_END = /\byet\W*$/i;
const NEGATION = /\b(?:not|never|no|none|nothing|nobody|nowhere|nope|nah|\w+n['’]t)\b/i;
const YOU_KNOW_WHAT = /^you know what\W*$/i;
const isYetQuestion = (plain: string) => (YET_END.test(plain) && !NEGATION.test(plain)) || YOU_KNOW_WHAT.test(plain.trim());

const QUESTION = new RegExp(
    "^(?:" + [
        "(?:what|why|how|who|where)\\s+(?:is|are|was|were|do|does|did|can|could|will|would|should|about|happened|else|much|many|long|old|come)\\b",
        "(?:what's|who's|where's|how's)\\b",
        "(?:do|does|did|can|could|are|is|was|were|will|would|should)\\s+(?:you|u|i|we|they|he|she|it|this|that|there|anyone|anybody|everyone|someone|these|those|my|your|the)\\b"
    ].join("|") + ")",
    "i"
);

const PROPER_NOUNS = /(?<![\w'’./&@#-])(monday|tuesday|wednesday|thursday|friday|saturday|sunday|january|february|april|june|july|august|september|october|november|december|english|spanish|french|german|dutch|italian|japanese|chinese|korean|russian|portuguese|arabic)(?![\w'’/&-]|\.\w)/g;

const REPEATS = /(?<![\w'’])(the|a|an|and|to|of|in|is|it|for|on|with|as|at|be|this|my|you|are|was|we|but|or|if)[ \t]+\1(?![\w'’])/gi;

const A_BEFORE_VOWEL = /^(uni|use|usa|uti|eu|one|once|ubiq|ufo|ura)/i;
const AN_BEFORE_CONSONANT = /^(hour|honest|honou?r|heir)/i;
const ARTICLE_SKIP = new Set(["is", "are", "was", "were", "and", "or", "in", "on", "at", "as", "it", "if", "to", "of", "a", "an"]);

// ---------- helpers ----------

const BEFORE = "(?<![\\w'’./&@#-])";
const AFTER = "(?![\\w'’/&-]|\\.\\w)";

function escapeRegex(s: string) {
    return s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

function buildWordRegex(keys: string[]) {
    return new RegExp(`(?<![\\w'’])(${keys.join("|")})(?![\\w'’])`, "gi");
}

const CONTRACTION_RE = buildWordRegex(Object.keys(CONTRACTIONS));
// "its" -> "it's" only when the next word shows it means "it is" / "it has" (its a, its not, its been...)
// ambiguous words (ill / id / lets) are only fixed when the next word makes the meaning clear
const CONTEXT_RULES: [RegExp, string][] = [
    [/(?<![\w'’])(id)(?=\s+(?:like|love|say|rather|be|have|never|prefer|want|think|guess|imagine|suggest|appreciate|probably|definitely|hate|need|take|give|just|also|always|still)(?![\w'’]))/gi, "I'd"],
    [/(?<![\w'’])(lets)(?=\s+(?:do|see|get|try|make|not|just|play|talk|start|be|take|keep|all|hope|say|meet|chat|pretend|move|begin|stop|fix|think|figure|win|party|hang|check|look|run|finish|continue|order|eat|watch|go(?!\s+of\b))(?![\w'’]))/gi, "let's"],
];
const ITS_RE = /(?<![\w'’])(its)(?=\s+(?:\d|a|an|the|not|so|very|too|really|pretty|quite|just|still|also|only|always|never|now|been|got|going|gonna|getting|being|coming|doing|like|okay|ok|fine|good|bad|great|true|false|time|late|early|over|done|here|there|what|how|why|who|because|my|your|our|their|his|her|all|nice|cool|crazy|weird|hard|easy|fun|funny|worth|ridiculous|insane|me|you|us|him|them)(?![\w'’]))/gi;
const TYPO_RE = buildWordRegex(Object.keys(TYPOS));

function parsePairs(src: string): Map<string, string> {
    const map = new Map<string, string>();
    for (const part of src.split(",")) {
        const i = part.indexOf("=");
        if (i < 1) continue;
        const key = part.slice(0, i).trim().toLowerCase();
        const value = part.slice(i + 1).trim();
        if (key && value) map.set(key, value);
    }
    return map;
}

function parseList(src: string): string[] {
    return src.split(",").map(w => w.trim().toLowerCase()).filter(Boolean);
}

function pairRegex(keys: string[]) {
    const sorted = [...keys].sort((a, b) => b.length - a.length).map(escapeRegex);
    return new RegExp(`${BEFORE}(${sorted.join("|")})${AFTER}`, "gi");
}

function matchCase(src: string, repl: string) {
    if (repl.startsWith("I'")) {
        return src.length > 1 && src === src.toUpperCase() ? src : repl;
    }
    if (src.length > 1 && src === src.toUpperCase()) return repl.toUpperCase();
    if (src[0] !== src[0].toLowerCase()) return repl[0].toUpperCase() + repl.slice(1);
    return repl;
}

function capitalizeWord(pre: string, word: string) {
    if (/\p{Lu}/u.test(word.slice(1))) return pre + word; // iPhone, eBay, camelCase
    return pre + word[0].toUpperCase() + word.slice(1);
}

// Things we must never modify. They are swapped for placeholders while processing.
const PROTECTED = new RegExp(
    [
        "```[\\s\\S]*?```",
        "`[^`\\n]+`",
        "(?:https?:\\/\\/|www\\.)\\S+",
        "<[^<>\\s]+>",
        "@\\w+",
        ":\\w{2,}:"
    ].join("|"),
    "g"
);

// ---------- processing ----------

function expandAbbreviations(text: string): string {
    let map = parsePairs(settings.store.abbreviationList ?? "");
    // If the saved list is empty or broken, fall back to the built-in list
    if (!map.size) map = parsePairs(DEFAULT_ABBREVIATIONS);
    return text.replace(pairRegex([...map.keys()]), m => {
        // two-letter ALL CAPS is probably a real acronym (MB, PM), leave it alone
        if (m.length === 2 && m === m.toUpperCase()) return m;
        return matchCase(m, map.get(m.toLowerCase()) ?? m);
    });
}

// BEGIN-BETA
// ---------- slang + smart grammar (beta) ----------
// Keep this block in sync with the "BEGIN-BETA" block in roblox-app/polish.py.

const SLANG: Record<string, string> = {
    js: "just", ima: "I'm going to", sum: "something", em: "them", smt: "something",
    yh: "yeah", ye: "yeah", gng: "gang", d2: "D2", whatevs: "whatever", lwk: "low-key", till: "until", til: "until", wsp: "What's poppin'", ez: "easy",
    asw: "as well", cause: "because", cgs: "congrats", lowk: "low-key", yea: "yeah", etc: "etcetera", lyk: "let you know", tbf: "to be fair", rip: "R.I.P.", boutta: "about to", ykw: "you know what", apps: "applications", "p-ops": "Police Operations Staff", pd: "Police Department"
};
const SLANG_RE = new RegExp(`(?<![\\w'’./@#-])(${Object.keys(SLANG).sort((a, b) => b.length - a.length).map(k => k.replace(/[.*+?^${}()|[\]\\/-]/g, "\\$&")).join("|")})(?![\\w'’/-]|\\.\\w)`, "gi");
const SLANG_EXACT = new Set(["p-ops", "pd"]); // always written exactly as given, whatever case they were typed in
const SLANG_KEEP_CAPS = new Set(["js", "sum", "em", "ye", "ez"]);
// "cause" is slang for "because", but also a real word ("the cause of", "will cause problems", "a good cause")
const CAUSE_PREV = new Set(["the", "a", "an", "this", "that", "these", "those", "my", "your", "his", "her", "its", "their", "our", "no", "any",
    "every", "root", "main", "major", "primary", "underlying", "common", "good", "great", "worthy", "lost", "real",
    "true", "probable", "likely", "possible", "another", "same", "only", "one", "first", "final", "ultimate",
    "direct", "indirect", "which", "what", "whats", "will", "would", "could", "can", "cant", "cannot", "might",
    "may", "shall", "should", "must", "to", "not", "dont", "doesnt", "didnt", "wont", "wouldnt", "couldnt",
    "shouldnt", "thatll", "that'll", "itll", "it'll", "also"]);
const RIP_NEXT = new Set(["current", "currents", "tide", "tides", "protocol", "routing", "version"]); // only capital RIP is "rest in peace"
const CAUSE_NEXT = new Set(["and", "effect", "effects", "for", "behind"]);
const SUM_PREV = new Set(["the", "a", "an", "this", "that", "their", "its", "his", "her", "my", "our", "your", "large", "small",
    "whole", "total", "full", "same", "exact", "huge", "tidy", "round", "lump", "one", "no"]);
const SUM_NEXT = new Set(["of", "up", "total", "is", "was", "are", "were", "to", "from", "over", "and"]);
const ILL_PREV = new Set(["feel", "feels", "felt", "feeling", "am", "is", "are", "was", "were", "be", "been", "being", "get", "gets", "got", "getting", "become", "becomes", "became", "fall", "falls", "fell", "so", "very", "too", "really", "look", "looks", "looked", "seem", "seems", "seemed", "sound", "sounds", "quite", "pretty", "mentally", "terminally", "critically", "seriously", "gravely", "deathly", "the", "an", "his", "her", "their", "my", "your", "our", "he", "she", "they", "we", "you", "it", "who", "that", "how", "i'm", "im", "he's", "she's", "it's", "they're", "we're", "you're"]);
const ILL_NEXT = new Set(["person", "people", "health", "effects", "fortune", "omen", "wind", "feeling", "feelings", "will", "treatment", "at", "ease"]);
const ILL_RE = /(?<![\w'’])ill(?![\w'’])/gi;
const EM_NEXT = new Set(["dash", "dashes", "space", "spaces"]);
const TILL_PREV = new Set(["the", "a", "an", "cash", "to", "my", "your", "our", "their", "his", "her", "this", "that"]);
const JS_NEXT = new Set(["is", "was", "are", "has", "file", "files", "code", "framework", "library", "project", "error", "script", "scripts", "bundle", "module", "runtime"]);

function prevWord(s: string, pos: number): string {
    const m = s.slice(0, pos).match(/([\w'’]+)\W*$/);
    return m ? m[1].toLowerCase() : "";
}

function nextWord(s: string, pos: number): string {
    const m = s.slice(pos).match(/^\W*([\w'’]+)/);
    return m ? m[1].toLowerCase() : "";
}

// ill -> I'll, except when it clearly means sick (feel ill, an ill person)
function fixIll(text: string): string {
    return text.replace(ILL_RE, (w: string, offset: number, str: string) => {
        if (ILL_PREV.has(prevWord(str, offset)) || ILL_NEXT.has(nextWord(str, offset + w.length))) return w;
        return matchCase(w, "I'll");
    });
}

// police ranks (roleplay) - only when the Police ranks switch is on
// Any capitalization works ("sgt", "Sgt", "SGT"), except CoP, which only counts when written exactly "CoP".
// Short ones that are also normal words (con, com, ac, dc, po, rec, col, maj, ins) only convert in
// capitals, or after a cue like "a con", "was a con", "ex rec" so "pros and cons" or "the ac" are left alone.
const RANKS: Record<string, string> = {
    REC: "Recruit", PO: "Police Officer", CON: "Constable", CPL: "Corporal", SGT: "Sergeant",
    LT: "Lieutenant", CPT: "Captain", MAJ: "Major", COL: "Colonel", CDR: "Commander",
    "D/COM": "Deputy Commissioner", COM: "Commissioner", SUPT: "Superintendent",
    CR: "Chief Rank", CRS: "Chief Ranks", "C/SUPT": "Chief Superintendent", CSUPT: "Chief Superintendent", "D/INS": "Deputy Inspector",
    INS: "Inspector", "C/INS": "Chief Inspector", CINS: "Chief Inspector", DC: "Deputy Chief",
    AC: "Assistant Chief", COP: "Chief of Police"
};
const RANK_RE = new RegExp(`(?<![\\w'’/.@-])(${Object.keys(RANKS).sort((a, b) => b.length - a.length).map(k => k.replace(/[.*+?^${}()|[\]\\/-]/g, "\\$&")).join("|")})(?![\\w'’/@-]|\\.\\w)`, "gi");
const RANK_AMBIGUOUS = new Set(["AC", "DC", "PO", "CON", "COM", "INS", "REC", "COL", "MAJ"]); // also real words / abbreviations
const RANK_CUES = new Set(["a", "an", "as", "ex", "former", "new", "acting", "became", "become", "promoted", "called", "named",
    "was", "were", "am", "im", "i'm", "i’m", "youre", "you're", "you’re", "ur", "hes", "he's", "he’s",
    "shes", "she's", "she’s", "we're", "we’re", "theyre", "they're", "they’re"]);
const RANK_SKIP_NEXT: Record<string, Set<string>> = {
    PO: new Set(["box", "boxes"]),
    AC: new Set(["unit", "units", "current", "adapter", "power", "repair", "vent", "system"]),
    DC: new Set(["comics", "universe", "metro", "area"]),
    CON: new Set(["artist", "artists", "man", "men", "game", "job", "trick", "queso"]),
    INS: new Set(["and"]),
    REC: new Set(["center", "centre", "room", "league", "hall", "field", "team"])
};

function fixRanks(text: string): string {
    return text.replace(RANK_RE, (k: string, _g: string, offset: number, str: string) => {
        const u = k.toUpperCase();
        if (u === "COP") return k === "CoP" ? "Chief of Police" : k; // cop / COP / Cop are just cops
        const ambiguous = RANK_AMBIGUOUS.has(u);
        const ls = str.lastIndexOf("\n", offset - 1) + 1;
        const le = str.indexOf("\n", offset + k.length);
        const line = str.slice(ls, le >= 0 ? le : str.length);
        const alone = new RegExp("^\\s*(?:[*\\-•>]|\\d+[.)])?\\s*" + k.replace(/[.*+?^${}()|[\]\\/-]/g, "\\$&") + "\\s*[.,!?:;]*\\s*$").test(line); // a pasted list: one rank per line
        if (ambiguous && !alone) {
            if (RANK_SKIP_NEXT[u]?.has(nextWord(str, offset + k.length))) return k;
            if (k !== u && !RANK_CUES.has(prevWord(str, offset))) return k;
        }
        const start = Math.max(...[".", "!", "?", "\n"].map(ch => str.lastIndexOf(ch, offset - 1)));
        const ends = [".", "!", "?", "\n"].map(ch => str.indexOf(ch, offset + k.length)).filter(i => i >= 0);
        const sentence = str.slice(start + 1, ends.length ? Math.min(...ends) : str.length);
        const shouting = (sentence.match(/[A-Za-z]/g) || []).length >= 4 && sentence === sentence.toUpperCase();
        if (shouting && ambiguous) return k; // "I LOVE MY AC" is not "Assistant Chief"
        return shouting ? RANKS[u].toUpperCase() : RANKS[u];
    });
}

const VETCON_RE = /(?<![\w'’./@#-])vet\s*\/?\s*con(?![\w'’/-]|\.\w)/gi;

function fixSlang(text: string): string {
    text = text.replace(VETCON_RE, "VET/CON"); // vet con / vetcon / vet/con
    text = text.replace(SLANG_RE, (w: string, _g: string, offset: number, str: string) => {
        const k = w.toLowerCase();
        if (w.length > 1 && w === w.toUpperCase() && SLANG_KEEP_CAPS.has(k)) return w;
        const end = offset + w.length;
        const prev = prevWord(str, offset), next = nextWord(str, end);
        if (k === "sum" && (SUM_PREV.has(prev) || SUM_NEXT.has(next) || /^\s*\d/.test(str.slice(end)))) return w;
        if (k === "em" && (EM_NEXT.has(next) || /\d\s*$/.test(str.slice(0, offset)))) return w;
        if ((k === "till" || k === "til") && TILL_PREV.has(prev)) return w;
        if (k === "js" && JS_NEXT.has(next)) return w;
        if (k === "ye" && (next === "olde" || next === "of")) return w;
        if (k === "yea" && (next === "nay" || prev === "nay" || /^\s+or\s+nay\b/i.test(str.slice(end)))) return w; // "yea or nay"
        if (k === "rip" && (w !== "RIP" || RIP_NEXT.has(next))) return w;
        if (k === "cause") {
            if (CAUSE_PREV.has(prev) || CAUSE_NEXT.has(next)) return w;
            if (next === "of" && /(?:^|[.!?\n])\s*$/.test(str.slice(0, offset))) return w; // "Cause of death ..." at the start of a sentence is the noun
        }
        if (SLANG_EXACT.has(k)) return SLANG[k];
        return matchCase(w, SLANG[k]);
    });
    text = text.replace(/R\.I\.P\.(?=[,!?;:])/g, "R.I.P"); // RIP! -> R.I.P!
    return text.replace(/R\.I\.P\.\.(?!\.)/g, "R.I.P."); // RIP. -> R.I.P.
}

const B_ = "(?<![\\w'’])";
const E_ = "(?![\\w'’])";
const TO_VERBS = "go|be|get|see|do|have|leave|say|know|tell|try|make|take|stop|wait|work|eat|sleep|run|play|buy|pay|find|" +
    "ask|hear|check|fix|use|call|come|talk|give|keep|move|start|finish|learn|study|write|read|clean|show|" +
    "watch|help|think|admit|stay|figure|win|lose|change|look|let|put|bring|send|text|meet|remember|worry|" +
    "choose|decide|focus";

// [pattern, template] - {1} is the first group; flags: ignore case + multiline
const BETA_SWAPS: [RegExp, string][] = ([
    [B_ + "(should|could|would|must|might)[ \\t]+of" + E_, "{1}'ve"],
    [B_ + "your[ \\t]+(welcome|going|gonna|not|so|very|getting|coming|always|never|just|still|really|already|a|an|the|such)" + E_, "you're {1}"],
    [B_ + "your[ \\t]+(right|wrong)(?=[ \\t]*(?:[.,!?]|$)|[ \\t]+(?:about|again|as|but|and|so|that|because|though|too|on)" + E_ + ")", "you're {1}"],
    [B_ + "their[ \\t]+(is|are|was|were)" + E_, "there {1}"],
    [B_ + "(?:their|there)[ \\t]+(going|gonna|being|doing|getting|coming|not)" + E_, "they're {1}"],
    [B_ + "(more|less|rather|other|better|worse|bigger|smaller|faster|slower|higher|lower|older|younger|easier|harder|" +
        "larger|longer|shorter|cheaper|stronger|taller|louder|greater)[ \\t]+then" + E_, "{1} than"],
    [B_ + "(he|she|it)[ \\t]+don'?t" + E_, "{1} doesn't"],
    [B_ + "(you|we|they)[ \\t]+was" + E_, "{1} were"],
    [B_ + "me[ \\t]+to(?=[ \\t]*(?:[.!?]|$))", "me too"],
    [B_ + "irregardless" + E_, "regardless"],
    [B_ + "supposably" + E_, "supposedly"],
    [B_ + "expresso" + E_, "espresso"],
    [B_ + "could[ \\t]+care[ \\t]+less" + E_, "couldn't care less"],
    [B_ + "for[ \\t]+all[ \\t]+intensive[ \\t]+purposes" + E_, "for all intents and purposes"],
    [B_ + "nip[ \\t]+it[ \\t]+in[ \\t]+the[ \\t]+butt" + E_, "nip it in the bud"],
    [B_ + "who's[ \\t]+(car|phone|house|book|turn|fault|idea|bag|dog|cat|name|team|account|server|channel|room|game)" + E_, "whose {1}"],
    [B_ + "there[ \\t]+is[ \\t]+(a[ \\t]+few|a[ \\t]+couple|many|several|two|three|four|five|lots[ \\t]+of)" + E_, "there are {1}"],
    [B_ + "there[ \\t]+was[ \\t]+(a[ \\t]+few|a[ \\t]+couple|many|several|two|three|four|five|lots[ \\t]+of)" + E_, "there were {1}"],
    [B_ + "(everyone|everybody|everything|nobody|nothing)[ \\t]+are" + E_, "{1} is"],
    [B_ + "(everyone|everybody|everything|nobody|nothing)[ \\t]+were" + E_, "{1} was"]
] as [string, string][]).map(([p, t]) => [new RegExp(p, "gim"), t] as [RegExp, string]);

const AUX = new Set(["have", "has", "had", "would", "could", "should", "might", "must", "will", "can", "do", "does", "did", "shall", "may"]);
const PERFECT_RE = new RegExp(B_ + "(I|we|you|they|he|she)[ \\t]+(seen|been)" + E_, "gi");
const GOT_RE = new RegExp(
    B_ + "(I|we|you|they|he|she)[ \\t]+got[ \\t]+(it|this|that|them|nothing|something|everything|enough|no|plenty|" +
    "a[ \\t]+lot|a[ \\t]+way|a[ \\t]+feeling|a[ \\t]+problem|a[ \\t]+question|an[ \\t]+idea|a[ \\t]+plan|a[ \\t]+point|" +
    "to[ \\t]+(?:" + TO_VERBS + "))" + E_, "gi");
const PAST_MARKERS = /(?<![\w'’])(yesterday|ago|last|earlier|then|when|after|before|once|from)(?![\w'’])/i;
const GOT_NEXT_SKIP = new Set(["wrong", "right", "back", "from", "off", "out", "away", "down", "in"]);

const INTRO = new Set(["however", "anyway", "anyways", "honestly", "actually", "basically", "obviously", "unfortunately", "luckily",
    "fortunately", "meanwhile", "personally", "seriously", "sadly", "hopefully", "clearly", "ultimately", "overall",
    "otherwise", "therefore", "thus", "instead", "finally", "firstly", "secondly", "thirdly", "hey", "hi", "hello"]);
const INTRO_SUBJ = new Set(["yeah", "yes", "yep", "nah", "nope", "no", "okay", "ok", "well", "sure", "sorry", "thanks"]);
const SUBJ_START = new Set(["i", "i'm", "i've", "i'll", "i'd", "we", "we're", "we've", "we'll", "you", "you're", "you've", "you'll",
    "he", "he's", "she", "she's", "they", "they're", "they've", "it", "it's", "that", "that's", "this",
    "there", "there's", "let's", "my"]);
const VOCATIVE = new Set(["guys", "everyone", "everybody", "man", "bro", "dude", "mate", "bruh", "folks", "fam"]);
const SUBORDINATORS = new Set(["if", "when", "while", "although", "though", "since", "after", "before", "once", "unless",
    "whenever", "because", "until"]);
const NOM = new Set(["i", "we", "he", "she", "they"]);
const NOM_NEEDS_AUX = new Set(["you", "it"]);
const AUX_NEXT = new Set(["will", "would", "can", "could", "should", "might", "must", "may", "shall", "need", "have", "had", "are",
    "were", "do", "don't", "can't", "won't", "'ll"]);
const COMPLEMENT_PREV = new Set(["say", "said", "says", "think", "thought", "know", "knew", "hope", "believe", "feel", "felt",
    "guess", "wish", "bet", "see", "saw", "realize", "mean", "means", "show", "shows", "remember",
    "understand", "understood", "wonder", "wondered", "that", "whether", "how", "why", "what", "who",
    "where", "which", "and", "but", "or", "than", "because", "if", "when", "while", "to", "of", "is",
    "was", "are", "were", "be", "been"]);
const TELL_VERBS = new Set(["told", "tell", "tells", "asked", "ask", "showed", "show", "promise", "promised", "convinced",
    "assure", "assured"]);
const RUNON_ADV = new Set(["now", "later", "today", "tonight", "tomorrow", "yesterday", "anyway", "anyways", "again"]);
const RUNON_SUBJ = new Set(["i", "we", "he", "she", "they"]);
const BUT_PREV_SKIP = new Set(["nothing", "anything", "everything", "all", "anyone", "everyone", "nobody", "none"]);
const SO_PREV_SKIP = new Set(["just", "only", "not", "even", "and", "or", "but", "so", "such", "said", "say", "says", "think", "thought",
    "guess", "hope", "believe", "know", "knew", "told"]);
const BUT_NEXT = new Set(["i", "we", "you", "he", "she", "they", "it", "there", "this", "that", "my", "your", "the", "our", "his",
    "her", "their", "a", "an", "now"]);
const SO_NEXT = new Set(["i", "we", "he", "she", "they", "it", "there", "you"]);
const PURPOSE_AUX = new Set(["could", "can", "would", "might", "may", "will"]);

function isWordTok(t: string): boolean {
    return /^[\w'’]/.test(t);
}

function baseWord(w: string): string {
    return w.toLowerCase().split(/['’]/)[0];
}

function caseFirst(src: string, out: string): string {
    return /^[A-Z]/.test(src) ? out[0].toUpperCase() + out.slice(1) : out;
}

function swapSentence(s: string): string {
    for (const [rx, tmpl] of BETA_SWAPS) {
        s = s.replace(rx, (...a: any[]) => caseFirst(a[0], tmpl.replace("{1}", typeof a[1] === "string" ? a[1] : "")));
    }
    const before = s;
    s = s.replace(PERFECT_RE, (m: string, who: string, verb: string, offset: number) => {
        if (AUX.has(prevWord(before, offset))) return m;
        return who + (/^(he|she)$/i.test(who) ? "'s " : "'ve ") + verb;
    });
    const mid = s;
    return s.replace(GOT_RE, (m: string, who: string, obj: string, offset: number) => {
        if (AUX.has(prevWord(mid, offset)) || PAST_MARKERS.test(mid) || GOT_NEXT_SKIP.has(nextWord(mid, offset + m.length))) return m;
        return who + (/^(he|she)$/i.test(who) ? "'s got " : "'ve got ") + obj;
    });
}

function commasSentence(s: string): string {
    const toks = [...s.matchAll(/[\w'’]+|[^\w\s]/g)];
    const n = toks.length;
    const words = toks.map(t => t[0].toLowerCase());
    const isw = toks.map(t => isWordTok(t[0]));
    const f = isw.indexOf(true);
    if (f < 0) return s;
    const ins = new Set<number>(); // a comma goes right after token i
    const run = (i: number, j: number) => { for (let k = i; k < j; k++) if (!isw[k]) return false; return true; };

    // 1. intro words / yes / okay / well ...
    if (f + 1 < n && isw[f + 1]) {
        const w = words[f], nxt = words[f + 1];
        const greet = w === "hey" || w === "hi" || w === "hello";
        if (greet && VOCATIVE.has(nxt)) {
            if (f + 2 < n && isw[f + 2]) ins.add(f + 1);
        } else if (INTRO.has(w) && !(greet && nxt === "there")) {
            ins.add(f);
        } else if (INTRO_SUBJ.has(w) && SUBJ_START.has(nxt)) {
            ins.add(f);
        } else if (w === "thanks" && VOCATIVE.has(nxt)) {
            ins.add(f);
        } else if (w === "thank" && nxt === "you" && f + 2 < n && VOCATIVE.has(words[f + 2])) {
            ins.add(f + 1);
        }
    }

    // 2. "If you come I will go" -> "If you come, I will go"
    if (SUBORDINATORS.has(words[f])) {
        for (let j = f + 3; j < n; j++) {
            if (!isw[j]) break;
            const b = baseWord(words[j]);
            const ok = NOM.has(b) || (NOM_NEEDS_AUX.has(b) && j + 1 < n && AUX_NEXT.has(words[j + 1]));
            if (!ok) continue;
            if (COMPLEMENT_PREV.has(words[j - 1]) || (j - 2 >= f && TELL_VERBS.has(words[j - 2]))) continue;
            ins.add(j - 1);
            break;
        }
    }

    // 3. "updated it now I got it" -> "updated it now, I got it"
    for (let k = f + 2; k < n - 1; k++) {
        if (RUNON_ADV.has(words[k]) && isw[k - 1] && isw[k - 2] && isw[k + 1] && RUNON_SUBJ.has(baseWord(words[k + 1]))) {
            ins.add(k);
        }
    }

    // 4. ", but" / ", so"
    for (let k = f + 2; k < n - 1; k++) {
        if (words[k] === "but" && run(k - 2, k) && isw[k + 1] && BUT_NEXT.has(baseWord(words[k + 1]))) {
            let notOnly = false;
            for (let i = f; i < k - 1; i++) if (words[i] === "not" && words[i + 1] === "only") notOnly = true;
            if (BUT_PREV_SKIP.has(words[k - 1]) || notOnly) continue;
            ins.add(k - 1);
        } else if (words[k] === "so" && run(k - 2, k) && isw[k + 1] && SO_NEXT.has(baseWord(words[k + 1]))) {
            if (SO_PREV_SKIP.has(words[k - 1]) || (k + 2 < n && PURPOSE_AUX.has(words[k + 2]))) continue;
            ins.add(k - 1);
        }
    }

    let out = s;
    for (const i of [...ins].sort((a, b) => b - a)) {
        const end = toks[i].index! + toks[i][0].length;
        if (end < out.length && out[end] === ",") continue;
        out = out.slice(0, end) + "," + out.slice(end);
    }
    return out;
}

function smartGrammar(text: string): string {
    const parts = text.split(/([.!?]+[ \t]+|\n)/);
    for (let i = 0; i < parts.length; i += 2) {
        const loud = (parts[i].match(/[A-Za-z]/g) || []).length >= 3 && parts[i] === parts[i].toUpperCase();
        parts[i] = commasSentence(loud ? parts[i] : swapSentence(parts[i]));
    }
    return parts.join("");
}
// END-BETA

function fixWords(text: string): string {
    const s = settings.store;

    if (s.fixSpacing) {
        text = text.replace(/(\S)[ \t]{2,}/g, "$1 ");
        text = text.replace(/,(?=\p{L})/gu, ", ");
    }

    // User's own spellings (exact result) and always-caps words
    const custom = parsePairs(s.customWords);
    if (custom.size) {
        text = text.replace(pairRegex([...custom.keys()]), m => custom.get(m.toLowerCase()) ?? m);
    }
    const caps = parseList(s.alwaysCaps);
    for (const w of BUILTIN_CAPS) if (!caps.includes(w)) caps.push(w);
    if (caps.length) {
        text = text.replace(pairRegex(caps), m => m.toUpperCase());
    }

    if (s.typos) {
        text = text.replace(TYPO_RE, m => matchCase(m, TYPOS[m.toLowerCase()]));
    }
    if (s.slang) {
        text = fixSlang(text);
    }
    if (s.ranks) {
        text = fixRanks(text);
    }
    if (s.contractions) {
        text = text.replace(CONTRACTION_RE, m => matchCase(m, CONTRACTIONS[m.toLowerCase()]));
        text = text.replace(ITS_RE, m => matchCase(m, "it's"));
        text = fixIll(text);
        for (const [re, repl] of CONTEXT_RULES) text = text.replace(re, m => matchCase(m, repl));
    }
    if (s.fixI) {
        text = text.replace(/(?<![\w.'’-])i(?![\w-]|\.\w)/g, "I");
    }
    if (s.fixRepeats) {
        text = text.replace(REPEATS, "$1");
    }
    if (s.fixArticles) {
        text = text.replace(
            /(?<![\w'’./-])(a|an)([ \t]+)(\p{L}[\p{L}'’]+)/giu,
            (m, art: string, ws: string, word: string) => {
                if (art !== art.toLowerCase() && art !== art[0].toUpperCase() + art.slice(1).toLowerCase()) return m; // "AN"
                if (word !== word.toLowerCase()) return m;
                if (ARTICLE_SKIP.has(word)) return m;
                const needsAn = AN_BEFORE_CONSONANT.test(word) || (/^[aeiou]/i.test(word) && !A_BEFORE_VOWEL.test(word));
                const lower = art.toLowerCase();
                if (needsAn && lower === "a") return (art === "A" ? "An" : "an") + ws + word;
                if (!needsAn && lower === "an") return (art === "An" ? "A" : "a") + ws + word;
                return m;
            }
        );
    }
    if (s.properNouns) {
        text = text.replace(PROPER_NOUNS, m => m[0].toUpperCase() + m.slice(1));
    }
    if (s.commas) {
        text = smartGrammar(text);
    }
    return text;
}

const ABBREVIATION = /(?:^|[\s(])(?:e\.g|i\.e|vs|dr|mr|mrs|ms|st)$/i;

function fixLine(line: string): string {
    const s = settings.store;

    // Keep list / quote / heading markers out of the way
    const prefix = line.match(/^\s*(?:(?:>\s?|#{1,3}\s|[-*]\s|\d+[.)]\s)\s*)*/)![0];
    let body = line.slice(prefix.length);
    const trailing = body.match(/\s*$/)![0];
    body = body.slice(0, body.length - trailing.length);
    if (!body) return line;

    if (s.capitalize) {
        body = body.replace(/^([*_~|"'(\[]*)(\p{Ll}[\p{L}\p{N}'’]*)/u, (_m, pre, word) => capitalizeWord(pre, word));
        body = body.replace(
            /([.!?]["')\]*_~|]*\s+)([*_~|"'(\[]*)(\p{Ll}[\p{L}\p{N}'’]*)/gu,
            (m, end, pre, word, offset: number, str: string) => {
                if (end[0] === "." && str[offset - 1] === ".") return m;
                if (end[0] === "." && ABBREVIATION.test(str.slice(0, offset))) return m;
                return end + capitalizeWord(pre, word);
            }
        );
    }

    if (s.addPeriod || s.allCapsExclaim || s.guessQuestions) {
        const m = body.match(/^([\s\S]*?)([*_~|"')\]]*)$/)!;
        let core = m[1];
        let tail = m[2];
        // "poppin'" / "goin'": that apostrophe belongs to the word, not to a closing quote
        if (tail.startsWith("'") && /[A-Za-z]in$/i.test(core)) { core += "'"; tail = tail.slice(1); }
        const last = core[core.length - 1];

        if (last && (/[\p{L}\p{N}]/u.test(last) || /in'$/i.test(core))) {
            const lastWord = (core.match(/[\p{L}\p{N}']+$/u)?.[0] ?? "").toLowerCase();
            if (!NO_PERIOD_WORDS.has(lastWord)) {
                const lastSentence = core.split(/[.!?]\s+/).pop() ?? core;
                const plain = lastSentence.replace(/^[*_~|"'(\[\s]+/, "");
                const letters = lastSentence.match(/\p{L}/gu) ?? [];
                let allCaps = letters.length >= 3 && lastSentence === lastSentence.toUpperCase();
                if (allCaps) {
                    const words = plain.split(/\s+/).filter(Boolean);
                    const only = words.length === 1 ? words[0].replace(/[^\p{L}\p{N}]/gu, "").toLowerCase() : "";
                    if (only && (parseList(s.alwaysCaps).includes(only) || BUILTIN_CAPS.includes(only) || only === "vetcon")) allCaps = false;
                }

                let punct = "";
                if (s.guessQuestions && (QUESTION.test(plain) || isYetQuestion(plain))) punct = "?";
                else if (allCaps && s.allCapsExclaim) punct = "!";
                else if (s.addPeriod) punct = ".";

                body = /[)\]]/.test(tail) ? core + tail + punct : core + punct + tail;
            }
        }
    }

    return prefix + body + trailing;
}

function polish(input: string): string {
    const s = settings.store;
    if (s.debug) {
        console.log("[Sulphur's Grammar Fixer] message received", {
            input, grammar: s.grammarEnabled, abbreviations: s.abbreviationsEnabled
        });
    }
    if (!s.grammarEnabled && !s.abbreviationsEnabled) return input;

    const prefixes = s.ignorePrefixes.split(",").map(p => p.trim()).filter(Boolean);
    for (const p of BUILTIN_PREFIXES) if (!prefixes.includes(p)) prefixes.push(p);
    const trimmed = input.trimStart();
    if (prefixes.some(p => trimmed.startsWith(p))) return input;

    const stash: string[] = [];
    let text = input.replace(PROTECTED, m => `\u0001${stash.push(m) - 1}\u0002`);

    if (s.abbreviationsEnabled) text = expandAbbreviations(text);
    if (s.grammarEnabled) {
        text = fixWords(text);
        text = text.split("\n").map(fixLine).join("\n");
    }

    const result = text.replace(/\u0001(\d+)\u0002/g, (_m, i) => stash[+i]);
    if (s.debug) console.log("[Sulphur's Grammar Fixer] result", { input, result });
    return result;
}

// ---------- effects: animation + sound ----------

const FX_STYLE = `
.ap-wrap{position:relative;display:inline-flex;align-items:center;justify-content:center;width:24px;height:24px;}
.ap-icon{display:inline-flex;transform-origin:center;}
.ap-on{animation:ap-pop-on .75s cubic-bezier(.2,1.3,.4,1);}
.ap-off{animation:ap-pop-off .55s ease;}
@keyframes ap-pop-on{
  0%{transform:scale(1) rotate(0);filter:none}
  25%{transform:scale(1.7) rotate(-25deg);filter:drop-shadow(0 0 8px var(--ap-color)) brightness(1.7)}
  65%{transform:scale(.88) rotate(380deg);filter:drop-shadow(0 0 5px var(--ap-color)) brightness(1.3)}
  100%{transform:scale(1) rotate(360deg);filter:none}
}
@keyframes ap-pop-off{
  0%{transform:scale(1) translateX(0)}
  15%{transform:scale(.75) translateX(-4px)}
  30%{transform:scale(.75) translateX(4px)}
  45%{transform:scale(.8) translateX(-3px)}
  60%{transform:scale(.85) translateX(3px)}
  100%{transform:scale(1) translateX(0)}
}
.ap-fx{position:absolute;left:50%;top:50%;width:0;height:0;pointer-events:none;z-index:100;}
.ap-ring{position:absolute;left:-12px;top:-12px;width:20px;height:20px;border:2px solid;border-radius:50%;animation:ap-ring .65s ease-out forwards;}
@keyframes ap-ring{from{transform:scale(.4);opacity:1}to{transform:scale(3);opacity:0}}
.ap-particle{position:absolute;left:0;top:0;border-radius:50%;animation:ap-fly .7s cubic-bezier(.1,.7,.3,1) forwards;}
@keyframes ap-fly{
  0%{transform:translate(0,0) scale(1.2);opacity:1}
  100%{transform:translate(var(--dx),var(--dy)) scale(0);opacity:0}
}
.ap-label{position:absolute;left:0;top:-16px;font:800 11px sans-serif;white-space:nowrap;animation:ap-rise .95s ease-out forwards;text-shadow:0 0 6px currentColor;}
@keyframes ap-rise{
  0%{transform:translate(-50%,8px) scale(.4);opacity:0}
  25%{transform:translate(-50%,-4px) scale(1.25);opacity:1}
  100%{transform:translate(-50%,-30px) scale(1);opacity:0}
}
@media (prefers-reduced-motion:reduce){
  .ap-on,.ap-off,.ap-ring,.ap-particle,.ap-label{animation-duration:.01s}
}

.ap-tune{animation:ap-tune .55s cubic-bezier(.2,1.3,.4,1);}
@keyframes ap-tune{
  0%{transform:scale(1) rotate(0)}
  30%{transform:scale(1.55) rotate(-35deg);filter:drop-shadow(0 0 7px var(--ap-color)) brightness(1.5)}
  70%{transform:scale(.92) rotate(12deg)}
  100%{transform:scale(1) rotate(0);filter:none}
}
.apm{display:flex;min-height:430px;max-height:68vh;margin:0 -16px;color:#dbdee1;}
.apm-tabs{width:176px;flex-shrink:0;padding:12px 8px;display:flex;flex-direction:column;gap:2px;background:#2b2d31;}
.apm-tab{border:0;background:transparent;text-align:left;padding:9px 12px;border-radius:6px;cursor:pointer;font-size:14px;font-weight:600;color:#b5bac1;transition:background .15s,color .15s,transform .18s cubic-bezier(.3,1.4,.5,1);}
.apm-tab:hover{background:#35373c;color:#dbdee1;transform:translateX(4px);}
.apm-tab.on{background:#404249;color:#f2f3f5;transform:translateX(4px);}
.apm-body{flex:1;overflow-y:auto;color-scheme:dark;padding:6px 22px 22px;animation:apm-in .3s cubic-bezier(.2,.9,.3,1);}
@keyframes apm-in{from{opacity:0;transform:translateX(16px)}to{opacity:1;transform:none}}
.apm-h{font-size:18px;font-weight:700;color:#f2f3f5;margin:16px 0 2px;}
.apm-sub{font-size:13px;color:#b5bac1;margin-bottom:8px;}
.apm-row{display:flex;align-items:center;gap:16px;padding:13px 0;border-bottom:1px solid #3f4147;}
.apm-rt{flex:1;min-width:0;}
.apm-title{font-weight:600;font-size:15px;color:#f2f3f5;}
.apm-title,.apm-desc,.apm-sub,.apm-h,.apm-name,.apm-txt{-webkit-font-smoothing:antialiased;}
.apm-desc{font-size:12.5px;color:#b5bac1;margin-top:2px;}
.apm-swwrap{position:relative;display:inline-flex;flex-shrink:0;}
.apm-sw{position:relative;width:46px;height:26px;border-radius:13px;border:0;padding:0;cursor:pointer;background:#80848e;transition:background .25s;}
.apm-sw.on{background:#23a55a;}
.apm-sw::after{content:"";position:absolute;top:3px;left:3px;width:20px;height:20px;border-radius:50%;background:#fff;transition:transform .3s cubic-bezier(.3,1.6,.5,1),width .12s;}
.apm-sw.on::after{transform:translateX(20px);}
.apm-sw:active::after{width:25px;}
.apm-sw.on:active::after{transform:translateX(15px);}
.apm-ta{width:100%;box-sizing:border-box;background:#191919;color:#ffffff;caret-color:#ffffff;color-scheme:dark;scrollbar-color:#555 #191919;border:1px solid #2c2c2c;border-radius:8px;padding:10px 12px;font:13px/1.55 Consolas,'Cascadia Mono',monospace;resize:vertical;outline:none;transition:box-shadow .15s,border-color .15s;}
.apm-ta::placeholder{color:#8d9199;}
.apm-ta::selection{background:#5865f2;color:#fff;}
.apm-ta:focus{border-color:#5865f2;box-shadow:0 0 0 2px rgba(88,101,242,.45);}
.apm-btn{border:0;border-radius:6px;padding:8px 16px;font-weight:600;font-size:14px;cursor:pointer;color:#fff;background:#5865f2;transition:transform .15s,filter .15s,box-shadow .2s;}
.apm-btn:hover{filter:brightness(1.12);transform:translateY(-2px);box-shadow:0 6px 14px rgba(0,0,0,.25);}
.apm-btn:active{transform:scale(.95);}
.apm-btn.grey{background:#4e5058;}
.apm-btns{display:flex;gap:10px;margin-top:14px;}
.apd-icon{width:38px;height:38px;border:0;border-radius:8px;background:#5865f2;color:#fff;display:inline-flex;align-items:center;justify-content:center;cursor:pointer;padding:0;transition:transform .18s cubic-bezier(.3,1.4,.5,1),filter .15s,box-shadow .2s;}
.apd-icon:hover{filter:brightness(1.15);transform:translateY(-2px) scale(1.06);box-shadow:0 6px 14px rgba(0,0,0,.3);}
.apd-icon:active{transform:scale(.92);}
.apd{padding:6px 2px 4px;color:#dbdee1;}
.apd-top{display:flex;align-items:center;gap:14px;margin-bottom:14px;}
.apd-logo{width:56px;height:56px;border-radius:14px;background:#5865f2;color:#fff;display:flex;align-items:center;justify-content:center;flex-shrink:0;}
.apd-text{font-size:15px;line-height:1.4;color:#dbdee1;}
.apd-join{display:flex;align-items:center;justify-content:center;gap:10px;width:100%;border:0;border-radius:6px;padding:12px 16px;background:#5865f2;color:#fff;font-size:16px;font-weight:700;cursor:pointer;transition:transform .15s,filter .15s,box-shadow .2s;}
.apd-join:hover{filter:brightness(1.12);transform:translateY(-2px);box-shadow:0 6px 14px rgba(0,0,0,.3);}
.apd-join:active{transform:scale(.97);}
.apd-join:disabled{opacity:.7;cursor:wait;transform:none;filter:none;box-shadow:none;}
.apd-check{display:flex;align-items:center;gap:10px;margin:16px 0 4px;font-size:14px;color:#dbdee1;cursor:pointer;user-select:none;}
.apd-check input{width:18px;height:18px;accent-color:#5865f2;cursor:pointer;margin:0;}
.apd-foot{display:flex;justify-content:flex-end;gap:10px;margin-top:18px;}
.apm-range{width:100%;accent-color:#5865f2;}
.apm-msg{display:flex;gap:12px;padding:8px 0;animation:apm-in .35s cubic-bezier(.2,.9,.3,1);}
.apm-av{width:36px;height:36px;border-radius:50%;flex-shrink:0;display:flex;align-items:center;justify-content:center;color:#fff;font-weight:700;}
.apm-name{font-weight:600;color:#f2f3f5;font-size:14px;}
.apm-txt{color:#dbdee1;font-size:15px;white-space:pre-wrap;word-break:break-word;}
.ap-trig{position:relative;display:inline-flex;align-items:center;justify-content:center;width:32px;height:32px;margin:0 2px;border:0;padding:0;background:transparent;color:#b5bac1;cursor:pointer;border-radius:6px;transition:color .15s;}
.ap-trig:hover,.ap-trig.open{color:#f2f3f5;}
.ap-trig-icon{display:inline-flex;transition:transform .42s cubic-bezier(.34,1.56,.64,1);}
.ap-trig.open .ap-trig-icon{transform:scale(1.14) rotate(-9deg);}
.ap-spark{transition:fill .3s;transform-origin:19px 6.5px;}
.ap-trig.open .ap-spark{animation:ap-twinkle .9s ease-in-out infinite;}
@keyframes ap-twinkle{0%,100%{transform:scale(1) rotate(0)}50%{transform:scale(1.35) rotate(45deg)}}
.ap-warn{transform-origin:19px 6.5px;animation:ap-warn-pulse 2.4s ease-in-out infinite;}
@keyframes ap-warn-pulse{0%,100%{transform:scale(1)}50%{transform:scale(1.14)}}
.ap-warn-dot{position:absolute;top:-3px;right:-4px;width:13px;height:13px;border-radius:50%;background:#f0b232;color:#1e1f22;font:800 10px/13px sans-serif;text-align:center;pointer-events:none;}
.ap-upd{display:flex;justify-content:center;align-items:center;margin:0 auto 4px;padding:3px 10px;border:0;background:transparent;cursor:pointer;font:700 13px/1 sans-serif;color:#f0b232;text-shadow:0 1px 4px rgba(0,0,0,.85);}
.ap-upd:hover{filter:brightness(1.25);}
.ap-upd-part{display:inline-block;opacity:0;transform:translateY(18px) scale(.25);transition:transform .18s ease-in,opacity .15s ease;transition-delay:calc((2 - var(--i)) * 22ms);}
.ap-pop.open .ap-upd-part{opacity:1;transform:none;transition:transform .5s cubic-bezier(.34,1.7,.55,1),opacity .22s ease;transition-delay:calc(var(--i) * 55ms + 50ms);}
.apd-cmd{display:block;width:100%;box-sizing:border-box;margin-top:10px;padding:8px 10px;border-radius:6px;border:1px solid #3a3c43;background:#1e1f22;color:#dbdee1;font:12px Consolas,monospace;}
.apd-note{margin-top:10px;font-size:13px;line-height:1.4;color:#b5bac1;}
.ap-pop{position:fixed;z-index:2000;transform:translateX(-50%);padding-bottom:10px;pointer-events:none;color:#b5bac1;--ap-knock:#1e1f22;}
.ap-pop.open{pointer-events:auto;}
.ap-pop-in{display:flex;gap:2px;padding:4px 6px;border-radius:14px;background:#1e1f22;border:1px solid #3a3c43;box-shadow:0 10px 28px rgba(0,0,0,.45);transform-origin:50% 100%;opacity:0;transform:translateY(14px) scale(.55);transition:opacity .18s ease,transform .22s cubic-bezier(.4,0,.8,.6);}
.ap-pop.open .ap-pop-in{opacity:1;transform:none;transition:opacity .2s ease,transform .42s cubic-bezier(.34,1.56,.64,1);}
.ap-pop-item{display:flex;opacity:0;transform:translateY(18px) scale(.25);transition:transform .18s ease-in,opacity .15s ease;transition-delay:calc((2 - var(--i)) * 22ms);}
.ap-pop.open .ap-pop-item{opacity:1;transform:none;transition:transform .5s cubic-bezier(.34,1.7,.55,1),opacity .22s ease;transition-delay:calc(var(--i) * 55ms + 50ms);}
@media (prefers-reduced-motion:reduce){.ap-tune,.apm-body,.apm-msg{animation-duration:.01s}.ap-pop-in,.ap-pop-item,.ap-upd-part,.ap-trig-icon{transition-duration:.01s!important;transition-delay:0s!important}}
`;

const FX_COLORS = {
    grammar: ["#43e6a0", "#4dd0ff", "#ffe066", "#ffffff"],
    abbr: ["#c77dff", "#ff6bd6", "#ffd166", "#ffffff"],
    tune: ["#5865f2", "#00b0f4", "#ffd166", "#ffffff"],
    off: ["#f04747", "#b9bbbe", "#7a7d85"]
};

const PARTICLES = Array.from({ length: 14 }, (_, i) => {
    const angle = (i / 14) * Math.PI * 2 + (i % 2 ? 0.22 : 0);
    const dist = 22 + (i % 3) * 8;
    return {
        dx: Math.round(Math.cos(angle) * dist),
        dy: Math.round(Math.sin(angle) * dist),
        size: 3 + (i % 3),
        delay: (i % 4) * 0.025
    };
});

let audioCtx: AudioContext | null = null;

function getAudio(): AudioContext | null {
    try {
        if (!audioCtx) {
            const Ctor = window.AudioContext ?? (window as any).webkitAudioContext;
            if (!Ctor) return null;
            audioCtx = new Ctor();
        }
        if (audioCtx.state === "suspended") void audioCtx.resume();
        return audioCtx;
    } catch {
        return null;
    }
}

function tone(
    ctx: AudioContext,
    o: { freq: number; endFreq?: number; start: number; dur: number; type: OscillatorType; gain: number; }
) {
    if (o.gain <= 0.0001) return;
    const osc = ctx.createOscillator();
    const g = ctx.createGain();
    osc.type = o.type;
    osc.frequency.setValueAtTime(o.freq, o.start);
    if (o.endFreq) osc.frequency.exponentialRampToValueAtTime(o.endFreq, o.start + o.dur);
    g.gain.setValueAtTime(0.0001, o.start);
    g.gain.exponentialRampToValueAtTime(o.gain, o.start + 0.012);
    g.gain.exponentialRampToValueAtTime(0.0001, o.start + o.dur);
    osc.connect(g).connect(ctx.destination);
    osc.start(o.start);
    osc.stop(o.start + o.dur + 0.05);
}

function playSound(on: boolean, variant: "grammar" | "abbr") {
    try {
        const ctx = getAudio();
        if (!ctx) return;
        const vol = Math.max(0, Math.min(100, settings.store.volume ?? 60)) / 100;
        const t = ctx.currentTime + 0.01;

        if (on) {
            // rising sparkle arpeggio, a different scale per button
            const notes = variant === "grammar"
                ? [523.25, 659.25, 783.99, 1046.5]
                : [440, 554.37, 659.25, 880, 1108.73];
            const type: OscillatorType = variant === "grammar" ? "triangle" : "square";
            notes.forEach((f, i) =>
                tone(ctx, { freq: f, start: t + i * 0.065, dur: 0.22, type, gain: (variant === "grammar" ? 0.16 : 0.07) * vol })
            );
            tone(ctx, { freq: 2093, endFreq: 3520, start: t + 0.18, dur: 0.4, type: "sine", gain: 0.06 * vol });
            tone(ctx, { freq: 130, endFreq: 260, start: t, dur: 0.12, type: "sine", gain: 0.18 * vol });
        } else {
            // falling power-down
            tone(ctx, { freq: 700, endFreq: 160, start: t, dur: 0.3, type: "sawtooth", gain: 0.08 * vol });
            tone(ctx, { freq: 110, endFreq: 50, start: t, dur: 0.22, type: "sine", gain: 0.2 * vol });
        }
    } catch (e) {
        console.error("[Sulphur's Grammar Fixer] sound failed", e);
    }
}

// short feedback for switches inside the settings window
function playBlip(on: boolean) {
    try {
        const ctx = getAudio();
        if (!ctx) return;
        const vol = Math.max(0, Math.min(100, settings.store.volume ?? 60)) / 100;
        const t = ctx.currentTime + 0.01;
        if (on) {
            tone(ctx, { freq: 660, start: t, dur: 0.11, type: "triangle", gain: 0.14 * vol });
            tone(ctx, { freq: 990, start: t + 0.06, dur: 0.16, type: "triangle", gain: 0.14 * vol });
            tone(ctx, { freq: 2200, endFreq: 3000, start: t + 0.08, dur: 0.18, type: "sine", gain: 0.04 * vol });
        } else {
            tone(ctx, { freq: 520, endFreq: 260, start: t, dur: 0.17, type: "triangle", gain: 0.13 * vol });
        }
    } catch { /* ignore */ }
}

// soft little pops when the hover menu opens / closes
function playPop(open: boolean) {
    try {
        const ctx = getAudio();
        if (!ctx) return;
        const vol = Math.max(0, Math.min(100, settings.store.volume ?? 60)) / 100;
        const t = ctx.currentTime + 0.01;
        if (open) {
            [587.33, 739.99, 880].forEach((f, i) =>
                tone(ctx, { freq: f, start: t + 0.05 * i + 0.04, dur: 0.16, type: "sine", gain: 0.075 * vol }));
            tone(ctx, { freq: 1760, endFreq: 2349, start: t + 0.12, dur: 0.22, type: "sine", gain: 0.02 * vol });
            tone(ctx, { freq: 120, endFreq: 200, start: t, dur: 0.1, type: "sine", gain: 0.08 * vol });
        } else {
            tone(ctx, { freq: 740, endFreq: 440, start: t, dur: 0.17, type: "sine", gain: 0.05 * vol });
        }
    } catch { /* ignore */ }
}

// the customize button
function playClick() {
    try {
        const ctx = getAudio();
        if (!ctx) return;
        const vol = Math.max(0, Math.min(100, settings.store.volume ?? 60)) / 100;
        const t = ctx.currentTime + 0.01;
        tone(ctx, { freq: 784, start: t, dur: 0.09, type: "triangle", gain: 0.15 * vol });
        tone(ctx, { freq: 1175, start: t + 0.05, dur: 0.12, type: "triangle", gain: 0.15 * vol });
        tone(ctx, { freq: 1760, endFreq: 2637, start: t + 0.08, dur: 0.22, type: "sine", gain: 0.05 * vol });
        tone(ctx, { freq: 150, endFreq: 230, start: t, dur: 0.1, type: "sine", gain: 0.16 * vol });
    } catch { /* ignore */ }
}

// ---------- chat bar buttons ----------

function GrammarIcon({ enabled = true, className }: { enabled?: boolean; className?: string; }) {
    return (
        <svg width="24" height="24" viewBox="0 0 24 24" className={className} aria-hidden="true">
            <text x="12" y="17" textAnchor="middle" fontSize="15" fontWeight="700" fontFamily="sans-serif" fill="currentColor">Aa</text>
            {!enabled && <line x1="3" y1="21" x2="21" y2="3" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" />}
        </svg>
    );
}

function AbbreviationIcon({ enabled = true, className }: { enabled?: boolean; className?: string; }) {
    return (
        <svg width="24" height="24" viewBox="0 0 24 24" className={className} aria-hidden="true">
            <text x="12" y="16" textAnchor="middle" fontSize="9.5" fontWeight="800" fontFamily="sans-serif" fill="currentColor">BTW</text>
            {!enabled && <line x1="3" y1="21" x2="21" y2="3" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" />}
        </svg>
    );
}

type Variant = "grammar" | "abbr" | "tune";
type Burst = { id: number; on: boolean; };

function TuneIcon({ className }: { className?: string; }) {
    return (
        <svg width="24" height="24" viewBox="0 0 24 24" className={className} aria-hidden="true">
            <g stroke="currentColor" strokeWidth="2" strokeLinecap="round">
                <line x1="4" y1="7" x2="20" y2="7" />
                <line x1="4" y1="12" x2="20" y2="12" />
                <line x1="4" y1="17" x2="20" y2="17" />
            </g>
            <g fill="currentColor" stroke="var(--ap-knock, #2b2d31)" strokeWidth="1.5">
                <circle cx="9" cy="7" r="2.6" />
                <circle cx="16" cy="12" r="2.6" />
                <circle cx="11" cy="17" r="2.6" />
            </g>
        </svg>
    );
}

function useBurst() {
    const [burst, setBurst] = useState<Burst | null>(null);
    const fire = (on: boolean) => {
        if (!settings.store.effects) return;
        const id = Date.now() + Math.random();
        setBurst({ id, on });
        setTimeout(() => setBurst(b => (b && b.id === id ? null : b)), 1000);
    };
    return [burst, fire] as const;
}

// ring + sparks + floating ON/OFF label, centred on the nearest positioned parent
function BurstLayer({ burst, variant, showLabel = true }: { burst: Burst | null; variant: Variant; showLabel?: boolean; }) {
    if (!burst) return null;
    const colors = burst.on ? FX_COLORS[variant] : FX_COLORS.off;
    const accent = colors[0];
    return (
        <span className="ap-fx" key={`fx-${burst.id}`} aria-hidden="true">
            <span className="ap-ring" style={{ borderColor: accent }} />
            {showLabel && <span className="ap-label" style={{ color: accent }}>{burst.on ? "ON" : "OFF"}</span>}
            {PARTICLES.slice(0, burst.on ? 14 : 6).map((p, i) => (
                <span
                    key={i}
                    className="ap-particle"
                    style={{
                        width: p.size,
                        height: p.size,
                        marginLeft: -p.size / 2,
                        marginTop: -p.size / 2,
                        background: colors[i % colors.length],
                        animationDelay: `${p.delay}s`,
                        "--dx": `${p.dx}px`,
                        "--dy": `${p.dy}px`
                    } as any}
                />
            ))}
        </span>
    );
}

function FxButton({ enabled, tooltip, onToggle, variant, children }: {
    enabled: boolean;
    tooltip: string;
    onToggle: (next: boolean) => void;
    variant: "grammar" | "abbr";
    children: any;
}) {
    const [burst, fire] = useBurst();

    const handleClick = () => {
        const next = !enabled;
        onToggle(next);
        if (settings.store.sounds) playSound(next, variant);
        fire(next);
    };

    const accent = (burst?.on === false ? FX_COLORS.off : FX_COLORS[variant])[0];

    return (
        <ChatBarButton tooltip={tooltip} onClick={handleClick}>
            <span className="ap-wrap">
                <span
                    key={burst?.id ?? "idle"}
                    className={burst ? (burst.on ? "ap-icon ap-on" : "ap-icon ap-off") : "ap-icon"}
                    style={{ "--ap-color": accent } as any}
                >
                    {children}
                </span>
                <BurstLayer burst={burst} variant={variant} />
            </span>
        </ChatBarButton>
    );
}

function TuneButton({ onOpen, badge = true }: { onOpen?: () => void; badge?: boolean; }) {
    const [burst, fire] = useBurst();
    const upd = useUpdateInfo();

    const handleClick = () => {
        if (settings.store.sounds) playClick();
        fire(true);
        onOpen?.();
        openModal(props => <SettingsModal modalProps={props} />);
    };

    return (
        <ChatBarButton tooltip="Customize Sulphur's Grammar Fixer" onClick={handleClick}>
            <span className="ap-wrap">
                <span
                    key={burst?.id ?? "idle"}
                    className={burst ? "ap-icon ap-tune" : "ap-icon"}
                    style={{ "--ap-color": FX_COLORS.tune[0] } as any}
                >
                    <TuneIcon />
                </span>
                {badge && upd && <span className="ap-warn-dot" aria-hidden="true">!</span>}
                <BurstLayer burst={burst} variant="tune" showLabel={false} />
            </span>
        </ChatBarButton>
    );
}

// ---------- the three buttons, and the single icon that pops them out on hover ----------

function GrammarBtn() {
    const { grammarEnabled } = settings.use(["grammarEnabled"]);
    return (
        <FxButton
            variant="grammar"
            enabled={grammarEnabled}
            tooltip={grammarEnabled ? "Auto grammar: ON (click to turn off)" : "Auto grammar: OFF (click to turn on)"}
            onToggle={next => { settings.store.grammarEnabled = next; }}
        >
            <GrammarIcon enabled={grammarEnabled} />
        </FxButton>
    );
}

function AbbrBtn() {
    const { abbreviationsEnabled } = settings.use(["abbreviationsEnabled"]);
    return (
        <FxButton
            variant="abbr"
            enabled={abbreviationsEnabled}
            tooltip={abbreviationsEnabled ? "Expand abbreviations: ON (click to turn off)" : "Expand abbreviations: OFF (click to turn on)"}
            onToggle={next => { settings.store.abbreviationsEnabled = next; }}
        >
            <AbbreviationIcon enabled={abbreviationsEnabled} />
        </FxButton>
    );
}

function MainIcon({ active, outdated = false }: { active: boolean; outdated?: boolean; }) {
    return (
        <svg width="24" height="24" viewBox="0 0 24 24" aria-hidden="true">
            <text x="9" y="19" textAnchor="middle" fontSize="13.5" fontWeight="700" fontFamily="sans-serif" fill="currentColor">Aa</text>
            {outdated ? (
                // Discord-style warning badge instead of the star when a newer version exists
                <g className="ap-warn">
                    <circle cx="19" cy="6.5" r="4.7" fill="#f0b232" />
                    <rect x="18.15" y="3.5" width="1.7" height="3.6" rx=".85" fill="#1e1f22" />
                    <circle cx="19" cy="9.1" r="1" fill="#1e1f22" />
                </g>
            ) : (
                <path
                    className="ap-spark"
                    d="M19 2.5l1.1 2.9 2.9 1.1-2.9 1.1L19 10.5l-1.1-2.9L15 6.5l2.9-1.1z"
                    fill={active ? "#43e6a0" : "#80848e"}
                />
            )}
        </svg>
    );
}

// Our CSS lives in the main window. Discord can show a chat in another document (a popped-out window), where the
// button and its menu would be unstyled and look dead, so the styles are copied into whichever document the button is in.
function ensureStyle(doc?: Document | null) {
    if (!doc || !doc.head || doc.getElementById("autopolish-fx")) return;
    const el = doc.createElement("style");
    el.id = "autopolish-fx";
    el.textContent = FX_STYLE;
    doc.head.appendChild(el);
}

function StyleGuard() {
    const ref = useRef<HTMLSpanElement>(null);
    useEffect(() => { ensureStyle(ref.current?.ownerDocument); });
    return <span ref={ref} style={{ display: "none" }} />;
}

function HoverMenu() {
    const { grammarEnabled, abbreviationsEnabled } = settings.use(["grammarEnabled", "abbreviationsEnabled"]);
    const upd = useUpdateInfo();
    const trig = useRef<HTMLButtonElement>(null);
    const [mounted, setMounted] = useState(false);
    const [open, setOpen] = useState(false);
    const [pos, setPos] = useState({ left: 0, bottom: 0 });
    const isOpen = useRef(false);
    const closeTimer = useRef<any>(0);
    const hideTimer = useRef<any>(0);
    const showTimer = useRef<any>(0);

    useEffect(() => () => {
        clearTimeout(closeTimer.current);
        clearTimeout(hideTimer.current);
        clearTimeout(showTimer.current);
    }, []);

    useEffect(() => {
        if (!mounted) return;
        const doc = trig.current?.ownerDocument ?? document;
        const away = (e: Event) => {
            const t = e.target as Node | null;
            if (t && (trig.current?.contains(t) || (t as HTMLElement).closest?.(".ap-pop"))) return;
            if (isOpen.current) hide(0);
        };
        doc.addEventListener("mousedown", away, true);
        return () => doc.removeEventListener("mousedown", away, true);
    }, [mounted]);

    const show = () => {
        clearTimeout(closeTimer.current);
        clearTimeout(hideTimer.current);
        if (isOpen.current) return;
        isOpen.current = true;
        const r = trig.current?.getBoundingClientRect();
        const win = trig.current?.ownerDocument?.defaultView ?? window;
        ensureStyle(trig.current?.ownerDocument);
        if (r) setPos({ left: r.left + r.width / 2, bottom: win.innerHeight - r.top + 2 });
        setMounted(true);
        // one frame in the hidden state first, so the pop-out can animate
        showTimer.current = setTimeout(() => setOpen(true), 24);
        if (settings.store.sounds) playPop(true);
    };

    const hide = (delay = 170) => {
        clearTimeout(closeTimer.current);
        closeTimer.current = setTimeout(() => {
            clearTimeout(showTimer.current);
            if (isOpen.current && settings.store.sounds) playPop(false);
            isOpen.current = false;
            setOpen(false);
            hideTimer.current = setTimeout(() => setMounted(false), 650);
        }, delay);
    };

    return (
        <>
            <button
                ref={trig}
                type="button"
                className={open ? "ap-trig open" : "ap-trig"}
                aria-label="Sulphur's Grammar Fixer"
                onMouseEnter={show}
                onMouseLeave={() => hide()}
                onClick={() => { if (!isOpen.current) show(); }}
            >
                <span className="ap-trig-icon"><MainIcon active={grammarEnabled || abbreviationsEnabled} outdated={!!upd} /></span>
            </button>
            {mounted && ReactDOM.createPortal(
                <div
                    className={open ? "ap-pop open" : "ap-pop"}
                    style={{ left: pos.left, bottom: pos.bottom }}
                    onMouseEnter={show}
                    onMouseLeave={() => hide()}
                >
                    {upd && (
                        <button
                            className="ap-upd" aria-label="Update available"
                            title={`Version ${upd.tag} is available (you have ${VERSION}). Click for details.`}
                            onClick={() => { if (settings.store.sounds) playClick(); hide(0); openUpdatePrompt(upd); }}
                        >
                            {["Up", "da", "te"].map((part, i) => (
                                <span key={i} className="ap-upd-part" style={{ "--i": i } as any}>{part}</span>
                            ))}
                        </button>
                    )}
                    <div className="ap-pop-in">
                        <div className="ap-pop-item" style={{ "--i": 0 } as any}><GrammarBtn /></div>
                        <div className="ap-pop-item" style={{ "--i": 1 } as any}><AbbrBtn /></div>
                        <div className="ap-pop-item" style={{ "--i": 2 } as any}><TuneButton badge={false} onOpen={() => hide(0)} /></div>
                    </div>
                </div>,
                trig.current?.ownerDocument?.body ?? document.body
            )}
        </>
    );
}

// ---------- customize window ----------

const ALL_KEYS = [
    "grammarEnabled", "abbreviationsEnabled", "hoverMenu", "effects", "sounds", "volume",
    "capitalize", "addPeriod", "allCapsExclaim", "guessQuestions", "contractions", "fixI", "typos",
    "fixArticles", "fixRepeats", "fixSpacing", "properNouns", "slang", "ranks", "commas",
    "alwaysCaps", "customWords", "abbreviationList", "ignorePrefixes", "debug", "checkUpdates"
];

const TABS: [string, string][] = [
    ["general", "General"],
    ["grammar", "Grammar"],
    ["abbreviations", "Abbreviations"],
    ["words", "Words"],
    ["preview", "Preview"],
    ["advanced", "Advanced"]
];

const GRAMMAR_ROWS: [string, string, string][] = [
    ["capitalize", "Capital letters", "The first letter of every sentence."],
    ["addPeriod", "Add a full stop", "Ends a message with . when you left it off. Your own ? and ! are kept."],
    ["guessQuestions", "Detect questions", "\"what is that\" or \"do you know\" end with ? instead of ."],
    ["allCapsExclaim", "Shouting gets !", "A sentence in ALL CAPS ends with ! instead of ."],
    ["contractions", "Contractions", "dont becomes don't, im becomes I'm, its a becomes it's a."],
    ["fixI", "Capital I", "A lone i becomes I (also in i'll, i've)."],
    ["typos", "Common typos", "teh, recieve, definately and friends. Checked locally, nothing is sent anywhere."],
    ["fixArticles", "a / an", "\"a apple\" becomes \"an apple\"."],
    ["fixRepeats", "Repeated words", "\"the the\" becomes \"the\"."],
    ["fixSpacing", "Spacing", "Removes double spaces and fixes \"hello,world\"."],
    ["properNouns", "Days, months, languages", "monday becomes Monday, english becomes English."],
    ["slang", "Slang", "js becomes just, ima becomes I'm going to, yh / ye become yeah, smt / sum become something, em becomes them, gng becomes gang, whatevs becomes whatever, lwk becomes low-key, d2 becomes D2, till becomes until, wsp becomes What's poppin', ez becomes easy, asw becomes as well, apps becomes applications, pd becomes Police Department, p-ops becomes Police Operations Staff, cause becomes because, boutta becomes about to, ykw becomes you know what, lyk becomes let you know, tbf becomes to be fair, RIP (capitals) becomes R.I.P., cgs becomes congrats, vet con / vetcon becomes VET/CON, lowk becomes low-key, yea becomes yeah, etc becomes etcetera."],
    ["ranks", "Police ranks", "For police roleplay. Works in any case (sgt, SGT). Short ones that are also normal words (con, com, ac, dc, po, rec, col, maj, ins) need capitals, to be on a line by themselves, or something like \"a con\" / \"was a con\" before them: REC Recruit, PO Police Officer, CON Constable, CPL Corporal, SGT Sergeant, LT Lieutenant, CPT Captain, MAJ Major, COL Colonel, CDR Commander, D/COM Deputy Commissioner, COM Commissioner, SUPT Superintendent, CR Chief Rank, CRS Chief Ranks, C/SUPT or CSUPT Chief Superintendent, D/INS Deputy Inspector, INS Inspector, C/INS or CINS Chief Inspector, DC Deputy Chief, AC Assistant Chief, CoP Chief of Police (CoP only with exactly that capitalization)."],
    ["commas", "Smart grammar (beta)", "Rewrites run-on sentences: adds commas (\"Updated it now I got it\" becomes \"Updated it now, I've got it\") and fixes mistakes like should of, your welcome and better then. Can be wrong sometimes, so it starts off."]
];

function SwitchRow({ k, title, desc, variant = "grammar" }: { k: string; title: string; desc: string; variant?: Variant; }) {
    const s = settings.use([k as any]) as any;
    const on = !!s[k];
    const [burst, fire] = useBurst();

    const click = () => {
        const next = !on;
        (settings.store as any)[k] = next;
        if (settings.store.sounds) playBlip(next);
        fire(next);
    };

    return (
        <div className="apm-row">
            <div className="apm-rt">
                <div className="apm-title">{title}</div>
                <div className="apm-desc">{desc}</div>
            </div>
            <span className="apm-swwrap">
                <button className={on ? "apm-sw on" : "apm-sw"} onClick={click} aria-label={title} aria-pressed={on} />
                <BurstLayer burst={burst} variant={variant} />
            </span>
        </div>
    );
}

// one entry per line in the window, stored comma separated like before
const toLines = (v: string) => (v ?? "").split(",").join("\n");
const fromLines = (v: string) => v.split(/\r?\n/).join(",");

// ---------- Discord invite ----------

function DiscordIcon({ size = 22 }: { size?: number; }) {
    return (
        <svg width={size} height={size} viewBox="0 0 24 24" fill="#ffffff" aria-hidden="true">
            <path d={DISCORD_PATH} />
        </svg>
    );
}

function openUrl(url: string) {
    try {
        const native = (window as any).VencordNative?.native;
        if (native?.openExternal) { native.openExternal(url); return; }
    } catch { /* fall through */ }
    window.open(url, "_blank", "noopener");
}

function openInvite() {
    openUrl(DISCORD_INVITE);
}

let promptOpen = false;
let promptTimer: any = null;

function openDiscordPrompt() {
    if (promptOpen) return;
    promptOpen = true;
    try {
        openModal(props => (
            <DiscordPromptModal modalProps={{ ...props, onClose: () => { promptOpen = false; props.onClose(); } }} />
        ));
    } catch (e) {
        promptOpen = false;
        throw e;
    }
}

// wait for Discord to finish loading, then show the invite (every start unless "don't ask again")
function schedulePrompt(tries = 0) {
    clearTimeout(promptTimer);
    promptTimer = setTimeout(() => {
        if (settings.store.hideDiscordPrompt) return;
        try { openDiscordPrompt(); } catch { if (tries < 10) schedulePrompt(tries + 1); }
    }, tries === 0 ? 3500 : 2000);
}

function DiscordButton({ style }: { style?: any; }) {
    return (
        <button
            className="apd-icon" style={style} title="Join the Discord" aria-label="Join the Discord"
            onClick={() => { if (settings.store.sounds) playClick(); openDiscordPrompt(); }}
        >
            <DiscordIcon />
        </button>
    );
}

function DiscordSettingsButton() {
    return (
        <div style={{ display: "flex", alignItems: "center", margin: "4px 0 8px" }}>
            <DiscordButton style={{ width: 38, height: 38, border: 0, borderRadius: 8, background: "#5865f2", cursor: "pointer", display: "inline-flex", alignItems: "center", justifyContent: "center", padding: 0 }} />
        </div>
    );
}

// ---------- update check (GitHub releases) ----------

type UpdateInfo = { tag: string; url: string; };

let latestUpdate: UpdateInfo | null = null;
const updateListeners = new Set<() => void>();
let updateOpen = false;
let updateTimer: any = null;

function setLatestUpdate(u: UpdateInfo | null) {
    latestUpdate = u;
    updateListeners.forEach(f => f());
}

function useUpdateInfo(): UpdateInfo | null {
    const [u, setU] = useState<UpdateInfo | null>(latestUpdate);
    useEffect(() => {
        const f = () => setU(latestUpdate);
        updateListeners.add(f);
        f();
        return () => { updateListeners.delete(f); };
    }, []);
    return u;
}

function parseVer(v: string): number[] {
    const n = (String(v).split("-")[0].match(/\d+/g) || []).map(Number).slice(0, 3);
    while (n.length < 3) n.push(0);
    return n;
}

function isNewer(latest: string, current: string): boolean {
    const a = parseVer(latest), b = parseVer(current);
    for (let i = 0; i < 3; i++) if (a[i] !== b[i]) return a[i] > b[i];
    return false;
}

async function fetchLatest(): Promise<UpdateInfo | null> {
    try {
        const ctrl = new AbortController();
        const t = setTimeout(() => ctrl.abort(), 8000);
        const r = await fetch(`https://api.github.com/repos/${REPO}/releases/latest`, { signal: ctrl.signal });
        clearTimeout(t);
        if (!r.ok) return null;
        const j = await r.json();
        const tag = String(j.tag_name ?? "").replace(/^v/i, "");
        if (!tag || j.draft || j.prerelease) return null;
        return { tag, url: j.html_url || RELEASES_URL };
    } catch {
        return null;
    }
}

type NativeApi = {
    updatePlugin: () => Promise<{ ok: boolean; error?: string; nativeChanged?: boolean; }>;
    restart: () => Promise<void>;
};

// the helper that lives in native.ts (only there once native.ts has been installed next to index.tsx)
function getNative(): NativeApi | null {
    try {
        const n = (window as any).VencordNative?.pluginHelpers?.["Sulphur's Grammar Fixer"];
        return n && typeof n.updatePlugin === "function" ? n : null;
    } catch {
        return null;
    }
}

function updateCommand(): string {
    const raw = "https://raw.githubusercontent.com/" + REPO + "/main/";
    const windows = /Win/i.test(navigator.platform || navigator.userAgent);
    return windows
        ? `irm ${raw}Windows/Discord-Plugin/update.ps1 | iex`
        : `curl -fsSL ${raw}Mac/Discord-Plugin/update.sh | bash`;
}

function openUpdatePrompt(info: UpdateInfo) {
    if (updateOpen) return;
    updateOpen = true;
    try {
        openModal(props => (
            <UpdateModal info={info} modalProps={{ ...props, onClose: () => { updateOpen = false; props.onClose(); } }} />
        ));
    } catch (e) {
        updateOpen = false;
        throw e;
    }
}

// "new" = a newer version exists, "current" = you're up to date, "offline" = couldn't reach GitHub
async function checkForUpdate(manual: boolean): Promise<"new" | "current" | "offline"> {
    const info = await fetchLatest();
    if (!info) return "offline";
    if (!isNewer(info.tag, VERSION)) { setLatestUpdate(null); return "current"; }
    setLatestUpdate(info);
    if (manual) { openUpdatePrompt(info); return "new"; }
    if (info.tag === settings.store.skippedVersion) return "new"; // the warning mark stays, the pop-up doesn't
    // don't stack on the Discord invite pop-up
    for (let i = 0; i < 20 && (promptOpen || updateOpen); i++) await new Promise(r => setTimeout(r, 1500));
    if (latestUpdate?.tag === info.tag) openUpdatePrompt(info);
    return "new";
}

function scheduleUpdateCheck() {
    clearTimeout(updateTimer);
    updateTimer = setTimeout(() => {
        if (!settings.store.checkUpdates) return;
        void checkForUpdate(false).catch(() => { });
    }, 7000);
}

function UpdateModal({ modalProps, info }: { modalProps: any; info: UpdateInfo; }) {
    // Escape / clicking outside close the modal without calling onClose, so reset the flag when it goes away
    useEffect(() => () => { updateOpen = false; }, []);
    const [skip, setSkip] = useState(false);
    const [copied, setCopied] = useState(false);
    const [phase, setPhase] = useState<"idle" | "working" | "done" | "error">("idle");
    const [err, setErr] = useState("");
    const [needsRestart, setNeedsRestart] = useState(false);
    const native = getNative();
    const cmd = updateCommand();
    const windows = /Win/i.test(navigator.platform || navigator.userAgent);

    const copy = async () => {
        if (settings.store.sounds) playClick();
        try { await navigator.clipboard.writeText(cmd); setCopied(true); } catch { setCopied(false); }
    };
    const later = () => {
        if (skip) settings.store.skippedVersion = info.tag; // only "Later" saves it, the X and Esc don't
        modalProps.onClose();
    };
    const updateNow = async () => {
        if (!native || phase === "working") return;
        if (settings.store.sounds) playClick();
        setPhase("working");
        setErr("");
        try {
            const r = await native.updatePlugin();
            if (r?.ok) { setNeedsRestart(!!r.nativeChanged); setPhase("done"); setLatestUpdate(null); }
            else { setErr(r?.error || "Something went wrong."); setPhase("error"); }
        } catch (e: any) {
            setErr(String(e?.message ?? e)); setPhase("error");
        }
    };
    const finish = () => {
        if (settings.store.sounds) playClick();
        if (needsRestart && native) void native.restart();
        else location.reload();
    };

    return (
        <ModalRoot {...modalProps} size={ModalSize.SMALL}>
            <ModalHeader>
                <span style={{ flex: 1, fontSize: 20, fontWeight: 700, color: "#f2f3f5" }}>Update available</span>
                <ModalCloseButton onClick={modalProps.onClose} />
            </ModalHeader>
            <ModalContent>
                <div className="apd">
                    <div className="apd-top">
                        <div className="apd-logo" style={{ background: "#f0b232", color: "#1e1f22", fontSize: 30, fontWeight: 800 }}>!</div>
                        <div className="apd-text">Sulphur's Grammar Fixer v{info.tag} is out. You have v{VERSION}.</div>
                    </div>
                    {phase !== "done" && (
                        <>
                            <button className="apd-join" onClick={copy}>
                                {copied ? "Copied! Now paste it" : "Copy the update command"}
                            </button>
                            <input className="apd-cmd" readOnly value={cmd} onFocus={e => e.currentTarget.select()} onClick={e => e.currentTarget.select()} />
                            <div className="apd-note">
                                Paste it into {windows ? "PowerShell" : "Terminal"} and press Enter, then fully restart Discord (quit it from the tray icon and open it again).
                            </div>
                        </>
                    )}
                    {native && phase !== "done" && (
                        <button className="apd-join" style={{ marginTop: 10, background: "#4e5058" }} disabled={phase === "working"} onClick={updateNow}>
                            {phase === "working" ? "Updating... about a minute" : phase === "error" ? "Try again" : "Or update without the terminal"}
                        </button>
                    )}
                    {phase === "done" && (
                        <button className="apd-join" onClick={finish}>
                            {needsRestart ? "Updated! Restart Discord" : "Updated! Reload Discord"}
                        </button>
                    )}
                    {phase === "error" && <div className="apd-note" style={{ color: "#f23f43" }}>{err}</div>}
                    {phase === "working" && <div className="apd-note">Building the new version. Keep Discord open.</div>}
                    <div className="apd-note">
                        <a onClick={() => openUrl(info.url)} style={{ cursor: "pointer" }}>See what's new</a>
                    </div>
                    <label className="apd-check">
                        <input type="checkbox" checked={skip} onChange={e => setSkip(e.target.checked)} />
                        Don't remind me about this version
                    </label>
                    <div className="apd-foot">
                        <button className="apm-btn" onClick={later}>Later</button>
                    </div>
                </div>
            </ModalContent>
        </ModalRoot>
    );
}

function DiscordPromptModal({ modalProps }: { modalProps: any; }) {
    useEffect(() => () => { promptOpen = false; }, []); // also when closed with Escape
    const [dontAsk, setDontAsk] = useState(!!settings.store.hideDiscordPrompt);

    const understood = () => {
        settings.store.hideDiscordPrompt = dontAsk; // only saved here, never on Cancel / X / Esc
        modalProps.onClose();
    };

    return (
        <ModalRoot {...modalProps} size={ModalSize.SMALL}>
            <ModalHeader>
                <span style={{ flex: 1, fontSize: 20, fontWeight: 700, color: "#f2f3f5" }}>Join the Discord</span>
                <ModalCloseButton onClick={modalProps.onClose} />
            </ModalHeader>
            <ModalContent>
                <div className="apd">
                    <div className="apd-top">
                        <div className="apd-logo"><DiscordIcon size={34} /></div>
                        <div className="apd-text">Get updates, new features and fixes for Sulphur's Grammar Fixer.</div>
                    </div>
                    <button className="apd-join" onClick={() => { if (settings.store.sounds) playClick(); openInvite(); }}>
                        <DiscordIcon size={22} /> Join the Discord
                    </button>
                    <label className="apd-check">
                        <input type="checkbox" checked={dontAsk} onChange={e => setDontAsk(e.target.checked)} />
                        Don't ask again
                    </label>
                    <div className="apd-foot">
                        <button className="apm-btn grey" onClick={modalProps.onClose}>Cancel</button>
                        <button className="apm-btn" onClick={understood}>Understood</button>
                    </div>
                </div>
            </ModalContent>
        </ModalRoot>
    );
}

function SettingsModal({ modalProps }: { modalProps: any; }) {
    const s = settings.use(ALL_KEYS as any) as any;
    const [tab, setTab] = useState("general");
    const [chat, setChat] = useState<{ raw: string; out: string; }[]>([]);
    const [draft, setDraft] = useState("");
    const [updMsg, setUpdMsg] = useState("");
    const st = settings.store as any;

    const resetAll = () => {
        const defs = (settings as any).def ?? {};
        for (const k of ALL_KEYS) if (defs[k] && "default" in defs[k]) st[k] = defs[k].default;
        if (st.sounds) playBlip(true);
    };

    const send = () => {
        const raw = draft.trim();
        if (!raw) return;
        let out = raw;
        try { out = polish(raw); } catch { /* keep raw */ }
        setChat(c => [...c, { raw, out }]);
        setDraft("");
        if (st.sounds) playBlip(out !== raw);
    };

    let body: any = null;

    if (tab === "general") {
        body = (
            <>
                <div className="apm-h">General</div>
                <div className="apm-sub">The same switches as the buttons in the chat bar, plus the effects.</div>
                <SwitchRow k="grammarEnabled" title="Auto grammar" desc="Capital letters, full stops, don't / I'm, typos, a / an and more." />
                <SwitchRow k="abbreviationsEnabled" variant="abbr" title="Expand abbreviations" desc="tbh becomes to be honest, u becomes you, and so on." />
                <SwitchRow k="hoverMenu" variant="tune" title="Single hover icon" desc="One icon in the chat bar. Hover it and the buttons pop out. Off shows all three buttons." />
                <SwitchRow k="effects" variant="tune" title="Button effects" desc="The ring, sparks and ON / OFF pop on every switch." />
                <SwitchRow k="sounds" variant="tune" title="Sound effects" desc="A short sound when you switch things on or off." />
                <div className="apm-row" style={{ display: "block" }}>
                    <div className="apm-title">Volume: {s.volume ?? 60}%</div>
                    <input
                        className="apm-range" type="range" min={0} max={100} value={s.volume ?? 60}
                        onChange={e => { st.volume = Number(e.target.value); }}
                        onMouseUp={() => { if (st.sounds) playBlip(true); }}
                    />
                </div>
            </>
        );
    } else if (tab === "grammar") {
        body = (
            <>
                <div className="apm-h">Grammar</div>
                <div className="apm-sub">Turn individual fixes on or off.</div>
                {GRAMMAR_ROWS.map(([k, t, d]) => <SwitchRow key={k} k={k} title={t} desc={d} />)}
            </>
        );
    } else if (tab === "abbreviations") {
        body = (
            <>
                <div className="apm-h">Abbreviations</div>
                <div className="apm-sub">One per line, written as abbreviation=full text. Used when "Expand abbreviations" is on.</div>
                <textarea
                    className="apm-ta" rows={14} spellCheck={false}
                    value={toLines(s.abbreviationList)}
                    onChange={e => { st.abbreviationList = fromLines(e.target.value); }}
                />
                <div className="apm-btns">
                    <button className="apm-btn grey" onClick={() => { st.abbreviationList = DEFAULT_ABBREVIATIONS; if (st.sounds) playBlip(true); }}>
                        Reset to default
                    </button>
                </div>
            </>
        );
    } else if (tab === "words") {
        body = (
            <>
                <div className="apm-h">Words</div>
                <div className="apm-sub">Words that should always be written one way.</div>
                <div className="apm-title" style={{ margin: "14px 0 6px" }}>Always ALL CAPS (separate with commas)</div>
                <textarea
                    className="apm-ta" rows={3} spellCheck={false}
                    value={s.alwaysCaps ?? ""}
                    onChange={e => { st.alwaysCaps = e.target.value.replace(/\r?\n/g, ","); }}
                />
                <div className="apm-title" style={{ margin: "18px 0 6px" }}>Always written like this (typed=Result, one per line)</div>
                <textarea
                    className="apm-ta" rows={8} spellCheck={false}
                    value={toLines(s.customWords)}
                    onChange={e => { st.customWords = fromLines(e.target.value); }}
                />
                <div className="apm-btns">
                    <button className="apm-btn grey" onClick={() => { st.alwaysCaps = DEFAULT_ALWAYS_CAPS; st.customWords = DEFAULT_CUSTOM_WORDS; if (st.sounds) playBlip(true); }}>
                        Reset to default
                    </button>
                </div>
            </>
        );
    } else if (tab === "preview") {
        body = (
            <>
                <div className="apm-h">Preview</div>
                <div className="apm-sub">Try it here without sending anything. Type a message and press Enter.</div>
                {chat.map((m, i) => (
                    <div key={i}>
                        <div className="apm-msg">
                            <div className="apm-av" style={{ background: "#80848e" }}>Y</div>
                            <div><div className="apm-name">You (typed)</div><div className="apm-txt">{m.raw}</div></div>
                        </div>
                        <div className="apm-msg">
                            <div className="apm-av" style={{ background: "#23a55a" }}>Y</div>
                            <div><div className="apm-name">You (sent)</div><div className="apm-txt">{m.out}</div></div>
                        </div>
                    </div>
                ))}
                <input
                    className="apm-ta" style={{ marginTop: 12, font: "15px sans-serif" }}
                    placeholder="Message #preview"
                    value={draft}
                    onChange={e => setDraft(e.target.value)}
                    onKeyDown={e => { if (e.key === "Enter") send(); }}
                />
            </>
        );
    } else {
        body = (
            <>
                <div className="apm-h">Advanced</div>
                <div className="apm-title" style={{ margin: "14px 0 2px" }}>Ignored message starts</div>
                <div className="apm-desc" style={{ marginBottom: 6 }}>
                    Messages starting with one of these are left alone (bot commands like !play). Comma separated.
                </div>
                <input
                    className="apm-ta" style={{ font: "13px Consolas, monospace" }}
                    value={s.ignorePrefixes ?? ""}
                    onChange={e => { st.ignorePrefixes = e.target.value; }}
                />
                <SwitchRow k="checkUpdates" variant="tune" title="Check for updates" desc="Looks for a newer version on GitHub when Discord starts and tells you." />
                <div className="apm-btns" style={{ alignItems: "center" }}>
                    <button
                        className="apm-btn grey"
                        onClick={async () => {
                            setUpdMsg("Checking...");
                            const r = await checkForUpdate(true);
                            setUpdMsg(r === "current" ? `You're up to date (v${VERSION}).` : r === "offline" ? "Couldn't reach GitHub." : "");
                        }}
                    >
                        Check for updates now
                    </button>
                    <span className="apm-desc" style={{ marginLeft: 12 }}>{updMsg || `You have v${VERSION}`}</span>
                </div>
                <SwitchRow k="debug" variant="tune" title="Debug log" desc="Print what Sulphur's Grammar Fixer does to each message in the console (Ctrl+Shift+I)." />
                <div className="apm-btns">
                    <button className="apm-btn grey" onClick={resetAll}>Reset everything to default</button>
                </div>
            </>
        );
    }

    return (
        <ModalRoot {...modalProps} size={ModalSize.LARGE}>
            <ModalHeader>
                <span style={{ flex: 1, fontSize: 20, fontWeight: 700, color: "#f2f3f5" }}>Sulphur's Grammar Fixer settings</span>
                <DiscordButton style={{ marginRight: 8 }} />
                <ModalCloseButton onClick={modalProps.onClose} />
            </ModalHeader>
            <ModalContent>
                <div className="apm">
                    <div className="apm-tabs">
                        {TABS.map(([k, label]) => (
                            <button
                                key={k}
                                className={tab === k ? "apm-tab on" : "apm-tab"}
                                onClick={() => { setTab(k); if (st.sounds) playBlip(true); }}
                            >
                                {label}
                            </button>
                        ))}
                    </div>
                    <div className="apm-body" key={tab}>{body}</div>
                </div>
            </ModalContent>
        </ModalRoot>
    );
}

const Buttons: ChatBarButtonFactory = props => {
    const { hoverMenu } = settings.use(["hoverMenu"]);

    // Show in normal chats, voice channel chat, threads and sidebar chats,
    // but not in the message edit box or things like profile bio editors.
    const kind: string = (props as any).type?.analyticsName ?? "normal";
    if (!props.isMainChat && /edit|bio|profile/i.test(kind)) return null;

    if (hoverMenu) return <><StyleGuard /><HoverMenu /></>;

    return (
        <>
            <StyleGuard />
            <GrammarBtn />
            <AbbrBtn />
            <TuneButton />
        </>
    );
};

// ---------- plugin ----------

export default definePlugin({
    name: "Sulphur's Grammar Fixer",
    description:
        "Automatically capitalizes, punctuates and cleans up your messages when you send them. Adds chat bar toggles for grammar and abbreviations, plus a customize button with every setting.",
    authors: [{ name: "Sulphur", id: 0n }],
    settings,

    chatBarButton: {
        icon: GrammarIcon,
        render: Buttons
    },

    start() {
        const el = document.createElement("style");
        el.id = "autopolish-fx";
        el.textContent = FX_STYLE;
        document.head.appendChild(el);
        schedulePrompt();
        scheduleUpdateCheck();
    },

    stop() {
        clearTimeout(promptTimer);
        clearTimeout(updateTimer);
        document.getElementById("autopolish-fx")?.remove();
        void audioCtx?.close().catch(() => { });
        audioCtx = null;
    },

    onBeforeMessageSend(_channelId, msg) {
        try {
            if (msg.content) msg.content = polish(msg.content);
        } catch (e) {
            console.error("[Sulphur's Grammar Fixer] failed, sending message untouched", e);
        }
    },

    onBeforeMessageEdit(_channelId, _messageId, msg) {
        try {
            if (msg.content) msg.content = polish(msg.content);
        } catch (e) {
            console.error("[Sulphur's Grammar Fixer] failed, editing message untouched", e);
        }
    }
});
