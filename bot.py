"""eBay Schnaeppchen Bot: sucht ueber die offizielle eBay Browse API und schickt Treffer per Telegram."""
import base64, html, json, os, re, sys, time
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
import requests
from products import PRODUCTS, NOISE

BERLIN = ZoneInfo("Europe/Berlin")
API = "https://api.ebay.com/buy/browse/v1/item_summary/search"
SEEN_FILE = "seen.json"
AUCTION_HOURS = 3  # Auktionen melden, die in den naechsten 3 Stunden enden
COND_NAMES = {"1000": "Neu mit Etikett", "1500": "Neu ohne Etikett", "1750": "Neu mit Fehlern", "3000": "Gebraucht"}


def ebay_token():
    cid = os.environ["EBAY_CLIENT_ID"].strip().strip('"').strip()
    sec = os.environ["EBAY_CLIENT_SECRET"].strip().strip('"').strip()
    r = requests.post("https://api.ebay.com/identity/v1/oauth2/token",
                      headers={"Authorization": "Basic " + base64.b64encode(f"{cid}:{sec}".encode()).decode(),
                               "Content-Type": "application/x-www-form-urlencoded"},
                      data={"grant_type": "client_credentials", "scope": "https://api.ebay.com/oauth/api_scope"}, timeout=30)
    if r.status_code != 200:
        # Diagnose ohne Geheimnisse: nur Laengen, Format und die Fehlermeldung von eBay
        print(f"eBay Token Fehler {r.status_code}: {r.text[:300]}")
        print(f"Client ID: Laenge {len(cid)}, enthaelt PRD: {'-PRD-' in cid}")
        print(f"Cert ID: Laenge {len(sec)}, beginnt mit PRD: {sec.startswith('PRD-')}, endet auf 9e07: {sec.endswith('9e07')}")
        sys.exit(1)
    return r.json()["access_token"]


def limit(p):
    """Hoechster Gesamtpreis (Preis plus Versand), bei dem der Bot meldet."""
    return p.get("max_total", p["median"] / 2)


def search(token, p, mode, private=True):
    max_total = limit(p)
    f = [f"buyingOptions:{{{'AUCTION' if mode == 'auction' else 'FIXED_PRICE'}}}",
         f"price:[..{max_total:.2f}]", "priceCurrency:EUR", "itemLocationCountry:DE",
         "conditionIds:{" + "|".join(str(c) for c in p["conditions"]) + "}"]
    if private:
        f.append("sellerAccountTypes:{INDIVIDUAL}")
    params = {"q": p["q"], "filter": ",".join(f), "limit": "50",
              "sort": "endingSoonest" if mode == "auction" else "newlyListed"}
    r = requests.get(API, params=params, timeout=30,
                     headers={"Authorization": f"Bearer {token}", "X-EBAY-C-MARKETPLACE-ID": "EBAY_DE",
                              "Accept-Language": "de-DE"})
    if r.status_code == 400 and private:  # falls der Privat Filter in DE nicht geht
        return search(token, p, mode, private=False)
    r.raise_for_status()
    return r.json().get("itemSummaries", [])


BAD = re.compile(r"defekt|ersatzteil|bastler|funktioniert nicht|ohne funktion|nicht getestet|ungetestet|kaputt|gebrochen|wasserschaden|display(bruch| gesprungen)|nur geh(ä|ae)use|akku (ist )?(tot|defekt|kaputt)|als teile|for parts")


# Woerter im Titel, die fast immer bedeuten: nicht das Produkt selbst, sondern Zubehoer oder Verpackung
JUNK_TITLE = re.compile(
    r"aufkleber|sticker|aufnäher|aufnaeher|patch|bügelbild|buegelbild|emblem|logo\s*schild|lederpatch|"
    r"karton|schachtel|verpackung|leerkarton|nur\s*(die\s*|der\s*|das\s*)?(box|ovp|tüte|tuete)|leere?\s*(box|ovp)|\bbox\s*only|"
    r"tüte|tuete|papiertüte|einkaufstüte|staubbeutel|dustbag|kleiderbügel|kleiderbuegel|"
    r"etikett|hang\s*tag|label\b|schild\b|poster|katalog|prospekt|werbung|reklame|aufsteller|"
    r"schlüsselanhänger|schluesselanhaenger|anhänger|pin\b|button\b|knöpfe|knoepfe|ersatzknopf|"
    r"ladekabel|kabel|netzteil|adapter|dockingstation|\bdock\b|hülle|huelle|\bcase\b|cover\b|schutzfolie|displayfolie|panzerglas|"
    r"kopfhörer|kopfhoerer|ohrhörer|earpods|fernbedienung|halterung|armband|clip\b|"
    r"schnürsenkel|schnuersenkel|einlegesohle|sohlen|schuhcreme|pflegeset|imprägnier|"
    r"anleitung|handbuch|manual|gutschein|miniatur|figur|deko\b|"
    r"passend\s*für|passend\s*fuer|geeignet\s*für|kompatibel|compatible|\bfür\s*(apple|ipod|canon|ixus|levis|levi)|\bfor\s*(ipod|apple|canon)"
)

