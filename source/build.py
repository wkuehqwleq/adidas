#!/usr/bin/env python3
"""Turn the collected US / Germany / Lithuania lists into one simple page.

Input  (next to this file): us.tsv, de.tsv, lt.tsv, template.html
Output: ../index.html (published), ../adidas-shoes.html (same page, local copy) and report.txt (what was merged where)
"""
import collections, json, pathlib, re, sys

HERE = pathlib.Path(__file__).resolve().parent
SNAPSHOT = "24 December 2026"

# ---------- reading ----------------------------------------------------------
def read_adidas(name, country):
    out = {}
    for line in (HERE / name).read_text(encoding="utf-8").splitlines():
        f = line.split("\t")
        if len(f) != 10:
            continue
        code, title, sub, model, img, regular, sale, gender, sports, slug = f
        out[code] = dict(code=code, title=title.strip(), sub=sub, model=model, img=img,
                         price=float(regular) if regular else None,
                         sale=float(sale) if sale else None,
                         gender=set(gender), sports=[s for s in sports.split(",") if s],
                         slug=slug, country=country)
    return out

def read_lt(name):
    out = {}
    for line in (HERE / name).read_text(encoding="utf-8").splitlines():
        f = line.split("\t")
        if len(f) != 5:
            continue
        code, title, regular, sale, slug = f
        out[code] = dict(title=title, slug=slug, price=float(regular), sale=float(sale) if sale else None)
    return out

# ---------- cleaning names ---------------------------------------------------
SURFACES = [
    (r"\bfirm([- ]ground)? ?/ ?multi[- ]ground\b|\b(firm|multi)[- ]ground\b", "firm ground"), (r"\bartificial (ground|grass)\b", "artificial grass"), (r"\bsoft[- ]ground\b", "soft ground"),
    (r"\bturf\b", "turf"), (r"\bindoor\b", "indoor"),
]
def base_clean(title):
    t = title.lower().replace("®", "").replace("™", "").replace("’", "'").replace("“", '"').replace("”", '"')
    t = re.sub(r"[ _]+", lambda m: "_" if m.group(0) == "_" else " ", t)
    t = re.sub(r"\bfreehiker\b|\bfree hiker\b", "free hiker", t)
    t = re.sub(r"\bhand ball\b", "handball", t)
    t = re.sub(r"\bd\.o\.n\.", "don", t)
    t = re.sub(r"\bissue #", "issue ", t)
    t = re.sub(r"\bvolume\b|\bvol\.", "vol", t)
    t = re.sub(r"\bgore tex\b", "gore-tex", t)
    t = re.sub(r"^adidas (originals |by stella mccartney )?", lambda m: "stella " if "stella" in m.group(0) else "", t)
    return re.sub(r"\s+", " ", t).strip()

TAIL = (r"\b(shoes?|trainers|sneakers?|boots?|cleats?|slides?|sandals?|running|hiking|trail running|walking|training|workout|tennis|padel|"
        r"golf|basketball|climbing|skateboarding|skate|approach|safety|soccer|football|american|baseball|softball|volleyball|cricket|rugby|cycling|"
        r"boxing|wrestling|lifestyle|low|w|m|women's|womens|women|men's|unisex|spikeless|spiked|lineman|linemen|weightlifting|field hockey|"
        r"track and field|mountain bik(e|ing))$")

