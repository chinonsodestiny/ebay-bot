# Produkte, die der Bot ueberwacht.
# median = typischer Verkaufspreis der letzten 30 Tage (eBay Terapeak, nur Einzelstuecke, nur Verkaeufer aus Deutschland, Stand 03.12.2026)
# Der Bot meldet nur, wenn Preis plus Versand hoechstens median / 2 ist.
# Zustand: 1000 = Neu mit Etikett, 1500 = Neu ohne Etikett, 3000 = Gebraucht
# cats = Regex, der im eBay Kategorie Pfad des Angebots vorkommen MUSS (klein geschrieben).
#   Herren Kleidung: MEN, Unisex oder Damen: CLOTHES, iPods: "mp3|ipod", Kameras: "digitalkamera".
#   must = Regex fuer den Titel, immer mit Marke UND Modell. Kinder Kategorien und Kindergroessen fliegen immer raus.
#   So fliegen Aufkleber, Kartons, Kabel und anderes Zubehoer raus, auch wenn der Titel passt.
# Einmal im Monat die median Werte aktualisieren.

NOISE = r"kinder|kids|baby|boys|girls|junge|jungs|mädchen|defekt|bastler|ersatzteil|teile|attrappe|fake|replica|imitat"

CLOTHES = r"kleidung"          # Unisex oder Damen
MEN = r"kleidung.*\|herren"     # nur Herren Kategorien

PRODUCTS = [
dict(name="Ralph Lauren Hemd Herren", q="ralph lauren hemd herren", median=46, n=20, cats=MEN,
conditions=[1000, 1500], must=r"(ralph|lauren).*hemd|hemd.*(ralph|lauren)", exclude=r"damen|bluse|kleid"),
dict(name="Lacoste Polo Herren", q="lacoste polo herren", median=40, n=11, cats=MEN,
conditions=[1000, 1500], must=r"lacoste.*polo|polo.*lacoste", exclude=r"damen|kleid|tasche|schuh|sneaker|socken|cap|mütze|parfum|eau|pullover|jacke"),
dict(name="Levi's 501 Herren", q="levis 501 jeans", median=41, n=16, cats=MEN,
conditions=[1000, 1500], must=r"levi.*501|501.*levi", exclude=r"damen|women|shorts|kurz|gürtel"),
dict(name="iPod nano 3. Generation", q="ipod nano 3. generation", median=40, n=39, cats=r"mp3|ipod",
conditions=[3000], must=r"(3\.?\s*gen|3g\b|third|3rd)", exclude=r"akku|display|hülle|case|kabel|ladekabel|dock|schutz|gehäuse|ohne funktion"),
dict(name="iPod nano 7. Generation", q="ipod nano 7. generation", median=81, n=47, cats=r"mp3|ipod",
conditions=[3000], must=r"(7\.?\s*gen|7g\b|seventh|7th)", exclude=r"akku|display|touchscreen|hülle|case|kabel|ladekabel|dock|schutz|gehäuse|ohne funktion"),
dict(name="Canon IXUS 115 HS", q="canon ixus 115 hs", median=126, n=23, cats=r"digitalkamera",
conditions=[3000], must=r"ixus\s*115", exclude=r"akku|ladegerät|tasche|hülle|case|anleitung|handbuch|gurt|strap|box|verpackung|objektiv|display"),
dict(name="Canon IXUS 105", q="canon ixus 105", median=111, n=28, cats=r"digitalkamera",
conditions=[3000], must=r"ixus\s*105\b", exclude=r"akku|ladegerät|tasche|hülle|case|anleitung|handbuch|gurt|strap|box|verpackung|objektiv|display"),
dict(name="Canon IXUS 185", q="canon ixus 185", median=131, n=37, cats=r"digitalkamera",
conditions=[3000], must=r"ixus\s*185", exclude=r"akku|ladegerät|tasche|hülle|case|anleitung|handbuch|gurt|strap|box|verpackung|objektiv|display"),
dict(name="Canon IXUS 95 IS", q="canon ixus 95 is", median=90, n=16, cats=r"digitalkamera",
conditions=[3000], must=r"ixus\s*95\b", exclude=r"akku|ladegerät|tasche|hülle|case|anleitung|handbuch|gurt|strap|box|verpackung|objektiv|display"),
dict(name="Canon IXUS 155", q="canon ixus 155", median=90, n=10, cats=r"digitalkamera",
conditions=[3000], must=r"ixus\s*155", exclude=r"akku|ladegerät|tasche|hülle|case|anleitung|handbuch|gurt|strap|box|verpackung|objektiv|display"),
dict(name="The North Face Nuptse Jacke", q="north face nuptse jacke", median=96, n=85, cats=MEN,
conditions=[1000, 1500, 3000], must=r"nuptse", exclude=r"weste|vest|damen|women|handschuh|mütze|beanie|schuh|bootie|hose"),
dict(name="UGG Ultra Mini Chestnut", q="ugg ultra mini chestnut", median=96, n=13, cats=CLOTHES,
conditions=[1000, 1500, 3000], must=r"ugg.*ultra\s*mini|ultra\s*mini.*ugg", exclude=r"platform|plateau|lowmel|tasman"),
dict(name="Ralph Lauren Polo Bear Pullover", q="ralph lauren polo bear pullover", median=102, n=43, cats=MEN,
conditions=[1000, 1500, 3000], must=r"(bear|bär).*(pullover|strick|knit|sweater)|(pullover|strick|knit|sweater).*(bear|bär)", exclude=r"damen|women|mütze|cap|tasse|figur|deko|t-shirt|tshirt|hoodie|kapuze|sweat|fleece|druck|grafik|print"),
dict(name="Arc'teryx Jacke", q="arcteryx jacke", median=116, n=11, cats=MEN,
conditions=[1000, 1500, 3000], must=r"arc.?teryx.*(jacke|jacket|shell|hoodie)|(jacke|jacket|shell|hoodie).*arc.?teryx", exclude=r"damen|women|mütze|beanie|rucksack|cap|weste|vest"),
dict(name="Birkenstock Boston Taupe", q="birkenstock boston taupe", median=86, n=52, cats=CLOTHES,
conditions=[1000, 1500, 3000], must=r"birkenstock.*boston|boston.*birkenstock", exclude=r"arizona|zermatt|clog\s*pflege|einlage"),
dict(name="Dr. Martens 1460 Boots", q="dr martens 1460", median=82, n=108, cats=CLOTHES,
conditions=[1000, 1500, 3000], must=r"(martens|doc).*1460|1460.*(martens|doc)", exclude=r"1461|2976|jadon|sinclair|chelsea|sandal|socken|schnürsenkel|pflege|creme|spray|einlage|nur\s*karton"),
dict(name="Stone Island Pullover", q="stone island pullover", median=70, n=70, cats=MEN,
conditions=[1000, 1500, 3000], must=r"stone\s*island", exclude=r"damen|women|mütze|beanie|cap|patch|badge|aufnäher|button|jacke|weste|hose|shorts|t-shirt|tshirt|socken"),
dict(name="Adidas Samba OG", q="adidas samba og", median=60, n=63, cats=CLOTHES,
conditions=[1000, 1500, 3000], must=r"samba", exclude=r"socken|tasche|shirt|jacke|hose|trikot|pullover|hoodie|rose|platform|plateau|xlg"),
]
