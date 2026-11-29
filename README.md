# eBay Schnäppchen Bot

Sucht alle 30 Minuten (7 bis 22 Uhr) über die offizielle eBay API nach Auktionen, die in den nächsten 3 Stunden enden, und nach neuen Sofortkauf Angeboten. Gemeldet wird nur, was mit Versand höchstens die Hälfte vom typischen Verkaufspreis kostet. Die Nachricht kommt per Telegram aufs Handy.

Kostenlos: eBay Developer Konto (5.000 Abfragen am Tag frei, der Bot braucht ca. 1.000), GitHub Actions (privates Repo: 2.000 Minuten im Monat frei, der Bot braucht ca. 1.000), Telegram.

## Secrets (GitHub Repo, Settings, Secrets and variables, Actions)
EBAY_CLIENT_ID = App ID (Client ID) vom Production Keyset
EBAY_CLIENT_SECRET = Cert ID (Client Secret) vom Production Keyset
TELEGRAM_TOKEN = Token von @BotFather
TELEGRAM_CHAT_ID = deine Chat ID von @userinfobot

## Test
Actions, Schnaeppchen Check, Run workflow, Haken bei "Nur Testnachricht schicken".

## Preise aktualisieren
Einmal im Monat in products.py die Werte median und n anpassen.
