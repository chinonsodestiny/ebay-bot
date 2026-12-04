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


def search(token, p, mode, private=True):
    max_total = p["median"] / 2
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


def details_ok(token, c):
    """Liest Beschreibung und Zustandsbeschreibung des Angebots und wirft Defekte raus."""
    try:
        r = requests.get(f"https://api.ebay.com/buy/browse/v1/item/{c['id']}", timeout=30,
                         headers={"Authorization": f"Bearer {token}", "X-EBAY-C-MARKETPLACE-ID": "EBAY_DE",
                                  "Accept-Language": "de-DE"})
        if not r.ok:
            return True
        d = r.json()
        text = " ".join([d.get("conditionDescription", "") or "", re.sub(r"<[^>]+>", " ", d.get("description", "") or ""),
                         d.get("shortDescription", "") or ""]).lower()
        hit = BAD.search(text)
        if hit:
            print(f"Raus wegen '{hit.group(0)}': {c['title']}")
            return False
        c["cond_text"] = (d.get("conditionDescription") or "").strip()[:150]
        return True
    except Exception as e:
        print("Detail Fehler:", e)
        return True


def shipping(it):
    opts = it.get("shippingOptions") or []
    vals = [float(o["shippingCost"]["value"]) for o in opts if o.get("shippingCost")]
    return min(vals) if vals else None


def candidates(p, items, mode, now):
    out = []
    for it in items:
        t = it.get("title", "")
        tl = t.lower()
        if not re.search(p["must"], tl) or re.search(p["exclude"], tl) or re.search(NOISE, tl):
            continue
        src = it.get("currentBidPrice") if mode == "auction" and it.get("currentBidPrice") else it.get("price")
        if not src:
            continue
        price = float(src["value"])
        ship = shipping(it)
        total = price + (ship if ship is not None else 5.0)
        if total > p["median"] / 2:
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
        max_bid = p["median"] / 2 - (c["ship"] if c["ship"] is not None else 5.0)
        lines.append(f"🔨 <b>Auktion</b> | {p['name']}")
        lines.append(f"Aktuell {eur(c['price'])} + {ship} Versand ({c['bids']} Gebote)")
        lines.append(f"Endet um {c['end'].astimezone(BERLIN):%H:%M} Uhr")
        lines.append(f"Dein Höchstgebot: <b>{eur(max(max_bid, 0))}</b>")
    else:
        lines.append(f"🛒 <b>Sofortkauf</b> | {p['name']}")
        lines.append(f"{eur(c['price'])} + {ship} Versand = <b>{eur(c['total'])}</b>")
    lines.append(f"Verkauf realistisch: {p['median']} € (Median, {p['n']} Verkäufe in 30 Tagen)")
    lines.append(f"Zustand laut Angebot: {c['cond']}")
    if c.get("cond_text"):
        lines.append(f"Zustandsbeschreibung: {html.escape(c['cond_text'])}")
    lines.append(f"<i>{html.escape(c['title'])}</i>")
    lines.append("Beschreibung ist automatisch auf Defekte geprüft. Fotos, Größe und Herren oder Damen prüfst du selbst.")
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
    r = requests.post(f"https://api.telegram.org/bot{tg_token()}/sendMessage",
                      data={"chat_id": re.sub(r"[^0-9-]", "", os.environ["TELEGRAM_CHAT_ID"]), "text": text, "parse_mode": "HTML"}, timeout=30)
    if not r.ok:
        print("Telegram Fehler:", r.text)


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
        max_bid = w["median"] / 2 - ship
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
            watch[c["id"]] = dict(end=c["end"].isoformat(), name=c["p"]["name"], url=c["url"],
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
        main()