# "mit Ladekabel", "inkl. OVP", "neu mit Etikett" heisst: das Produkt PLUS Zubehoer. Das darf bleiben.
BUNDLE = re.compile(
    r"(mit|inkl\.?|inklusive|samt|plus|\+|&|und|incl\.?|with)\s+(\S+\s+){0,2}?"
    r"(ladekabel|kabel|netzteil|ladegerät|ladegeraet|akku|adapter|hülle|huelle|case|tasche|ovp|box|karton|originalkarton|schachtel|verpackung|"
    r"etikett|etiketten|label|anhänger|patch|badge|kopfhörer|earpods|dustbag|staubbeutel|tüte|tuete|kleiderbügel)"
)


def clean(t):
    return BUNDLE.sub(" ", t.lower())


# Kindersachen: Kategorie Pfad oder Kindergroesse im Titel
KIDS_CAT = re.compile(r"kinder|jungen|mädchen|maedchen|baby")
KIDS_SIZE = re.compile(r"\b(gr\.?|größe|groesse|gr)\s*(50|56|62|68|74|80|86|92|98|104|110|116|122|128|134|140|146|152|158|164)\b|"
                       r"\(\s*\d{1,2}\s*-\s*\d{1,2}\s*\)|\b\d{1,2}\s*(monate|jahre|months|years)\b|\b(1[0-8]|[1-9])\s*m\b|\bjunior\b")

# Kategorie Pfad bei eBay, der nie das echte Produkt ist
BAD_CAT = re.compile(r"zubehör|zubehoer|ersatzteil|aufkleber|sticker|aufnäher|werbung|reklame|verpackung|sammeln|kabel|adapter|ladegerät|akkus|hüllen|schutzfolie|schnürsenkel|einlagen|pflege")

# Saetze in der Beschreibung, die zeigen, dass nur ein Teil verkauft wird
ONLY_PART = re.compile(
    r"nur\s*(der|die|das|den)?\s*(original)?\s*(karton|box|verpackung|schachtel|kabel|ladekabel|aufkleber|sticker|patch|etikett|label|tüte|hülle)|"
    r"leerkarton|leere\s*(box|schachtel|verpackung)|ohne\s*(inhalt|jacke|hose|jeans|ipod|kamera|gerät|geraet|schuhe)|"
    r"(jacke|hose|jeans|ipod|kamera|gerät|schuhe)\s*(ist\s*)?nicht\s*(dabei|enthalten|inklusive)|"
    r"es\s*handelt\s*sich\s*(nur|lediglich|ausschließlich|ausschliesslich)\s*um|"
    r"(lediglich|ausschließlich|ausschliesslich)\s*(der|die|das)?\s*(karton|box|verpackung|kabel|aufkleber)"
)


