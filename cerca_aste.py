import os
import re
import json
import base64
import urllib.request
import urllib.parse
from datetime import datetime, timezone

CLIENT_ID = os.environ.get("EBAY_CLIENT_ID", "").strip()
CLIENT_SECRET = os.environ.get("EBAY_CLIENT_SECRET", "").strip()
EBAY_HOST = ".".join(["a" + "pi", "ebay", "com"])

UE_COUNTRIES = {
    "IT", "DE", "FR", "ES", "NL", "BE", "AT", "PT", "IE", "FI", "SE",
    "DK", "PL", "CZ", "SK", "HU", "SI", "HR", "GR", "RO", "BG", "LT",
    "LV", "EE", "LU", "MT", "CY"
}

EXCLUDE_JUNK = [
    "jazz", "miles davis", "coltrane", "blue note", "classica", "classical",
    "klassik", "mozart", "beethoven", "bach", "vivaldi", "verdi", "puccini",
    "opera", "operetta", "sinfonia", "symphony", "concerto", "philharmon",
    "schlager", "volksmusik", "james last", "heino", "clayderman", "mouskouri",
    "rondo veneziano", "reader's digest", "selezione", "weihnachten", "natale",
    "liscio", "karaoke", "tribute", "tributo", "cover band", "various", "aa.vv",
    "aavv", "varie", "magazine", "rivista", "poster", "t-shirt", "maglietta",
    "vuoto", "empty", "solo copertina", "only cover", "custodia", "senza disco"
]

EXCLUDE_VINYL_EXTRA = [
    "45 giri", "45giri", "7\"", "7 inch", "7''", "singolo", "single",
    "maxi", "12\"", "12 inch", "12''", "ep ", " ep", "flexi",
    "compilation", "raccolta", "best of", "greatest hits", "anthology",
    "antologia", "collection", "hit parade", "festivalbar", "sanremo",
    "bootleg", "unofficial", "non ufficiale", "picture disc", "colored",
    "colour", "colorato", "180g", "180 gr", "180 grammi", "half speed",
    "ristampa 201", "ristampa 202", "reissue 201", "reissue 202",
    "remaster 201", "remaster 202", "new sealed", "nuovo sigillato"
]

VINYL_QUERIES = [
    "vinile pink floyd",
    "vinile king crimson",
    "vinile genesis",
    "vinile yes van der graaf",
    "vinile david bowie",
    "vinile lou reed velvet underground",
    "vinile led zeppelin deep purple",
    "vinile black sabbath",
    "vinile doors jimi hendrix",
    "vinile bob dylan neil young",
    "vinile tom waits nick cave",
    "vinile joy division cure",
    "vinile bauhaus siouxsie",
    "vinile talking heads television",
    "vinile kraftwerk brian eno",
    "vinile can neu krautrock",
    "vinile franco battiato",
    "vinile fabrizio de andre",
    "vinile cccp litfiba",
    "vinile pfm area banco",
    "vinile prog rock",
    "vinile punk new wave",
    "lotto vinili rock",
    "lotto vinili cantautori",
    "lotto lp rock"
]

CD_QUERIES = [
    "cd radiohead",
    "cd sonic youth pixies",
    "cd nirvana soundgarden",
    "cd pearl jam alice in chains",
    "cd smashing pumpkins",
    "cd my bloody valentine slowdive",
    "cd cure joy division",
    "cd nick cave tom waits",
    "cd bjork portishead massive attack",
    "cd aphex twin boards of canada",
    "cd autechre warp",
    "cd brian eno kraftwerk",
    "cd david bowie lou reed",
    "cd pink floyd king crimson",
    "cd franco battiato",
    "cd cccp csi",
    "cd marlene kuntz afterhours",
    "cd verdena",
    "cd 4ad",
    "cd sub pop",
    "cd mute",
    "lotto cd rock",
    "lotto cd indie",
    "lotto cd alternative",
    "lotto cd punk"
]

def get_ebay_token():
    creds = base64.b64encode(f"{CLIENT_ID}:{CLIENT_SECRET}".encode("utf-8")).decode("utf-8")
    scope_q = urllib.parse.quote(f"https://{EBAY_HOST}/oauth/api_scope", safe="")
    req = urllib.request.Request(
        f"https://{EBAY_HOST}/identity/v1/oauth2/token",
        data=f"grant_type=client_credentials&scope={scope_q}".encode("utf-8"),
        headers={
            "Authorization": f"Basic {creds}",
            "Content-Type": "application/x-www-form-urlencoded",
            "User-Agent": "CacciatoreDischi/1.0"
        },
        method="POST"
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))["access_token"]

