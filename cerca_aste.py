import os
import re
import json
import base64
import random
import xml.etree.ElementTree as ET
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
    "vuoto", "empty", "solo copertina", "only cover", "custodia", "senza disco",
    "vasco rossi", "ligabue", "eros ramazzotti", "laura pausini", "tiziano ferro",
    "pooh", "nomadi", "baglioni", "zero", "celentano", "mina", "battisti"
]

EXCLUDE_VINYL_EXTRA = [
    "cd", "compact disc", "cassetta", "musicassetta", "mc ", "vhs", "dvd",
    "45 giri", "45giri", "7\"", "7 inch", "7''", "singolo", "single",
    "maxi", "12\"", "12 inch", "12''", "ep ", " ep", "flexi",
    "compilation", "raccolta", "best of", "greatest hits", "anthology",
    "antologia", "collection", "hit parade", "festivalbar", "sanremo",
    "bootleg", "unofficial", "non ufficiale", "picture disc", "colored",
    "colour", "colorato", "180g", "180 gr", "180 grammi", "half speed",
    "ristampa 201", "ristampa 202", "reissue 201", "reissue 202",
    "remaster 201", "remaster 202", "new sealed", "nuovo sigillato"
]

# Cerchie sonore, sottogeneri ed etichette cult (niente liste chiuse di singoli artisti)
VINYL_CIRCLES = [
    "prog rock lp", "progressive rock vinile", "psichedelia vinile", "psych rock lp",
    "krautrock lp", "post punk vinile", "new wave vinile", "darkwave lp",
    "cantautori vinile", "rock italiano anni 70 vinile", "cramps records vinile",
    "harvest records lp", "vertigo lp", "island records lp", "factory records lp",
    "rough trade lp", "4ad lp", "mute records lp", "elektra lp", "warp lp",
    "elettronica vinile", "ambient lp", "synth pop lp", "industrial lp",
    "hard rock anni 70 vinile", "blues rock anni 70 lp", "folk rock vinile",
    "lotto vinili rock", "lotto vinili cantautori", "lotto lp 33 giri",
    "collezione vinili rock", "stock vinili lp"
]

CD_CIRCLES = [
    "cd post punk", "cd new wave", "cd shoegaze", "cd dream pop",
    "cd grunge", "cd alternative rock", "cd indie rock", "cd noise rock",
    "cd post rock", "cd math rock", "cd slowcore", "cd lo-fi",
    "cd prog rock", "cd psichedelia", "cd krautrock",
    "cd elettronica", "cd idm", "cd trip hop", "cd ambient", "cd industrial",
    "cd cantautori", "cd rock alternativo italiano", "cd hip hop underground",
    "cd 4ad", "cd warp", "cd sub pop", "cd mute", "cd touch and go",
    "cd matador", "cd domino", "cd rough trade", "cd constellation",
    "lotto cd rock", "lotto cd indie", "lotto cd alternative", "lotto cd musica"
]

def fetch_rss_artists(urls):
    artists = set()
    headers = {"User-Agent": "Mozilla/5.0 (compatible; CacciatoreDischi/1.0)"}
    for u in urls:
        try:
            req = urllib.request.Request(u, headers=headers)
            with urllib.request.urlopen(req, timeout=12) as resp:
                xml_bytes = resp.read()
            root = ET.fromstring(xml_bytes)
            for item in root.findall(".//item/title")[:25]:
                txt = (item.text or "").strip()
                parts = re.split(r'\s+[-–—:]\s+', txt)
                cand = re.sub(r'\s*\(\d{4}\)\s*', '', parts[0]).strip()
                if 3 <= len(cand) <= 32 and not any(w in cand.lower() for w in ["speciale", "intervista", "classifica", "report", "festival", "news", "playlist"]):
                    artists.add(cand)
        except Exception:
            continue
    return list(artists)