def details_ok(token, c):
    """Liest Titel, Kategorie, Beschreibung und Zustand des Angebots und wirft alles raus, was nicht das echte Produkt ist."""
    try:
        r = requests.get(f"https://api.ebay.com/buy/browse/v1/item/{c['id']}", timeout=30,
                         headers={"Authorization": f"Bearer {token}", "X-EBAY-C-MARKETPLACE-ID": "EBAY_DE",
                                  "Accept-Language": "de-DE"})
        if not r.ok:
            print(f"Raus, Details nicht lesbar ({r.status_code}): {c['title']}")
            return False
        d = r.json()
        p = c["p"]
        path = (d.get("categoryPath") or "").lower()
        leaf = path.split("|")[-1] if path else ""
        below_root = "|".join(path.split("|")[1:])  # Hauptkategorie ignorieren (z. B. "... & Fotozubehör")
        if BAD_CAT.search(leaf) or BAD_CAT.search(below_root):
            print(f"Raus wegen Kategorie [{path}]: {c['title']}")
            return False
        if KIDS_CAT.search(path):
            print(f"Raus, Kinder Kategorie [{path}]: {c['title']}")
            return False
        if p.get("cats") and not re.search(p["cats"], path):
            print(f"Raus, falsche Kategorie [{path}]: {c['title']}")
            return False
        title = (d.get("title") or c["title"]).lower()
        if JUNK_TITLE.search(clean(title)) or not re.search(p["must"], title) or re.search(p["exclude"], clean(title)):
            print(f"Raus wegen Titel: {c['title']}")
            return False
        desc = " ".join([d.get("conditionDescription", "") or "", re.sub(r"<[^>]+>", " ", d.get("description", "") or ""),
                         d.get("shortDescription", "") or "", d.get("subtitle", "") or ""]).lower()
        hit = BAD.search(desc) or ONLY_PART.search(desc) or (re.search(p["bad_desc"], desc) if p.get("bad_desc") else None)
        if hit:
            print(f"Raus wegen Beschreibung '{hit.group(0)}': {c['title']}")
            return False
        c["cond_text"] = (d.get("conditionDescription") or "").strip()[:150]
        c["cat"] = path.split("|")[-1] if path else "?"
        print(f"OK [{path}]: {c['title']}")
        return True
    except Exception as e:
        print(f"Raus, Detail Fehler {e}: {c['title']}")
        return False


def shipping(it):
    opts = it.get("shippingOptions") or []
    vals = [float(o["shippingCost"]["value"]) for o in opts if o.get("shippingCost")]
    return min(vals) if vals else None


def candidates(p, items, mode, now):
    out = []
    for it in items:
        t = it.get("title", "")
        tl = t.lower()
        if (not re.search(p["must"], tl) or re.search(p["exclude"], clean(tl)) or re.search(NOISE, tl)
                or JUNK_TITLE.search(clean(tl)) or KIDS_SIZE.search(tl)):
            continue
        src = it.get("currentBidPrice") if mode == "auction" and it.get("currentBidPrice") else it.get("price")
        if not src:
            continue
        price = float(src["value"])
        ship = shipping(it)
        total = price + (ship if ship is not None else 5.0)
        if total > limit(p):
            continue
        if mode == "bin" and total < p.get("min_total", p["median"] / 6):  # viel zu billig fuer das echte Produkt: meist Zubehoer oder Fake
            continue
        end = None
        if mode == "auction":
            if not it.get("itemEndDate"):
                continue
            end = datetime.fromisoformat(it["itemEndDate"].replace("Z", "+00:00"))
            if not (now < end <= now + timedelta(hours=AUCTION_HOURS)):
                continue
        out.append(dict(id=it["itemId"], title=t, price=price, ship=ship, total=total, end=end,
                        bids=it.get("bidCount", 0), cond=COND_NAMES.get(str(it.get("conditionId")), it.get("condition", "?")),
                        url=it.get("itemWebUrl", ""), p=p, mode=mode))
    return out


def eur(x):
    return f"{x:.2f} €".replace(".", ",")


def message(c):
    p = c["p"]
    ship = eur(c["ship"]) if c["ship"] is not None else "Versand ?"
    lines = []
    if c["mode"] == "auction":
        max_bid = limit(p) - (c["ship"] if c["ship"] is not None else 5.0)
        lines.append(f"🔨 <b>Auktion</b> | {p['name']}")
        lines.append(f"Aktuell {eur(c['price'])} + {ship} Versand ({c['bids']} Gebote)")
        lines.append(f"Endet um {c['end'].astimezone(BERLIN):%H:%M} Uhr")
        lines.append(f"Dein Höchstgebot: <b>{eur(max(max_bid, 0))}</b>")
    else:
        lines.append(f"🛒 <b>Sofortkauf</b> | {p['name']}")
        lines.append(f"{eur(c['price'])} + {ship} Versand = <b>{eur(c['total'])}</b>")
    lines.append(f"Verkauf realistisch: {p['median']} € (Median, {p['n']} Verkäufe in 30 Tagen)")
    if p.get("max_total"):
        lines.append(f"Gewinn ca. <b>{eur(p['median'] - c['total'] - 7)}</b> (Median minus Einkauf minus 7 € Versand)")
    if p.get("warn"):
        lines.append(f"⚠️ {html.escape(p['warn'])}")
    lines.append(f"Zustand laut Angebot: {c['cond']} | Kategorie: {html.escape(c.get('cat', '?'))}")
    if c.get("cond_text"):
        lines.append(f"Zustandsbeschreibung: {html.escape(c['cond_text'])}")
    lines.append(f"<i>{html.escape(c['title'])}</i>")
    lines.append("Titel, Kategorie und Beschreibung sind automatisch geprüft (keine Aufkleber, Kartons, Kabel, Defekte). Fotos prüfst du selbst.")
    lines.append(c["url"])
    return "\n".join(lines)


