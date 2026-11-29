"""Prove senza rete: esegui con  python tests/test_autodeals.py"""
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from autodeals import engine, settings

ITEM = {"asin": "B0TEST0001", "images": {"primary": {"large": {"url": "https://x/y.jpg"}}},
        "itemInfo": {"title": {"displayValue": "Omino Bianco Detersivo Lavatrice, 2000 ml x 3 | Smacchia in profondità"}},
        "offersV2": {"listings": [
            {"isBuyBoxWinner": True, "merchantInfo": {"name": "Amazon"},
             "price": {"money": {"amount": 10.99}, "savingBasis": {"money": {"amount": 29.99},
                                                                 "savingBasisType": "WAS_PRICE"},
                       "savings": {"percentage": 63}}},
            {"isBuyBoxWinner": False, "type": "SUBSCRIBE_AND_SAVE", "merchantInfo": {"name": "Amazon"},
             "price": {"money": {"amount": 9.0}, "savingBasis": {"money": {"amount": 29.99}},
                       "savings": {"percentage": 70}}}]}}


def mk(asin, pct, cat, seller="Amazon", basis="WAS_PRICE", price=20.0, title=None):
    return engine.Deal(asin, title or "marca" + "".join("abcdefghij"[int(c)] if c.isdigit() else c for c in asin), price, price * 100 / (100 - pct), pct, basis, seller, "u", cat, "l")


d = engine.parse_item(ITEM, "casa")
assert d and d.discount == 63 and d.price == 10.99 and d.basis == "WAS_PRICE", d
assert d.price_txt == "10,99€" and d.old_price_txt == "29,99€" and d.title.startswith("Omino Bianco")
assert d.link == "https://www.amazon.it/dp/B0TEST0001?tag=drscount06-21"
bad = dict(ITEM, offersV2={"listings": [{"isBuyBoxWinner": True, "price": {"money": {"amount": 5}}}]})
assert engine.parse_item(bad, "casa") is None   # nessuno sconto -> scartato

cfg = settings.load({"settings": {"casa_di_fila": 0}})
assert cfg["sconto_min"] == 40
assert not engine.passes(mk("a", 30, "casa"), cfg)            # sotto il 40%
assert not engine.passes(mk("a", 95, "casa"), cfg)            # sopra il massimo
assert not engine.passes(mk("a", 50, "casa", seller="Pincopallino"), cfg)
assert engine.passes(mk("a", 50, "casa"), cfg)
cfg["base_sconto"] = "was"
assert not engine.passes(mk("a", 50, "casa", basis="LIST_PRICE"), cfg)

# quote per categoria e tetto giornaliero
cfg = settings.load({"settings": {"casa_di_fila": 0, "categorie": {"elettrodomestici": {"max_giorno": 1}}, "max_al_giorno": 3}})
cands = [mk("e1", 60, "elettrodomestici"), mk("e2", 55, "elettrodomestici"), mk("c1", 50, "casa"),
         mk("c2", 45, "casa"), mk("c3", 41, "casa")]
got = engine.pick(cands, cfg, {}, limit=10)
assert [x.asin for x in got] == ["c1", "c2", "c3"], [x.asin for x in got]   # casa pesa di più; tetto 3

# già pubblicati oggi + doppioni recenti
day = dt.datetime.now(dt.timezone(dt.timedelta(hours=1))).strftime("%Y-%m-%d")
st = {"deals_daily": {day: {"elettrodomestici": 1}}, "deals_seen": {"c1": dt.datetime.now(dt.timezone.utc).isoformat()}}
got = engine.pick(cands, cfg, st, limit=10)
assert [x.asin for x in got] == ["c2", "c3"], [x.asin for x in got]       # e* esaurito, c1 già visto
# categoria spenta
cfg["categorie"]["casa"]["attiva"] = False
assert engine.pick(cands, cfg, {}, limit=10)[0].category == "elettrodomestici"
# controllo categoria sul titolo
def it(title, price=300.0):
    x = dict(ITEM); x["itemInfo"] = {"title": {"displayValue": title}}
    x["offersV2"] = {"listings": [{"isBuyBoxWinner": True, "merchantInfo": {"name": "Amazon"},
        "price": {"money": {"amount": price}, "savingBasis": {"money": {"amount": price * 2}, "savingBasisType": "LIST_PRICE"},
                  "savings": {"percentage": 50}}}]}
    return x