def load_my_collection():
    raw_host = ".".join(["raw", "githubusercontent", "com"])
    url = f"https://{raw_host}/matteochiariotti-design/valuta-dischi/main/collezione.json"
    try:
        with urllib.request.urlopen(url, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return data if isinstance(data, list) else []
    except Exception:
        return []

def build_dynamic_queries(collection):
    # 70% cerchie/sottogeneri/etichette + 30% spunti dinamici da RYM/Ondarock/Sentireascoltare/Collezione
    v_circles = VINYL_CIRCLES[:]
    c_circles = CD_CIRCLES[:]
    random.shuffle(v_circles)
    random.shuffle(c_circles)

    web_artists = fetch_rss_artists([
        "https://rateyourmusic.com",
        "https://ondarock.it",
        "https://sentireascoltare.com"
    ])
    col_artists = list({(d.get("artist") or "").strip() for d in collection if len((d.get("artist") or "").strip()) >= 3})
    random.shuffle(web_artists)
    random.shuffle(col_artists)

    vinyl_q = v_circles[:24]
    cd_q = c_circles[:26]

    for a in (web_artists[:6] + col_artists[:5]):
        vinyl_q.append(f"{a} vinile")
        cd_q.append(f"cd {a}")

    return list(dict.fromkeys(vinyl_q))[:35], list(dict.fromkeys(cd_q))[:38]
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

def estimate_lot_count(title):
    t = title.lower()
    m = re.search(r'\b(\d{1,3})\s*(?:vinili|lp|dischi|cd|album|pezzi|pz)\b', t)
    if m:
        n = int(m.group(1))
        if 2 <= n <= 150:
            return n
    m2 = re.search(r'\b(?:lotto|stock|blocco|collezione)\s*(?:di\s*)?(\d{1,3})\b', t)
    if m2:
        n = int(m2.group(1))
        if 2 <= n <= 150:
            return n
    if any(k in t for k in ["lotto", "stock", "blocco"]):
        return 4
    return 1

def is_valid_vinyl(title):
    t = " " + re.sub(r'[^\w\s"\']', ' ', title.lower()) + " "
    for bad in EXCLUDE_JUNK + EXCLUDE_VINYL_EXTRA:
        if f" {bad} " in t or (len(bad) >= 5 and bad in t):
            return False
    if re.search(r'\b20(?:1\d|2\d)\b', t):
        return False
    return True

def is_valid_cd(title):
    t = " " + re.sub(r'[^\w\s"\']', ' ', title.lower()) + " "
    for bad in EXCLUDE_JUNK:
        if f" {bad} " in t or (len(bad) >= 5 and bad in t):
            return False
    if any(k in t for k in [" singol", "cd single", "promo", "senza cd", "vinile", "33 giri", "45 giri"]):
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

def search_ebay(token, query, category_id, max_total_price, only_italy=False):
    loc_filter = ",itemLocationCountry:IT" if only_italy else ""
    params = {
        "q": query,
        "category_ids": category_id,
        "filter": f"buyingOptions:{{AUCTION}},price:[1..{max_total_price}],priceCurrency:EUR,deliveryCountry:IT{loc_filter}",
        "sort": "endingSoonest",
        "limit": "40"
    }
    url = f"https://{EBAY_HOST}/buy/browse/v1/item_summary/search?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(
        url,
        headers={
            "Authorization": f"Bearer {token}",
            "X-EBAY-C-MARKETPLACE-ID": "EBAY_IT",
            "X-EBAY-C-ENDUSERCTX": "contextualLocation=country%3DIT%2Czip%3D06034",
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
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    max_search_price = 95 if is_vinyl else 45

    for q in queries:
        items = search_ebay(token, q, category_id, max_search_price, only_italy=True)
        if len(items) < 8:
            items += search_ebay(token, q, category_id, max_search_price, only_italy=False)

        for it in items:
            iid = it.get("itemId")
            if not iid or iid in seen:
                continue

            end_date = it.get("itemEndDate", "")
            if end_date and end_date <= now_iso:
                continue

            loc = (it.get("itemLocation") or {}).get("country", "")
            if loc and loc not in UE_COUNTRIES:
                continue

            # Scarta venditori che NON hanno opzioni di spedizione valide verso l'Italia
            ship_opts = it.get("shippingOptions") or []
            if not ship_opts:
                continue
            sc = ship_opts[0].get("shippingCost") or {}
            if sc.get("value") is None:
                continue
            ship_val = float(sc.get("value", 0))

            title = it.get("title", "").strip()
            if is_vinyl and not is_valid_vinyl(title):
                continue
            if not is_vinyl and not is_valid_cd(title):
                continue

            price_val = float((it.get("price") or {}).get("value", 999))
            total_cost = round(price_val + ship_val, 2)
            qty = estimate_lot_count(title)
            per_disc_total = round(total_cost / qty, 2)
            is_lot = qty > 1

            if is_vinyl:
                if is_lot and per_disc_total > 7.0:
                    continue
                if not is_lot and price_val > 15.0:
                    continue
            else:
                if is_lot and per_disc_total > 3.0:
                    continue
                if not is_lot and price_val > 5.50:
                    continue

            img = (it.get("image") or {}).get("imageUrl", "")
            if not img and it.get("thumbnailImages"):
                img = it["thumbnailImages"][0].get("imageUrl", "")

            bids = it.get("bidCount", 0)
            in_col = check_in_collection(title, collection)

            deal_tag = ""
            if is_vinyl:
                if not is_lot and price_val <= 10.0:
                    deal_tag = "Asta ≤ 10 €"
                elif is_lot and per_disc_total <= 4.5:
                    deal_tag = "Super Lotto"
            else:
                if not is_lot and price_val <= 3.5:
                    deal_tag = "Asta ≤ 3,50 €"
                elif is_lot and per_disc_total <= 2.0:
                    deal_tag = "Super Lotto"

            seen[iid] = {
                "id": iid,
                "title": title,
                "price": round(price_val, 2),
                "shipping": round(ship_val, 2),
                "total": total_cost,
                "qty": qty,
                "per_disc": per_disc_total,
                "is_lot": is_lot,
                "bids": bids,
                "country": loc or "IT",
                "end_date": end_date,
                "url": it.get("itemWebUrl", ""),
                "image": img,
                "in_collection": in_col,
                "deal_tag": deal_tag
            }

    results = list(seen.values())
    results.sort(key=lambda x: (x["end_date"] or "9999", x["price"]))
    return results[:180]

def merge_unexpired(old_list, new_list):
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    merged = {}
    for item in old_list:
        end_d = item.get("end_date", "")
        if end_d and end_d > now_iso:
            merged[item["id"]] = item
    for item in new_list:
        merged[item["id"]] = item
    res = list(merged.values())
    res.sort(key=lambda x: (x.get("end_date") or "9999", x.get("price", 999)))
    return res[:220]

def main():
    if not CLIENT_ID or not CLIENT_SECRET:
        raise RuntimeError("Mancano EBAY_CLIENT_ID o EBAY_CLIENT_SECRET nei Secrets di GitHub!")

    old_data = {"vinyls": [], "cds": []}
    if os.path.exists("aste.json"):
        try:
            with open("aste.json", "r", encoding="utf-8") as f:
                old_data = json.load(f)
        except Exception:
            pass

    token = get_ebay_token()
    collection = load_my_collection()
    vinyl_q, cd_q = build_dynamic_queries(collection)

    # Categoria 176985 = solo Vinili; Categoria 176984 = solo CD
    new_vinyls = collect_category(token, vinyl_q, "176985", True, collection)
    new_cds = collect_category(token, cd_q, "176984", False, collection)

    vinyls = merge_unexpired(old_data.get("vinyls", []), new_vinyls)
    cds = merge_unexpired(old_data.get("cds", []), new_cds)

    output = {
        "updated_at": datetime.now(timezone.utc).strftime("%d/%m/%Y %H:%M UTC"),
        "vinyls": vinyls,
        "cds": cds
    }
    with open("aste.json", "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
    print(f"Totale attivi: {len(vinyls)} vinili e {len(cds)} CD (nuovi: {len(new_vinyls)} LP / {len(new_cds)} CD).")

if __name__ == "__main__":
    main()