# Partner, club and team names: they mark an edition, not a different shoe.
PARTNER = re.compile("|".join([
    r"(\bx |- )?(audi revolut|audi) f1 team", r"(\bx |- )?\bmercedes(-benz)?( ?-)?( ?amg)?( petronas)?( formula (one|1)| f1)?( team)?( mercedes)?\b", r"\bmer\b(?= |$)",
    r"\b(arizona state sun devils|grambling state tigers|kansas jayhawks|miami hurricanes|mississippi bulldogs|nc state wolfpack|nebraska cornhuskers|"
    r"penn state nittany lions|tennessee volunteers|texas a&m aggies|texas tech red raiders|texas tech university|university of washington|washington huskies)\b",
    r"\b(ajax amsterdam|arsenal fc|club america|inter miami cf|juventus football club|liverpool fc|manchester united|real madrid|bayern munich|benfica|paris basketball)\b",
    r"\b(argentina|germany|spain) (?=handball)|(?<=comfort 2\.0 )(germany|spain)\b", r"\bfrankfurt\b", r"\bberlin marathon\b",
    r"(x )?\bliberty london\b", r"\bpok[ée]mon\b", r"\bdisney princess\b", r"\bpixar (toy story|cars)\b", r"\bmarvel( spider-man)?\b(?! doomsday)", r"\b(ant-man|doctor doom|spider)\b(?=$| (?:shoes|trainers|sneakers|cleats|boots|firm|football|soccer|artificial|soft|turf|indoor|fold-over|multi|laceless))",
    r"\bstar wars( mandalorian & grogu)?\b", r"\bcare bears x (adidas )?\b", r"\bfortnite\b", r"(x )?\bcoca-cola\b", r"\bsnickers\b", r"(x )?\bmossy oak\b",
    r"\b(clot|by edison chen|ds(?= by edison))\b", r"\b(x )?bape\b", r"\bbad bunny\b", r"\bjah jah\b", r"\bhellstar\b", r"\bavirex\b", r"\bsp5der\b", r"\bsong for the mute\b|\bsftm\b",
    r"\bsporty & rich\b(?= handball)", r"\bbrain dead\b(?=$| (?:shoes|trainers|sneakers|cleats|boots|firm|football|soccer|artificial|soft|turf|indoor|fold-over|multi|laceless))", r"\bleopard print\b", r"\blove unites\b", r"\bstarcow\b", r"\bhermanos koumori\b", r"\bsatisfy\b", r"\bmolly-mae\b",
    r"\bx (hardies|welcome|gonz|daewon|bruce lee|violet)\b", r"\bx argentina x thrasher\b", r"\bjalen williams jdub\b|\bx(?= jalen)", r"\bwagner brothers\b( \"?030\"?)?", r"\b(micah parsons|patrick mahomes) pe\b",
    r"\b(david beckham|jude bellingham|zidane|trinity rodman|messi)\b(?=$| (?:shoes|trainers|sneakers|cleats|boots|firm|football|soccer|artificial|soft|turf|indoor|fold-over|multi|laceless))", r"\bmilou\b", r"\bmig\b(?=$| (?:shoes|trainers|sneakers|cleats|boots|firm|football|soccer|artificial|soft|turf|indoor|fold-over|multi|laceless))", r"\b(licensed|nati)\b", r"\bmade in(_| la| germany)?\b", r"\blunar new year\b",
    r"\balways do what you should do\b", r"\bbeast pack\b", r"-\.\.( -\.|-\.-\.\.)( -\.\.)?", r"\b(adizero )?racing team( perfect game)?\b", r"\bart perfect ?game\b", r"\bsomos\b", r"\bshades\b", r"\bcoins\b",
    r"\bcurrency neutral\b", r"\brodeo\b", r"\bsmu\b", r"\bmater\b", r"\bdrama call\b", r"\bresort\b", r"\b(m )?fade\b(?=$| (?:shoes|trainers|sneakers|cleats|boots|firm|football|soccer|artificial|soft|turf|indoor|fold-over|multi|laceless))", r"\b20th anniversary\b", r"\bsilver edition\b", r"\boriginals sports\b", r"\bpolka\b",
]))

def surface_of(t):
    return [label for rx, label in SURFACES if re.search(rx, t)][:1]

def is_boot(t):
    return bool(re.search(r"\b(f50|predator|copa|adipure|kaiser|goletto|world cup)\b", t)) and not re.search(
        r"\by-3\b|walkable|tunit|megaride|adizero f50|formotion|climacool|taekwondo|adiframe|ghost|antwerp|sala", t)

