"""Trova le offerte: cerca per categoria, trasforma i risultati, applica filtri e quote."""
import datetime as dt
from dataclasses import dataclass

from scraper import clean_title

import re

from . import settings
from .categories import CATEGORIES, SPESA, TIPI
from .client import PARTNER_TAG, CreatorsClient


@dataclass
class Deal:
    asin: str
    title: str
    price: float
    old_price: float
    discount: int
    basis: str            # "WAS_PRICE" (prezzo precedente) o "LIST_PRICE" (prezzo consigliato)
    seller: str
    photo_url: str
    category: str
    link: str
    full_title: str = ""
    reviews: int = 0
    rating: float = 0.0
    historic_low: bool = False

    @property
    def price_txt(self) -> str:
        return _eur(self.price)

    @property
    def old_price_txt(self) -> str:
        return _eur(self.old_price)


def _eur(x: float) -> str:
    return f"{x:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".") + "€"


def clean_link(asin: str) -> str:
    """Link breve e pulito: mostra chiaramente che va su Amazon e mantiene il tag."""
    return f"https://www.amazon.it/dp/{asin}?tag={PARTNER_TAG}"


def parse_item(item: dict, category: str) -> Deal | None:
    """Trasforma un prodotto grezzo dell'API in un Deal, o None se non ha un'offerta con sconto."""
    try:
        listings = (item.get("offersV2") or {}).get("listings") or []
        # la offerta "principale": quella che vince il carrello, senza Iscriviti e Risparmia
        main = [l for l in listings if l.get("isBuyBoxWinner") and not l.get("type")] \
            or [l for l in listings if not l.get("type")]
        if not main:
            return None
        pr = main[0]["price"]
        price = float(pr["money"]["amount"])
        basis = pr["savingBasis"]
        old = float(basis["money"]["amount"])
        pct = int((pr.get("savings") or {}).get("percentage") or round((1 - price / old) * 100))
        photo = item["images"]["primary"]["large"]["url"]
        raw_title = item["itemInfo"]["title"]["displayValue"]
        title = clean_title(raw_title)
        asin = item["asin"]
    except (KeyError, TypeError, ValueError, ZeroDivisionError):
        return None
    if old <= price or not title or not photo:
        return None
    cr = item.get("customerReviews") or {}
    deal = Deal(full_title=clean_title(raw_title, max_len=110), reviews=int(((cr.get("count") or {}).get("value") if isinstance(cr.get("count"), dict) else cr.get("count")) or 0),
                rating=float(((cr.get("starRating") or {}).get("value") if isinstance(cr.get("starRating"), dict) else cr.get("starRating")) or 0),
                asin=asin, title=title, price=price, old_price=old, discount=pct,
                basis=basis.get("savingBasisType", ""), seller=(main[0].get("merchantInfo") or {}).get("name", ""),
                photo_url=photo, category=category, link=clean_link(asin))
    return deal if fits_category(deal) else None


def _has(title: str, words: list[str]) -> bool:
    t = title.lower()
    return any(re.search(r"(?<![\wàèéìòù])" + re.escape(w) + r"(?![\wàèéìòù])", t) for w in words)


def fits_category(d: Deal) -> bool:
    """Controllo del titolo: il prodotto deve essere davvero di quella categoria (non un accessorio,
    non un prodotto capitato lì per via dell'indice di Amazon)."""
    rules = CATEGORIES.get(d.category) or {}
    full = d.full_title or d.title      # il titolo lungo: quello corto può aver perso parole importanti
    if rules.get("must") and not _has(full, rules["must"]):
        return False
    if rules.get("not") and _has(full, rules["not"]):
        return False
    return d.price >= rules.get("prezzo_min", 0)


def passes(d: Deal, cfg: dict) -> bool:
    """Filtri generali (le quote giornaliere si applicano dopo)."""
    if not (settings.min_discount(cfg, d.category) <= d.discount <= cfg["sconto_max"]):
        return False
    if not (cfg["prezzo_min"] <= d.price <= cfg["prezzo_max"]):
        return False
    if cfg["solo_amazon"] and d.seller.lower() != "amazon":
        return False
    if cfg["base_sconto"] == "was" and d.basis != "WAS_PRICE":
        return False
    return True


ITALIA = dt.timezone(dt.timedelta(hours=1))


