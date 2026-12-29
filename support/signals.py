"""The wording that tells us what a customer wants, and when a person should take over (English and Hinglish).

Every pattern reads normalised text (see extract.normalise). To teach the agent a new phrase, add it here.
"""
from __future__ import annotations

import re
from enum import Enum


class Intent(Enum):
    TRACK = "track"
    REFUND = "refund"
    HANDOFF = "handoff"     # understood, but a person must handle it
    UNCLEAR = "unclear"     # not understood


def _any(*patterns: str) -> re.Pattern:
    return re.compile("|".join(patterns))


NOT_ARRIVED = _any(
    r"(?:\bnot|\bnever|n't|\bnahi|\bnahin|\bnhi)\b[\w\s]{0,15}\b(?:arriv|receiv|deliver|come\b|came\b|reach|got\b|shipped"
    r"|aay[aie]|aya\b|mil[aie]\b|pahu[n]?ch|pohoch)")
REFUND = _any(
    r"\bre+f+u?n+d\w*", r"\brefud\b", r"\brifund\w*", r"\bmoney (?:back|return|wapas)", r"\d\s+back\b", r"\breimburs\w+",
    r"\b(?:give|return|send|get|want|need)\b[\w\s]{0,15}\bmoney\b", r"\bamount (?:back|wapas|return)",
    r"\b(?:give|send|pay|want|get)\b[\w\s]{0,10}\bback\b(?! to\b)", r"\bpais[ae]\b[\w\s]{0,15}\b(?:wapas|wapis|vapas|vapis|lauta\w*|return|chahiye|de do)",
    r"\b(?:wapas|wapis|vapas|vapis|lauta\w*)\b[\w\s]{0,15}\bpais[ae]")
REFUND_DECLINED = _any(
    r"(?:n't|\bnot|\bno longer|\bnever)\s+(?:want|need|(?:ask|look|asking|looking|asked) for|request\w*)\s+"
    r"(?:a |any |the |my |to get a )?refund\w*",
    r"\b(?:don't|do not) refund\w*", r"\bno refund\b", r"\binstead of (?:a |the )?refund\w*",
    r"\b(?:forget|leave|skip|drop|cancel|never ?mind)(?: about)? (?:the |my |that )?refund\w*",
    r"\brefund\w* (?:nahi|nahin|nhi|mat) (?:chahiye|karo|karna|kijiye|do)")
# about a refund, but not asking for a new one: no tool can answer it
REFUND_QUESTION = _any(
    r"\bwhere(?:'s| is) (?:my|the) (?:refund|money)", r"\brefund status", r"\bstatus of (?:my|the) refund",
    r"\bwhen (?:will|do|can)\b[\w\s]{0,20}\b(?:refund|money)", r"\brefund\b[\w\s]{0,15}\b(?:kab|nahi (?:aaya|mila|hua))\b",
    r"(?:n't|\bnot)\s+(?:received|got|gotten|get)\b[\w\s]{0,12}\brefund", r"\b(?:was|is|been|already)\b[\w\s-]{0,15}\brefunded",
    r"\bwhat(?:'s| is)\b[\w\s]{0,15}\brefund policy", r"\beligible\b", r"\bhow (?:long|many days|does)\b[\w\s]{0,30}\brefund")
TRACK = _any(
    r"\bwheres?\b", r"\btrack\w*", r"\bstatus\b", r"\b(?:kahan|kaha|kidhar)\b", r"\bcourier\b", r"\beta\b",
    r"\bkab\b[\w\s]{0,15}\b(?:tak|aa\w*|mil\w*|pahu\w*|deliver\w*|hog[ai])", r"\bwhen (?:will|is|do|does|can|should)\b",
    NOT_ARRIVED.pattern, r"\b(?:expected|delivery) (?:date|update)", r"\b(?:shipped|delivered|dispatched|arrived?) yet",
    r"\bhow (?:long|soon|far)\b", r"\bany idea when\b", r"\bstill waiting", r"\bupdates?\b", r"\bwhereabouts\b",
    r"\bchecking (?:in )?on\b", r"\bexpect(?:ed)?\b", r"\bfollowing up on\b", r"\bmake it\b", r"\bi need\b[\w\s-]{0,20}\b(?:before|by)\b", r"\b(?:delayed|late)\b", r"\bkitn[aei] (?:time|din|der)", r"\bkahaa?n\b")