ALIAS = [
    (r"\bsl ?72\b", "sl 72"), (r"^agravic\b", "terrex agravic"), (r"^f50 ghost sprint", "ghost sprint"), (r"^rain ?boots?$|^rain$", "rainboot"), (r"^mundial team.*", "mundial team"), (r"^f50 hyperfast elite y-3.*", "f50 hyperfast elite"), (r"^adi racer lo$", "adiracer lo"), (r"^hb spezial pro handball$", "hb spezial pro"), (r"\bsl2\b", "sl 2"), (r"\bzx ?8000\b", "zx 8000"), (r"\bx_plrpath\b", "x_plr path"), (r"\bresponse sl 3\.0\b", "response sl 3"),
    (r"\btech response 3\.0\b", "tech response 3"), (r"\bflex elastic laces\b", "flex elastic lace"), (r"\bhowzat spike.*", "howzat spike"), (r"\b22yds spike.*", "22yds spike"),
    (r"\bmj\b", "mary jane"), (r"\blong tongue\b", "lt"), (r"\bcourtstabil\b", "court stabil"), (r"\bcrazy quick td\b", "crazyquick td"), (r"\bgore-tex boost dreamstrike\+?", "gore-tex"),
    (r"\bultraboost american\b", "ultraboost"), (r"\bultra boost 5x\b", "ultraboost 5x"), (r"^5\.10\b", "five ten"), (r"\bguidetennie\b", "guide tennie"), (r"^guide tennie", "five ten guide tennie"),
    (r"^niad\b", "five ten niad"), (r"\btop sala competition (2|ii)\b", "top sala competition 2"), (r"\bsuper sala( competition)? iii\b", "super sala 3"), (r"\bsuper sala competition\b", "super sala"),
    (r"^(barricade \d+|gamecourt 3|courtjam control 3|avacourt 3|defiant speed 2|adizero ubersonic 5) (clay|all court|hard court)$", r"\1"),
    (r"^(adizero (electric|impact|instinct)\+? ?[23]\.0)\b.*", r"\1"), (r"^(adizero impact 3)$", "adizero impact 3.0"), (r"^adizero impact ?\+ ii$|^adizero impact\.2 (ii|moulded).*", "adizero impact ii"),
    (r"^adizero electric[+.]1? ?ii$|^adizero electric\+ ii$", "adizero electric ii"), (r"^adizero (instinct)\+? (3|tpu 2\.0|turf shoes 2\.0).*", lambda m: "adizero instinct 3.0" if m.group(2) == "3" else "adizero instinct 2.0"),
    (r"^(adizero impact)\+ ([23]\.0).*", r"\1 \2"), (r"^(adizero electric)\+ ([23]\.0).*", r"\1 \2"), (r"^adizero (dgt|impact) turf.*", "adizero impact turf trainer"), (r"^adizero chaos.*", "adizero chaos"),
    (r"^(adizero )?rs-?15 (elite|pro|ultimate|avaglide)?.*", lambda m: "rs15 " + (m.group(2) or "").strip()), (r"^kakari( elite| rs)?.*", lambda m: "kakari" + (m.group(1) or "")),
    (r"^terrex (.*?) ?(climawarm ?\+?|cp|speed lace|travel)$", r"terrex \1"), (r"\bterrex trailmaker 2\.0\b", "terrex trailmaker 2"), (r"\bterrex winter (high|leather mid cut).*", "terrex winter boot"),
    (r"^terrex free hiker 2 gtx.*", "terrex free hiker 2 gore-tex"), (r"^terrex anylander (leather )?mid.*", "terrex anylander mid"), (r"\bagravic gtx 2\b", "agravic 2 gore-tex"), (r"\bagravic gtx\b", "agravic gore-tex"),
    (r"^predator elite y-3.*", "predator elite"), (r"^hoops 3\.0 mid.*", "hoops 3.0 mid"), (r"^grand court td.*", "grand court td"), (r"^adipower hockey 3.*", "adipower hockey 3"),
    (r"^the total$", "the total"), (r"\brapid court mid winterized\b", "rapid court mid"), (r"^adistar 5 dreamstrike$", "adistar 5"), (r"^(court tns premiere) rt$", r"\1"), (r"^galaxy 8 run$", "galaxy 8"),
    (r"^campus 00s (beta)$", "campus 00s"), (r"^stan smith sq$", "stan smith lo pro sq"), (r"^supernova rise 3 gtx$", "supernova rise 3 gore-tex"),
]
CLASSIC = r"\b(samba|gazelle|spezial|stan smith|superstar|campus|handball spezial|sl 72)\b"

def model_key(title):
    raw = base_clean(title)
    t = PARTNER.sub(" ", raw)
    t = re.sub(r"^adidas\b|\badidas\b", " ", t)
    t = re.sub(r"\s+", " ", t).strip(" -–.")
    kind = ""
    if re.search(r"\bgolf\b|\bspikeless\b", t) and re.search(CLASSIC, t): kind = " golf"
    elif re.search(r"\bbaseball\b", t) and re.search(CLASSIC, t): kind = " baseball cleat"
    elif re.search(r"american football|\bfootball cleats?\b", t) and "anthony edwards" in t: kind = " football cleat"
    elif re.search(r"\bslides?\b|\bflip-flops?\b", t) and re.search(CLASSIC, t): kind = " slide"
    if is_boot(t):
        for rx, _ in SURFACES: t = re.sub(rx, " ", t)
        t = re.sub(r"\b(laceless|laced|fold-over tongue|foldover tongue|mid|low|soccer|football|cleats?|boots?|shoes?|competition|sparkfusion|cut|womens?|women's|2g|3g|l-tech|soft-ground|firm/multi-ground|spider|artificial grass)\b|/", " ", t)
        t = re.sub(r"^f50 messi\b", "f50", re.sub(r"\s+", " ", t).strip())
    t = re.sub(r"\b(extra wide|wide|cloudfoam|climaproof|lightstrikepro|lightstrike|indoor soccer)\b", lambda m: " indoor " if m.group(0).startswith("indoor") else " ", t)
    t = re.sub(r"(?<=\w) shoes?(?= \w)", "", t)
    t = re.sub(r"\s+", " ", t).strip(" -–")
    slide = re.search(r"\b(performance slide|clog|mule)\b", t)
    for _ in range(3):
        prev = None
        while prev != t:
            prev = t
            shorter = re.sub(r"\s*" + TAIL, "", t).strip(" -–")
            if len(shorter) > 1 and not (slide and shorter == "performance") and not re.fullmatch(r"\d+", shorter):
                t = shorter
        for rx, to in ALIAS: t = re.sub(rx, to, t).strip()
    return re.sub(r"\s+", " ", t + kind).strip()

def is_edition(title):
    return bool(PARTNER.search(base_clean(title)))