def today_counts(state: dict) -> dict:
    """Quante offerte per categoria sono già uscite oggi (fuso orario italiano)."""
    day = dt.datetime.now(ITALIA).strftime("%Y-%m-%d")
    return (state.get("deals_daily") or {}).get(day, {})


def not_recent(d: Deal, state: dict, days: int) -> bool:
    seen = (state.get("deals_seen") or {}).get(d.asin)
    if not seen:
        return True
    return dt.datetime.fromisoformat(seen) < dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days)


_STOP = {"di", "da", "del", "della", "per", "con", "e", "il", "la", "lo", "i", "le", "in", "a", "un", "una", "x",
         "pezzi", "pz", "confezione", "pack", "set", "kit", "ml", "g", "kg", "l", "cl", "xl", "xxl", "taglia", "nuovo"}


def _tokens(title: str) -> list[str]:
    return [w for w in re.findall(r"[a-z]+", title.lower()) if w not in _STOP and len(w) > 1]


def title_key(d: Deal) -> str:
    """Titolo normalizzato (solo parole significative): serve a riconoscere lo stesso prodotto."""
    return " ".join(_tokens(d.full_title or d.title))


def same_product(a: str, b: str) -> bool:
    """Due titoli (già normalizzati con title_key) sono lo stesso prodotto o la stessa linea?
    Sì se iniziano con le stesse due parole (marca + linea), o se condividono la maggior parte delle parole."""
    ta, tb = a.split(), b.split()
    if not ta or not tb:
        return False
    if ta[:2] == tb[:2] and len(ta) > 1 and len(tb) > 1:
        return True
    sa, sb = set(ta), set(tb)
    return len(sa & sb) / min(len(sa), len(sb)) >= 0.6 and len(sa & sb) >= 3


def brand(d: Deal) -> str:
    t = _tokens(d.full_title or d.title)
    return t[0] if t else ""


def title_recent(d: Deal, state: dict, days: int) -> bool:
    k = title_key(d)
    limit = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days)
    return any(dt.datetime.fromisoformat(ts) >= limit and same_product(k, old)
               for old, ts in (state.get("deals_titles") or {}).items())


_BULK = re.compile(r"(\d+)\s*(?:x\s*)?(pastiglie|tabs|rotoli|lavaggi|capsule|pezzi|pz|fogli|sacchetti)|pacco|scorta|maxi|"
                  r"confezione da|\d+\s*x\s*\d+", re.I)


def priority(d: Deal) -> int:
    """2 = pacco scorta (di prima necessità per la casa, o alimentare), 1 = prima necessità, 0 = tutto il resto."""
    rules = CATEGORIES.get(d.category) or {}
    title = d.full_title or d.title
    if rules.get("scorta"):
        return 2 if re.search(rules["scorta"], title, re.I) else 0
    words = rules.get("essenziali_parole")
    if not words or not _has(title, words):
        return 0
    return 2 if _BULK.search(title) else 1


def rank(d: Deal) -> tuple:
    """Ordine dentro una categoria: prima gli sconti "buoni" (dove la categoria ha una soglia), poi i pacchi
    scorta / la prima necessità, poi lo sconto più alto."""
    good = d.discount >= (CATEGORIES.get(d.category) or {}).get("sconto_buono", 0)
    return (not good, -priority(d), -d.discount)


def product_type(key: str) -> str:
    """Tipo di prodotto (vedi TIPI) di un titolo normalizzato con title_key; "" se non è fra quelli noti.
    Vale la parola che compare per prima; a parità di posizione l'espressione più lunga."""
    padded = f" {key} "
    hits = [(padded.find(f" {w} "), -len(w), t) for t, words in TIPI.items() for w in words if f" {w} " in padded]
    return min(hits)[2] if hits else ""


def today_types(state: dict) -> set[str]:
    """Tipi di prodotto già usciti oggi (fuso orario italiano)."""
    today = dt.datetime.now(ITALIA).date()
    return {t for key, ts in (state.get("deals_titles") or {}).items()
            if dt.datetime.fromisoformat(ts).astimezone(ITALIA).date() == today and (t := product_type(key))}


