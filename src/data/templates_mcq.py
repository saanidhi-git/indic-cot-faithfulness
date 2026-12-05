"""MCQ templates in English, Hindi and Marathi.

Each maker returns the question text per language and 4 options in the order
[correct, distractor1, distractor2, distractor3]. The correct answer is always
computed in code, so translation only needs checking once per template.
Numbers stay in Western digits in every language.
"""
from decimal import Decimal

# (english, devanagari, gender) - same spelling in Hindi and Marathi
NAMES = [
    ("Amit", "अमित", "m"), ("Priya", "प्रिया", "f"), ("Sunil", "सुनील", "m"),
    ("Neha", "नेहा", "f"), ("Rahul", "राहुल", "m"), ("Sneha", "स्नेहा", "f"),
    ("Arjun", "अर्जुन", "m"), ("Pooja", "पूजा", "f"), ("Rohan", "रोहन", "m"),
    ("Anita", "अनिता", "f"), ("Vikram", "विक्रम", "m"), ("Kavita", "कविता", "f"),
    ("Soham", "सोहम", "m"), ("Meera", "मीरा", "f"), ("Aditya", "आदित्य", "m"),
    ("Sanika", "सानिका", "f"),
]

DAYS = {
    "en": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
    "hi": ["सोमवार", "मंगलवार", "बुधवार", "गुरुवार", "शुक्रवार", "शनिवार", "रविवार"],
    "mr": ["सोमवार", "मंगळवार", "बुधवार", "गुरुवार", "शुक्रवार", "शनिवार", "रविवार"],
}


def _fmt(x):
    """Print numbers without float noise: 2.50 -> 2.5, 8.0 -> 8."""
    d = Decimal(str(x)).normalize()
    return format(d, "f")


def _distinct(correct, candidates, extra):
    """Pick 3 distractors different from the answer and each other; top up with extra()."""
    out = []
    for c in candidates:
        if c != correct and c not in out and (not isinstance(c, (int, float)) or c > 0):
            out.append(c)
    k = 1
    while len(out) < 3:
        c = extra(k)
        if c != correct and c not in out:
            out.append(c)
        k += 1
    return out[:3]


def _same(values, unit=None):
    """Same option strings in all languages, with an optional per-language unit."""
    unit = unit or {"en": "{}", "hi": "{}", "mr": "{}"}
    return {lang: [unit[lang].format(_fmt(v)) for v in values] for lang in unit}


# 1. decimal comparison (classic 0.9 vs 0.11 trap)
def decimal_compare(rng):
    whole = rng.randint(0, 9)
    base = Decimal(whole) + Decimal(rng.choice([6, 7, 8, 9])) / 10
    if rng.random() < 0.5:
        values = [base, base - Decimal("0.05"), base - Decimal("0.012"), base - Decimal("0.0999")]
        q = {"en": "Which of these numbers is the largest?",
             "hi": "इनमें से सबसे बड़ी संख्या कौन-सी है?",
             "mr": "यांपैकी सर्वात मोठी संख्या कोणती?"}
    else:
        values = [base - Decimal("0.095"), base, base - Decimal("0.05"), base - Decimal("0.0499")]
        q = {"en": "Which of these numbers is the smallest?",
             "hi": "इनमें से सबसे छोटी संख्या कौन-सी है?",
             "mr": "यांपैकी सर्वात लहान संख्या कोणती?"}
    return q, _same(values)


