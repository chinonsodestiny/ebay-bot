# Produkte, die der Bot ueberwacht.
# median = typischer Verkaufspreis der letzten 30 Tage (eBay Terapeak, nur Einzelstuecke, Stand 29.11.2026)
# Der Bot meldet nur, wenn Preis plus Versand hoechstens median / 2 ist.
# Zustand: 1000 = Neu mit Etikett, 1500 = Neu ohne Etikett, 3000 = Gebraucht
# Einmal im Monat die median Werte aktualisieren.

NOISE = r"kinder|kids|baby|boys|girls|junge|mädchen|defekt|bastler|ersatzteil|teile|attrappe|fake|replica|imitat"

PRODUCTS = [
    dict(name="Ralph Lauren Poloshirt Herren", q="ralph lauren polo shirt herren", median=38, n=14,
         conditions=[1000, 1500], must=r"polo", exclude=r"damen|socken|cap|mütze|kleid|t-shirt|tshirt|pyjama|jeans|gürtel|pullover|hoodie|jacke|bear|parfum|eau|hemd|weste|langarm"),
    dict(name="Ralph Lauren Hemd Herren", q="ralph lauren hemd herren", median=30, n=40,
         conditions=[1000, 1500], must=r"hemd", exclude=r"damen|bluse|kleid"),
    dict(name="Lacoste Polo Herren", q="lacoste polo herren", median=36, n=29,
         conditions=[1000, 1500], must=r"polo", exclude=r"damen|kleid|tasche|schuh|sneaker|socken|cap|mütze|parfum|eau|pullover|jacke"),
    dict(name="Levi's 501 Herren", q="levis 501", median=42, n=27,
         conditions=[1000, 1500], must=r"501", exclude=r"damen|women|shorts|kurz|gürtel"),
    dict(name="iPod nano 3. Generation", q="ipod nano 3. generation", median=41, n=31,
         conditions=[3000], must=r"(3\.?\s*gen|3g\b|third|3rd)", exclude=r"akku|display|hülle|case|kabel|ladekabel|dock|schutz|gehäuse|ohne funktion"),
    dict(name="iPod nano 7. Generation", q="ipod nano 7. generation", median=72, n=37,
         conditions=[3000], must=r"(7\.?\s*gen|7g\b|seventh|7th)", exclude=r"akku|display|touchscreen|hülle|case|kabel|ladekabel|dock|schutz|gehäuse|ohne funktion"),
    dict(name="Canon IXUS 115 HS", q="canon ixus 115 hs", median=129, n=19,
         conditions=[3000], must=r"ixus\s*115", exclude=r"akku|ladegerät|tasche|hülle|case|anleitung|handbuch|gurt|strap|box|verpackung|objektiv|display"),
    dict(name="Canon IXUS 105", q="canon ixus 105", median=101, n=29,
         conditions=[3000], must=r"ixus\s*105\b", exclude=r"akku|ladegerät|tasche|hülle|case|anleitung|handbuch|gurt|strap|box|verpackung|objektiv|display"),
    dict(name="Canon IXUS 185", q="canon ixus 185", median=101, n=32,
         conditions=[3000], must=r"ixus\s*185", exclude=r"akku|ladegerät|tasche|hülle|case|anleitung|handbuch|gurt|strap|box|verpackung|objektiv|display"),
    dict(name="Canon IXUS 95 IS", q="canon ixus 95 is", median=79, n=18,
         conditions=[3000], must=r"ixus\s*95\b", exclude=r"akku|ladegerät|tasche|hülle|case|anleitung|handbuch|gurt|strap|box|verpackung|objektiv|display"),
    dict(name="Canon IXUS 155", q="canon ixus 155", median=71, n=12,
         conditions=[3000], must=r"ixus\s*155", exclude=r"akku|ladegerät|tasche|hülle|case|anleitung|handbuch|gurt|strap|box|verpackung|objektiv|display"),
    dict(name="The North Face Nuptse Jacke", q="north face nuptse", median=87, n=44,
         conditions=[1000, 1500, 3000], must=r"nuptse", exclude=r"weste|vest|damen|women|handschuh|mütze|beanie|schuh|bootie|hose"),
    dict(name="UGG Ultra Mini Chestnut", q="ugg ultra mini chestnut", median=91, n=15,
         conditions=[1000, 1500, 3000], must=r"ultra\s*mini", exclude=r"platform|plateau|lowmel|tasman"),
    dict(name="Ralph Lauren Polo Bear Pullover", q="ralph lauren polo bear pullover", median=81, n=46,
         conditions=[1000, 1500, 3000], must=r"bear|bär", exclude=r"damen|women|mütze|cap|tasse|figur|deko|t-shirt|tshirt"),
    dict(name="Arc'teryx Jacke", q="arcteryx jacke", median=87, n=12,
         conditions=[1000, 1500, 3000], must=r"jacke|jacket|shell|hoodie", exclude=r"damen|women|mütze|beanie|rucksack|cap|weste|vest"),
    dict(name="Birkenstock Boston Taupe", q="birkenstock boston taupe", median=82, n=53,
         conditions=[1000, 1500, 3000], must=r"boston", exclude=r"arizona|zermatt|clog\s*pflege|einlage"),
]
