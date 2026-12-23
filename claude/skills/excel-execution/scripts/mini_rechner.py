"""Kleiner Formelrechner als Ersatz, wenn LibreOffice fehlt.

Deckt gängige Funktionen ab. Was er nicht kennt, meldet er als "nicht geprüft"
und rät nie. Datumsfunktionen, Matrixrechnung und Namen gehören nicht dazu.
Datumswerte werden wie in Excel als fortlaufende Zahl gerechnet.
"""
import datetime, fnmatch, math, statistics
from openpyxl.formula import Tokenizer
from openpyxl.utils import range_boundaries
from openpyxl.utils.datetime import to_excel


class NichtUnterstuetzt(Exception): pass
class ExcelFehler(Exception): pass


def flach(args):
    for a in args:
        if isinstance(a, list):
            for x in flach(a): yield x
        else: yield a


def zahlen(args):
    # In Bereichen zählen nur Zahlen. Text oder Wahrheitswert als Einzelargument
    # behandelt Excel je nach Herkunft verschieden, deshalb nicht raten.
    if any(isinstance(a, (str, bool)) for a in args): raise NichtUnterstuetzt("Text oder Wahrheitswert als Einzelargument")
    return [x for x in flach(args) if isinstance(x, (int, float)) and not isinstance(x, bool)]


def z(x):
    if isinstance(x, list): raise NichtUnterstuetzt("Matrixrechnung")
    if x is None: return 0
    if isinstance(x, (int, float)): return x
    try: return float(x)
    except (TypeError, ValueError): raise ExcelFehler("#VALUE!")


def gleich(a, b):
    if isinstance(a, str) and isinstance(b, str): return a.lower() == b.lower()
    if a is None: a = "" if isinstance(b, str) else 0
    if b is None: b = "" if isinstance(a, str) else 0
    return a == b


def passt(wert, krit):
    if isinstance(krit, list): krit = krit[0][0]
    if isinstance(krit, str):
        for op in (">=", "<=", "<>", ">", "<", "="):
            if krit.startswith(op):
                r = krit[len(op):]
                try: r = float(r)
                except ValueError: pass
                if op == "=": return gleich(wert, r)
                if op == "<>": return not gleich(wert, r)
                if not isinstance(wert, (int, float)) or isinstance(r, str): return False
                return {">=": wert >= r, "<=": wert <= r, ">": wert > r, "<": wert < r}[op]
        if isinstance(wert, str): return fnmatch.fnmatchcase(wert.lower(), krit.lower())
        try: return wert == float(krit)
        except ValueError: return False
    return gleich(wert, krit)


def liste(b): return list(flach([b]))


def gleich_lang(a, b):
    a, b = liste(a), liste(b)
    if len(a) != len(b): raise NichtUnterstuetzt("Bereiche verschieden groß")
    return list(zip(a, b))


def potenz(a, b):
    a, b = z(a), z(b)
    if a == 0 and b < 0: raise ExcelFehler("#DIV/0!")
    try: r = a ** b
    except (OverflowError, ValueError): raise ExcelFehler("#NUM!")
    if isinstance(r, complex): raise ExcelFehler("#NUM!")
    return r


def wahr(x):
    if isinstance(x, list): raise NichtUnterstuetzt("Matrixrechnung")
    if isinstance(x, str): raise ExcelFehler("#VALUE!")
    return bool(x)


def alle_wahr(args):
    w = [x for x in flach(args) if x is not None]
    if any(isinstance(x, str) for x in w): raise NichtUnterstuetzt("Text in Wahrheitsprüfung")
    return [bool(x) for x in w]


def mehrfach(paare):
    maske = None
    for bereich, krit in zip(paare[::2], paare[1::2]):
        m = [passt(w, krit) for w in liste(bereich)]
        if maske is not None and len(m) != len(maske): raise ExcelFehler("#VALUE!")
        maske = m if maske is None else [x and y for x, y in zip(maske, m)]
    return maske


def teile(a, b):
    if z(b) == 0: raise ExcelFehler("#DIV/0!")
    return z(a) / z(b)