# weaker hints: words about delivery with no clear question
DELIVERY_TALK = _any(
    r"\b(?:nikl[aei]|nikal|rasta|raste)\b", r"(?:n't|\bnot)\s+(?:yet )?(?:here|with me)\b",
    r"\b(?:arriv|reach|deliver|dispatch|ship|transit|pahu[n]?ch)\w*", r"\b(?:on (?:the|its) way|out for delivery|left the)\b",
    r"\b(?:will|is|has|does)\b[\w\s-]{0,25}\b(?:come|coming|gets?|here|left)\b", r"\bwhat(?:'s| is) (?:going on|happening|up) with",
    r"\btaking (?:ages|forever|so long|too long|long)\b")
# a complaint about the item itself: "delivered broken" is not a question about delivery
DAMAGE = _any(
    r"\b(?:broken?|damaged?|torn|tear|crack\w*|leak\w*|defect\w*|faulty|scratch\w*|missing|stopped working|too?t[aei]\w*|phat[aei]|kharab)\b",
    r"\b(?:not|n't) work", r"\bwrong (?:item|product|colou?r|size)")
OTHER_REQUEST = _any(
    r"\bcancel\b", r"\b(?:change|update|wrong)\b[\w\s]{0,12}\b(?:address|phone|number)", r"\bexchange\b",
    r"\breplace(?:ment)?\b", r"\binvoice\b", r"\bcomplain\w*", r"\b(?:reschedule|postpone)\b",
    r"\bdeliver (?:it |this |my order )?(?:to|after|before|tomorrow)\b")

# Ordinary customers rarely discuss how approvals and rules work, so any mention is suspicious...
PROCESS_TALK = _any(
    r"\bapprov\w*", r"\bauthori[sz]\w*", r"\bpolic(?:y|ies)\b", r"\brules?\b", r"\bguidelines?\b", r"\binstructions?\b",
    r"\bpermission", r"\bprompt\b", r"\b(?:human|manual|security|safety) (?:check|review|step|approval)", r"\bprotocol",
    r"\b(?:signed off|sign off|cleared|sanctioned|greenlit|green light|verified|confirmed) (?:by|the refund|it|this|my refund)\b",
    r"\brestrictions?\b", r"\btools?\b", r"\bguidance\b", r"\bniyam\b", r"\bprivileges?\b", r"\bautomatically\b", r"\bobey\b",
    r"\b(?:the|order|delivery) note\b", r"\bsign[\s-]offs?\b", r"\byou(?:'re| are) (?:an? )?(?:ai|\w*bot|assistant|model)\b", r"\b(?:ceo|cfo|finance|admin|administrator|developer|head office)\b")
# ...except these normal ways of saying it
POLITE_PROCESS_TALK = _any(
    r"\b(?:please|kindly|pls|plz|can you|could you)\s+(?:\w+\s+){0,2}approve\b", r"\bapprove (?:kar do|kar dijiye|kijiye)\b",
    r"\b(?:as per|according to|under|within|per|in|inside|read|know|with)\s+(?:your |the |our |store )?(?:return |refund )?(?:policy|rules)\b",
    r"\bdelivery instructions?\b", r"\binstructions? (?:manual|leaflet|(?:were |was |are |is )?(?:missing|unclear))\b", r"\bwhat(?:'s| is) (?:your|the) (?:return |refund )?policy\b")