E = "elettrodomestici"
assert engine.parse_item(it("Bosch Lavatrice 9 kg 1400 giri"), E)
assert engine.parse_item(it("Samsung Smart TV 55 pollici 4K"), E)
assert engine.parse_item(it("Candy Frigorifero Combinato 300 L"), E)
assert not engine.parse_item(it("Supporto TV da parete per 32-65 pollici"), E)       # accessorio
assert not engine.parse_item(it("Tubo di scarico per lavatrice 3 m"), E)               # ricambio
assert not engine.parse_item(it("Mobile TV moderno con cassetti"), E)
assert not engine.parse_item(it("Lavatrice giocattolo", 20.0), E)                      # sotto il prezzo minimo
assert not engine.parse_item(it("Zaino per il laptop impermeabile"), "casa")           # non è casa
assert engine.parse_item(it("Set di pentole antiaderenti 8 pezzi", 40.0), "casa")
# varianti dello stesso prodotto (ASIN diversi, stesso titolo): ne esce una sola
v1, v2 = mk("v1", 60, "casa", title="Pannolini Pampers"), mk("v2", 55, "casa", title="Pannolini Pampers")
cfg2 = settings.load({"settings": {"casa_di_fila": 0}})
assert [x.asin for x in engine.pick([v1, v2, mk("v3", 50, "casa", title="Altro")], cfg2, {}, limit=5)] == ["v1", "v3"]
st2 = {"deals_titles": {engine.title_key(v1): dt.datetime.now(dt.timezone.utc).isoformat()}}
assert engine.pick([v2], cfg2, st2, limit=5) == []
# rotazione fra categorie in proporzione alle quote (casa 4, cura 2, elettronica 1)
cfg3 = settings.load({"settings": {"casa_di_fila": 0, "max_al_giorno": 50, "categorie": {c: {"attiva": False} for c in
                                    settings.DEFAULTS["categorie"]}}})
for c, n in (("casa", 4), ("cura_persona", 2), ("elettronica", 1)):
    cfg3["categorie"][c] = {"attiva": True, "max_giorno": n}
