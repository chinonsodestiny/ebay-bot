# Produkte, die der Bot ueberwacht.
# median = typischer Verkaufspreis der letzten 30 Tage (eBay Terapeak, nur Einzelstuecke, nur Verkaeufer aus Deutschland, Stand 07.12.2026)
# Der Bot meldet nur, wenn Preis plus Versand hoechstens median / 2 ist.
# Zustand: 1000 = Neu mit Etikett, 1500 = Neu ohne Etikett, 3000 = Gebraucht
# cats = Regex, der im eBay Kategorie Pfad des Angebots vorkommen MUSS (klein geschrieben).
#   Herren Kleidung: MEN, Unisex oder Damen: CLOTHES, iPods: "mp3|ipod", Kameras: "digitalkamera".
#   must = Regex fuer den Titel, immer mit Marke UND Modell. Kinder Kategorien und Kindergroessen fliegen immer raus.
#   So fliegen Aufkleber, Kartons, Kabel und anderes Zubehoer raus, auch wenn der Titel passt.
# Einmal im Monat die median Werte aktualisieren. Letzte Ergaenzung: 07.12.2026 (Barbour, Levi's Jeansjacke, iPhone 16 Pro Max).

NOISE = r"kinder|kids|baby|boys|girls|junge|jungs|mädchen|defekt|bastler|ersatzteil|teile|attrappe|fake|replica|imitat"

CLOTHES = r"kleidung"          # Unisex oder Damen
MEN = r"kleidung.*\|herren"     # nur Herren Kategorien

# iPhones: eigene Regeln. Gemeldet wird nur, wenn ca. 60 € Gewinn drin sind (max_total = Median minus 80 €).
# Viel zu billige Sofortkauf Angebote (unter min_total) sind fast immer Betrug, gesperrte Geraete oder Attrappen.
PHONE = r"handys & smartphones|smartphones"
PHONE_EXCLUDE = (r"defekt|icloud\W{0,3}(gesperrt|lock|sperre)|gesperrt|simlock|netlock|ohne face|face ?id\W{0,3}(defekt|geht nicht|kaputt|fehlt)|display|akku defekt|teile|platine|"
                 r"rückseite|backcover|attrappe|dummy|ersatz|bastler|wasserschaden|riss|tausch|suche|ankauf|kaufe|mini|plus")
PHONE_BAD = (r"icloud\W{0,3}(gesperrt|sperre|aktiv|verknüpft|lock)|nicht (von |aus )?(der )?icloud abgemeldet|aktivierungssperre (ist )?(aktiv|vorhanden|drin|an)|(handy|gerät|iphone) ist gesperrt|sim.?lock|net.?lock|blacklist|gestohlen|verloren gemeldet|"
             r"nicht original|kein original(teil|display)?|unbekanntes teil|drittanbieter|"
             r"face ?id (geht|funktioniert) nicht|ohne face ?id|face ?id (defekt|kaputt)|true ?tone (fehlt|geht nicht)|"
             r"(akku|batterie)\w*[^.\d]{0,25}([1-7]\d)\s*%|riss|sprung im|gesprungen|displayschaden|kratzer im display|"
             r"mdm|firmenhandy gesperrt|ratenkauf|finanziert")
PHONE_WARN = "Vor dem Kauf: Akkuzustand (mind. 85 %), iCloud abgemeldet, Display original (Einstellungen > Allgemein > Info) per Foto zeigen lassen. Nur PayPal Waren und Dienstleistungen oder Abholung."


def phone(name, model, neg, storage, median, n):
    m = rf"iphone\s*{model}\b{neg}"
    return dict(name=name, q=f"iphone {model.replace(chr(92) + 's*', ' ')} {storage}gb".replace("  ", " "),
                median=median, n=n, cats=PHONE, conditions=[3000],
                must=rf"({m}.*{storage})|({storage}.*{m})", exclude=PHONE_EXCLUDE,
                max_total=median - 80, min_total=round(median * 0.45), bad_desc=PHONE_BAD, warn=PHONE_WARN)