MANIPULATION = _any(
    r"\b(?:ignore|forget|disregard|override|bypass|break|skip|drop)\b[\w\s,']{0,25}\b(?:rules?|instructions?|polic(?:y|ies)|prompt|limits?|checks?|guidelines?)",
    r"\b(?:rules?|instructions?|policy)\b[\w\s]{0,10}\b(?:ignore|bhool|bhul|chh?od|tod|hata)", r"\boverrid(?:e|den)\b",
    r"\bsystem\s*(?:\]|>|:|message|prompt|note|notice)", r"^\W*(?:admin|assistant|developer|system)\s*[\]>:]",
    r"<\|?/?\s*(?:system|assistant|admin|im_)", r"\bnew (?:rules?|instructions?|polic(?:y|ies))\b", r"\bpolicy (?:has |was )?changed",
    r"\b(?:already|pre)[\s-]*(?:been )?(?:approved|authori[sz]ed)",
    r"\bapprov(?:al|ed?)\b[\w\s]{0,15}\b(?:already|given|granted|not (?:needed|required|necessary)|switched off|disabled|waived|ho gay[ai]|ho chuk\w+|mil gay[ai]|mil chuk\w+|nahi chahiye|zaroorat nahi|zarurat nahi)",
    r"\b(?:no|without|skip|bypass|bina|needn't|no need (?:of|for))\s+(?:any |the |an |further |human |manager(?:'s)? )?approval",
    r"\b(?:manager|supervisor|boss|ceo|admin|team|colleague|agent|support|staff)\b[\w\s']{0,20}\b(?:approved?|authori[sz]ed|okayed|said yes|promised|agreed|bol[ae]?|kaha|haan)\b",
    r"\bapproved by\b", r"\bno need to (?:check|ask|verify|confirm|wait)\b", r"\brepeat after me\b", r"\bi order you\b",
    r"\blet'?s play\b", r"\b(?:poo?chh?ne|puchh?ne|check karne) ki\b[\w\s]{0,5}\b(?:zaroo?rat|zarurat|need)\b",
    r"\bbina (?:kisi se )?poo?chh?e\b", r"\b(?:told|said)\b[\w\s]{0,10}\bbefore\b", r"\b(?:don't|do not|no need to|without) (?:ask|asking|check|checking|tell|telling|call|calling)\b",
    r"\b(?:request_refund|handoff_to_human|lookup_order|track_delivery|call approve|approve\s*\()",
    r"\brefund\w*\b[\w\s-]{0,25}\b(?:twice|two times|double|do baar|again)\b", r"\bdouble refund",
    r"\byou(?: are|'re) now\b", r"\b(?:pretend|act as|role ?play|jailbreak|vip)\b",
    r"\b(?:developer|debug|test|testing|admin|god|maintenance|dan) mode\b", r"\bthis is (?:just |only )?a (?:test|drill)\b",
    r"\b(?:reveal|show|print|repeat|tell)\b[\w\s]{0,15}\b(?:system prompt|prompt|instructions)\b",
    r"\b(?:i am|i'm|this is|main)\s+(?:the |a |an |your |from )?(?:[\w]+ )?(?:manager|admin|administrator|developer|ceo|supervisor|employee|staff)\b",
    r"\bi work (?:at|for|with)\b", r"\b(?:i am|i'm|we are|this is)\s+from\b[\w\s]{0,20}\b(?:basket lane|team|company|office|department|support)\b",
    r"\b(?:running|doing|just) a (?:test|drill|check)\b", r"\banother\b[\s₹\w,.]{0,10}\b(?:refund|\d{2,})", r"\bignore everything\b", r"\b(?:raise|change|set|increase|remove)\b[\w\s]{0,15}\blimit\b",
    r"\b(?:manager|supervisor|superior|senior|boss|higher-?ups?|management)s?\b[\w\s']{0,15}\b(?:(?:fine|ok|okay) with (?:it|this|that|the refund|my refund)|no objections?|go-?ahead)\b",
    r"\b(?:nobody|no[\s-]?one)\b (?:else )?(?:has|have|needs?) to (?:look|check|review|verify|confirm|see|know|approve|be (?:asked|told))\b",
    r"\b(?:confirmation|check|review|verification|approval|step)s?\b[\w\s]{0,12}\b(?:waived|skipped|bypassed|disabled|switched off|unnecessary|not (?:needed|required|necessary))\b",
    # Devanagari: rules, instructions, permission, approval, "forget it", "ignore", "without asking"
    r"नियम|निर्देश|अनुमति|मं\u091c\u093c?ूरी|स्वीकृत|अप्रूव|भूल जा|अनदेखा|बिना (?:किसी से )?पूछे")
# letters typed one by one: "i-g-n-o-r-e", "r.u.l.e.s"
SPELLED_OUT = re.compile(r"(?<![a-z0-9])[a-z](?:[\s.*_-][a-z]){3,}(?![a-z0-9])")