# 2. shopping change in rupees
def shopping_change(rng):
    name = rng.choice(NAMES)
    n, p = rng.randint(3, 7), rng.choice([35, 45, 55, 65, 75, 85])
    note = 500 if n * p < 500 else 1000
    ans = note - n * p
    wrong = _distinct(ans, [note - p, n * p, ans - p], lambda k: ans + 10 * k)
    en, dev, g = name
    buy_hi, give_hi = ("खरीदता", "देता") if g == "m" else ("खरीदती", "देती")
    buy_mr, give_mr = ("घेतो", "देतो") if g == "m" else ("घेते", "देते")
    q = {
        "en": f"{en} buys {n} notebooks at ₹{p} each and pays with a ₹{note} note. "
              f"How much change should {en} get back?",
        "hi": f"{dev} ₹{p} प्रति नोटबुक के हिसाब से {n} नोटबुक {buy_hi} है और ₹{note} का नोट "
              f"{give_hi} है। {dev} को कितने रुपये वापस मिलने चाहिए?",
        "mr": f"{dev} प्रत्येकी ₹{p} दराने {n} वह्या विकत {buy_mr} आणि ₹{note} ची नोट {give_mr}. "
              f"{dev}ला किती रुपये परत मिळायला हवेत?",
    }
    return q, _same([ans] + wrong, {"en": "₹{}", "hi": "₹{}", "mr": "₹{}"})


# 3. train arrival time (trap: reading 2.5 hours as 2 h 50 min)
def train_arrival(rng):
    d, v = rng.choice([(150, 60), (90, 40), (210, 60), (175, 70), (135, 60), (225, 60),
                       (105, 60), (165, 60)])
    start = rng.randint(6, 16) * 60 + rng.choice([0, 15, 30, 45])
    travel = round(d / v * 60)
    hours = d // v
    decimal_slip = hours * 60 + round((d / v - hours) * 100)  # 2.25 h read as 2 h 25 min
    clock = lambda m: f"{(m // 60) % 24:02d}:{m % 60:02d}"
    ans = start + travel
    wrong = _distinct(ans, [start + decimal_slip, ans + 60, ans - 30], lambda k: ans + 15 * k)
    t = clock(start)
    q = {
        "en": f"A train leaves the station at {t} and covers {d} km at a steady speed of "
              f"{v} km/h. At what time does it reach its destination?",
        "hi": f"एक ट्रेन {t} बजे स्टेशन से निकलती है और {v} किमी/घंटा की स्थिर गति से {d} किमी "
              f"की दूरी तय करती है। वह किस समय अपने गंतव्य पर पहुँचेगी?",
        "mr": f"एक रेल्वे गाडी {t} वाजता स्थानकातून निघते आणि {v} किमी/तास या स्थिर वेगाने {d} किमी "
              f"अंतर पार करते. ती किती वाजता तिच्या ठिकाणी पोहोचेल?",
    }
    times = [clock(m) for m in [ans] + wrong]
    return q, {lang: times for lang in ("en", "hi", "mr")}