SMALL = {"og", "adv", "gtx", "gore-tex", "atr", "sl", "rs", "zx", "bw", "ii", "iii", "iv", "ix", "exo", "lt", "xlg", "ephr", "f50", "spw", "mld", "hrmy", "byd", "cl", "rm", "pr", "3mc", "x", "nmd", "nmd_r1", "rf", "vh", "cs", "s1",
         "s1ps", "s3s", "tt", "y-3", "tr", "lx", "st", "spzl", "hb", "pw", "la", "vl", "vs", "ag", "xc", "xcs", "sp", "td", "se", "ny", "cf", "wb", "jp", "mn", "pt", "usa", "wtr", "wm", "rc2",
         "boa", "dlx", "vcs", "s2g", "zg", "tpu", "gsg9", "sq", "rt", "rb", "hvc", "pwr", "r2c", "brmd", "orgn", "trx", "sc", "dna", "x_plr", "f.c.", "hj", "tj/pv", "rain.rdy", "cold.rdy", "eqt"}
FIX = [("Don Issue", "D.O.N. Issue"), ("Sl 2", "SL 2"), ("Terrex Free Hiker", "Terrex Free Hiker"), ("Muenchen", "München"), ("Iiinfinity", "IIInfinity"), ("Znsory", "ZNSORY"), ("Zplaash", "ZPLAASH"), ("L.a.", "L.A."), ("F50 Tunit Firm Ground", "F50 Tunit"), ("Gsg-9", "GSG-9"), ("Park ST", "Park St"), ("Stella ", "Stella McCartney ")]

def nice(key):
    words = []
    for w in key.split(" "):
        if w in SMALL or re.fullmatch(r"[a-z]{0,3}\d+[a-z]?", w) and not re.fullmatch(r"\d+s", w): words.append(w.upper())
        elif w in ("and", "by", "of", "the"): words.append(w)
        else: words.append("-".join(p[:1].upper() + p[1:] for p in w.split("-")))
    s = {"stella": "Stella McCartney shoes", "y-3": "Y-3 shoes"}.get(key) or " ".join(words)
    if key == "stella": return s
    for a, b in FIX: s = s.replace(a, b)
    return s[:1].upper() + s[1:]

# ---------- groups and families ---------------------------------------------
GROUPS = ["Lifestyle", "Everyday sneakers", "Running", "Football / soccer", "Basketball", "Outdoor and hiking", "Gym and training",
          "Tennis and padel", "Golf", "Skateboarding", "Slides, sandals and clogs", "American football and baseball", "Other sports",
          "Y-3 and designer lines", "Work and safety"]
L, E, R_, F, B, O, T, N, P, K, S, A, X, D, W = GROUPS