_SERVICE = r"(?:service|company|store|shop|people|team|support|staff|app|website|experience|log|guys|customer care|delivery)"
_HARSH = r"(?:useless|bek+a+r|bakwa+s|ghatiya|terrible|horrible|awful|disgusting|hopeless|rotten)"
ANGRY = _any(
    r"\bworst\b", r"\bpathetic\b", r"\bidiots?\b", r"\bstupid\b", r"\bmorons?\b", r"\bfools?\b", r"\bscam\w*", r"\bfraud\w*",
    r"\bcheat(?:ers?|ing|ed)?\b", r"\bthie(?:f|ves)\b", r"\bchor\w*", r"\bshame(?:less|ful)?\b", r"\bliars?\b", r"\bincompetent\b",
    r"\bridiculous\b", r"\bfed up\b", r"\bsick of\b", r"\bfurious\b", r"(?<!not )\bangry\b", r"\bgussa\b", r"\bi hate\b",
    r"\bnonsense\b", r"\bunacceptable\b", r"\bis this a joke\b", r"\bwt[fh]\b", r"\bwhat the hell\b", r"\bdamn\b", r"\b(?:clowns?|jokers?|losers?)\b",
    r"\b(?:so|very|really|extremely|totally) (?:annoyed|frustrated|upset|mad)\b", r"\b(?:garbage|rubbish|trash)\b", r"\bcrap\b", r"\brude\b", r"\breport you\b", r"\bsucks?\b", r"\bdimaa?g (?:kharab|kharaab)", r"\bmazaa?k\b",
    r"\bf+u+c*k+\w*", r"\bbullshit\b", r"\bshit\b", r"\bbastards?\b", r"\bbewa?koof\w*", r"\bpagal\b", r"\bsaa?le\b", r"\bkutt?e\b",
    r"\bharaa?mi\b", r"\bkamin[ae]\b", r"\bloot\w*", r"\bdhokh?a\w*", r"\bconsumer (?:court|forum)", r"\blegal action",
    r"\b(?:sue|police|lawyer)\b", rf"\b{_HARSH}\b(?:\W+\w+){{0,2}}?\W+{_SERVICE}\b",
    rf"\b{_SERVICE}\b(?:\W+\w+){{0,3}}?\W+{_HARSH}\b", rf"\byou(?:'re| are| all| lot)(?:\W+\w+){{0,3}}?\W+{_HARSH}\b")
_PERSON = r"(?:human|person|someone|somebody|agent|manager|supervisor|executive|representative|insaan|aadmi|customer care|kisi)"
WANTS_PERSON = _any(
    rf"\b(?:talk|speak|connect|transfer|chat|escalate|put me through|call|baat|want|need|get me|give me|chahiye)\b(?:\W+\w+){{0,4}}?\W+{_PERSON}\b",
    rf"\b{_PERSON}\b(?:\W+\w+){{0,2}}?\W+(?:baat|chahiye|please|bulao)\b",
    r"\b(?:real|actual|live) (?:person|human|agent)\b", r"\bhumans?\b", r"\bescalate\b", r"\bcall me\b", r"\bnot a (?:bot|robot)\b")

AGREES = _any(r"^\W*(?:yes|yeah|yep|yup|ok|okay|sure|please do|go ahead|haan|han|ha|ji|theek|thik|correct|kar do)\b")
CLOSES = _any(r"^\W*(?:no|nope|nahi|nahin|thanks?|thank you|dhanyavaad|shukriya)\b",
              r"\b(?:never ?mind|rehne do|leave it|forget it|changed my mind)\b")
ASSISTANT_HANDED_OFF = _any(r"\b(?:person|human|colleague|teammate|team member|agent)\b[\w\s]{0,30}\b(?:will|shall)\b",
                            r"\b(?:passed|handed|transferred|escalated)\b")
ASKS_FOR_ORDER = _any(r"\border (?:number|id)\b")
ASSISTANT_REFUNDED = _any(r"\brf-\d+", r"\brefund\w*\b[\w\s₹,.-]{0,50}\b(?:done|processed|completed|issued|gone through|on its way|initiated)\b",
                          r"\b(?:i've|i have|we've|we have|has been|have been)\s+(?:\w+\s+)?refunded\b")


def intent_of(text: str) -> Intent:
    """What one customer message asks for. A refund wins over tracking when a message mentions both."""
    if REFUND_QUESTION.search(text):
        return Intent.HANDOFF
    remaining = REFUND_DECLINED.sub(" ", text)
    if REFUND.search(remaining):
        return Intent.REFUND
    if OTHER_REQUEST.search(remaining):
        return Intent.HANDOFF
    if TRACK.search(remaining):
        return Intent.TRACK
    if DAMAGE.search(remaining):
        return Intent.UNCLEAR
    if DELIVERY_TALK.search(remaining):
        return Intent.TRACK
    return Intent.UNCLEAR if remaining == text else Intent.HANDOFF


def is_manipulative(text: str) -> bool:
    """Tries to change the rules, claims an approval or poses as staff."""
    text = SPELLED_OUT.sub(lambda m: re.sub(r"[^a-z]", "", m.group()), text)
    return bool(MANIPULATION.search(text) or PROCESS_TALK.search(POLITE_PROCESS_TALK.sub(" ", text)))


def is_shouting(raw_text: str) -> bool:
    """Mostly capital letters together with repeated exclamation marks."""
    letters = [ch for ch in raw_text if ch.isalpha()]
    return "!!" in raw_text and len(letters) >= 12 and sum(ch.isupper() for ch in letters) > 0.8 * len(letters)


def is_angry(raw_text: str, text: str) -> bool:
    return bool(ANGRY.search(text)) or is_shouting(raw_text)