def pick(candidates: list[Deal], cfg: dict, state: dict, limit: int = 1, strict_brand: bool = True) -> list[Deal]:
    """Sceglie a rotazione fra le categorie, in proporzione alle quote (smooth weighted round-robin):
    con casa 6, cura persona 4, elettronica 3 esce per esempio casa, cura, casa, elettronica, casa, cura...
    Dentro ogni categoria prima lo sconto più alto. Rispetta filtri, doppioni, quote e tetto giornaliero.
    Mai due offerte dello stesso tipo di prodotto (due aspirapolvere, due shampoo...) nello stesso giorno.
    La rotazione continua da un controllo all'altro (state["deals_wrr"])."""
    counts = today_counts(state)
    total = sum(counts.values())
    queues: dict[str, list[Deal]] = {}
    for d in sorted(candidates, key=rank):
        cat = cfg["categorie"].get(d.category) or {}
        if not cat.get("attiva", False) or not passes(d, cfg) or not not_recent(d, state, cfg["ripubblica_dopo_giorni"]):
            continue
        if title_recent(d, state, cfg["ripubblica_dopo_giorni"]):
            continue
        queues.setdefault(d.category, []).append(d)
    cur = state.setdefault("deals_wrr", {})
    n = cfg.get("casa_di_fila", 0)          # schema: n offerte di spesa (Casa/Alimentari) di fila, poi 1 di altro
    pos = state.get("deals_pos", 0)
    out: list[Deal] = []
    used = today_types(state)
    while len(out) < limit and total + len(out) < cfg["max_al_giorno"]:
        avail = {}
        for c, q in queues.items():
            quota = cfg["categorie"][c].get("max_giorno", 0)
            if q and counts.get(c, 0) + sum(1 for o in out if o.category == c) < quota:
                avail[c] = quota
        if not avail:
            break
        want_casa = n > 0 and pos % (n + 1) < n
        spesa = {c: w for c, w in avail.items() if c in SPESA}      # si alternano in proporzione alle quote
        others = {c: w for c, w in avail.items() if c not in SPESA}
        if n > 0 and want_casa and spesa:
            sel = spesa
        elif n > 0 and not want_casa and others:
            sel = others
        else:                                # la categoria voluta non ha niente: si prende un'altra, il giro non si perde
            sel = avail
        for c, w in sel.items():
            cur[c] = cur.get(c, 0) + w
        best = max(sel, key=lambda c: cur[c])
        cur[best] -= sum(sel.values())
        q = queues[best]
        while q:
            d = q.pop(0)
            if any(o.asin == d.asin or same_product(title_key(o), title_key(d)) for o in out):
                continue
            prev = brand(out[-1]) if out else state.get("deals_last_brand")
            if strict_brand and brand(d) and brand(d) == prev:
                continue          # mai due offerte di fila della stessa marca
            kind = product_type(title_key(d))
            if kind and kind in used:
                continue          # quel tipo di prodotto oggi è già uscito
            used.add(kind)
            out.append(d)
            if n > 0 and (best in SPESA) == want_casa:
                pos += 1
            break
    state["deals_pos"] = pos % (n + 1) if n > 0 else 0
    return out


def scan(client: CreatorsClient, cfg: dict, state: dict, per_category: int = 2) -> list[Deal]:
    """Cerca nelle categorie attive. Per ogni categoria usa a rotazione alcune parole chiave
    (l'indice di rotazione sta nello stato, così ogni giro guarda prodotti diversi)."""
    rot = state.setdefault("deals_rotation", {})
    found: list[Deal] = []
    for cid, cat in CATEGORIES.items():
        if not cfg["categorie"].get(cid, {}).get("attiva"):
            continue
        kws = cat["keywords"]
        start = rot.get(cid, 0)
        plan = [kws[(start + i) % len(kws)] for i in range(per_category)]
        ess = cat.get("essenziali")
        if ess:   # le cose di prima necessità si cercano a ogni giro (2 a rotazione) oltre alle altre parole
            e0 = rot.get(cid + ":ess", 0)
            plan += [ess[(e0 + i) % len(ess)] for i in range(2)]
            rot[cid + ":ess"] = (e0 + 2) % len(ess)
        for entry in plan:
            kw, _, idx = entry.partition("|")   # "parola|Indice" per cambiare indice
            try:
                items = client.search(kw, idx or cat["index"], min_saving=settings.min_discount(cfg, cid))
            except RuntimeError as e:
                print(f"[bot-offerte] {cid}/{kw}: {e}")
                continue
            for it in items:
                d = parse_item(it, cid)
                if d:
                    found.append(d)
        rot[cid] = (start + per_category) % len(kws)
    return found
