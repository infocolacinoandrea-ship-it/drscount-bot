"""Prova a secco dell'autodeals: cerca offerte vere e le mostra, senza pubblicare niente."""
import sys

from autodeals import engine, settings
from autodeals.categories import CATEGORIES
from autodeals.client import CreatorsClient


def main() -> int:
    cfg = settings.load({})
    state: dict = {}
    client = CreatorsClient()
    found = engine.scan(client, cfg, state, per_category=2)
    print(f"\nTrovati {len(found)} prodotti con sconto, di cui {sum(engine.passes(d, cfg) for d in found)} "
          f"passano i filtri (sconto {cfg['sconto_min']}-{cfg['sconto_max']}%, solo Amazon={cfg['solo_amazon']})\n")
    for cid, cat in CATEGORIES.items():
        mine = [d for d in found if d.category == cid]
        ok = [d for d in mine if engine.passes(d, cfg)]
        print(f"== {cat['label']}: {len(mine)} con sconto, {len(ok)} validi")
        for d in sorted(ok, key=lambda x: -x.discount)[:3]:
            print(f"   -{d.discount}% {d.price_txt} (era {d.old_price_txt}, {d.basis}) {d.seller} | {d.title}")
    chosen = engine.pick(found, cfg, state, limit=cfg["max_al_giorno"])
    print(f"\nSelezione con quote giornaliere: {len(chosen)} offerte")
    for d in chosen:
        print(f"   [{d.category}] -{d.discount}% {d.price_txt} | {d.title} | {d.link}")
    print("\n== PROVA ALIMENTARI (tutte le parole)")
    kws = CATEGORIES["alimentari"]["keywords"]
    raw = {}
    for kw in kws:
        for it in client.search(kw, "GroceryAndGourmetFood", min_saving=20):
            d = engine.parse_item(it, "alimentari")
            if d:
                raw[d.asin] = d
    from collections import Counter
    print(len(raw), "prodotti con sconto >=20%", Counter((d.basis, d.seller == "Amazon") for d in raw.values()))
    for soglia in (40, 30, 20):
        for base in ("was", "any"):
            for solo in (True, False):
                n = [d for d in raw.values() if d.discount >= soglia and (base == "any" or d.basis == "WAS_PRICE")
                     and (not solo or d.seller.lower() == "amazon") and 5 <= d.price]
                print(f"soglia {soglia} base {base} soloAmazon {solo}: {len(n)}")
    for d in sorted(raw.values(), key=lambda x: -x.discount)[:20]:
        print(f"   -{d.discount}% {d.price_txt} {d.basis} {d.seller} | {d.full_title}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
