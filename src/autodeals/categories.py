"""Categorie di ricerca. Ogni categoria ha un indice Amazon (SearchIndex del marketplace italiano)
e un elenco di parole chiave a rotazione: l'API cerca per parola chiave, non "tutte le offerte"."""

# parole che indicano un accessorio/ricambio e non il prodotto vero
ACCESSORI = ["supporto", "staffa", "mensola", "mobile tv", "porta tv", "carrello", "telecomando", "cavo", "antenna",
             "decoder", "stick", "copertura", "filtro", "tubo", "guarnizione", "ricambio", "ricambi", "kit",
             "adattatore", "cestello", "piedini", "pellicola", "protezione", "pulitore", "detersivo", "anticalcare",
             "manopola", "staffe", "rack", "ripiano", "base", "spugna", "tappetino", "custodia", "cover",
             "pastiglie", "sacchetti", "lampada", "pulizia", "scatola", "contenitore", "stand", "cuscino"]

CATEGORIES = {
    "elettrodomestici": {
        "label": "Grandi elettrodomestici", "index": "Appliances",
        "keywords": ["lavatrice", "frigorifero", "lavastoviglie", "forno", "asciugatrice", "congelatore",
                     "piano cottura", "condizionatore", "cappa", "lavasciuga", "smart tv|Electronics",
                     "televisore 4k|Electronics", "tv oled|Electronics", "tv led|Electronics"],
        # il titolo deve nominare uno di questi (parole intere) e non essere un accessorio
        "must": ["lavatrice", "lavatrici", "lavasciuga", "asciugatrice", "asciugatrici", "frigorifero", "frigo",
                 "congelatore", "lavastoviglie", "lavastoviglie", "forno", "piano cottura", "cappa",
                 "condizionatore", "climatizzatore", "tv", "televisore", "smart tv", "oled", "qled",
                 "cucina a gas", "frigocongelatore", "combinato", "side by side"],
        "not": ACCESSORI,
        "prezzo_min": 90,
    },
    "abbigliamento": {
        "label": "Abbigliamento", "index": "Apparel",
        "keywords": ["scarpe", "giacca", "jeans", "felpa", "maglione", "sneakers", "pantaloni", "piumino",
                     "t-shirt", "zaino"],
    },
    "casa": {
        "label": "Casa e cucina", "index": "All",
        "keywords": ["detersivo", "pentole", "aspirapolvere", "lenzuola", "piumone", "organizer",
                     "bottiglia termica", "friggitrice ad aria", "frullatore", "ferro da stiro", "materasso"],
        # prodotti di prima necessità, comprati da tutti e a scorta: cercati a ogni giro e messi davanti agli altri
        "essenziali": ["pastiglie lavastoviglie", "ammorbidente", "carta igienica", "detersivo lavatrice",
                       "detersivo piatti", "carta cucina", "detersivo capsule", "sgrassatore", "sacchetti spazzatura",
                       "candeggina", "brillantante", "fazzoletti", "deodorante per ambienti", "profumatore per ambienti"],
        "essenziali_parole": ["pastiglie", "tabs", "ammorbidente", "carta igienica", "detersivo", "detersivi",
                              "carta cucina", "scottex", "rotoli", "capsule", "brillantante", "candeggina",
                              "sgrassatore", "fazzoletti", "sacchetti", "ambiente", "ambienti", "profumatore", "profumatori",
                              "spray casa", "diffusore"],
        # "Casa" cerca su tutto Amazon: servono parole del titolo che confermino il prodotto
        "must": ["detersivo", "pentola", "pentole", "padella", "aspirapolvere", "lenzuola", "lenzuolo", "piumone",
                 "organizer", "termica", "friggitrice", "frullatore", "ferro da stiro", "materasso", "set", "caffè", "pastiglie", "tabs", "ammorbidente", "carta", "rotoli", "capsule", "brillantante",
                 "candeggina", "sgrassatore", "fazzoletti", "sacchetti", "ambiente", "ambienti", "profumatore",
                 "profumatori", "spray casa", "diffusore",
                 "bollitore", "tostapane", "scopa", "robot", "asciugamani", "coperta", "tappeto", "cuscino"],
        "not": ["tv", "smartphone", "cuffie"],
    },
    "alimentari": {
        "label": "Alimentari", "index": "GroceryAndGourmetFood",
        # solo dispensa: prodotti a lunga conservazione
        "keywords": ["pasta di semola", "olio extravergine di oliva", "tonno", "passata di pomodoro", "riso",
                     "legumi", "sugo pronto", "pesto", "farina", "pelati", "olio di semi", "sgombro"],
        # pacchi scorta: cercati a ogni giro (2 a rotazione) oltre alle altre parole
        "essenziali": ["pasta confezione scorta", "tonno multipack", "olio extravergine 5 litri",
                       "passata di pomodoro confezione", "pasta 5 kg", "legumi confezione scorta"],
        # titoli che indicano un pacco quantità: passano davanti ai pezzi singoli
        "scorta": r"\d+\s*x\s*\d+|\bx\s*\d+\b|\b\d+\s*x\b|confezione|multipack|pacco|scorta|maxi|"
                  r"\b\d+\s*(?:pezzi|pz|lattine|vasetti|barattoli|bottiglie|confezioni|pacchi)\b|"
                  r"(?<![\d,.])(?:[2-9]|\d{2})\s*(?:kg|l|lt|litri)\b",
        # sconto "interessante": sotto questa soglia si pubblica solo se non c'è di meglio
        "sconto_buono": 30,
        "must": ["pasta", "spaghetti", "penne", "fusilli", "rigatoni", "riso", "olio extravergine", "olio extra vergine",
                 "olio di oliva", "olio d'oliva", "olio evo", "olio di semi", "tonno", "sgombro", "passata", "pelati",
                 "pomodoro", "pomodori", "pomodorini", "sugo", "sughi", "pesto", "legumi", "ceci", "fagioli",
                 "lenticchie", "piselli", "farina", "sardine"],
        # "pasta" e "olio" indicano anche cose che non si mangiano
        "not": ["dentifricia", "lavamani", "abrasiva", "termica", "modellare", "macchina", "pentola", "cuocipasta",
                "cuociriso", "contenitore", "barattolo", "dispenser", "oliera", "cane", "cani", "gatto", "gatti",
                "viso", "corpo", "capelli", "massaggio", "motore", "integratore", "perle", "compresse", "capsule",
                "softgel"],
    },
    "cura_persona": {
        "label": "Bellezza e cura persona", "index": "Beauty",
        "keywords": ["shampoo", "crema viso", "profumo", "rasoio", "spazzolino elettrico", "deodorante",
                     "siero viso", "bagnoschiuma", "asciugacapelli"],
        # il deodorante per la casa/auto va nella categoria Casa, non qui
        "not": ["ambiente", "ambienti", "profumatore", "profumatori", "spray casa", "diffusore", "auto", "stanza",
                "armadio", "scarpe", "tessuti", "bucato"],
    },
    "elettronica": {
        "label": "Elettronica", "index": "Electronics",
        "keywords": ["cuffie", "caricatore", "smartwatch", "tablet", "robot aspirapolvere", "telecamera",
                     "altoparlante", "power bank", "soundbar"],
        "not": ["custodia", "cover", "pellicola", "vetro temperato", "televisore", "tv oled", "smart tv"],
    },
    "informatica": {
        "label": "Informatica", "index": "Computers",
        "keywords": ["ssd", "monitor", "mouse", "tastiera", "router", "stampante", "hard disk"],
    },
    "infanzia": {
        "label": "Prima infanzia", "index": "Baby",
        "keywords": ["pannolini", "passeggino", "seggiolino", "biberon", "salviette", "lettino"],
    },
}