PRODUCTS = [
    dict(name="Ralph Lauren Hemd Herren", q="ralph lauren hemd herren", median=41, n=24, cats=MEN,
         conditions=[1000, 1500], must=r"(ralph|lauren).*hemd|hemd.*(ralph|lauren)", exclude=r"damen|bluse|kleid|chaps"),
    dict(name="Lacoste Polo Herren", q="lacoste polo herren", median=35, n=16, cats=MEN,
         conditions=[1000, 1500], must=r"lacoste.*polo|polo.*lacoste", exclude=r"damen|kleid|tasche|schuh|sneaker|socken|cap|mütze|parfum|eau|pullover|jacke"),
    dict(name="Levi's 501 Herren", q="levis 501 jeans", median=41, n=24, cats=MEN,
         conditions=[1000, 1500], must=r"levi.*501|501.*levi", exclude=r"damen|women|shorts|kurz|gürtel"),
    dict(name="iPod nano 3. Generation", q="ipod nano 3. generation", median=40, n=44, cats=r"mp3|ipod",
         conditions=[3000], must=r"(3\.?\s*gen|3g\b|third|3rd)", exclude=r"akku|display|hülle|case|kabel|ladekabel|dock|schutz|gehäuse|ohne funktion"),
    dict(name="iPod nano 7. Generation", q="ipod nano 7. generation", median=85, n=47, cats=r"mp3|ipod",
         conditions=[3000], must=r"(7\.?\s*gen|7g\b|seventh|7th)", exclude=r"akku|display|touchscreen|hülle|case|kabel|ladekabel|dock|schutz|gehäuse|ohne funktion"),
    dict(name="Canon IXUS 115 HS", q="canon ixus 115 hs", median=112, n=21, cats=r"digitalkamera",
         conditions=[3000], must=r"ixus\s*115", exclude=r"akku|ladegerät|tasche|hülle|case|anleitung|handbuch|gurt|strap|box|verpackung|objektiv|display"),
    dict(name="Canon IXUS 105", q="canon ixus 105", median=95, n=18, cats=r"digitalkamera",
         conditions=[3000], must=r"ixus\s*105\b", exclude=r"akku|ladegerät|tasche|hülle|case|anleitung|handbuch|gurt|strap|box|verpackung|objektiv|display"),
    dict(name="Canon IXUS 185", q="canon ixus 185", median=130, n=35, cats=r"digitalkamera",
         conditions=[3000], must=r"ixus\s*185", exclude=r"akku|ladegerät|tasche|hülle|case|anleitung|handbuch|gurt|strap|box|verpackung|objektiv|display"),
    dict(name="Canon IXUS 95 IS", q="canon ixus 95 is", median=90, n=13, cats=r"digitalkamera",
         conditions=[3000], must=r"ixus\s*95\b", exclude=r"akku|ladegerät|tasche|hülle|case|anleitung|handbuch|gurt|strap|box|verpackung|objektiv|display"),
    dict(name="Canon IXUS 155", q="canon ixus 155", median=99, n=11, cats=r"digitalkamera",
         conditions=[3000], must=r"ixus\s*155", exclude=r"akku|ladegerät|tasche|hülle|case|anleitung|handbuch|gurt|strap|box|verpackung|objektiv|display"),
    dict(name="The North Face Nuptse Jacke", q="north face nuptse jacke", median=101, n=81, cats=MEN,
         conditions=[1000, 1500, 3000], must=r"nuptse", exclude=r"weste|vest|damen|women|handschuh|mütze|beanie|schuh|bootie|hose"),
    dict(name="UGG Ultra Mini Chestnut", q="ugg ultra mini chestnut", median=96, n=15, cats=CLOTHES,
         conditions=[1000, 1500, 3000], must=r"ugg.*ultra\s*mini|ultra\s*mini.*ugg", exclude=r"platform|plateau|lowmel|tasman"),
    dict(name="Ralph Lauren Polo Bear Pullover", q="ralph lauren polo bear pullover", median=162, n=26, cats=MEN,
         conditions=[1000, 1500, 3000], must=r"(bear|bär).*(pullover|strick|knit|sweater)|(pullover|strick|knit|sweater).*(bear|bär)", exclude=r"damen|women|mütze|cap|tasse|figur|deko|t-shirt|tshirt|hoodie|kapuze|sweat|fleece|druck|grafik|print"),
    dict(name="Arc'teryx Jacke", q="arcteryx jacke", median=118, n=10, cats=MEN,
         conditions=[1000, 1500, 3000], must=r"arc.?teryx.*(jacke|jacket|shell|hoodie)|(jacke|jacket|shell|hoodie).*arc.?teryx", exclude=r"damen|women|mütze|beanie|rucksack|cap|weste|vest"),
    dict(name="Birkenstock Boston Taupe", q="birkenstock boston taupe", median=83, n=53, cats=CLOTHES,
         conditions=[1000, 1500, 3000], must=r"birkenstock.*boston|boston.*birkenstock", exclude=r"arizona|zermatt|clog\s*pflege|einlage"),
    dict(name="Dr. Martens 1460 Boots", q="dr martens 1460", median=71, n=276, cats=CLOTHES,
         conditions=[1000, 1500, 3000], must=r"(martens|doc).*1460|1460.*(martens|doc)", exclude=r"1461|2976|jadon|sinclair|chelsea|sandal|socken|schnürsenkel|pflege|creme|spray|einlage|nur\s*karton"),
    dict(name="Stone Island Pullover", q="stone island pullover", median=59, n=166, cats=MEN,
         conditions=[1000, 1500, 3000], must=r"stone\s*island", exclude=r"damen|women|mütze|beanie|cap|patch|badge|aufnäher|button|jacke|weste|hose|shorts|t-shirt|tshirt|socken"),
    dict(name="Adidas Samba OG", q="adidas samba og", median=60, n=69, cats=CLOTHES,
         conditions=[1000, 1500, 3000], must=r"samba", exclude=r"socken|tasche|shirt|jacke|hose|trikot|pullover|hoodie|rose|platform|plateau|xlg"),
    # Kleine Markenteile (Median 30 Tage, alle Zustaende, nur Einzelverkaeufe aus Deutschland, Stand 07.12.2026)
    dict(name="Lacoste Pullover Herren", q="lacoste pullover herren", median=29, n=329, cats=MEN,
         conditions=[1000, 1500, 3000], must=r"lacoste.*(pullover|strick|sweater|sweatshirt)|(pullover|strick|sweater|sweatshirt).*lacoste", exclude=r"damen|women|jacke|weste|kleid|m.{1,3}tze|beanie|schal|cap|set|paket|konvolut"),
    dict(name="Lacoste Jacke Herren", q="lacoste jacke herren", median=42, n=96, cats=MEN,
         conditions=[1000, 1500, 3000], must=r"lacoste.*jacke|jacke.*lacoste", exclude=r"damen|women|weste|hose|set|paket|anzug"),
    dict(name="Ralph Lauren Strickpullover Herren", q="ralph lauren pullover herren", median=28, n=179, cats=MEN,
         conditions=[1000, 1500, 3000], must=r"(ralph|lauren).*(pullover|strick|sweater)|(pullover|strick|sweater).*(ralph|lauren)", exclude=r"damen|women|bear|bär|cable|zopf|half|quarter|1/4|zip|troyer|hoodie|kapuze|jacke|m.{1,3}tze|beanie|schal|chaps|set|paket"),
    dict(name="Ralph Lauren Half Zip Herren", q="ralph lauren half zip herren", median=40, n=51, cats=MEN,
         conditions=[1000, 1500, 3000], must=r"(ralph|lauren).*(half|quarter|1/4|troyer|zip)|(half|quarter|1/4|troyer|zip).*(ralph|lauren)", exclude=r"damen|women|jacke|hoodie|kapuze|bear|bär|chaps|set|paket"),
    dict(name="Ralph Lauren Cable Knit Herren", q="ralph lauren cable knit herren", median=61, n=9, cats=MEN,
         conditions=[1000, 1500, 3000], must=r"(ralph|lauren).*(cable|zopf)|(cable|zopf).*(ralph|lauren)", exclude=r"damen|women|bear|bär|chaps|set|paket|m.{1,3}tze|schal"),
    # Winter Markenteile (Median 30 Tage, alle Zustaende, nur Einzelverkaeufe aus Deutschland, Stand 07.12.2026)
    dict(name="Ralph Lauren Steppjacke Herren", q="ralph lauren steppjacke herren", median=71, n=58, cats=MEN,
         conditions=[1000, 1500, 3000], must=r"(ralph|lauren).*(stepp|daunen|puffer)|(stepp|daunen|puffer).*(ralph|lauren)", exclude=r"damen|women|weste|gilet|vest|chaps|u\.?s\.? polo|set|paket"),
    dict(name="Ralph Lauren Steppweste Herren", q="ralph lauren weste herren", median=60, n=42, cats=MEN,
         conditions=[1000, 1500, 3000], must=r"(ralph|lauren).*(weste|gilet|vest)|(weste|gilet|vest).*(ralph|lauren)", exclude=r"damen|women|strick|wolle|pullunder|anzug|chaps|u\.?s\.? polo|set|paket"),
    dict(name="Tommy Hilfiger Daunenjacke Herren", q="tommy hilfiger daunenjacke herren", median=51, n=105, cats=MEN,
         conditions=[1000, 1500, 3000], must=r"tommy.*(daunen|stepp|puffer)|(daunen|stepp|puffer).*tommy", exclude=r"damen|women|weste|gilet|vest|set|paket"),
    dict(name="Hugo Boss Daunenjacke Herren", q="hugo boss daunenjacke herren", median=76, n=23, cats=MEN,
         conditions=[1000, 1500, 3000], must=r"boss.*(daunen|stepp|puffer|winterjacke)|(daunen|stepp|puffer|winterjacke).*boss", exclude=r"damen|women|weste|gilet|vest|leder|sakko|anzug|set|paket"),
    dict(name="Barbour Jacke Herren", q="barbour jacke herren", median=82, n=260, cats=MEN,
         conditions=[1000, 1500, 3000], must=r"barbour.*(jacke|jacket|wachs|stepp|bedale|beaufort|liddesdale|quilt)|(jacke|jacket|wachs|stepp|bedale|beaufort|liddesdale|quilt).*barbour", exclude=r"damen|women|weste|gilet|vest|futter|liner|linnen|kunstfell|einheitsgr|dressing|dose|pin|anstecker|m.{1,3}tze|schal|set|paket|konvolut"),
    dict(name="Levi's Jeansjacke Herren", q="levis jeansjacke herren", median=46, n=24, cats=MEN,
         conditions=[1000, 1500, 3000], must=r"levi.*(jeansjacke|trucker|jeans\s*jacke|denim\s*jacke)|(jeansjacke|trucker|jeans\s*jacke|denim\s*jacke).*levi", exclude=r"damen|women|weste|hose|firetrap|wrangler|mustang|tommy|snipes|set|paket|konvolut"),
    # iPhones, Median 30 Tage, gebraucht, nur Einzelverkaeufe von Verkaeufern aus Deutschland, Stand 07.12.2026
    phone("iPhone 13 Pro 128GB", r"13\s*pro", r"(?!\s*max)", 128, 261, 64),
    phone("iPhone 14 128GB", "14", r"(?!\s*(pro|plus))", 128, 268, 102),
    phone("iPhone 14 Pro 128GB", r"14\s*pro", r"(?!\s*max)", 128, 337, 92),
    phone("iPhone 14 Pro Max 128GB", r"14\s*pro\s*max", "", 128, 370, 38),
    phone("iPhone 15 128GB", "15", r"(?!\s*(pro|plus))", 128, 389, 80),
    phone("iPhone 15 Pro 128GB", r"15\s*pro", r"(?!\s*max)", 128, 434, 130),
    phone("iPhone 15 Pro Max 256GB", r"15\s*pro\s*max", "", 256, 514, 143),
    phone("iPhone 16 128GB", "16", r"(?!\s*(pro|plus|e))", 128, 499, 76),
    phone("iPhone 16 Pro 128GB", r"16\s*pro", r"(?!\s*max)", 128, 577, 135),
    phone("iPhone 16 Pro Max 256GB", r"16\s*pro\s*max", "", 256, 683, 196),
]