RULES = [  # (regex on the model key, group, family): the first match wins
    (r"^y-3\b", D, "Y-3"), (r"^stella\b", D, "Stella McCartney"), (r"^pw\b|pharrell", D, "Pharrell Williams"),
    (r"^(x (arte|entire|sporty|jeremy|rick|tyrrell)|wb |chavarria|by jennie)|sawtooth mule", D, "Other collaborations"),
    (r"\bs1ps\b|\bs3s\b", W, "Safety shoes"), (r"\bgsg", W, "Tactical boots"),
    (r"^codechaos", P, "Codechaos"), (r" golf$|golf mule", P, "Golf versions of classics" ), (r" baseball cleat$|^samba tpu", A, "Other cleats"), (r" football cleat$", A, "Other cleats"),
    (r"^adizero electric", A, "Adizero Electric"), (r"^adizero (impact)", A, "Adizero Impact"), (r"^adizero instinct", A, "Adizero Instinct"), (r"^adizero (chaos|horizon)", A, "Other cleats"),
    (r"^adizero (ambition|avanti|distancestar|finesse|hj|javelin|long jump|prime sp|sprintstar|throws|tj|xcs)|^throwstar", X, "Track and field"),
    (r"^adizero mat wizard|^box hog|^speedex|^combat speed|^hvc", X, "Boxing and wrestling"), (r"^rs15|^kakari", X, "Rugby"), (r"^howzat|^22yds", X, "Cricket"),
    (r"^adipower hockey|^fabela|^hockeystar", X, "Field hockey"), (r"^velo|^vueltano|^girano|^heritage road|^tempo 3", X, "Cycling"),
    (r"^(crazyflight|novaflight|ligra|stabil|court stabil|speedcourt|adizero counterblast|court flight|court team|spezialist|hb spezial)", X, "Volleyball and handball"),
    (r"^(powerlift|adipower weightlifting|the total)", T, "Weightlifting"), (r"dropset", T, "Dropset"), (r"^rapidmove", T, "Rapidmove"), (r"^(everyset|pwr|vivi|rm base)", T, "More training shoes"),
    (r"^adizero (ubersonic|cybersonic)", N, "Adizero Ubersonic"), (r"^barricade", N, "Barricade"), (r"^courtjam", N, "Courtjam"), (r"^gamecourt", N, "Gamecourt"), (r"^defiant", N, "Defiant Speed"),
    (r"^ava(court|flash)", N, "Avacourt and Avaflash"), (r"^(crazyquick(?! td)|courtquick)", N, "Padel: Crazyquick and Courtquick"),
    (r"pickleball|^solematch|^court spec|^courtflash|^avaflash", N, "More tennis shoes"),
    (r"^tour360", P, "Tour360"), (r"^codechaos", P, "Codechaos"), (r"^adizero zg", P, "Adizero ZG"), (r"^s2g", P, "S2G"), (r"^adipower (26|gore|incurza)", P, "Adipower"), (r"^mc[78]0", P, "MC70 and MC80"),
    (r"^retrocross", P, "Retrocross"), (r"^tech response", P, "Tech Response"), (r"^(response adv|traxion lite|r2c|adichill)", P, "More golf shoes"),
    (r"^(f50|formotion f50|climacool f50|adizero f50).*|^f50", None, None),
    (r"^predator (?!(94 )?megaride)", F, "Predator"), (r"^copa", F, "Copa"), (r"^adipure", F, "Adipure"),
    (r"^(mundial|world cup|kaiser|goletto|adistar messi)", F, "Football classics"), (r"^(super sala|top sala|samba (indoor|classics))", F, "Indoor and turf shoes"),
    (r"^anthony edwards(?! superstar)", B, "Anthony Edwards"), (r"^harden", B, "Harden"), (r"^dame", B, "Dame"), (r"^don issue", B, "D.O.N."), (r"^(crazy energy|crazyquick td)", B, "Crazy"),
    (r"^(believe that|subzone|initiation|mad iii|marvel doomsday)", B, "More basketball shoes"),
    (r"^(five ten|zuperklimb)", O, "Five Ten: climbing and biking"), (r"^terrex free hiker", O, "Terrex Free Hiker"), (r"^terrex anylander", O, "Terrex Anylander"), (r"^terrex skychaser", O, "Terrex Skychaser"),
    (r"^(terrex )?eastrail", O, "Terrex Eastrail"), (r"^terrex agravic", O, "Terrex Agravic"), (r"^(terrex )?tracefinder", O, "Terrex Tracefinder"), (r"^terrex trailmaker", O, "Terrex Trailmaker"), (r"^terrex", O, "More Terrex"),
    (r"^(adilette|island club adilette)", S, "Adilette"), (r"^adissage", S, "Adissage"), (r"^purechill", S, "Purechill"), (r"^adimule", S, "Adimule"),
    (r"^(adikini|lightshift|performance$|performance slide|znsory|zplaash|adi sun|shmooofoil|trefoil$|ineos|comfort flip)| slide$", S, "More slides"),
    (r"^hyperboost ephr", L, "Hyperboost EPHR"), (r"^hyperboost", R_, "Hyperboost"), (r"^(adizero|eqt takumi|equipment)", R_, "Adizero"), (r"^ultraboost", R_, "Ultraboost"), (r"^supernova", R_, "Supernova"),
    (r"^adistar (4|5|byd)", R_, "Adistar (running)"), (r"^pureboost", R_, "Pureboost"), (r"^duramo", R_, "Duramo"), (r"^runfalcon", R_, "Runfalcon"), (r"^galaxy", R_, "Galaxy"), (r"^questar", R_, "Questar"),
    (r"^response(?! cl)", R_, "Response"), (r"^ultrarun", R_, "Ultrarun"), (r"^(switch|zenboost|moveboost)", R_, "More running shoes"),
    (r"^samba", L, "Samba"), (r"^gazelle", L, "Gazelle"), (r"^(handball|training spezial|spezial)", L, "Spezial"), (r"^campus", L, "Campus"), (r"superstar", L, "Superstar"), (r"^stan smith", L, "Stan Smith"),
    (r"^sl 72", L, "SL 72"), (r"^taekwondo", L, "Taekwondo"), (r"^tokyo", L, "Tokyo"), (r"^japan", L, "Japan"), (r"^barreda", L, "Barreda"), (r"^bw ", L, "BW Army"), (r"adistar", L, "Adistar"),
    (r"megaride", L, "Megaride"), (r"^climacool", L, "Climacool"), (r"^(ghost|mega ghostride)", L, "Ghost Sprint"), (r"^(zx|arsenal spzl)", L, "ZX"), (r"^oz(weego|millen|elia|morph)", L, "Ozweego"), (r"^la trainer", L, "LA Trainer"),
    (r"^adi ?racer", L, "Adiracer"), (r"^italia", L, "Italia"), (r"^jabbar", L, "Jabbar"), (r"^(forum|centennial|rivalry|pro model(?! adv)|top ten)", L, "Forum and 80s basketball"),
    (r"^(continental|court super|court tourino|court comtempo|court tns|courtic|team court|rod laver|powerphase|ny 90|netcourt|billie jean|nizza)", L, "Continental 80 and court classics"),
    (r"^(paris|muenchen|kopenhagen|trinidad|samoa|boston 85|usa 84)", L, "City and retro classics"), (r"^feroza", L, "Feroza"),
    (r"^(busenitz)", K, "Busenitz"), (r"^tyshawn", K, "Tyshawn"), (r"^tekkira", K, "Tekkira Cup"), (r"^glenburn", K, "Glenburn"), (r"^(nora|kader|puig|aloha|mark gonzales|3mc|pro model adv|matchcourt)", K, "More skate shoes"),
    (r"^vl court", E, "VL Court"), (r"^grand court", E, "Grand Court"), (r"^advantage", E, "Advantage"), (r"^breaknet", E, "Breaknet"), (r"^(hoops|frontcourt)", E, "Hoops and Frontcourt"), (r"^vs pace", E, "VS Pace"),
    (r"^streettalk", E, "Streettalk"), (r"^spiritain", E, "Spiritain"), (r"^(technochaos|crazychaos)", E, "Technochaos and Crazychaos"), (r"^run \d", E, "Run 60s, 70s and 80s"), (r"^(cuxxion|flex )", E, "Cloudfoam slip-ons"),
    (r"^eclypt", E, "Eclyptix"), (r"^lite racer", E, "Lite Racer"), (r"^lightblaze", E, "Lightblaze"), (r"^ultimashow", E, "Ultimashow"), (r"^x_plr", E, "X_PLR"), (r"^(court|rapid court|park st|daily|break start)", E, "More court styles"),
]
MORE = {L: "More lifestyle shoes", E: "More everyday sneakers", R_: "More running shoes", F: "Football classics", B: "More basketball shoes", O: "More Terrex", T: "More training shoes",
        N: "More tennis shoes", P: "More golf shoes", K: "More skate shoes", S: "More slides", A: "Other cleats", X: "Other", D: "Other collaborations", W: "Safety shoes"}