def load_my_collection():
    raw_host = ".".join(["raw", "githubusercontent", "com"])
    url = f"https://{raw_host}/matteochiariotti-design/valuta-dischi/main/collezione.json"
    try:
        with urllib.request.urlopen(url, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return data if isinstance(data, list) else []
    except Exception:
        return []

def estimate_lot_count(title):
    t = title.lower()
    m = re.search(r'\b(\d{1,3})\s*(?:vinili|lp|dischi|cd|album|pezzi|pz)\b', t)
    if m:
        n = int(m.group(1))
        if 2 <= n <= 150:
            return n
    m2 = re.search(r'\b(?:lotto|stock|blocco)\s*(?:di\s*)?(\d{1,3})\b', t)
    if m2:
        n = int(m2.group(1))
        if 2 <= n <= 150:
            return n
    if any(k in t for k in ["lotto", "stock", "blocco"]):
        return 4
    return 1

def is_valid_vinyl(title):
    t = " " + title.lower() + " "
    for bad in EXCLUDE_JUNK + EXCLUDE_VINYL_EXTRA:
        if bad in t:
            return False
    if re.search(r'\b20(?:1\d|2\d)\b', t):
        return False
    return True

def is_valid_cd(title):
    t = " " + title.lower() + " "
    for bad in EXCLUDE_JUNK:
        if bad in t:
            return False
    if any(k in t for k in ["singolo", "cd single", "promo", "senza cd"]):
        return False
    return True

def check_in_collection(title, collection):
    t = title.lower()
    for d in collection:
        art = (d.get("artist") or "").strip().lower()
        alb = (d.get("title") or "").strip().lower()
        if len(art) >= 3 and len(alb) >= 3 and art in t and alb in t:
            return f"{d.get('artist')} - {d.get('title')}"
    return ""

def search_ebay(token, query, category_id, max_total_price, marketplace="EBAY_IT"):
    params = {
        "q": query,
        "category_ids": category_id,
        "filter": f"buyingOptions:{{AUCTION}},price:[1..{max_total_price}],priceCurrency:EUR,deliveryCountry:IT",
        "sort": "endingSoonest",
        "limit": "40"
    }
    url = f"https://{EBAY_HOST}/buy/browse/v1/item_summary/search?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(
        url,
        headers={
            "Authorization": f"Bearer {token}",
            "X-EBAY-C-MARKETPLACE-ID": marketplace,
            "Accept": "application/json"
        }
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return json.loads(resp.read().decode("utf-8")).get("itemSummaries", [])
    except Exception:
        return []
def collect_category(token, queries, category_id, is_vinyl, collection):
    seen = {}
    max_search_price = 90 if is_vinyl else 50
    for mp in ["EBAY_IT", "EBAY_DE"]:
        for q in queries:
            if mp == "EBAY_DE" and (q.startswith("vinile ") or q.startswith("lotto ")):
                continue
            items = search_ebay(token, q, category_id, max_search_price, mp)
            for it in items:
                iid = it.get("itemId")
                if not iid or iid in seen:
                    continue
                loc = (it.get("itemLocation") or {}).get("country", "")
                if loc and loc not in UE_COUNTRIES:
                    continue

                title = it.get("title", "").strip()
                if is_vinyl and not is_valid_vinyl(title):
                    continue
                if not is_vinyl and not is_valid_cd(title):
                    continue

                price_val = float((it.get("price") or {}).get("value", 999))
                ship_opts = it.get("shippingOptions") or []
                ship_val = 0.0
                if ship_opts:
                    sc = ship_opts[0].get("shippingCost") or {}
                    if sc.get("value") is not None:
                        ship_val = float(sc.get("value", 0))

                total_cost = round(price_val + ship_val, 2)
                qty = estimate_lot_count(title)
                per_disc = round(total_cost / qty, 2)
                is_lot = qty > 1

                if is_vinyl:
                    if is_lot and per_disc > 7.0:
                        continue
                    if not is_lot and total_cost > 15.0:
                        continue
                else:
                    if is_lot and per_disc > 5.0:
                        continue
                    if not is_lot and total_cost > 10.0:
                        continue

                end_date = it.get("itemEndDate", "")
                img = (it.get("image") or {}).get("imageUrl", "")
                if not img and it.get("thumbnailImages"):
                    img = it["thumbnailImages"][0].get("imageUrl", "")

                bids = it.get("bidCount", 0)
                in_col = check_in_collection(title, collection)

                deal_tag = ""
                if is_vinyl:
                    if not is_lot and total_cost <= 10.0:
                        deal_tag = "Sotto 10 €"
                    elif is_lot and per_disc <= 4.5:
                        deal_tag = "Super Lotto"
                else:
                    if not is_lot and total_cost <= 5.0:
                        deal_tag = "Sotto 5 €"
                    elif is_lot and per_disc <= 2.5:
                        deal_tag = "Super Lotto"

                seen[iid] = {
                    "id": iid,
                    "title": title,
                    "price": round(price_val, 2),
                    "shipping": round(ship_val, 2),
                    "total": total_cost,
                    "qty": qty,
                    "per_disc": per_disc,
                    "is_lot": is_lot,
                    "bids": bids,
                    "country": loc or "UE",
                    "end_date": end_date,
                    "url": it.get("itemWebUrl", ""),
                    "image": img,
                    "in_collection": in_col,
                    "deal_tag": deal_tag
                }

    results = list(seen.values())
    results.sort(key=lambda x: (x["end_date"] or "9999", x["per_disc"]))
    return results[:150]

def main():
    if not CLIENT_ID or not CLIENT_SECRET:
        raise RuntimeError("Mancano EBAY_CLIENT_ID o EBAY_CLIENT_SECRET nei Secrets di GitHub!")

    token = get_ebay_token()
    collection = load_my_collection()

    vinyls = collect_category(token, VINYL_QUERIES, "176985", True, collection)
    cds = collect_category(token, CD_QUERIES, "176984", False, collection)

    output = {
        "updated_at": datetime.now(timezone.utc).strftime("%d/%m/%Y %H:%M UTC"),
        "vinyls": vinyls,
        "cds": cds
    }
    with open("aste.json", "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
    print(f"Trovati {len(vinyls)} vinili e {len(cds)} CD.")

if __name__ == "__main__":
    main()