# La "spesa": queste categorie si dividono i posti dello schema "di fila" (vedi engine.pick)
SPESA = ("casa", "alimentari")

# Tipi di prodotto: al massimo UNA offerta per tipo al giorno, di qualsiasi marca e categoria.
# Le parole sono confrontate col titolo normalizzato (engine.title_key: minuscole, senza numeri, "di", "per"...).
# Se un titolo ne contiene più di una vale la prima che compare ("Detersivo Lavatrice" è un detersivo).
TIPI = {
    "aspirapolvere": ["aspirapolvere", "aspirapolveri", "robot aspirapolvere", "robot lavapavimenti", "roomba",
                      "scopa elettrica", "scopa ricaricabile", "scopa senza fili", "aspirabriciole"],
    # casa
    "detersivo piatti": ["detersivo piatti"],
    "detersivo": ["detersivo", "detersivi", "capsule lavatrice", "pods"],
    "pastiglie lavastoviglie": ["pastiglie", "tabs"],
    "ammorbidente": ["ammorbidente"], "profumatore": ["profumatore", "profumatori", "deodorante ambienti"],
    "carta igienica": ["carta igienica"], "carta cucina": ["carta cucina", "scottex", "asciugatutto"],
    "sacchetti": ["sacchetti"], "sgrassatore": ["sgrassatore"], "candeggina": ["candeggina"],
    "brillantante": ["brillantante"], "fazzoletti": ["fazzoletti"],
    "pentole": ["pentola", "pentole", "padella", "padelle"], "lenzuola": ["lenzuola", "lenzuolo"],
    "piumone": ["piumone"], "materasso": ["materasso"], "bottiglia termica": ["bottiglia termica", "borraccia"],
    "friggitrice": ["friggitrice"], "organizer": ["organizer"], "frullatore": ["frullatore"], "ferro da stiro": ["ferro stiro"],
    # elettrodomestici ed elettronica
    "lavatrice": ["lavatrice", "lavasciuga"], "asciugatrice": ["asciugatrice"], "lavastoviglie": ["lavastoviglie"],
    "frigorifero": ["frigorifero", "frigo", "frigocongelatore"], "congelatore": ["congelatore"], "forno": ["forno"],
    "condizionatore": ["condizionatore", "climatizzatore"], "tv": ["tv", "televisore"],
    "cuffie": ["cuffie", "auricolari"], "caricatore": ["caricatore", "caricabatterie"], "smartwatch": ["smartwatch"],
    "tablet": ["tablet"], "telecamera": ["telecamera"], "altoparlante": ["altoparlante", "speaker"],
    "power bank": ["power bank", "powerbank"], "soundbar": ["soundbar"], "ssd": ["ssd"], "monitor": ["monitor"],
    "mouse": ["mouse"], "tastiera": ["tastiera"], "router": ["router"], "stampante": ["stampante"],
    "hard disk": ["hard disk"],
    # cura persona
    "shampoo": ["shampoo"], "bagnoschiuma": ["bagnoschiuma", "bagnodoccia"],
    "deodorante": ["deodorante", "deodoranti", "deo"], "profumo": ["profumo", "parfum", "eau de toilette"],
    "crema": ["crema"], "siero": ["siero"], "rasoio": ["rasoio"], "spazzolino": ["spazzolino"],
    "asciugacapelli": ["asciugacapelli", "phon"],
    # alimentari
    "pasta": ["pasta", "spaghetti", "penne", "fusilli", "rigatoni"], "riso": ["riso"],
    "olio": ["olio extravergine", "olio extra vergine", "olio oliva", "olio evo", "olio semi"],
    "tonno": ["tonno"], "sgombro": ["sgombro"], "sardine": ["sardine"],
    "pomodoro": ["passata", "pelati", "pomodoro", "pomodori", "pomodorini"], "sugo": ["sugo", "sughi", "pesto"],
    "legumi": ["legumi", "ceci", "fagioli", "lenticchie", "piselli"], "farina": ["farina"],
    # abbigliamento e infanzia
    "scarpe": ["scarpe", "sneakers", "sneaker"], "giacca": ["giacca", "giubbotto", "piumino"], "jeans": ["jeans"],
    "felpa": ["felpa"], "maglione": ["maglione"], "pantaloni": ["pantaloni"], "maglietta": ["maglietta", "shirt"],
    "zaino": ["zaino"], "pannolini": ["pannolini"], "passeggino": ["passeggino"], "seggiolino": ["seggiolino"],
    "biberon": ["biberon"], "salviette": ["salviette"], "lettino": ["lettino"],
}

# Quote giornaliere di partenza (modificabili da Telegram)
DEFAULT_QUOTAS = {"elettrodomestici": 2, "abbigliamento": 3, "casa": 6, "alimentari": 6, "cura_persona": 4,
                  "elettronica": 3, "informatica": 2, "infanzia": 2}