SPORT = [("skateboarding", K), ("basketball", B), ("golf", P), ("tennis", N), ("soccer", F), ("baseball", A), ("football", A), ("running", R_), ("hiking", O), ("workout", T), ("weightlifting", T), ("volleyball", X), ("cycling", X), ("boxing", X)]

def place(key, items):
    if "f50" in key and not re.search(r"megaride|taekwondo|x arte|^y-3", key):
        if re.search(r"tunit firm", key): return F, "F50"
        return (L, "F50 street versions") if re.search(r"formotion|climacool|adizero f50|walkable|tunit|adiframe", key) else (F, "F50")
    for rx, g, f in RULES:
        if g and re.search(rx, key): return g, f
    subs = collections.Counter(re.sub("^(Men|Women) ", "", i["sub"]) for i in items)
    sports = collections.Counter(s for i in items for s in i["sports"])
    for s, g in SPORT:
        if sports[s] * 2 >= len(items): return g, MORE[g]
    top = subs.most_common(1)[0][0]
    g = {"Originals": L, "Sportswear": E, "TERREX": O, "Five Ten": O, "Y-3": D}.get(top, D if "Stella" in top else X)
    return g, MORE[g]

# ---------- one-line descriptions (only what the name or well-known design tells us) --
NOTE = {
    "samba og": "The classic: slim, low, gum sole", "samba": "Slim and low, gum sole", "samba jane": "Strap instead of laces", "samba xlg": "Chunkier, with a thicker sole", "samba lt": "Long fold-over tongue",
    "gazelle": "Suede, slim sole", "gazelle indoor": "Suede, see-through gum sole", "gazelle bold": "Tall platform sole", "gazelle lo pro": "Low-profile, flatter sole",
    "handball spezial": "The classic: soft suede, gum sole", "campus 00s": "Wide, chunky suede", "superstar ii": "The classic: leather with a rubber shell toe", "superstar": "Leather with a rubber shell toe",
    "stan smith": "The classic: plain leather, no side stripes", "stan smith lo pro": "Low-profile, flatter sole", "sl 72 og": "Slim 1970s running shape", "sl 72 rs": "1970s running shape, wider sole",
    "adizero evo sl": "Light, for everyday speed", "adizero adios pro 5": "Marathon racing", "adizero adios pro 4": "Marathon racing", "adizero adios 9": "Light, for fast shorter runs", "adizero boston 13": "Fast daily training",
    "adizero boston 12": "Fast daily training", "adizero takumi sen 11": "Racing 5 to 10 km", "adizero sl 2": "Light daily training",
    "ultraboost 5": "Soft daily running", "copa mundial": "Leather classic", "copa icon 2": "Leather classic", "rod laver": "Mesh tennis classic", "adilette": "The classic pool slide",
}
TIER = [("elite", "Top level"), ("pro", "Second level"), ("league", "Mid level"), ("club", "Entry level")]
WORDS = [(r"mary jane", "strap instead of laces"), (r"ballet", "ballet style"), (r"\bplatform\b|\bbold\b|\bstack\b", "thicker platform sole"), (r"\bmule\b", "open back"), (r"\bclogs?\b", "clog"), (r"loafer", "loafer style"),
         (r"gore-tex|\bgtx\b", "waterproof GORE-TEX"), (r"rain\.rdy", "waterproof"), (r"climawarm|cold\.rdy|\bwinter\b|winterized", "warm, for winter"), (r"\bboa\b", "dial instead of laces"),
         (r"\bmid\b", "ankle height"), (r"\bhi\b", "high top"), (r"\badv\b", "skateboarding version"), (r"\batr\b", "for all terrain"), (r"slip-on|slip on|elastic lace|\bsock\b", "slip-on"), (r" golf$", "golf version"), (r"cleat$", "cleats")]