def mittel(w):
    if not w: raise ExcelFehler("#DIV/0!")
    return sum(w) / len(w)


def runden(x, n=0, art="r"):
    f = 10 ** int(z(n)); v = abs(z(x)) * f
    v = {"r": math.floor(v + 0.5 + 1e-9), "u": math.ceil(v - 1e-9), "d": math.floor(v + 1e-9)}[art]
    return math.copysign(v / f, z(x)) if v else 0


def verweis(wert, tab, sp, ungefaehr=True):
    treffer = None
    if ungefaehr and (isinstance(wert, str) or any(isinstance(r[0], str) for r in tab)): raise NichtUnterstuetzt("ungefähre Suche mit Text")
    for zeile in tab:
        if ungefaehr:
            if zeile[0] is not None and type(zeile[0]) in (int, float) and zeile[0] <= z(wert): treffer = zeile
        elif gleich(zeile[0], wert): treffer = zeile; break
    if treffer is None: raise ExcelFehler("#N/A")
    if int(z(sp)) > len(treffer): raise ExcelFehler("#REF!")
    return treffer[int(z(sp)) - 1]


def match(wert, bereich, art=1):
    l = liste(bereich)
    if z(art) == 0:
        for i, x in enumerate(l, 1):
            if passt(x, wert): return i
    else:
        if isinstance(wert, str) or any(isinstance(x, str) for x in l): raise NichtUnterstuetzt("ungefähre Suche mit Text")
        k = [i for i, x in enumerate(l, 1) if isinstance(x, (int, float)) and (x <= z(wert) if z(art) > 0 else x >= z(wert))]
        if k: return k[-1]
    raise ExcelFehler("#N/A")


def index(b, r, c=None):
    if not isinstance(b, list): b = [[b]]
    if c is None and len(b) == 1: r, c = 1, r
    if z(r) < 1 or (c is not None and z(c) < 1) or (c is None and len(b[0]) > 1): raise NichtUnterstuetzt("INDEX liefert einen Bereich")
    try: return b[int(z(r)) - 1][int(z(1 if c is None else c)) - 1]
    except IndexError: raise ExcelFehler("#REF!")


def sumif(b, k, s=None):
    return sum(z(y) for x, y in gleich_lang(b, s if s is not None else b) if passt(x, k) and isinstance(y, (int, float)))


def summenprodukt(b):
    if len({len(x) for x in b}) > 1: raise ExcelFehler("#VALUE!")
    return sum(math.prod(x if isinstance(x, (int, float)) and not isinstance(x, bool) else 0 for x in t) for t in zip(*b))