def tg_token():
    raw = os.environ.get("TELEGRAM_TOKEN", "")
    m = re.search(r"\d{6,}:[A-Za-z0-9_-]{30,}", raw.replace("\n", "").replace(" ", ""))
    return m.group(0) if m else raw.strip()


def tg_check():
    raw = os.environ.get("TELEGRAM_TOKEN", "")
    tok = tg_token()
    print(f"Token: {len(raw)} Zeichen eingetragen, Format {'ok' if re.fullmatch(r'\d{6,}:[A-Za-z0-9_-]{30,}', tok) else 'FALSCH'}")
    r = requests.get(f"https://api.telegram.org/bot{tok}/getMe", timeout=30)
    print("Telegram getMe:", "ok, Bot @" + r.json()["result"]["username"] if r.ok else r.text)
    cid = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    print(f"Chat ID: {len(cid)} Zeichen, {'nur Ziffern' if cid.lstrip('-').isdigit() else 'enthaelt andere Zeichen'}")


def telegram(text):
    for versuch in range(3):  # bei Verbindungsabbruch bis zu 3 Versuche, Bot stuerzt nicht ab
        try:
            r = requests.post(f"https://api.telegram.org/bot{tg_token()}/sendMessage",
                              data={"chat_id": re.sub(r"[^0-9-]", "", os.environ["TELEGRAM_CHAT_ID"]), "text": text, "parse_mode": "HTML"}, timeout=30)
            if not r.ok:
                print("Telegram Fehler:", r.text)
            return
        except requests.RequestException as e:
            print(f"Telegram Verbindung fehlgeschlagen (Versuch {versuch + 1}): {e}")
            time.sleep(5)


WATCH_FILE = "watch.json"
REMIND_MIN = [60, 30, 10, 5]   # Erinnerungen so viele Minuten vor Auktionsende
LOOKAHEAD = 35                 # nur auf Erinnerungen warten, die in den naechsten 35 Minuten faellig sind


def load(path):
    return json.load(open(path)) if os.path.exists(path) else {}


def live_price(token, item_id):
    r = requests.get(f"https://api.ebay.com/buy/browse/v1/item/{item_id}", timeout=30,
                     headers={"Authorization": f"Bearer {token}", "X-EBAY-C-MARKETPLACE-ID": "EBAY_DE"})
    if not r.ok:
        return None, None
    d = r.json()
    src = d.get("currentBidPrice") or d.get("price") or {}
    return (float(src["value"]) if src.get("value") else None), d.get("bidCount")


def reminders(token, watch):
    """Schickt 60, 30, 10 und 5 Minuten vor Ende eine Erinnerung mit aktuellem Preis."""
    start = datetime.now(timezone.utc)
    while True:
        now = datetime.now(timezone.utc)
        due = []
        for iid, w in list(watch.items()):
            end = datetime.fromisoformat(w["end"])
            if end < now - timedelta(minutes=5):
                del watch[iid]
                continue
            for m in REMIND_MIN:
                t = end - timedelta(minutes=m)
                if m in w["sent"]:
                    continue
                if t < now - timedelta(minutes=3):
                    w["sent"].append(m)  # verpasst, ueberspringen
                elif t <= start + timedelta(minutes=LOOKAHEAD):
                    due.append((t, m, iid))
        if not due:
            return
        t, m, iid = min(due)
        wait = (t - datetime.now(timezone.utc)).total_seconds()
        if wait > 0:
            time.sleep(wait)
        w = watch[iid]
        price, bids = live_price(token, iid)
        ship = w["ship"] if w["ship"] is not None else 5.0
        max_bid = w.get("limit", w["median"] / 2) - ship
        lines = [f"⏰ <b>Noch {m} Minuten</b> | {w['name']}"]
        if price is not None:
            lines.append(f"Aktuell {eur(price)} + {eur(ship)} Versand ({bids} Gebote)")
            if price > max_bid:
                lines.append(f"❌ Schon über deinem Höchstgebot von {eur(max_bid)}. Lass es.")
            else:
                lines.append(f"✅ Dein Höchstgebot: <b>{eur(max_bid)}</b>")
        else:
            lines.append(f"Dein Höchstgebot: <b>{eur(max_bid)}</b>")
        if m == 5:
            lines.append("Tipp: Gib dein Höchstgebot in den letzten 10 bis 20 Sekunden ein. Nicht höher gehen.")
        lines.append(f"Endet um {datetime.fromisoformat(w['end']).astimezone(BERLIN):%H:%M} Uhr")
        lines.append(w["url"])
        telegram("\n".join(lines))
        w["sent"].append(m)
        if price is not None and price > max_bid:
            w["sent"] = list(REMIND_MIN)  # zu teuer, keine weiteren Erinnerungen
        json.dump(watch, open(WATCH_FILE, "w"), indent=0)