pool = [mk(f"{c}{i}", 70 - i, c) for c, n in (("casa", 6), ("cura_persona", 4), ("elettronica", 3)) for i in range(n)]
seq = [x.category for x in engine.pick(pool, cfg3, {}, limit=20)]
assert seq.count("casa") == 4 and seq.count("cura_persona") == 2 and seq.count("elettronica") == 1, seq
assert seq[:3] != ["casa"] * 3 and seq[0] == "casa" and "cura_persona" in seq[:3], seq   # alternate, non a blocchi
print("sequenza:", seq)
# casa: prima necessità e formato scorta davanti agli altri, anche con sconto più basso
cfgc = settings.load({"settings": {"casa_di_fila": 0, "categorie": {"casa": {"max_giorno": 3}}}})
a = mk("x1", 70, "casa", title="Set di pentole antiaderenti 8 pezzi")
b = mk("x2", 45, "casa", title="Finish Quantum Pastiglie Lavastoviglie, 120 Lavaggi")
c = mk("x3", 50, "casa", title="Carta igienica Foxy 18 rotoli")
assert [x.asin for x in engine.pick([a, b, c], cfgc, {}, limit=3)] == ["x3", "x2", "x1"]
assert engine.priority(b) == 2 and engine.priority(a) == 0
# deodoranti: persona -> cura_persona, ambienti -> casa
assert engine.parse_item(it("Nivea Deodorante Roll-on 48h Black & White", 3.0), "cura_persona")
assert not engine.parse_item(it("Air Wick Deodorante per ambienti spray 3 pezzi", 6.0), "cura_persona")
assert engine.parse_item(it("Air Wick Deodorante per ambienti spray 3 pezzi", 6.0), "casa")
# quasi identici: stessa marca+linea, titoli un po' diversi
k = lambda t: engine.title_key(mk("z", 50, "casa", title=t))
assert engine.same_product(k("Finish Ultimate Infinity Shine Pastiglie Lavastoviglie 60"), k("Finish Ultimate Plus Infinity Shine 90 Tabs"))
assert not engine.same_product(k("Borotalco Deodorante Spray Intensivo"), k("Borotalco Kit 3 Bagnodoccia Tripla Azione"))
assert not engine.same_product(k("Scottonelle Carta Igienica 18 Rotoli"), k("Lenor Profumatore Bucato Lavatrice"))
f1 = mk("f1", 60, "casa", title="Finish Ultimate Infinity Shine Pastiglie 60")
f2 = mk("f2", 58, "casa", title="Finish Ultimate Plus Infinity Shine 90")
o1 = mk("o1", 50, "casa", title="Lenor Ammorbidente 100 lavaggi")
assert [x.asin for x in engine.pick([f1, f2, o1], cfgc, {}, limit=3)] == ["o1", "f1"]
# non due offerte di fila della stessa marca, nemmeno fra un controllo e l'altro
m1, m2 = mk("m1", 60, "casa", title="Dixan Detersivo Lavatrice 100"), mk("m2", 59, "casa", title="Dixan Ammorbidente 80")
assert engine.pick([m1, m2], cfgc, {"deals_last_brand": "dixan"}, limit=2) == []
# elettrodomestici: solo super offerte (60%+), 1 al giorno
cfge = settings.load({"settings": {"casa_di_fila": 0}})
assert cfge["categorie"]["elettrodomestici"]["max_giorno"] == 1 and settings.min_discount(cfge, "elettrodomestici") == 60
assert settings.min_discount(cfge, "casa") == 40
lav50, lav65, lav70 = (mk("w1", 50, "elettrodomestici", price=300), mk("w2", 65, "elettrodomestici", price=300),
                       mk("w3", 70, "elettrodomestici", price=400, title="Samsung Frigorifero Combinato"))
assert [x.asin for x in engine.pick([lav50, lav65, lav70], cfge, {}, limit=3)] == ["w3"]   # il 50% non passa, ne esce 1 solo
# schema: 2 di Casa di fila, poi 1 di altro, e si ripete
cfgp = settings.load({"settings": {"max_al_giorno": 50}})
assert cfgp["casa_di_fila"] == 2
pp = [mk(f"{c}{i}", 70 - i, c) for c, n in (("casa", 8), ("cura_persona", 4), ("abbigliamento", 3), ("elettronica", 3)) for i in range(n)]
seq2 = [x.category for x in engine.pick(pp, cfgp, {}, limit=9)]
assert [c == "casa" for c in seq2] == [True, True, False] * 3, seq2
# Casa e Alimentari si dividono i posti "di fila" a metà
assert cfgp["categorie"]["casa"]["max_giorno"] == cfgp["categorie"]["alimentari"]["max_giorno"] == 6
food = ["Barilla Spaghetti", "De Cecco Olio Extra Vergine", "Rio Mare Tonno", "Mutti Passata", "Scotti Riso", "Valfrutta Ceci"]
fp = [mk(f"al{i}", 60 - i, "alimentari", title=t) for i, t in enumerate(food)]
seqf = [x.category for x in engine.pick(pp + fp, cfgp, {}, limit=12)]
assert [c in ("casa", "alimentari") for c in seqf] == [True, True, False] * 4, seqf
assert seqf.count("casa") == 4 and seqf.count("alimentari") == 4, seqf
assert engine.parse_item(it("Barilla Pasta Spaghetti n.5, 5 kg", 8.0), "alimentari")
assert engine.parse_item(it("Rio Mare Tonno all'Olio di Oliva 12 x 80 g", 9.0), "alimentari")
assert not engine.parse_item(it("Pasta Dentifricia Sbiancante 6 pezzi", 9.0), "alimentari")
assert not engine.parse_item(it("Macchina per la pasta in acciaio", 40.0), "alimentari")
assert not engine.parse_item(it("Crocchette per gatti al tonno 3 kg", 12.0), "alimentari")
# passaggio dalle impostazioni salvate: la quota di Casa si divide una volta sola
from autodeals import runner
old = {"settings": {"_v": 4, "categorie": {"casa": {"attiva": True, "max_giorno": 12}}}}
runner._migrate(old); runner._migrate(old)
assert old["settings"]["categorie"]["casa"]["max_giorno"] == old["settings"]["categorie"]["alimentari"]["max_giorno"] == 6
assert settings.min_discount(settings.load(old), "alimentari") == 20 and settings.min_discount(settings.load(old), "casa") == 40
# alimentari: sconti buoni davanti, a parità di fascia i pacchi; il 20% solo se non c'è altro
cfga = settings.load({"settings": {"casa_di_fila": 0}})
g1 = mk("g1", 22, "alimentari", title="Rio Mare Tonno 12 x 80 g")
g2 = mk("g2", 35, "alimentari", title="Mutti Passata 700 g")
g3 = mk("g3", 32, "alimentari", title="De Cecco Pasta 5 kg")
g4 = mk("g4", 18, "alimentari", title="Scotti Riso confezione da 6")
assert [x.asin for x in engine.pick([g1, g2, g3, g4], cfga, {}, limit=4)] == ["g3", "g2", "g1"]
for t in ("Olio extra vergine 5 L", "Pomodori pelati 6 x 400 g", "Tonno multipack", "Fagioli 12 lattine"):
    assert engine.priority(mk("p", 30, "alimentari", title=t)) == 2, t