FUNKTIONEN = {
    "SUM": lambda *a: sum(zahlen(a)), "PRODUCT": lambda *a: math.prod(zahlen(a)),
    "AVERAGE": lambda *a: mittel(zahlen(a)), "MEDIAN": lambda *a: statistics.median(zahlen(a)),
    "MIN": lambda *a: min(zahlen(a), default=0), "MAX": lambda *a: max(zahlen(a), default=0),
    "COUNT": lambda *a: len(zahlen(a)), "COUNTA": lambda *a: sum(1 for x in flach(a) if x is not None),
    "COUNTBLANK": lambda b: sum(1 for x in liste(b) if x in (None, "")),
    "STDEV": lambda *a: statistics.stdev(zahlen(a)), "STDEV.S": lambda *a: statistics.stdev(zahlen(a)),
    "STDEV.P": lambda *a: statistics.pstdev(zahlen(a)), "VAR.S": lambda *a: statistics.variance(zahlen(a)),
    "SUMIF": sumif, "COUNTIF": lambda b, k: sum(passt(x, k) for x in liste(b)),
    "AVERAGEIF": lambda b, k, s=None: mittel([y for x, y in gleich_lang(b, s if s is not None else b) if passt(x, k) and isinstance(y, (int, float))]),
    "SUMIFS": lambda s, *p: sum(x for x, m in gleich_lang(s, mehrfach(p)) if m and isinstance(x, (int, float))),
    "COUNTIFS": lambda *p: sum(mehrfach(p)),
    "AVERAGEIFS": lambda s, *p: mittel([x for x, m in gleich_lang(s, mehrfach(p)) if m and isinstance(x, (int, float))]),
    "SUMPRODUCT": lambda *a: summenprodukt([liste(b) for b in a]),
    "AND": lambda *a: all(alle_wahr(a)), "OR": lambda *a: any(alle_wahr(a)),
    "NOT": lambda x: not wahr(x), "ABS": lambda x: abs(z(x)), "SQRT": lambda x: math.sqrt(z(x)), "POWER": potenz,
    "INT": lambda x: math.floor(z(x)), "MOD": lambda a, b: z(a) - z(b) * math.floor(teile(a, b)),
    "ROUND": lambda x, n=0: runden(x, n), "ROUNDUP": lambda x, n=0: runden(x, n, "u"), "ROUNDDOWN": lambda x, n=0: runden(x, n, "d"),
    "EXP": lambda x: math.exp(z(x)), "LN": lambda x: math.log(z(x)),
    "VLOOKUP": verweis, "MATCH": match, "INDEX": index,
    "LEN": lambda s: len(text(s)), "LEFT": lambda s, n=1: text(s)[:int(z(n))], "RIGHT": lambda s, n=1: text(s)[-int(z(n)):] if z(n) else "",
    "UPPER": lambda s: text(s).upper(), "LOWER": lambda s: text(s).lower(), "TRIM": lambda s: " ".join(text(s).split()),
    "CONCATENATE": lambda *a: "".join(text(x) for x in a), "ISBLANK": lambda x: x is None, "ISNUMBER": lambda x: isinstance(x, (int, float)),
    "NPV": lambda r, *a: sum(w / (1 + z(r)) ** i for i, w in enumerate(zahlen(a), 1)),
    "PMT": lambda r, n, pv, fv=0, t=0: -(z(pv) + z(fv)) / z(n) if z(r) == 0 else -(z(pv) * (1 + z(r)) ** z(n) + z(fv)) * z(r) / ((1 + z(r) * z(t)) * ((1 + z(r)) ** z(n) - 1)),
}


def text(x):
    if x is None: return ""
    if isinstance(x, list): raise NichtUnterstuetzt("Matrixrechnung")
    if isinstance(x, bool): return "TRUE" if x else "FALSE"
    return format(x, ".15g") if isinstance(x, float) else str(x)