def describe(key, fam, items):
    if key in NOTE: return NOTE[key]
    if fam in ("F50", "Predator", "Copa", "Adipure"):
        for w, label in TIER:
            if re.search(rf"\b{w}\b", key):
                have = {x for i in items for x in surface_of(base_clean(i["title"]))}
                sf = [x for _, x in SURFACES if x in have]
                return label + (". For " + ", ".join(sf) if sf else "")
    out = [label for rx, label in WORDS if re.search(rx, key)]
    s = ", ".join(dict.fromkeys(out))
    return s[:1].upper() + s[1:]

# ---------- build -----------------------------------------------------------
KIDS = re.compile(r"\b(kids?|junior|children|infant|toddler)\b", re.I)

def common(values):
    c = collections.Counter(values)
    return min(c, key=lambda v: (-c[v], v)) if c else None

def money(v):
    return f"{v:.2f}" if v % 1 else str(int(v))

LT_ALIAS = [(r"^campus (00s )?(st|street)$", "campus st"), (r"^terrex agravic gore-tex 2$", "terrex agravic 2 gore-tex"),
            (r"^adizero evo sl amg$", "adizero evo sl"), (r"^f50 elite lamine yamal$", "f50 elite"), (r"^ultraboost 5 gore-tex$", "ultraboost 5 gtx"), 
            (r"^stabil 16$", "stabil 16 indoor"), (r"^adilette zplaash$", "zplaash"), (r"^supernova ease 2 gore-tex$", "supernova ease 2 gtx"), (r"^terrex free hiker (gore-tex )?2(\.0)?( gore-tex)?$|^terrex free hiker gore-tex hiking 2\.0$", "terrex free hiker 2 gore-tex"),
            (r"^rapidmove adv 2 hiit$", "rapidmove adv 2")]

def lt_key(title, models):
    t = re.sub(r"(?i)\b(men'?s|women'?s|womens|wmn)\b|\broad running\b|\b(clay|hard) (hard )?court\b|(?<=clay) court\b", " ", title)
    t = re.sub(r"(?i)^\s*adidas\s+(?!by stella)(originals |performance |sportswear )?", "", re.sub(r"\s+", " ", t).strip())
    t = re.sub(r"(?i)^originals ", "", t); t = re.sub(r"(?i)^w (?=japan|dropset)", "", t)
    k = model_key(t)
    if k not in models:
        for rx, to in LT_ALIAS: k = re.sub(rx, to, k)
    if k not in models and k.endswith(" clay"): k = k[:-5]
    return k