for t in ("Olio di semi 1,5 L", "Pasta di semola 500 g", "Sugo al basilico 400 g"):
    assert engine.priority(mk("p", 30, "alimentari", title=t)) == 0, t
# Casa senza offerte: il giro non si perde, esce un'altra categoria e lo schema riprende
seq3 = [x.category for x in engine.pick([x for x in pp if x.category != "casa"], cfgp, {}, limit=3)]
assert len(seq3) == 3 and "casa" not in seq3
print("schema:", seq2)
# mai due prodotti dello stesso tipo nello stesso giorno, anche di marche e categorie diverse
a1 = mk("s1", 60, "casa", title="Famivac FV Aspirapolvere senza fili 45 kPa")
a2 = mk("s2", 55, "casa", title="Philips Aspirapolvere senza sacco PowerPro Compact")
a3 = mk("s3", 70, "elettronica", title="Lefant Robot Aspirapolvere Lavapavimenti")
a4 = mk("s4", 65, "casa", title="Dyson Scopa Elettrica senza fili")
alt = mk("s5", 45, "casa", title="Bialetti Padella antiaderente")
assert {engine.product_type(engine.title_key(x)) for x in (a1, a2, a3, a4)} == {"aspirapolvere"}
got = engine.pick([a1, a2, a3, a4, alt], cfgc, {}, limit=5)
assert sum(x.asin != "s5" for x in got) == 1 and alt in got, [x.asin for x in got]
now = dt.datetime.now(dt.timezone.utc)
oggi = {"deals_titles": {engine.title_key(a1): now.isoformat()}}
assert engine.pick([a2, a3, a4], cfgc, dict(oggi), limit=3) == []
assert engine.pick([a2, a3, a4], cfgc, dict(oggi), limit=1, strict_brand=False) == []    # nemmeno in ultima spiaggia
ieri = {"deals_titles": {engine.title_key(a1): (now - dt.timedelta(days=1, hours=1)).isoformat()}}
assert len(engine.pick([a2], cfgc, ieri, limit=1)) == 1                                   # il giorno dopo sì
tipo = lambda t: engine.product_type(k(t))
assert tipo("Dixan Detersivo Lavatrice 100") == "detersivo"
assert tipo("Svelto Detersivo Piatti Limone") == "detersivo piatti"
assert tipo("Rio Mare Tonno all'Olio di Oliva") == "tonno"
assert tipo("Air Wick Deodorante per ambienti") == "profumatore"
assert tipo("Borotalco Deodorante Spray") == "deodorante"
assert tipo("Davidoff Cool Water Eau de Parfum Uomo") == tipo("Hugo Boss Eau de Toilette") == "profumo"
assert tipo("Oggetto sconosciuto") == ""
print("tutto ok")