class Rechner:
    def __init__(self, wb):
        self.wb, self.cache, self.laeuft = wb, {}, set()

    def zelle(self, blatt, r, c):
        k = (blatt, r, c)
        if k in self.cache:
            v = self.cache[k]
            if isinstance(v, Exception): raise v
            return v
        if k in self.laeuft: raise ExcelFehler("Zirkelbezug")
        self.laeuft.add(k)
        try:
            v = self.wb[blatt].cell(r, c).value
            if hasattr(v, "text"): raise NichtUnterstuetzt("Array-Formel")
            if isinstance(v, str) and v.startswith("="):
                v = self.formel(v, blatt)
                if isinstance(v, list): v = v[0][0]
                if v is None: v = 0
            if isinstance(v, (datetime.datetime, datetime.date, datetime.time, datetime.timedelta)): v = to_excel(v)
            self.cache[k] = v
            return v
        except (ExcelFehler, NichtUnterstuetzt) as e:
            self.cache[k] = e; raise
        finally: self.laeuft.discard(k)

    def bereich(self, ref, blatt):
        if "!" in ref:
            blatt, ref = ref.rsplit("!", 1); blatt = blatt.strip("'").replace("''", "'")
        if blatt not in self.wb.sheetnames: raise ExcelFehler("#REF!")
        try: c1, r1, c2, r2 = range_boundaries(ref.replace("$", ""))
        except (ValueError, TypeError): raise NichtUnterstuetzt("Name oder Bezug " + ref)
        ws = self.wb[blatt]
        c1, r1, c2, r2 = c1 or 1, r1 or 1, c2 or ws.max_column, r2 or ws.max_row
        if ":" not in ref: return self.zelle(blatt, r1, c1)
        return [[self.zelle(blatt, r, c) for c in range(c1, c2 + 1)] for r in range(r1, r2 + 1)]

    def formel(self, f, blatt):
        self_t = [t for t in Tokenizer(f).items if t.type != "WHITE-SPACE"]
        pos = [0]

        def schau(): return self_t[pos[0]] if pos[0] < len(self_t) else None
        def nimm(): t = self_t[pos[0]]; pos[0] += 1; return t

        RANG = {"=": 1, "<>": 1, "<": 1, ">": 1, "<=": 1, ">=": 1, "&": 2, "+": 3, "-": 3, "*": 4, "/": 4, "^": 6}

        # Jeder Ausdruck wird zu einer Funktion, damit IF nur den nötigen Zweig rechnet
        def ausdruck(minimum=0):
            links = einzeln()
            while schau() and schau().type == "OPERATOR-INFIX" and RANG[schau().value] >= minimum:
                op = nimm().value
                links = verbinde(op, links, ausdruck(RANG[op] + 1))
            return links

        def verbinde(op, a, b):
            def f():
                x, y = a(), b()
                if isinstance(x, list) or isinstance(y, list): raise NichtUnterstuetzt("Matrixrechnung")
                if op == "+": return z(x) + z(y)
                if op == "-": return z(x) - z(y)
                if op == "*": return z(x) * z(y)
                if op == "/": return teile(x, y)
                if op == "^": return potenz(x, y)
                if op == "&": return text(x) + text(y)
                if op == "=": return gleich(x, y)
                if op == "<>": return not gleich(x, y)
                x, y = ("" if x is None and isinstance(y, str) else x or 0), ("" if y is None and isinstance(x, str) else y or 0)
                if isinstance(x, str) != isinstance(y, str): return isinstance(y, str) if "<" in op else isinstance(x, str)
                return {"<": x < y, ">": x > y, "<=": x <= y, ">=": x >= y}[op]
            return f

        def einzeln():
            t = nimm()
            if t.type == "OPERATOR-PREFIX":
                w = einzeln()  # Excel: -2^2 = 4
                return (lambda: -z(w())) if t.value == "-" else w
            if t.type == "OPERAND":
                if t.subtype == "NUMBER": v = float(t.value); w = lambda: v
                elif t.subtype == "TEXT": s = t.value[1:-1].replace('""', '"'); w = lambda: s
                elif t.subtype == "LOGICAL": b = t.value.upper() == "TRUE"; w = lambda: b
                elif t.subtype == "ERROR": raise ExcelFehler(t.value)
                else: ref = t.value; w = lambda: self.bereich(ref, blatt)
            elif t.type == "PAREN": w = ausdruck(); nimm()
            elif t.type == "FUNC":
                name = t.value[:-1].upper().replace("_XLFN.", ""); args = []
                while schau().subtype != "CLOSE":
                    if schau().type == "SEP": nimm(); args += [lambda: None] if schau().type == "SEP" or schau().subtype == "CLOSE" else []; continue
                    args.append(ausdruck())
                nimm(); w = aufruf(name, args)
            else: raise NichtUnterstuetzt("Formelteil " + t.value)
            while schau() and schau().type == "OPERATOR-POSTFIX":
                nimm(); innen = w; w = lambda: z(innen()) / 100
            return w

        def aufruf(name, args):
            if name == "IF": return lambda: args[1]() if wahr(args[0]()) else (args[2]() if len(args) > 2 else False)
            if name in ("IFERROR", "IFNA"):
                def f():
                    try: return args[0]()
                    except ExcelFehler as e:
                        if name == "IFNA" and str(e) != "#N/A": raise
                        return args[1]()
                return f
            if name not in FUNKTIONEN: raise NichtUnterstuetzt("Funktion " + name)
            def g():
                try: return FUNKTIONEN[name](*[a() for a in args])
                except TypeError: raise NichtUnterstuetzt("Argumente von " + name)
                except ZeroDivisionError: raise ExcelFehler("#DIV/0!")
                except (ValueError, OverflowError, statistics.StatisticsError): raise ExcelFehler("#NUM!")
            return g

        w = ausdruck()
        if schau(): raise NichtUnterstuetzt("Formelteil " + schau().value)
        return w()