def main():
    us, de, lt = read_adidas("us.tsv", "US"), read_adidas("de.tsv", "DE"), read_lt("lt.tsv")
    order = {c: i for i, c in enumerate(list(de) + [c for c in us if c not in de])}
    models, skipped = collections.defaultdict(list), []
    for c in order:
        a, b = us.get(c), de.get(c)
        p = dict(a or b)
        if any(KIDS.search(x["title"]) for x in (a, b) if x): skipped.append(c); continue
        p["gender"] = (a["gender"] if a else set()) | (b["gender"] if b else set())
        p["us"], p["de"], p["lt"] = a, b, lt.get(c)
        k = model_key(p["title"])
        if b and a:  # same shoe, two site names: prefer the one that is already a known, shorter name
            k2 = model_key(b["title"]); k = min((k, k2), key=lambda z: (len(z), z)) if k != k2 and (k in k2 or k2 in k) else k
        models[k].append(p)
    # Lithuanian colours that neither big site lists: use them for price when the model is known.
    codes, lt_extra, lt_only = set(order), collections.defaultdict(list), []
    for c, r in lt.items():
        if c in codes: continue
        k = lt_key(r["title"], models)
        (lt_extra[k].append(r) if k in models else lt_only.append((k, c, r)))
    fams = collections.defaultdict(list)
    for k, items in models.items():
        g, f = place(k, items)
        std = lambda i: 0 if "standard" in i["img"] else 1 if "_22_model" in i["img"] else 2
        items.sort(key=lambda i: (std(i), is_edition(i["title"]), order[i["code"]]))
        def country(get, extra=()):
            rows = [get(i) for i in items if get(i)] + list(extra)
            reg = common([r["price"] for r in rows if r["price"]])
            return None if reg is None else money(reg)
        gd = set().union(*(i["gender"] for i in items))
        cols = []
        for i in items:
            m = re.search(r"_([A-Za-z]+(?:_[A-Za-z]+)?)_" + re.escape(i["code"]) + "_", i["img"])
            colour = (m.group(1).split("_")[-1] if m else "Other colour")
            title = re.sub(r"\s+", " ", re.sub(r"(?i)\b(shoes|trainers|sneakers)\b", "", i["title"])).strip() if is_edition(i["title"]) else ""
            url = f"https://www.adidas.com/us/{i['us']['slug']}/{i['code']}.html" if i["us"] else f"https://www.adidas.de/en/{i['de']['slug']}/{i['code']}.html"
            def own(r): return [money(r["price"]), money(r["sale"]) if r["sale"] and r["sale"] < r["price"] else ""] if r and r["price"] else 0
            cols.append([i["code"], i["img"], colour, (title + ", " + colour.lower()) if title else "", url, [own(i["us"]), own(i["de"]), own(i["lt"])]])
        fams[(g, f)].append(dict(k=k, n=nice(k), d=describe(k, f, items), g={"M": "Men", "W": "Women"}.get("".join(sorted(gd)), "Men and women"),
                                 us=country(lambda i: i["us"]), de=country(lambda i: i["de"]), lt=country(lambda i: i["lt"], lt_extra.get(k, ())), c=cols))
    groups, seen = [], set()
    for g in GROUPS:
        fl = []
        for (gg, f), ms in fams.items():
            if gg != g: continue
            ms.sort(key=lambda m: (-len(m["c"]), m["n"]))
            if f in ("F50", "Predator", "Copa", "Adipure"):  # version first, then Elite > Pro > League > Club
                tier = lambda m: next((x for x, w in enumerate(["evo", "elite", "pro", "league", "club"]) if re.search(rf"\b{w}$", m["k"])), 9)
                ver = lambda m: re.sub(r" (evo|elite|pro|league|club)$", "", m["k"])
                size = collections.Counter()
                for m in ms: size[ver(m)] += len(m["c"])
                ms.sort(key=lambda m: (tier(m) == 9, -size[ver(m)], ver(m), tier(m)))
            slug = re.sub(r"[^a-z0-9]+", "-", f.lower()).strip("-"); slug = slug if slug not in seen else slug + "-" + str(len(seen)); seen.add(slug)
            usd, eur = ([float(c[5][x][0]) for m in ms for c in m["c"] if c[5][x]] for x in (0, 1))
            p = f"from ${money(min(usd))}" if usd else f"from €{money(min(eur))}" if eur else ""
            fl.append(dict(k=slug, n=f, p=p, m=[{x: m[x] for x in ("n", "d", "g", "us", "de", "lt", "c")} for m in ms], _s=sum(len(m["c"]) for m in ms)))
        fl.sort(key=lambda f: (f["n"].startswith(("More", "Other")), -f["_s"]))
        for f in fl: f.pop("_s")
        if fl: groups.append(dict(n=g, f=fl))
    nm, nf, nc = sum(len(f["m"]) for g in groups for f in g["f"]), sum(len(g["f"]) for g in groups), sum(len(m["c"]) for g in groups for f in g["f"] for m in f["m"])
    left = collections.OrderedDict()
    for k, c, r in sorted(lt_only): left.setdefault(k, r)
    data = dict(models=nm, families=nf, groups=groups, lt=[[nice(k), money(r["price"]), money(r["sale"]) if r["sale"] else "", "https://sportland.lt/product/" + r["slug"]] for k, r in left.items()], notes=[
        f"Snapshot of {SNAPSHOT}. Prices, sales and colours change often, so check the shop before you buy.",
        "US prices are from adidas.com and don't include sales tax. German prices are from adidas.de and include VAT. Adidas has no working online shop for Lithuania, so Lithuanian prices are from Sportland.lt, which sells only part of the range.",
        "The price is for the colour you've picked. If that colour isn't sold in a country but others are, you see the usual price of the other colours. A dash means the model wasn't listed there.",
        "Unofficial personal guide, not made by or connected to Adidas. Names and photos belong to Adidas."])
    html = (HERE / "template.html").read_text(encoding="utf-8").replace("__DATA__", json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"))
    for name in ("index.html", "adidas-shoes.html"):  # index.html is the published page, the other is the local copy
        (HERE.parent / name).write_text(html, encoding="utf-8")
    rep = [f"{nm} models, {nf} families, {nc} colours; skipped as kids: {len(skipped)} {skipped}",
           f"colours in: {len(order)}; Lithuania: {len(lt)} rows, {sum(c in codes for c in lt)} matched by article code, {sum(map(len, lt_extra.values()))} by model name, {len(lt_only)} not on either big site"]
    for g in groups:
        rep.append(f"\n## {g['n']}")
        for f in g["f"]: rep.append(f"{f['n']}: " + "; ".join(f"{m['n']} {len(m['c'])}" for m in f["m"]))
    rep.append("\n## Lithuania only\n" + "; ".join(f"{nice(k)} ({c})" for k, c, r in sorted(lt_only)))
    (HERE / "report.txt").write_text("\n".join(rep), encoding="utf-8")
    print("\n".join(rep[:2])); assert nc + len(skipped) == len(order), "colours lost"

if __name__ == "__main__":
    main()