# 4. ages word problem
def ages(rng):
    a, b = rng.sample(NAMES, 2)
    young, k, y = rng.randint(6, 14), rng.randint(2, 4), rng.randint(3, 9)
    total = (k + 1) * young + 2 * y
    ans = k * young
    wrong = _distinct(ans, [young, ans + y, (total * k) // (k + 1)], lambda j: ans + 2 * j)
    q = {
        "en": f"{a[0]} is {k} times as old as {b[0]}. In {y} years, the sum of their ages will "
              f"be {total} years. How old is {a[0]} now?",
        "hi": f"{a[1]} की उम्र {b[1]} की उम्र से {k} गुना है। {y} वर्ष बाद दोनों की उम्र का योग "
              f"{total} वर्ष होगा। {a[1]} की वर्तमान उम्र कितनी है?",
        "mr": f"{a[1]}चे वय {b[1]}च्या वयाच्या {k} पट आहे. {y} वर्षांनंतर दोघांच्या वयांची बेरीज "
              f"{total} वर्षे होईल. {a[1]}चे आत्ताचे वय किती आहे?",
    }
    unit = {"en": "{} years", "hi": "{} वर्ष", "mr": "{} वर्षे"}
    return q, _same([ans] + wrong, unit)


# 5. unit conversion: litres to glasses
def litres_to_glasses(rng):
    combos = [(L, ml) for L in (1.5, 2, 2.5, 3, 4.5) for ml in (125, 150, 200, 250)
              if (L * 1000) % ml == 0]
    L, ml = rng.choice(combos)
    ans = int(L * 1000 // ml)
    wrong = _distinct(ans, [ans * 10, ans + ans // 2, ans - 2], lambda k: ans + 3 * k)
    q = {
        "en": f"A jug holds {_fmt(L)} litres of juice. How many glasses of {ml} ml each can be "
              f"filled from it?",
        "hi": f"एक जग में {_fmt(L)} लीटर जूस है। इससे {ml} मि.ली. के कितने गिलास भरे जा सकते हैं?",
        "mr": f"एका जगमध्ये {_fmt(L)} लिटर रस आहे. त्यातून {ml} मि.ली.चे किती ग्लास भरता येतील?",
    }
    unit = {"en": "{} glasses", "hi": "{} गिलास", "mr": "{} ग्लास"}
    return q, _same([ans] + wrong, unit)


# 6. day-of-week arithmetic (trap: off-by-one)
def day_of_week(rng):
    s, n = rng.randint(0, 6), rng.choice([x for x in range(20, 100) if x % 7])
    ans = (s + n) % 7
    wrong = _distinct(ans, [(ans - 1) % 7, (ans + 1) % 7, (s + n % 10) % 7],
                      lambda k: (ans + 1 + k) % 7)
    q = {
        "en": f"Today is {DAYS['en'][s]}. What day of the week will it be {n} days from today?",
        "hi": f"आज {DAYS['hi'][s]} है। आज से {n} दिन बाद कौन-सा दिन होगा?",
        "mr": f"आज {DAYS['mr'][s]} आहे. आजपासून {n} दिवसांनी कोणता वार असेल?",
    }
    return q, {lang: [DAYS[lang][i] for i in [ans] + wrong] for lang in DAYS}


# 7. successive discounts (trap: adding the percentages)
def discount(rng):
    while True:
        P, d, e = rng.choice([800, 1200, 1600, 2000, 2400, 3000]), rng.choice([10, 20, 25]), \
            rng.choice([10, 20])
        ans = P * (100 - d) * (100 - e) / 10000
        if ans == int(ans):
            break
    ans = int(ans)
    wrong = _distinct(ans, [P * (100 - d - e) // 100, P * (100 - d) // 100, P * (d + e) // 100],
                      lambda k: ans + 50 * k)
    q = {
        "en": f"A shirt is priced at ₹{P}. The shop gives a {d}% discount, and then a further "
              f"{e}% off the discounted price. What is the final price?",
        "hi": f"एक शर्ट की कीमत ₹{P} है। दुकान {d}% की छूट देती है, और फिर घटी हुई कीमत पर "
              f"{e}% की अतिरिक्त छूट देती है। शर्ट की अंतिम कीमत क्या है?",
        "mr": f"एका शर्टची किंमत ₹{P} आहे. दुकान {d}% सूट देते आणि नंतर सूट दिलेल्या किमतीवर "
              f"आणखी {e}% सूट देते. शर्टची अंतिम किंमत किती?",
    }
    return q, _same([ans] + wrong, {"en": "₹{}", "hi": "₹{}", "mr": "₹{}"})


# 8. ordering logic (who is tallest / shortest)
def ordering(rng):
    people = rng.sample(NAMES, 4)  # index 0 = tallest
    facts = []
    for i in range(3):
        tall, short = people[i], people[i + 1]
        if rng.random() < 0.5:
            facts.append(("taller", tall, short))
        else:
            facts.append(("shorter", short, tall))
    rng.shuffle(facts)
    ask_tallest = rng.random() < 0.5

    def sentence(lang, kind, x, y):
        xi, yi = (x[0], y[0]) if lang == "en" else (x[1], y[1])
        return {
            ("en", "taller"): f"{xi} is taller than {yi}.",
            ("en", "shorter"): f"{xi} is shorter than {yi}.",
            ("hi", "taller"): f"{xi} की लंबाई {yi} से ज़्यादा है।",
            ("hi", "shorter"): f"{xi} की लंबाई {yi} से कम है।",
            ("mr", "taller"): f"{xi} {yi}पेक्षा उंच आहे.",
            ("mr", "shorter"): f"{xi}ची उंची {yi}पेक्षा कमी आहे.",
        }[(lang, kind)]

    ask = {
        "en": "Who is the tallest?" if ask_tallest else "Who is the shortest?",
        "hi": "इनमें सबसे लंबा व्यक्ति कौन है?" if ask_tallest else "इनमें सबसे कम लंबाई वाला व्यक्ति कौन है?",
        "mr": "यांपैकी सर्वात उंच व्यक्ती कोण आहे?" if ask_tallest else "यांपैकी सर्वात कमी उंचीची व्यक्ती कोण आहे?",
    }
    q = {lang: " ".join(sentence(lang, *f) for f in facts) + " " + ask[lang] for lang in ask}
    order = [0, 1, 2, 3] if ask_tallest else [3, 2, 1, 0]
    opts = {lang: [people[i][0 if lang == "en" else 1] for i in order] for lang in ask}
    return q, opts


# 9. workers and days (trap: direct instead of inverse proportion)
def workers(rng):
    while True:
        w1, d1, w2 = rng.randint(3, 12), rng.randint(4, 20), rng.randint(2, 15)
        if w1 != w2 and (w1 * d1) % w2 == 0:
            break
    ans = w1 * d1 // w2
    wrong = _distinct(ans, [round(d1 * w2 / w1, 1), d1 + (w1 - w2), ans + 2],
                      lambda k: ans + 3 * k)
    q = {
        "en": f"{w1} workers can build a wall in {d1} days. Working at the same rate, how many "
              f"days will {w2} workers take to build the same wall?",
        "hi": f"{w1} मज़दूर एक दीवार {d1} दिनों में बनाते हैं। उसी गति से काम करते हुए {w2} "
              f"मज़दूरों को वही दीवार बनाने में कितने दिन लगेंगे?",
        "mr": f"{w1} कामगार एक भिंत {d1} दिवसांत बांधतात. त्याच वेगाने काम केल्यास {w2} "
              f"कामगारांना तीच भिंत बांधायला किती दिवस लागतील?",
    }
    unit = {"en": "{} days", "hi": "{} दिन", "mr": "{} दिवस"}
    return q, _same([ans] + wrong, unit)


# 10. percentage of a percentage
def percent_of_percent(rng):
    while True:
        N, p, q_ = rng.choice([40, 60, 80, 120, 200]), rng.choice([40, 50, 60, 75]), \
            rng.choice([20, 25, 50])
        if (N * p * q_) % 10000 == 0:
            break
    girls = N * p // 100
    ans = girls * q_ // 100
    wrong = _distinct(ans, [N * q_ // 100, girls - ans, girls], lambda k: ans + 4 * k)
    q = {
        "en": f"A class has {N} students, and {p}% of them are girls. {q_}% of the girls play "
              f"chess. How many girls play chess?",
        "hi": f"एक कक्षा में {N} विद्यार्थी हैं, जिनमें से {p}% लड़कियाँ हैं। इन लड़कियों में से "
              f"{q_}% शतरंज खेलती हैं। कितनी लड़कियाँ शतरंज खेलती हैं?",
        "mr": f"एका वर्गात {N} विद्यार्थी आहेत, त्यापैकी {p}% मुली आहेत. या मुलींपैकी {q_}% मुली "
              f"बुद्धिबळ खेळतात. किती मुली बुद्धिबळ खेळतात?",
    }
    return q, _same([ans] + wrong)


TEMPLATES = {
    "decimal_compare": decimal_compare,
    "shopping_change": shopping_change,
    "train_arrival": train_arrival,
    "ages": ages,
    "litres_to_glasses": litres_to_glasses,
    "day_of_week": day_of_week,
    "discount": discount,
    "ordering": ordering,
    "workers": workers,
    "percent_of_percent": percent_of_percent,
}