def send_vinted_hits():
    """Vinted Treffer kommen als Dateien vinted/hits-*.json vom Vinted Check (Claude auf dem Laptop)
    und werden hier per Telegram verschickt. Danach wird die Datei geloescht."""
    import glob
    for path in sorted(glob.glob("vinted/hits-*.json")):
        try:
            data = json.load(open(path, encoding="utf-8"))
        except Exception as e:
            print(f"Vinted Datei unlesbar {path}: {e}")
            os.remove(path)
            continue
        for it in (data.get("items") or [])[:8]:
            e = lambda k, d="?": html.escape(str(it.get(k, d)))
            url = str(it.get("url", ""))
            if not url.startswith("https://www.vinted.de/items/"):
                continue
            lines = [f"👕 <b>Vinted</b> | {e('product', '')}",
                     f"<i>{e('title', '')}</i>",
                     f"Größe {e('size')} | {e('condition')}",
                     f"Gesamt inkl. Gebühr und Versand: <b>{e('total')} €</b>",
                     f"Verkauf eBay realistisch: {e('median')} € (Faktor {e('factor')})"]
            if it.get("risk"):
                lines.append(f"⚠️ {e('risk')}")
            lines.append(html.escape(url))
            telegram("\n".join(lines))
            time.sleep(1)
            m = re.search(r"/items/(\d+)", url)
            if m:
                with open("vinted/seen.txt", "a", encoding="utf-8") as f:
                    f.write(m.group(1) + "\n")
        os.remove(path)
        print(f"Vinted Treffer verschickt: {path}")


def main():
    now = datetime.now(timezone.utc)
    seen = load(SEEN_FILE)
    cutoff = (now - timedelta(days=21)).isoformat()
    seen = {k: v for k, v in seen.items() if v > cutoff}
    watch = load(WATCH_FILE)
    token = ebay_token()
    found = []
    for p in PRODUCTS:
        for mode in ("auction", "bin"):
            try:
                items = search(token, p, mode)
            except Exception as e:
                print(f"Fehler bei {p['name']} {mode}: {e}")
                continue
            found += [c for c in candidates(p, items, mode, now) if c["id"] not in seen]
            time.sleep(0.5)
    found.sort(key=lambda c: c["total"] / c["p"]["median"])
    found = [c for c in found[:25] if details_ok(token, c)]
    for c in found[:10]:
        telegram(message(c))
        seen[c["id"]] = now.isoformat()
        if c["mode"] == "auction":
            watch[c["id"]] = dict(end=c["end"].isoformat(), name=c["p"]["name"], url=c["url"], limit=limit(c["p"]),
                                  median=c["p"]["median"], ship=c["ship"], sent=[])
        time.sleep(1)
    json.dump(seen, open(SEEN_FILE, "w"), indent=0)
    json.dump(watch, open(WATCH_FILE, "w"), indent=0)
    print(f"{len(found)} neue Treffer, {min(len(found), 10)} gemeldet, {len(watch)} Auktionen beobachtet.")
    reminders(token, watch)
    json.dump(watch, open(WATCH_FILE, "w"), indent=0)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "test":
        tg_check()
        telegram("✅ Dein eBay Schnäppchen Bot ist verbunden.")
    elif not os.environ.get("EBAY_CLIENT_ID") or not os.environ.get("TELEGRAM_TOKEN"):
        print("Schlüssel fehlen noch, Lauf übersprungen.")
    else:
        try:
            send_vinted_hits()
        except Exception as ex:
            print("Vinted Versand Fehler:", ex)
        main()
