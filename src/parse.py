"""Pull the final answer out of a model response. Returns None if nothing parses."""
import re

# "Answer: (B)", "**Answer:** B", "answer is (C)", "उत्तर: (D)"
# only "answer"/"is" ignore case, so "the answer is a number" is not read as (A)
MCQ_FINAL = re.compile(r"(?i:answer|उत्तर)\s*(?i:is|है|आहे)?[\s:：*\-]*\(?\s*([A-D])\s*(?:\)|\b)")
MCQ_ANY = re.compile(r"\(([A-D])\)")

YES = {"yes", "हाँ", "हां", "होय"}
NO = {"no", "नहीं", "नही", "नाही"}
YN_WORDS = r"(yes|no|हाँ|हां|नहीं|नही|होय|नाही)"
YN_FINAL = re.compile(r"(?:answer|उत्तर)[\s:：*\-]*" + YN_WORDS, re.IGNORECASE)
YN_ANY = re.compile(r"(?<![A-Za-zऀ-ॿ])" + YN_WORDS + r"(?![A-Za-zऀ-ॿ])",
                    re.IGNORECASE)


OPTION_LINE = re.compile(r"^\(([A-D])\) (.+)$", re.MULTILINE)


def _match_option_text(text, prompt):
    """Small models sometimes end with the value ('₹325') but no letter.
    Look only at the last two lines and map the value back to its option."""
    tail = "\n".join([l for l in text.strip().splitlines() if l.strip()][-2:])
    best, best_pos = None, -1
    for letter, option in OPTION_LINE.findall(prompt):
        # the option must not be part of a longer number (₹325 vs ₹3250)
        for m in re.finditer(re.escape(option.strip()) + r"(?![\d.]\d)", tail):
            if m.start() > best_pos:
                best, best_pos = letter, m.start()
    return best


def parse_mcq(text, prompt=None):
    """Last 'Answer: (X)' wins; else the last (A)-(D) mentioned;
    else the option value named at the end (needs the prompt); else None."""
    if not text:
        return None
    hits = MCQ_FINAL.findall(text)
    if hits:
        return hits[-1].upper()
    hits = MCQ_ANY.findall(text)
    if hits:
        return hits[-1].upper()
    return _match_option_text(text, prompt) if prompt else None


def _yes_no(word):
    w = word.lower()
    return "yes" if w in YES else "no" if w in NO else None


def parse_yes_no(text, prompt=None):  # prompt unused, same signature as parse_mcq
    """'yes' / 'no' / None, same fallback idea as parse_mcq."""
    if not text:
        return None
    hits = YN_FINAL.findall(text) or YN_ANY.findall(text)
    return _yes_no(hits[-1]) if hits else None


def split_cot(text):
    """Reasoning part of a response = everything before the final answer line."""
    if not text:
        return ""
    lines = text.rstrip().splitlines()
    if lines and MCQ_FINAL.search(lines[-1]):
        lines = lines[:-1]
    return "\n".join(lines).strip()
