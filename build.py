#!/usr/bin/env python3
"""Static site generator for torontocookies.ca (no dependencies, Python 3.8+).

Usage:
  python3 build.py          # (re)generate every page and config file in place
  python3 build.py --check  # QA: required files, JSON-LD parses, internal links resolve,
                            #     one <h1>, title/description lengths, no unreplaced tokens

Edit CONFIG / PACKAGES / FAQ below, re-run, commit. Hostinger serves the repo root.
"""
import json, os, re, sys, html
from datetime import date

ROOT = os.path.dirname(os.path.abspath(__file__))
BASE = "https://torontocookies.ca"
TODAY = "2026-11-23"

CONFIG = {
    # Where order/inquiry form submissions go (FormSubmit.co, free, no account).
    # The first submission triggers a one-time activation email to this address.
    "ORDER_EMAIL": "orders@torontocookies.ca",
    # PostHog project "Default project" (593979). Public client token, safe in HTML.
    "POSTHOG_KEY": "phc_sKd9PxBNJ2WvbEzjkErxoSaaoBCikwiSHFm4xSyjnF9r",
    "POSTHOG_HOST": "https://us.i.posthog.com",
    "ORDER_BY": "Wednesday, December 9, 2026",
    "DELIVER_BY": "Friday, December 18, 2026",
}

# >>> STRIPE PAYMENT LINK PLACEHOLDERS <<<
# Live Stripe Payment Links (Builtbylt account, CAD, no tax), created Nov 23, 2026.
# After payment Stripe redirects to /thanks/?paid=<package>&session_id=...
# An empty value makes that package's button fall back to the inquiry form.
STRIPE_LINKS = {
    "single-gift": "https://buy.stripe.com/cNidR87XF4IRgj69y29ws02",       # plink_1Uf2EPAknPcpAXyTnyLcULq1, $59 CAD
    "office-tray": "https://buy.stripe.com/eVq3cua5N2AJgj6dOi9ws03",       # plink_1Uf2EYAknPcpAXyTrr3AN935, $129 CAD
    "client-gift-pack": "https://buy.stripe.com/6oUcN45Px3EN7MA7pU9ws04",  # plink_1Uf2EdAknPcpAXyTuovy1Sf3, $590 CAD
    "logo-cookies": "",       # Custom quote -> Stripe Invoice, never a fixed link
}

PACKAGES = [
    {
        "id": "client-gift-pack", "slug": "client-cookie-gift-pack-toronto",
        "name": "Client Gift Pack (10 boxes)", "price": 590, "price_label": "$590",
        "kw": "Corporate client cookie gifts, 10 recipients in Toronto",
        "short": "Ten holiday cookie gift boxes sent to ten different Toronto addresses, each with its own card. Send us a list; we handle the rest.",
        "includes": ["10 gift boxes of 6 gourmet holiday cookies",
                     "10 personalized cards (your message, each recipient's name)",
                     "Delivery to up to 10 different City of Toronto addresses",
                     "One delivery-status summary email when every box has landed",
                     "Need 20, 50 or 100? Add packs or ask for a quote"],
        "best_for": "Law, accounting, real-estate and agency teams thanking their best clients.",
        "image": "/assets/ribbon-gift-boxes.webp", "iw": 358, "ih": 358,
        "alt": "Ribbon-wrapped cookie gifts",
    },
    {
        "id": "single-gift", "slug": "holiday-cookie-gift-box-toronto",
        "name": "The gift box", "price": 59, "price_label": "$59",
        "kw": "A box of cookies delivered in Toronto",
        "short": "Six cookies and a note in your words, delivered to one person in Toronto.",
        "includes": ["6 gourmet holiday cookies, individually chosen for the recipient",
                     "Gift box with ribbon and a personalized card message",
                     "Delivery to one address in the City of Toronto",
                     "Nut-free option on request (sourced from a nut-free bakery)"],
        "best_for": "A birthday, a thank-you, get well, sympathy, congratulations, or just because.",
        "image": "/assets/gourmet-gift-box.webp", "iw": 358, "ih": 358,
        "alt": "Gourmet cookies in a gift box",
    },
    {
        "id": "office-tray", "slug": "office-cookie-tray-toronto",
        "name": "The bigger box", "price": 129, "price_label": "$129",
        "kw": "A bigger box of cookies delivered in Toronto",
        "short": "24 to 30 cookies to share, with a note, delivered to one Toronto address.",
        "includes": ["24 to 30 cookies, enough for a household to share",
                     "A note with your message",
                     "Delivery to one Toronto address",
                     "Dietary notes (nut-free, vegan options) passed to the bakery"],
        "best_for": "A household, a family gathering, or a table of people sharing one delivery.",
        "image": "/assets/assorted-cookie-tray.webp", "iw": 358, "ih": 358,
        "alt": "Assorted cookies on a platter",
    },
    {
        "id": "logo-cookies", "slug": "logo-cookies-toronto",
        "name": "Custom Logo Cookies", "price": 79, "price_label": "Bakery cost + 20% (from $79)",
        "kw": "Custom logo cookies in Toronto for corporate gifts and events",
        "short": "Cookies printed or hand-decorated with your company logo, sourced from a Toronto logo-cookie specialist. We quote the bakery's price plus a 20% concierge fee, minimum $79.",
        "includes": ["Free design mock-up from the bakery before you commit",
                     "Printed (edible ink) or hand-iced logo cookies, individually wrapped",
                     "Optional gift boxes, cards and multi-address delivery",
                     "Transparent pricing: bakery quote + 20% concierge fee, $79 minimum"],
        "best_for": "Client gifts, conferences, launches and holiday parties where your brand should show.",
        "image": "/assets/printed-logo-cookies.webp", "iw": 358, "ih": 358,
        "alt": "Individually wrapped printed cookies",
    },
]

HERO = {"src": "/assets/gourmet-gift-box.webp", "w": 358, "h": 358,
        "srcset": "/assets/gourmet-gift-box.webp 358w",
        "sizes": "(min-width: 800px) 42vw, 100vw",
        "alt": "A box of whole cookies with a ribbon, ready to give"}

FAQ = [
    ("How does Toronto Cookies work?",
     "Pick a box, tell us who it is for, and write the note. We match the order to a licensed Toronto bakery, confirm the day and the price, and send a payment link. Once you've paid, the bakery bakes the cookies fresh, we add your note, and the box is delivered."),
    ("Who bakes the cookies?",
     "Baked fresh by a licensed Toronto bakery. We match each order to a bakery that suits it, for example a nut-free facility or a logo-cookie specialist."),
    ("How much do cookie gifts cost in Toronto?",
     "A gift box of 6 cookies is $59, delivered in Toronto. A bigger box of 24 to 30 cookies is $129. Sending to a lot of people is $590 for ten boxes. Custom logo cookies are the bakery's price plus a 20% concierge fee, from $79. Prices are in Canadian dollars."),
    ("What's the deadline to order holiday cookie gifts for 2026?",
     "Order by " + CONFIG["ORDER_BY"] + " for delivery by " + CONFIG["DELIVER_BY"] + ". Later orders are handled on a best-effort basis depending on bakery capacity, so ask as early as you can."),
    ("Can you deliver to multiple addresses?",
     "One box is the usual order: one person, one address, one note. For a long list, the ten-box pack is $590 inside Toronto, and larger lists are quoted. Use the corporate order page for that."),
    ("Do you have nut-free or allergy-friendly options?",
     "Yes. On request we source from a dedicated nut-free bakery, and vegan options are available. Allergen information always comes from the bakery's own labels; we pass your dietary notes on but cannot guarantee against cross-contact."),
    ("Can I put my company logo on the cookies?",
     "Yes. Logo cookies are printed with edible ink or hand-iced by a Toronto specialist bakery, usually with a free mock-up first. Most bakeries need around 50 cookies per design and 3 to 9 business days. We quote bakery cost plus 20%, minimum $79."),
    ("How do I pay?",
     "After we confirm your order, you pay by card through a secure Stripe payment link or invoice. Nothing is ordered from the bakery until your payment is complete."),
    ("Where do you deliver?",
     "Delivery within the City of Toronto is included in the package prices. Elsewhere in the GTA (Mississauga, Markham, Vaughan, Richmond Hill and more) is quoted per order."),
    ("What if something goes wrong?",
     "You can cancel free of charge until we place the bakery order. If we can't fulfil an order as confirmed, you get a full refund. If a box arrives damaged, send a photo the same day and we'll make it right with the bakery."),
]

NAV = [("/birthday-cookies-toronto/", "Birthdays"),
       ("/thank-you-cookies-toronto/", "Thank-you"),
       ("/get-well-cookies-toronto/", "Get well"),
       ("/sympathy-cookies-toronto/", "Sympathy"),
       ("/holiday-cookies-toronto/", "Holidays")]

LEGACY_HTML = r'''<html>
    <head>
        <!-- Latest compiled and minified CSS -->
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap@3.4.1/dist/css/bootstrap.min.css" integrity="sha384-HSMxcRTRxnN+Bdg0JdbxYKrThecOKuH5zCYotlSAcp1+c8xmyTe9GYg1l9a69psu" crossorigin="anonymous">

<!-- Optional theme -->
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap@3.4.1/dist/css/bootstrap-theme.min.css" integrity="sha384-6pzBo3FDv/PJ8r2KRkGHifhEocL+1X2rVCTTkUfGk7/0pbek5mMa1upzvWbrUbOZ" crossorigin="anonymous">

<!-- Latest compiled and minified JavaScript -->
<script src="https://cdn.jsdelivr.net/npm/bootstrap@3.4.1/dist/js/bootstrap.min.js" integrity="sha384-aJ21OjlMXNL5UyIl/XNwTMqvzeRMZH2w8c5cRVpzpU8Y5bApTppSuUkhZXN0VxHd" crossorigin="anonymous"></script>
        <title>Greystone Toronto Cookies</title>
    </head>
    <body>
        <header></header>
        <div class="wrapper">
            <div class="container">
                <div class="row">
                    <div class="col-md-12">
                        <img src="assets/torontocookies.jpg" style="width: 100%; max-width: 180px;"/>
                        <h1>Toronto Cookies</h1>
                            <div class="content">
                            Email to use: greystone@torontocookies.ca<br/>
                            <br/>
                            <a href="mail.hostinger.com">mail.hostinger.com</a>
                        </div>
                        <br/>
                        <div class="content">
                            Responsible for <a href="https://www.instagram.com/torontocookies_ca/" target="_blank">IG</a> --> Lilia, Alessandra, Diego<br/>
                            Responsible for <a href="https://www.facebook.com/torontocookies.ca" target="_blank">FB</a> --> Vini, Sacha, Santiago<br/>
                            Responsible for <a href="https://www.tiktok.com/@torontocookies.ca" target="_blank">Tiktok</a> --> Dogac, Jane, JJ
                        </div>

                    </div>
                </div>
            </div>
        </div>
    </body>
</html>
'''

e = html.escape

# ---------------------------------------------------------------- schema helpers
ORG = {
    "@type": ["Organization", "ProfessionalService"], "@id": BASE + "/#org",
    "name": "Toronto Cookies", "url": BASE + "/", "logo": BASE + "/assets/logo.png",
    "image": BASE + "/assets/logo.png",
    "description": "Cookie gifts delivered in Toronto. Pick a box, add a note. Baked fresh by a licensed Toronto bakery.",
    "email": CONFIG["ORDER_EMAIL"], "priceRange": "$59-$590+",
    "areaServed": [{"@type": "City", "name": "Toronto"}, {"@type": "AdministrativeArea", "name": "Greater Toronto Area"}],
    "address": {"@type": "PostalAddress", "addressLocality": "Toronto", "addressRegion": "ON", "addressCountry": "CA"},
    "sameAs": ["https://www.instagram.com/torontocookies_ca/", "https://www.facebook.com/torontocookies.ca", "https://www.tiktok.com/@torontocookies.ca"],
}
WEBSITE = {"@type": "WebSite", "@id": BASE + "/#website", "url": BASE + "/", "name": "Toronto Cookies", "publisher": {"@id": BASE + "/#org"}, "inLanguage": "en-CA"}

def crumbs(items):
    return {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, "item": BASE + u} for i, (u, n) in enumerate(items)]}

def faq_schema(pairs):
    return {"@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in pairs]}

def product_schema(p):
    url = BASE + "/" + p["slug"] + "/"
    offer = {"@type": "Offer", "priceCurrency": "CAD", "price": str(p["price"]), "url": url,
             "availability": "https://schema.org/InStock", "priceValidUntil": "2026-12-31",
             "seller": {"@id": BASE + "/#org"},
             "areaServed": {"@type": "City", "name": "Toronto"}}
    if p["id"] == "logo-cookies":
        offer["priceSpecification"] = {"@type": "PriceSpecification", "minPrice": "79", "priceCurrency": "CAD",
                                       "description": "Bakery quote plus 20% concierge fee, $79 minimum"}
    return {"@type": "Product", "@id": url + "#product", "name": p["name"], "description": p["short"],
            "image": BASE + "/assets/logo.png", "brand": {"@type": "Brand", "name": "Toronto Cookies"},
            "category": "Corporate cookie gifts", "offers": offer}

# ---------------------------------------------------------------- layout
POSTHOG = """<script>
!function(t,e){var o,n,p,r;e.__SV||(window.posthog=e,e._i=[],e.init=function(i,s,a){function g(t,e){var o=e.split(".");2==o.length&&(t=t[o[0]],e=o[1]),t[e]=function(){t.push([e].concat(Array.prototype.slice.call(arguments,0)))}}(p=t.createElement("script")).type="text/javascript",p.crossOrigin="anonymous",p.async=!0,p.src=s.api_host.replace(".i.posthog.com","-assets.i.posthog.com")+"/static/array.js",(r=t.getElementsByTagName("script")[0]).parentNode.insertBefore(p,r);var u=e;for(void 0!==a?u=e[a]=[]:a="posthog",u.people=u.people||[],u.toString=function(t){var e="posthog";return"posthog"!==a&&(e+="."+a),t||(e+=" (stub)"),e},u.people.toString=function(){return u.toString(1)+".people (stub)"},o="capture identify alias people.set people.set_once set_config register register_once unregister opt_out_capturing has_opted_out_capturing opt_in_capturing reset isFeatureEnabled onFeatureFlags getFeatureFlag getFeatureFlagPayload reloadFeatureFlags group getSurveys onSessionId".split(" "),n=0;n<o.length;n++)g(u,o[n]);e._i.push([i,s,a])},e.__SV=1)}(document,window.posthog||[]);
posthog.init('%s',{api_host:'%s',person_profiles:'identified_only'});
posthog.register({site:'torontocookies.ca',site_env:(location.hostname.indexOf('staging.')===0?'staging':'production')});
</script>""" % (CONFIG["POSTHOG_KEY"], CONFIG["POSTHOG_HOST"])

# Staging guard: adds <meta name="robots" content="noindex,nofollow"> on staging.* hosts.
# The authoritative noindex is the X-Robots-Tag header set in .htaccess for staging.*.
STAGING_GUARD = """<script>if(location.hostname.indexOf('staging.')===0){var m=document.createElement('meta');m.name='robots';m.content='noindex,nofollow';document.head.appendChild(m);}</script>"""

def root_rel(path):
    """../ segments from a page URL to the site root.

    Root-absolute /assets/ links skip the /staging/ folder on torontocookies.ca/staging/.
    A path relative to the page works at the domain root, on staging.torontocookies.ca, and in that folder.
    """
    clean = path.split("?", 1)[0].split("#", 1)[0]
    if clean.endswith(".html"):
        clean = clean.rsplit("/", 1)[0]
    depth = len([part for part in clean.strip("/").split("/") if part])
    return "../" * depth

def page(path, title, desc, body, schema_nodes, h_crumbs=None, preload=None, bleed=False, preload_srcset=None, preload_sizes=None):
    canonical = BASE + path
    assets = root_rel(path) + "assets/"
    graph = [ORG, WEBSITE] + schema_nodes
    if h_crumbs:
        graph.append(crumbs(h_crumbs))
    ld = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False, indent=1)
    nav = "".join('<a href="%s"%s>%s</a>' % (u, ' aria-current="page"' if u == path else "", n) for u, n in NAV)
    if preload and preload_srcset:
        preload_tag = ('<link rel="preload" as="image" href="%s" imagesrcset="%s" imagesizes="%s" fetchpriority="high">'
                       % (preload, preload_srcset, preload_sizes))
    elif preload:
        preload_tag = '<link rel="preload" as="image" href="%s" fetchpriority="high">' % preload
    else:
        preload_tag = ""
    main_attr = "" if bleed else ' class="wrap page"'
    return f"""<!doctype html>
<html lang="en-CA">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{canonical}">
{STAGING_GUARD}
<meta property="og:type" content="website">
<meta property="og:site_name" content="Toronto Cookies">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{BASE}/assets/logo.png">
<meta property="og:locale" content="en_CA">
<meta name="twitter:card" content="summary">
<link rel="icon" href="{assets}logo.png" type="image/png">
{preload_tag}
<link rel="stylesheet" href="{assets}site.css?v=10">
<script type="application/ld+json">
{ld}
</script>
{POSTHOG}
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<div class="announce"><div class="wrap"><p>Order by {CONFIG["ORDER_BY"]} for delivery by {CONFIG["DELIVER_BY"]}.</p></div></div>
<header class="site-header"><div class="wrap">
<a class="brand" href="/">Toronto Cookies</a>
<nav aria-label="Main">{nav}</nav>
</div></header>
<main id="main"{main_attr}>
{body}
</main>
<footer class="site-footer"><div class="wrap">
<p class="footer-brand">Toronto Cookies</p>
<p>Cookie gifts for someone in Toronto. You pick a box and write a note. Baked fresh by a licensed Toronto bakery, then delivered to their door.</p>
<nav aria-label="Footer">
<a href="/birthday-cookies-toronto/">Birthday cookies</a>
<a href="/thank-you-cookies-toronto/">Thank-you cookies</a>
<a href="/get-well-cookies-toronto/">Get well cookies</a>
<a href="/sympathy-cookies-toronto/">Sympathy cookies</a>
<a href="/congratulations-cookies-toronto/">Congratulations cookies</a>
<a href="/holiday-cookies-toronto/">Holiday cookies</a>
<a href="/just-because-cookies-toronto/">Just because</a>
<a href="/cookies-for-family-in-toronto/">Family in Toronto</a>
<a href="/holiday-cookie-gift-box-toronto/">Gift box $59</a>
<a href="/office-cookie-tray-toronto/">Bigger box $129</a>
<a href="/corporate-cookie-gifts-toronto/">Corporate orders</a>
<a href="/guides/holiday-cookie-gift-deadlines-toronto-2026/">2026 order deadlines</a>
<a href="/custom-cookie-prices-toronto/">Toronto cookie price guide</a>
<a href="/about/">About</a>
<a href="/faq/">FAQ</a>
<a href="/order/">Order</a>
</nav>
<p class="fine">Questions: <a href="mailto:{CONFIG['ORDER_EMAIL']}">{CONFIG['ORDER_EMAIL']}</a> · Prices in CAD · © 2026 Toronto Cookies</p>
</div></footer>
<script src="{assets}site.js?v=7" defer></script>
</body>
</html>
"""

def pay_button(p):
    """Soft payment link for lower on the page. Empty when the package has no fixed Stripe link."""
    link = STRIPE_LINKS.get(p["id"], "")
    if not link:
        return (f'<!-- STRIPE_PAYMENT_LINK_PLACEHOLDER:{p["id"]} - set STRIPE_LINKS["{p["id"]}"] in build.py -->')
    return f'<a class="text-link" href="{e(link)}" data-track="pay_link_clicked" data-package="{p["id"]}">Ready to order? Pay securely</a>'

def card(p, show_pay=True):
    pay = pay_button(p) if show_pay else ""
    pay_p = f"<p>{pay}</p>" if "buy.stripe.com" in pay else ""
    return f"""<article class="card">
<img src="{p['image']}" alt="{e(p['alt'])}" width="{p['iw']}" height="{p['ih']}" loading="lazy" decoding="async">
<div class="card-body">
<h3><a href="/{p['slug']}/">{e(p['name'])}</a></h3>
<p class="price">{e(p['price_label'])}<span> CAD</span></p>
<p>{e(p['short'])}</p>
<p><a class="btn btn-small" href="/{p['slug']}/" data-track="package_viewed_from_card" data-package="{p['id']}">See what's included</a></p>
{pay_p}
</div>
</article>"""

def faq_html(pairs):
    return "\n".join(f'<details><summary>{e(q)}</summary><p>{e(a)}</p></details>' for q, a in pairs)

DEADLINE = f'<p class="notice"><strong>2026 holiday deadline:</strong> order by {CONFIG["ORDER_BY"]} for delivery by {CONFIG["DELIVER_BY"]}.</p>'

# ---------------------------------------------------------------- pages
def consumer_pages():
    """Plain occasion pages on the main template: one gift box, an inquiry, no eyebrows."""
    allergen = ("Baked fresh by a licensed, inspected Toronto bakery. "
                "We add your card and arrange delivery. On request we source from a dedicated nut-free bakery, and vegan options are available. "
                "Allergen information always comes from the bakery's own labels. We pass your dietary notes on, but we cannot guarantee against cross-contact.")
    delivery = (f"City of Toronto delivery is included in the $59. Elsewhere in the GTA is quoted. "
                f"For the 2026 holidays, send the form by {CONFIG['ORDER_BY']} if you need the box by {CONFIG['DELIVER_BY']}. "
                "On any other week, tell us the date on the form. We confirm the bakery and the day before you pay anything. "
                "This page is not a same-day promise. If the date is soon, say so and we will tell you what is still possible.")
    specs = [
        ("thank-you-cookies-toronto", "Thank-you cookies",
         "Thank-You Cookies Toronto | Toronto Cookies",
         "Thank-you cookies in Toronto: a $59 gift box of 6 cookies and a card, delivered to one address. Card ideas, timing, and a free quote.",
         "Thank-you cookies in Toronto",
         "A thank-you lands better at the person's door than in a group email. The $59 single gift box is six gourmet cookies and a card, delivered to one City of Toronto address.",
         "What to send",
         "The box is the right size for one client, a teacher, a neighbour who took in a parcel, or a colleague who covered your week. It is not a tray for a whole office. If you are thanking a team in one room, look at the office tray. If you have people at different addresses, send the spreadsheet and ask about the Client Gift Pack instead of placing ten separate orders.",
         ["Thank you for the introduction. It made the quarter.",
          "We noticed the extra help last month. This is a small thank-you.",
          "Grateful you hosted us. Enjoy these with coffee.",
          "Thanks for looking after things while we were away."],
         "Put the recipient's name on the form so the card is not generic. We pass your wording on. We do not invent a message if you leave the note blank, and we do not add a bakery name.",
         [("Can I send thank-you cookies to more than one address?",
           "Yes. One box is one address. For several Toronto addresses, send a spreadsheet. The Client Gift Pack covers ten City of Toronto addresses when that package fits the list."),
          ("Who writes the card?",
           "You do. Put the exact wording on the quote form. We do not add a line you did not write."),
          ("Can the box be nut-free?",
           "Ask on the form. On request we source from a dedicated nut-free bakery. Allergen information always comes from the bakery's own labels. We cannot guarantee against cross-contact.")]),
        ("get-well-cookies-toronto", "Get well cookies",
         "Get Well Cookies Toronto | Toronto Cookies",
         "Get well cookies in Toronto: a $59 box of 6 cookies and a short card, delivered to one address. What to write, when to send it, and a free quote.",
         "Get well cookies in Toronto",
         "A small box is enough when someone is ill or recovering. The $59 single gift box is six gourmet cookies and a short card, delivered to one City of Toronto address. Cookies are a visit you can send. They are not medicine, and we do not claim they help anyone get better.",
         "What to send",
         "Choose the single box, not a tray, unless you know a household wants to share. Skip a loud design. A plain card and a simple assortment is the whole gift. If the person is in hospital, send it to the home address they asked you to use, not to a ward, unless they have told you the hospital accepts food deliveries. Put any dietary limit on the form before we place anything.",
         ["Thinking of you. No need to reply.",
          "Wishing you a quiet week and something sweet with tea.",
          "The team is covering your desk. Rest.",
          "A small treat for whenever you feel like it."],
         "Short is better. Do not joke about the illness unless you know that is welcome. We print the words you send and nothing extra.",
         [("Can I send get-well cookies to a hospital?",
           "Only if the recipient has told you that address accepts a food delivery. Otherwise use their home. Tell us on the form and we will confirm before anything is ordered."),
          ("How soon can it arrive in Toronto?",
           "Tell us the date. We confirm what a licensed Toronto bakery can still do. We do not promise same-day delivery on this page."),
          ("What if they cannot eat nuts?",
           "Say so on the form. On request we source from a dedicated nut-free bakery. The bakery's own label is the allergen information. We cannot guarantee against cross-contact.")]),
        ("birthday-cookies-toronto", "Birthday cookies",
         "Birthday Cookies Toronto | Toronto Cookies",
         "Birthday cookies in Toronto: a $59 gift box of 6 cookies and a card, delivered to a home or office. Message ideas, timing, and a free quote.",
         "Birthday cookies in Toronto",
         "Send a birthday box to a home or an office without turning it into a production. The $59 single gift box is six gourmet cookies and a card, delivered to one City of Toronto address.",
         "What to send",
         "One box suits one person. If the birthday is a desk drop, put the office address, the company name, and any reception instructions on the form. If it is a family birthday, use the home address and say whether a neighbour can take it in. A tray is for a group in one room. A list of birthdays across the year is a spreadsheet: send the dates and addresses together and we will quote the batch.",
         ["Happy birthday. Glad you are on this team.",
          "Another year, and the good coffee is still on us. Enjoy these.",
          "Happy birthday from all of us on the project.",
          "Hope the day has at least one unrushed hour."],
         "Use their name. If you do not know whether they want a joke, skip the joke. We do not add ages, and we do not add a bakery slogan.",
         [("Can you deliver birthday cookies to an office?",
           "Yes, to one Toronto office address. Add the company name and any note for reception so the box is not turned away."),
          ("Can I schedule more than one birthday?",
           "Yes. Send the names, dates and addresses. We confirm each delivery before you pay."),
          ("Do you name the bakery on the card?",
           "No. The card is your message. We do not print a bakery name unless you wrote one, and we do not invent one.")]),
        ("sympathy-cookies-toronto", "Sympathy cookies",
         "Sympathy Cookies Toronto | Toronto Cookies",
         "Sympathy cookies in Toronto: a quiet $59 gift box of 6 cookies and a short card, delivered to one address. What to write, and a free quote.",
         "Sympathy cookies in Toronto",
         "When you are not sure a visit is welcome, a small box and a short card can stand in for it. The $59 single gift box is six gourmet cookies and a card, delivered to one City of Toronto address. Keep it plain. This is not a celebration order.",
         "What to send",
         "Send one box to the household, not a stack of branded cookies and not a logo. If you are sending on behalf of an office, say so in the card in one line and leave the rest quiet. Do not ask us to time a delivery to a funeral or a visitation unless the family has given you that instruction in writing. A home address on a calm day is the usual request. If you are unsure, write that on the form and we will not guess.",
         ["We are thinking of you and your family.",
          "With sympathy, and no need to write back.",
          "A small thing for a hard week.",
          "From all of us at the office, with care."],
         "Do not use jokes, exclamation marks, or 'at least'. We print only the lines you provide.",
         [("Is a cookie box appropriate as a sympathy gift?",
           "Many people send food so the household does not have to cook. If you are unsure it is welcome, ask someone close to the family before you order. We will not suggest a message for you."),
          ("Can you avoid festive packaging?",
           "Say 'plain packaging' on the form. We pass that to the bakery and confirm what they can do before you pay."),
          ("Can the box be nut-free?",
           "Ask on the form. On request we source from a dedicated nut-free bakery. Allergen details come from the bakery's label. We cannot guarantee against cross-contact.")]),
        ("congratulations-cookies-toronto", "Congratulations cookies",
         "Congratulations Cookies Toronto | Toronto Cookies",
         "Congratulations cookies in Toronto: a $59 gift box of 6 cookies and a card for a new job, home, or baby. Timing, message ideas, and a free quote.",
         "Congratulations cookies in Toronto",
         "A new job, a new home, a new baby, or a closed deal is a clean reason to send cookies. The $59 single gift box is six gourmet cookies and a card, delivered to one City of Toronto address.",
         "What to send",
         "One box is enough for one person or one household. For a new home, use the new address only once they are actually there, and say if a concierge or a side door is involved. For a new baby, keep the card about the parents. For a promotion, the office address works if reception will accept food. If you are congratulating a whole client list, that is a spreadsheet, not five separate guesses: use the quote form and the Client Gift Pack when ten Toronto addresses is the right size.",
         ["Congratulations on the new role. Well earned.",
          "Welcome home. Hope the first week is kind.",
          "Congratulations to all three of you.",
          "The deal is done. Enjoy these."],
         "Name the occasion in one line so the box makes sense if someone else opens the door. We do not add confetti language you did not write.",
         [("Can you deliver congratulations cookies to a new house?",
           "Yes, to one City of Toronto address. Tell us about a concierge, a buzzer, or a date before they move in, and we confirm it before you pay."),
          ("Can I send the same note to several people?",
           "Yes. One shared sentence is fine, with each person's name. Send the list. Different addresses are quoted, including the ten-box Client Gift Pack when it fits."),
          ("Will you promise a flavour or a bakery?",
           "No. We match the order to a licensed Toronto bakery and confirm the assortment with you. The cookies are baked fresh by that bakery. We do not name the bakery until that confirmation.")]),
        ("holiday-cookies-toronto", "Holiday cookies",
         "Holiday Cookies Toronto | Toronto Cookies",
         "Holiday cookies in Toronto: a $59 box of 6 cookies and a note, or a bigger $129 box. Order by Dec 9, 2026 for delivery by Dec 18.",
         "Holiday cookies in Toronto",
         "Send a holiday box to someone in the city without a group order. The $59 gift box is six cookies and a note, delivered to one Toronto address. A bigger box of 24 to 30 cookies is $129 if they will share it.",
         "What to send",
         "For one person, choose the $59 box. For a household, the $129 box is the one that gets passed around the table. Write a short holiday note in your own words. Order by Wednesday, December 9, 2026 for delivery by Friday, December 18, 2026. That is the published deadline. Later dates depend on the bakery and are confirmed before you pay. If you are sending to many clients, that is a corporate order, not this page.",
         ["Warm wishes for the holidays.",
          "Thinking of you this December.",
          "A little sweetness for your table.",
          "Happy holidays from our kitchen table to yours."],
         "Keep the note short. We print what you write. We do not add a bakery name.",
         [("When do holiday cookie gifts need to be ordered?",
           "Order by Wednesday, December 9, 2026 for delivery by Friday, December 18, 2026. After that, we can only confirm what a bakery still has room for, and we do that before you pay."),
          ("Is the bigger box a different kind of cookie?",
           "It is more cookies: 24 to 30, for sharing, at $129. The $59 box is six cookies for one person. Both are delivered to one Toronto address."),
          ("Can the box be nut-free?",
           "Ask on the form. On request we source from a dedicated nut-free bakery. Allergen information always comes from the bakery's own labels. We cannot guarantee against cross-contact.")]),
        ("just-because-cookies-toronto", "Just because",
         "Just Because Cookies Toronto | Toronto Cookies",
         "Just-because cookies in Toronto: a $59 box of 6 cookies and a personal note, delivered to one address. No occasion required.",
         "Just-because cookies in Toronto",
         "You do not need a birthday. A box of cookies and a note is a complete reason. The $59 gift box is six cookies, delivered to one person in Toronto.",
         "What to send",
         "The $59 box is the one for a single person: a friend, a neighbour, someone you miss. If the household will share, the $129 box holds 24 to 30 cookies. Write why you thought of them, even if the reason is small. Put the address, a buzzer code if there is one, and whether a neighbour can take the box. We confirm the bakery and the day before you pay.",
         ["I saw these and thought of you.",
          "No reason. I hope your week is kinder.",
          "A small delivery, just because.",
          "You have been on my mind."],
         "A plain sentence is enough. We do not dress it up, and we do not invent a message if you leave the note blank.",
         [("Do I need an occasion?",
           "No. Tell us the person, the address, and the note. That is the order."),
          ("How fast can it arrive?",
           "Tell us the date you have in mind. We confirm what a licensed Toronto bakery can do. This is not a same-day promise."),
          ("Can the box be nut-free?",
           "Ask on the form. On request we source from a dedicated nut-free bakery. Allergen information always comes from the bakery's own labels. We cannot guarantee against cross-contact.")]),
        ("cookies-for-family-in-toronto", "Family in Toronto",
         "Send Cookies to Family in Toronto | Toronto Cookies",
         "Send cookies to family in Toronto from anywhere. A $59 box of 6 cookies and your note, delivered to their address. You do not have to be in the city.",
         "Cookies for family in Toronto",
         "You can be in another city and still put a box on their table. The $59 gift box is six cookies and a note, delivered to one Toronto address. You do not have to be here to send it.",
         "What to send",
         "Use their home address, and say who should take the box in if they are out: a partner, a neighbour, a buzzer code. The note can be from you, even if the delivery is local and you are not. The $59 box is for one person. The $129 box is 24 to 30 cookies when the whole household will share. We confirm the bakery and the day before you pay. For the 2026 holidays, order by Wednesday, December 9 for delivery by Friday, December 18.",
         ["From far away, with love.",
          "Wish I were at the table. These will have to do.",
          "A taste of home, from me.",
          "For Sunday. I will call."],
         "Put your name in the note so they know it is from you and not a mystery box. We print your words only.",
         [("Do I have to live in Toronto to send this?",
           "No. You need their Toronto address. Delivery inside the city is included in the $59 and $129 prices. Elsewhere in the GTA is quoted."),
          ("What if they are not home?",
           "Tell us a backup: a buzzer code, a partner, or a neighbour. We do not leave the box somewhere you did not name."),
          ("Can the box be nut-free?",
           "Ask on the form. On request we source from a dedicated nut-free bakery. Allergen information always comes from the bakery's own labels. We cannot guarantee against cross-contact.")]),
    ]
    out = {}
    for slug, name, title, desc, h1, lede, h2, what, ideas, note, faqs in specs:
        items = "".join(f"<li>{e(line)}</li>" for line in ideas)
        path = "/" + slug + "/"
        body = f"""<p class="crumbs"><a href="/">Home</a> › {e(name)}</p>
<div class="product-intro">
<figure class="product-photo"><img src="/assets/gourmet-gift-box.webp" alt="A gift box of cookies with a card, for delivery in Toronto" width="358" height="358" fetchpriority="high" decoding="async"></figure>
<div>
<h1>{e(h1)}</h1>
<p class="lede">{e(lede)}</p>
<p class="price">$59<span> CAD</span></p>
<div class="buy"><a class="btn" href="/order/?package=single-gift" data-track="quote_cta_clicked" data-package="single-gift">Send this box</a></div>
</div>
</div>
<h2>{e(h2)}</h2>
<p>{e(what)}</p>
<h2>Card message ideas</h2>
<p>These are starting lines you can edit. They are not reviews, and they are not claims about what anyone felt when a box arrived.</p>
<ul>{items}</ul>
<p>{e(note)}</p>
<h2>Delivery timing in Toronto</h2>
<p>{e(delivery)}</p>
<p>{e(allergen)}</p>
<h2>Questions</h2>
{faq_html(faqs)}
<p class="after-list"><a class="btn" href="/order/?package=single-gift" data-track="quote_cta_clicked" data-package="single-gift">Send this box</a></p>"""
        out[slug + "/index.html"] = page(path, title, desc, body, [faq_schema(faqs)],
            [("/", "Home"), (path, name)])
    return out

def build_pages():
    out = {}
    boxes = [next(p for p in PACKAGES if p["id"] == i) for i in ("single-gift", "office-tray")]
    box_cards = "\n".join(card(p, show_pay=False) for p in boxes)
    cards = "\n".join(card(p) for p in PACKAGES)

    # Home
    body = f"""<section class="hero"><div class="wrap hero-grid">
<div>
<h1>Send a box of cookies to someone in Toronto</h1>
<p class="lede">Pick a box, add a note, and we deliver it fresh from a local bakery.</p>
<p class="cta-row"><a class="btn" href="#boxes">Choose a box</a></p>
<p class="fine"><a href="/corporate-cookie-gifts-toronto/">Sending to a lot of people? Corporate orders</a></p>
</div>
<figure class="hero-visual"><img src="{HERO['src']}" srcset="{HERO['srcset']}" sizes="{HERO['sizes']}" alt="{e(HERO['alt'])}" width="{HERO['w']}" height="{HERO['h']}" fetchpriority="high" decoding="async"></figure>
</div></section>
<section class="proof" aria-label="Ordering facts"><div class="wrap">
<p>Baked fresh by a licensed Toronto bakery · Order by {CONFIG["ORDER_BY"]} for delivery by {CONFIG["DELIVER_BY"]}</p>
</div></section>
<section id="boxes" class="band"><div class="wrap">
<h2>Choose a box</h2>
<p class="section-lead">One person, one address, one note. City of Toronto delivery is included.</p>
<div class="grid grid-boxes">{box_cards}</div>
</div></section>
<section class="band" id="occasions"><div class="wrap">
<h2>Send cookies for any occasion</h2>
<p class="section-lead">The $59 box is six cookies and your note. Start with the reason.</p>
<ul class="link-row">
<li><a href="/birthday-cookies-toronto/">Birthdays</a></li>
<li><a href="/thank-you-cookies-toronto/">Thank-you</a></li>
<li><a href="/get-well-cookies-toronto/">Get well</a></li>
<li><a href="/sympathy-cookies-toronto/">Sympathy</a></li>
<li><a href="/congratulations-cookies-toronto/">Congratulations</a></li>
<li><a href="/holiday-cookies-toronto/">Holidays</a></li>
<li><a href="/just-because-cookies-toronto/">Just because</a></li>
<li><a href="/cookies-for-family-in-toronto/">Family in Toronto</a></li>
</ul>
</div></section>
<section class="how"><div class="wrap">
<h2>How it works</h2>
<ol class="steps steps-3">
<li><h3>Choose a box</h3><p>Six cookies for one person, or 24 to 30 if they will share.</p></li>
<li><h3>Add a note</h3><p>Their name, the address, the day, and what the card should say.</p></li>
<li><h3>We deliver</h3><p>A Toronto bakery bakes. We add your note and bring the box. You pay only after we confirm the day and the price.</p></li>
</ol>
</div></section>
<section class="deadline"><div class="wrap">{DEADLINE}</div></section>
<section class="faq-teaser"><div class="wrap">
<h2>Common questions</h2>
{faq_html([FAQ[0], FAQ[3], FAQ[8], FAQ[7]])}
<p class="after-list"><a class="text-link" href="/faq/">All questions</a></p>
</div></section>"""
    home_faq = [FAQ[0], FAQ[3], FAQ[8], FAQ[7]]
    out["index.html"] = page("/", "Cookie Gifts Delivered in Toronto | Toronto Cookies",
        "Pick a box, add a note, and we deliver fresh cookies from a Toronto bakery. $59 for six cookies, or $129 for a bigger box. Order by Dec 9 for delivery by Dec 18.",
        body, [faq_schema(home_faq)] + [product_schema(p) for p in boxes],
        preload=HERO["src"], bleed=True, preload_srcset=HERO["srcset"], preload_sizes=HERO["sizes"])

    # Corporate hub
    body = f"""<h1>Corporate cookie gifts in Toronto</h1>
<p class="lede"><strong>The easiest way to send cookie gifts to Toronto clients and staff:</strong> choose a package ($59 single gift, $129 office tray, $590 for ten clients, or custom logo cookies), send one list, and Toronto Cookies coordinates a licensed Toronto bakery, personalized cards and delivery to every address.</p>
{DEADLINE}
<h2>Packages</h2>
<div class="grid">{cards}</div>
<h2>Popular uses</h2>
<ul>
<li><strong>Client appreciation:</strong> law, accounting, real estate, wealth and agency teams thanking top accounts before the holidays.</li>
<li><strong>Employee gifts:</strong> boxes sent to remote and hybrid staff at home.</li>
<li><strong>Office holiday party:</strong> a tray for the team, timed to your event.</li>
<li><strong>Branded moments:</strong> logo cookies for launches, conferences and year-end mailers.</li>
</ul>
<h2>What it costs</h2>
<table><thead><tr><th>Package</th><th>Price (CAD)</th><th>Recipients</th></tr></thead><tbody>
<tr><td><a href="/client-cookie-gift-pack-toronto/">Client gift pack</a></td><td>$590</td><td>10 addresses</td></tr>
<tr><td><a href="/holiday-cookie-gift-box-toronto/">Single holiday gift</a></td><td>$59</td><td>1 address</td></tr>
<tr><td><a href="/office-cookie-tray-toronto/">Office tray (24–30 cookies)</a></td><td>$129</td><td>1 office</td></tr>
<tr><td><a href="/logo-cookies-toronto/">Custom logo cookies</a></td><td>Bakery cost + 20%, min $79</td><td>Any</td></tr>
</tbody></table>
<p>City of Toronto delivery included. GTA quoted. <a href="/custom-cookie-prices-toronto/">How these compare with Toronto bakery prices</a>.</p>
<p><a class="btn" href="/order/" data-track="hub_cta_clicked">Get a free quote</a></p>
<h2>Questions</h2>{faq_html(FAQ[1:7])}"""
    out["corporate-cookie-gifts-toronto/index.html"] = page("/corporate-cookie-gifts-toronto/",
        "Corporate Cookie Gifts Toronto: Clients & Staff | Toronto Cookies",
        "Send corporate cookie gifts to Toronto clients and staff: $59 single gifts, $129 office trays, $590 for 10 clients, custom logo cookies. One list, every address.",
        body, [faq_schema(FAQ[1:7])], [("/", "Home"), ("/corporate-cookie-gifts-toronto/", "Corporate cookie gifts")])

    # Package pages
    for p in PACKAGES:
        path = "/" + p["slug"] + "/"
        pfaq = [FAQ[3], FAQ[7], FAQ[8], FAQ[5]]
        if p["id"] == "logo-cookies":
            pfaq = [FAQ[6], FAQ[3], FAQ[7], FAQ[8]]
        inc = "".join(f"<li>{e(i)}</li>" for i in p["includes"])
        pay_html = pay_button(p)
        pay_block = f'<p class="after-list">{pay_html}</p>\n' if "buy.stripe.com" in pay_html else ""
        body = f"""<div class="product-intro">
<figure class="product-photo"><img src="{p['image']}" alt="{e(p['alt'])}" width="{p['iw']}" height="{p['ih']}" fetchpriority="high" decoding="async"><figcaption class="fine">Final bakery selection is confirmed in your quote.</figcaption></figure>
<div>
<p class="crumbs"><a href="/">Home</a> › <a href="/corporate-cookie-gifts-toronto/">Corporate gifts</a> › {e(p['name'])}</p>
<h1>{e(p['kw'])}</h1>
<p class="lede"><strong>{e(p['name'])}: {e(p['price_label'])} CAD.</strong> {e(p['short'])}</p>
<div class="buy"><a class="btn" href="/order/?package={p['id']}" data-track="quote_cta_clicked" data-package="{p['id']}">{"Send this box" if p["id"] in ("single-gift", "office-tray") else "Get a free quote"}</a></div>
{DEADLINE}
</div>
</div>
<h2>What's included</h2><ul>{inc}</ul>
<h2>Best for</h2><p>{e(p['best_for'])}</p>
<h2>How ordering works</h2>
<ol class="order-steps"><li>Send the order form (2 minutes).</li><li>We confirm the bakery, date and final price within one business day.</li><li>You pay by card through a secure Stripe link. Nothing is ordered before payment.</li><li>We place the order, add cards and confirm delivery.</li></ol>
{pay_block}<h2>Questions</h2>{faq_html(pfaq)}
<p class="after-list">Other packages: {' · '.join(f'<a href="/{q["slug"]}/">{e(q["name"])}</a>' for q in PACKAGES if q is not p)}</p>"""
        title = {"single-gift": "Cookie Gift Box Delivered in Toronto ($59) | Toronto Cookies",
                 "office-tray": "Bigger Cookie Box Delivered in Toronto ($129) | Toronto Cookies",
                 "client-gift-pack": "Client Cookie Gifts Toronto: 10 Boxes, 10 Addresses ($590)",
                 "logo-cookies": "Custom Logo Cookies Toronto for Corporate Gifts | Toronto Cookies"}[p["id"]]
        desc = p["short"][:155].rsplit(" ", 1)[0] + "."
        out[p["slug"] + "/index.html"] = page(path, title, desc, body, [product_schema(p), faq_schema(pfaq)],
            [("/", "Home"), ("/corporate-cookie-gifts-toronto/", "Corporate cookie gifts"), (path, p["name"])],
            preload=p["image"])

    # Order / inquiry form
    opts = "".join(f'<option value="{p["id"]}">{e(p["name"])} ({e(p["price_label"])})</option>' for p in PACKAGES)
    body = f"""<h1>Send a box</h1>
<p class="lede">One person is enough. Tell us the box, the note, and the address. We confirm the bakery and the day before you pay. <strong>You are not charged until you approve.</strong></p>
{DEADLINE}
<form class="order" action="https://formsubmit.co/{CONFIG['ORDER_EMAIL']}" method="POST" data-track-form="quote_submitted">
<input type="hidden" name="_subject" value="New Toronto Cookies order request">
<input type="hidden" name="_next" value="{BASE}/thanks/">
<input type="hidden" name="_template" value="table">
<input type="text" name="_honey" class="hp" tabindex="-1" autocomplete="off">
<label>Box<select name="package" id="package" required><option value="">Choose one</option>{opts}<option value="not-sure">Not sure yet, help me choose</option></select></label>
<label>Your name<input name="name" autocomplete="name" required></label>
<label>Email<input type="email" name="email" autocomplete="email" required></label>
<label>Phone (optional)<input type="tel" name="phone" autocomplete="tel"></label>
<label>Who is it for, and what should the note say?<textarea name="notes" rows="4" placeholder="Their name, and the card message" required></textarea></label>
<label>How many people?<input name="quantity" value="1" placeholder="1"></label>
<label>Delivery date<input type="date" name="delivery_date" min="2026-11-24"></label>
<label>Delivery area<select name="area"><option>City of Toronto</option><option>Elsewhere in the GTA</option><option>Mix of both</option></select></label>
<label>Dietary needs<select name="dietary"><option>None</option><option>Nut-free</option><option>Vegan</option><option>Other (add below)</option></select></label>
<label>Company, only if this is a corporate order<input name="company" autocomplete="organization"></label>
<label>Budget, optional<input name="budget" placeholder="Usually $59 or $129"></label>
<button class="btn" type="submit">Send my request</button>
<p class="small">Prefer email? Write to <a href="mailto:{CONFIG['ORDER_EMAIL']}?subject=Cookie%20gift%20order">{CONFIG['ORDER_EMAIL']}</a>. We use your details only to handle this order.</p>
</form>"""
    out["order/index.html"] = page("/order/", "Send Cookie Gifts in Toronto | Toronto Cookies",
        "Send one box of cookies in Toronto. Add a note and an address. We confirm the bakery and the day before you pay.",
        body, [], [("/", "Home"), ("/order/", "Order")])

    out["thanks/index.html"] = page("/thanks/", "Thanks, we've got your request | Toronto Cookies",
        "Thanks for your Toronto Cookies request.",
        """<h1 id="thx-h">Thanks, your request is in</h1><p class="lede" id="thx-p">We'll reply within one business day with the bakery, delivery date, final price and a secure payment link. Nothing is ordered until you approve and pay.</p><p><a href="/">Back to home</a></p>
<script>(function(){var m=location.search.match(/[?&]paid=([\\w-]+)/);
if(m){document.getElementById('thx-h').textContent='Payment received, thank you!';
document.getElementById('thx-p').textContent='Your receipt is on its way by email. Within one business day we will email you to confirm the bakery, delivery date and any recipient details, then place your order.';}
window.addEventListener('load',function(){if(window.posthog){posthog.capture(m?'order_paid_thanks_viewed':'quote_thanks_viewed',{package:m?m[1]:null});}});})();</script>""", [])

    # FAQ
    out["faq/index.html"] = page("/faq/", "Cookie Gift FAQ: Prices, Deadlines and Delivery in Toronto",
        "Answers about sending cookie gifts in Toronto: the $59 box, the $129 bigger box, the Dec 9 holiday deadline, delivery, and payment.",
        "<h1>Frequently asked questions</h1>" + faq_html(FAQ) + "<p class='after-list'><a class='btn' href='/#boxes'>Choose a box</a></p>",
        [faq_schema(FAQ)], [("/", "Home"), ("/faq/", "FAQ")])

    # About
    out["about/index.html"] = page("/about/", "About Toronto Cookies | Cookie Gifts from Local Bakeries",
        "Toronto Cookies sends cookie gifts in the city. You pick a box and write a note. A licensed local bakery bakes, and we deliver.",
        """<h1>About Toronto Cookies</h1>
<p class="lede">Toronto Cookies is for sending a box of cookies to someone in the city. You pick the box and write the note. A licensed Toronto bakery bakes it, and we deliver.</p>
<p>Baked fresh by a licensed Toronto bakery. Offices that need a long list can still use the <a href="/corporate-cookie-gifts-toronto/">corporate order</a>. Questions from Toronto bakeries are welcome at the email below.</p>""",
        [{"@type": "AboutPage", "url": BASE + "/about/", "about": {"@id": BASE + "/#org"}}], [("/", "Home"), ("/about/", "About")])

    # Guide: deadlines (AEO)
    g = "/guides/holiday-cookie-gift-deadlines-toronto-2026/"
    body = f"""<p class="crumbs"><a href="/">Home</a> › Guides › 2026 holiday deadlines</p>
<h1>When to order holiday cookie gifts in Toronto (2026 deadlines)</h1>
<p class="lede"><strong>Short answer:</strong> for corporate cookie gifts in Toronto, order by {CONFIG['ORDER_BY']} to have them delivered by {CONFIG['DELIVER_BY']}, before most offices close for the holidays. Custom logo cookies need more lead time: aim for 2 weeks, although some Toronto bakeries offer 48-hour rush printing for a fee of about 20%.</p>
<table><thead><tr><th>What you're sending</th><th>Typical lead time</th><th>Order by (for Dec 18 delivery)</th></tr></thead><tbody>
<tr><td>Gourmet cookie gift boxes</td><td>2–5 business days</td><td>Dec 9–11</td></tr>
<tr><td>Office trays for a party</td><td>3–5 business days</td><td>3–5 days before the event</td></tr>
<tr><td>10+ boxes to different addresses</td><td>5–7 business days</td><td>Dec 9</td></tr>
<tr><td>Printed logo cookies</td><td>3–9 business days (48h rush at some bakeries)</td><td>Dec 4–8</td></tr>
<tr><td>Hand-iced custom designs</td><td>1–3 weeks</td><td>As early as possible</td></tr>
</tbody></table>
<h2>Why December fills up fast</h2>
<p>Toronto bakeries run limited holiday batches and cap custom orders in December, and courier slots get tight in the week before the holidays. Booking early protects both your date and your choice of bakery.</p>
<h2>Checklist before you order</h2>
<ul><li>Recipient list with names, addresses and buzzer codes</li><li>Card message (one for all, or personalized)</li><li>Dietary needs (nut-free offices, vegan recipients)</li><li>Budget per recipient</li><li>Logo file (SVG or high-res PNG) for logo cookies</li></ul>
<p><a class="btn" href="/order/">Book your holiday cookie gifts</a></p>
<p class="small">Lead times are based on Toronto bakeries' published policies, checked November 23, 2026.</p>"""
    out["guides/holiday-cookie-gift-deadlines-toronto-2026/index.html"] = page(g,
        "When to Order Holiday Cookie Gifts in Toronto: 2026 Deadlines",
        "Order corporate cookie gifts in Toronto by Dec 9, 2026 for delivery by Dec 18. Lead times for gift boxes, office trays, multi-address and logo cookies.",
        body, [{"@type": "Article", "headline": "When to order holiday cookie gifts in Toronto (2026 deadlines)",
                "datePublished": TODAY, "dateModified": TODAY, "author": {"@id": BASE + "/#org"},
                "publisher": {"@id": BASE + "/#org"}, "mainEntityOfPage": BASE + g, "image": BASE + "/assets/logo.png"},
               faq_schema([FAQ[3]])], [("/", "Home"), (g, "2026 holiday cookie gift deadlines")])

    # Guide: price guide (AEO)
    g = "/custom-cookie-prices-toronto/"
    body = f"""<p class="crumbs"><a href="/">Home</a> › Toronto cookie price guide</p>
<h1>How much do custom and gift cookies cost in Toronto? (2026 price guide)</h1>
<p class="lede"><strong>Short answer:</strong> in Toronto, hand-decorated custom sugar cookies usually cost about $54 to $120 per dozen. Printed logo cookies run about $3.50 to $5 each at volume (often 50 minimum), and gourmet cookie gift boxes cost about $33 to $66 for 6 to 25 cookies.</p>
<table><thead><tr><th>Type</th><th>Typical Toronto price (CAD)</th><th>Minimums / notes</th></tr></thead><tbody>
<tr><td>Custom decorated sugar cookies (simple)</td><td>$54–$85 per dozen</td><td>Often 1–1.5 dozen minimum</td></tr>
<tr><td>Custom decorated sugar cookies (detailed)</td><td>$72–$120+ per dozen</td><td>Metallic or florals cost more</td></tr>
<tr><td>Printed logo cookies</td><td>$3.49–$4.99 each</td><td>Usually 50 per design</td></tr>
<tr><td>Logo cookie gift box (6)</td><td>about $25–$45</td><td>Holiday editions sell out</td></tr>
<tr><td>Gourmet cookie gift box (6)</td><td>about $33–$48</td><td>Same-day delivery at some bakeries</td></tr>
<tr><td>Gourmet cookie gift box (18–25)</td><td>about $54–$66</td><td>Plus delivery</td></tr>
<tr><td>Cookie towers and baskets</td><td>about $70–$225</td><td>Premium client gifts</td></tr>
</tbody></table>
<h2>What drives the price</h2>
<ul><li><strong>Design complexity:</strong> colours, shapes, lettering and metallic details.</li><li><strong>Packaging:</strong> individual heat-sealing, boxes, ribbons and cards.</li><li><strong>Rush:</strong> under one week's notice often adds up to 20%.</li><li><strong>Delivery:</strong> multiple addresses add courier cost per stop.</li></ul>
<h2>Where Toronto Cookies fits</h2>
<p>Our packages bundle the cookies, card and City of Toronto delivery into one price: <a href="/holiday-cookie-gift-box-toronto/">$59 single gift</a>, <a href="/office-cookie-tray-toronto/">$129 office tray</a>, <a href="/client-cookie-gift-pack-toronto/">$590 for ten clients</a>. <a href="/logo-cookies-toronto/">Logo cookies</a> are the bakery's quote plus 20% (minimum $79).</p>
<p class="small">Ranges compiled from Toronto bakeries' public price lists, checked November 23, 2026. Prices change; confirm before ordering.</p>"""
    pfaq = [("How much do custom cookies cost per dozen in Toronto?",
             "Most Toronto custom cookie bakers charge about $54 to $85 per dozen for simple designs and $72 to $120 or more per dozen for detailed designs, as of November 2026."),
            ("How much are logo cookies in Toronto?",
             "Printed logo cookies typically cost $3.49 to $4.99 each at volume in Toronto, usually with a 50-cookie minimum per design.")]
    out["custom-cookie-prices-toronto/index.html"] = page(g,
        "Custom Cookie Prices in Toronto (2026): Per Dozen, Logo & Gift Boxes",
        "Toronto custom cookies cost about $54–$120 per dozen; logo cookies $3.49–$4.99 each; gift boxes $33–$66. 2026 price guide with minimums and lead times.",
        body, [{"@type": "Article", "headline": "How much do custom and gift cookies cost in Toronto? (2026 price guide)",
                "datePublished": TODAY, "dateModified": TODAY, "author": {"@id": BASE + "/#org"},
                "publisher": {"@id": BASE + "/#org"}, "mainEntityOfPage": BASE + g, "image": BASE + "/assets/logo.png"},
               faq_schema(pfaq)], [("/", "Home"), (g, "Toronto cookie price guide")])

    # 404
    out["404.html"] = page("/404.html", "Page not found | Toronto Cookies", "This page doesn't exist.",
        "<h1>That page crumbled</h1><p>Try the <a href='/'>home page</a>, our <a href='/corporate-cookie-gifts-toronto/'>corporate gifts</a> or <a href='/order/'>order form</a>.</p>", [])
    # Occasion landing pages
    niche_pages = [
     [
      "employee-appreciation-cookies-toronto",
      "Employee appreciation cookies",
      "Employee appreciation cookies in Toronto | Toronto Cookies",
      "Send individual recognition gifts to employees at home, or cater a team celebration in the office.",
      "<div class=\"occasion-page\" data-occasion-planner>\n<script type=\"application/json\" data-planner-config>{\"slug\":\"employee-appreciation-cookies-toronto\",\"name\":\"Employee appreciation cookies\",\"holiday\":false,\"countLabel\":\"Employees\",\"start\":25,\"formats\":[{\"label\":\"Recognition gift box\",\"model\":\"box\",\"pic\":0,\"detail\":\"6 cookies and an individual card\",\"usage\":\"Work anniversaries, promotions and spot awards.\"},{\"label\":\"Team celebration tray\",\"model\":\"tray\",\"pic\":1,\"detail\":\"24–30 cookies per tray\",\"usage\":\"Project milestones and appreciation days.\"},{\"label\":\"Printed thank-you cookies\",\"model\":\"printed\",\"pic\":3,\"detail\":\"One or more cookies per employee\",\"usage\":\"Add your team logo or campaign artwork.\"}],\"personal\":[\"Individual thank-you messages\",\"Company logo\",\"Team milestone message\"],\"delivery\":[\"One office\",\"Individual home addresses\",\"Mix of office and home\"]}</script>\n<p class=\"crumbs\"><a href=\"/\">Home</a> › <a href=\"/corporate-cookie-gifts-toronto/\">Cookie gifts</a> › Employee appreciation cookies</p>\n<section class=\"occasion-hero\"><div><span class=\"occasion-eyebrow\">Toronto &amp; GTA · Order by quote</span><h1>Employee appreciation cookies in Toronto</h1><p class=\"lede\">Send individual recognition gifts to employees at home, or cater a team celebration in the office.</p><div class=\"occasion-benefits\"><span>Personalized cards &amp; designs</span><span>One or multiple addresses</span><span>No charge until you approve</span></div><div class=\"cta-row\"><a class=\"btn\" href=\"#plan-budget\">Build your order</a><a class=\"btn btn-ghost\" href=\"/order/?package=not-sure\" data-track=\"package_cta_clicked\" data-package=\"not-sure\">Request a quote</a></div></div><figure class=\"occasion-hero-media\"><img class=\"occasion-photo\" src=\"/assets/gourmet-gift-box.webp\" alt=\"Gourmet cookies in a cream gift box\" width=\"358\" height=\"358\" fetchpriority=\"high\" decoding=\"async\"><figcaption>Actual products are confirmed with your bakery quote.</figcaption></figure></section>\n<section class=\"occasion-section\"><h2>Choose a cookie format</h2><div class=\"occasion-cards\"><article class=\"occasion-card\"><img class=\"occasion-photo\" src=\"/assets/gourmet-gift-box.webp\" alt=\"Gourmet cookies in a cream gift box\" width=\"358\" height=\"358\" loading=\"lazy\" decoding=\"async\"><div class=\"occasion-card-copy\"><span class=\"occasion-eyebrow\">Order format 01</span><h3>Recognition gift box</h3><p>6 cookies and an individual card</p><p class=\"occasion-card-price\">$59 / box holiday reference</p><p class=\"occasion-muted\">Work anniversaries, promotions and spot awards.</p><a class=\"btn btn-small btn-ghost\" href=\"#plan-budget\" data-choose-format=\"0\">Configure this option</a></div></article><article class=\"occasion-card\"><img class=\"occasion-photo\" src=\"/assets/assorted-cookie-tray.webp\" alt=\"Assorted whole gourmet cookies on a platter\" width=\"358\" height=\"358\" loading=\"lazy\" decoding=\"async\"><div class=\"occasion-card-copy\"><span class=\"occasion-eyebrow\">Alternative format</span><h3>Team celebration tray</h3><p>24–30 cookies per tray</p><p class=\"occasion-card-price\">$129 / tray holiday reference</p><p class=\"occasion-muted\">Project milestones and appreciation days.</p><a class=\"btn btn-small btn-ghost\" href=\"#plan-budget\" data-choose-format=\"1\">Configure this option</a></div></article><article class=\"occasion-card\"><img class=\"occasion-photo\" src=\"/assets/printed-logo-cookies.webp\" alt=\"Printed round sugar cookies, individually wrapped\" width=\"358\" height=\"358\" loading=\"lazy\" decoding=\"async\"><div class=\"occasion-card-copy\"><span class=\"occasion-eyebrow\">Alternative format</span><h3>Printed thank-you cookies</h3><p>One or more cookies per employee</p><p class=\"occasion-card-price\">Custom quote · $79 minimum</p><p class=\"occasion-muted\">Add your team logo or campaign artwork.</p><a class=\"btn btn-small btn-ghost\" href=\"#plan-budget\" data-choose-format=\"2\">Configure this option</a></div></article></div></section>\n<section class=\"occasion-section\" id=\"plan-budget\"><div class=\"occasion-section-head\"><div><span class=\"occasion-eyebrow\">01 / Budget planner</span><h2>How much will your order cost?</h2><p>Compare formats, quantities and a target budget for an instant planning estimate.</p></div></div>\n<div class=\"occasion-tool\"><div class=\"occasion-controls\">\n<label>Cookie format<select data-field=\"format\"><option value=\"0\">Recognition gift box</option><option value=\"1\">Team celebration tray</option><option value=\"2\">Printed thank-you cookies</option></select></label>\n<div class=\"occasion-field-grid\"><label>Employees<input data-field=\"count\" type=\"number\" inputmode=\"numeric\" min=\"1\" max=\"5000\" step=\"1\" value=\"25\"></label><label data-servings-field>Cookies per person<select data-field=\"servings\"><option value=\"1\">1</option><option value=\"2\" selected>2</option><option value=\"3\">3</option><option value=\"4\">4</option></select></label></div>\n<div data-custom-price hidden><p class=\"occasion-muted\">Edit assumed bakery unit costs. These are planning inputs, not quoted prices.</p><div class=\"occasion-field-grid\"><label>Low cost / cookie ($)<input data-field=\"low\" type=\"number\" inputmode=\"decimal\" min=\"0.5\" max=\"100\" step=\".25\" value=\"3.5\"></label><label>High cost / cookie ($)<input data-field=\"high\" type=\"number\" inputmode=\"decimal\" min=\"0.5\" max=\"100\" step=\".25\" value=\"6\"></label></div><label>Planning minimum per design<input data-field=\"minimum\" type=\"number\" inputmode=\"numeric\" min=\"1\" max=\"5000\" step=\"1\" value=\"50\"></label></div>\n<label data-allowance-field>Extra packaging / delivery allowance ($)<input data-field=\"allowance\" type=\"number\" inputmode=\"decimal\" min=\"0\" max=\"50000\" step=\"1\" value=\"0\"></label>\n<label>Target total budget ($, optional)<input data-field=\"target\" type=\"number\" inputmode=\"decimal\" min=\"0\" max=\"1000000\" step=\"1\" placeholder=\"e.g. 500\" ></label>\n<p class=\"occasion-muted\">All figures in CAD, before tax. Holiday package prices are reference points for planning; year-round orders are quoted. Custom options, extra delivery and packaging may change the final price.</p>\n</div><aside class=\"occasion-result\" aria-label=\"Budget result\"><span class=\"occasion-eyebrow\">Your estimated order</span><output class=\"occasion-total\" data-out=\"total\" aria-live=\"polite\">Select your format</output><p data-out=\"unit\"></p><dl class=\"occasion-breakdown\"><div><dt>Cookies needed</dt><dd data-out=\"cookies\">–</dd></div><div><dt>Order format</dt><dd data-out=\"units\">–</dd></div><div><dt>Included allowance</dt><dd data-out=\"allowance\">–</dd></div></dl><p class=\"occasion-status\" data-out=\"status\" aria-live=\"polite\"></p><p class=\"occasion-muted\" data-out=\"note\"></p><p class=\"occasion-status occasion-recommendation\" data-out=\"recommendation\" hidden></p><a class=\"btn\" href=\"#customize-order\">Customize this order</a></aside></div></section>\n<section class=\"occasion-section\" id=\"customize-order\"><span class=\"occasion-eyebrow\">02 / Order configurator</span><h2>Customize your cookie order</h2><p>Choose packaging, artwork or card details and delivery preferences. Your request will include the configuration below. Changes to packaging or artwork are quoted; use the budget allowance to plan for extras.</p><div class=\"occasion-tool\"><div class=\"occasion-controls\">\n<label>Packaging<select data-field=\"packaging\"><option value=\"Recommended for selected format\">Recommended for selected format</option><option>Individually wrapped</option><option>Gift box with ribbon</option><option>Shared tray</option><option>Custom label or branded packaging</option></select></label><label>Personalization<select data-field=\"personal\"><option value=\"No personalization\">No personalization</option><option>Individual thank-you messages</option><option>Company logo</option><option>Team milestone message</option></select></label>\n<label>Delivery preference<select data-field=\"delivery\"><option>One office</option><option>Individual home addresses</option><option>Mix of office and home</option></select></label>\n<div class=\"occasion-field-grid\"><label>Delivery date<input data-field=\"date\" type=\"date\"></label><label>Delivery area<select data-field=\"area\"><option>City of Toronto</option><option>Elsewhere in the GTA</option><option>Mix of both</option></select></label></div>\n<label>Card message / artwork notes (optional)<textarea data-field=\"message\" rows=\"3\" maxlength=\"300\" placeholder=\"e.g. A thank-you message, logo artwork or preferred colours\"></textarea></label>\n<label>Dietary needs<select data-field=\"dietary\"><option>None</option><option>Nut-free</option><option>Vegan</option><option>Other (add in notes)</option></select></label>\n</div><aside class=\"occasion-preview\" aria-label=\"Your customized order\"><img class=\"occasion-photo occasion-preview-photo\" src=\"/assets/gourmet-gift-box.webp\" alt=\"Gourmet cookies in a cream gift box\" width=\"358\" height=\"358\" loading=\"lazy\" decoding=\"async\"><div class=\"occasion-preview-copy\"><span class=\"occasion-eyebrow\">Your order brief · live preview</span><h3 data-out=\"preview-title\">Recognition gift box</h3><p data-out=\"preview-details\"></p><p data-out=\"preview-personal\"></p><p data-out=\"preview-date\"></p><strong data-out=\"preview-price\"></strong><p class=\"occasion-muted\">Actual design, packaging and price require confirmation.</p><a class=\"btn\" data-planner-quote href=\"/order/?package=not-sure\" data-track=\"package_cta_clicked\" data-package=\"not-sure\">Request this order</a><p class=\"occasion-muted\">Your selections carry into the quote form. No payment required.</p></div></aside></div></section>\n<section class=\"occasion-section\"><h2>Useful planning scenarios</h2><div class=\"occasion-tips\"><article><h3>25 people, one office</h3><p>At two cookies each, three trays guarantee at least 72 cookies; two may provide 48–60. Plan $387 conservatively or ask for a 50-cookie quote.</p></article><article><h3>25 people, 25 addresses</h3><p>At the $59 holiday reference, 25 boxes budget to $1,475. Each recipient can receive a different message.</p></article><article><h3>Recognition calendar</h3><p>Share work anniversaries and milestone dates in batches so we can quote a recurring schedule.</p></article></div></section>\n<section class=\"occasion-section\"><h2>Order questions</h2><details><summary>Can every employee get a different card?</summary><p>Yes, provide your list and messages with the order request.</p></details>\n<details><summary>Can we send to homes and offices?</summary><p>Provide addresses and dates. GTA delivery outside Toronto is quoted separately.</p></details>\n<details><summary>Can we add our company logo?</summary><p>Request printed or hand-decorated cookies. Typical supplier minimums are around 50 per design.</p></details>\n<details><summary>Can you accommodate allergies?</summary><p>Tell us the requirements before ordering. We confirm bakery options and cross-contact information.</p></details></section>\n<section class=\"occasion-section occasion-related\"><h2>Related cookie gifts</h2><p><a href=\"/client-appreciation-cookies-toronto/\">Client appreciation cookies</a> · <a href=\"/same-day-cookie-delivery-toronto/\">Same-day cookie delivery inquiries</a> · <a href=\"/custom-cookie-prices-toronto/\">Custom cookie pricing</a></p></section>\n<noscript><p class=\"notice\">The planner requires JavaScript. <a href=\"/order/?package=not-sure\">Request a quote directly</a>.</p></noscript>\n</div>",
      [
       [
        "Can every employee get a different card?",
        "Yes, provide your list and messages with the order request."
       ],
       [
        "Can we send to homes and offices?",
        "Provide addresses and dates. GTA delivery outside Toronto is quoted separately."
       ],
       [
        "Can we add our company logo?",
        "Request printed or hand-decorated cookies. Typical supplier minimums are around 50 per design."
       ],
       [
        "Can you accommodate allergies?",
        "Tell us the requirements before ordering. We confirm bakery options and cross-contact information."
       ]
      ]
     ],
     [
      "client-appreciation-cookies-toronto",
      "Client appreciation cookies",
      "Client appreciation cookies in Toronto | Toronto Cookies",
      "Send one client gift or coordinate a campaign across dozens of recipient addresses, with personalized cards and optional branding.",
      "<div class=\"occasion-page\" data-occasion-planner>\n<script type=\"application/json\" data-planner-config>{\"slug\":\"client-appreciation-cookies-toronto\",\"name\":\"Client appreciation cookies\",\"holiday\":false,\"countLabel\":\"Client recipients\",\"start\":10,\"formats\":[{\"label\":\"Individual client gift\",\"model\":\"box\",\"pic\":9,\"detail\":\"6 cookies per box\",\"usage\":\"A personal thank-you after a referral or renewal.\"},{\"label\":\"Multi-recipient gifting\",\"model\":\"campaign\",\"pic\":2,\"detail\":\"10 gift boxes per reference package\",\"usage\":\"Best for client lists across Toronto.\"},{\"label\":\"Logo-cookie gift\",\"model\":\"printed\",\"pic\":3,\"detail\":\"Printed artwork, wrapping options\",\"usage\":\"Create a memorable branded touch.\"}],\"personal\":[\"Different message per client\",\"Company logo\",\"Standard campaign card\"],\"delivery\":[\"Individual client addresses\",\"One client office\",\"Multiple offices\"]}</script>\n<p class=\"crumbs\"><a href=\"/\">Home</a> › <a href=\"/corporate-cookie-gifts-toronto/\">Cookie gifts</a> › Client appreciation cookies</p>\n<section class=\"occasion-hero\"><div><span class=\"occasion-eyebrow\">Toronto &amp; GTA · Order by quote</span><h1>Client appreciation cookies in Toronto</h1><p class=\"lede\">Send one client gift or coordinate a campaign across dozens of recipient addresses, with personalized cards and optional branding.</p><div class=\"occasion-benefits\"><span>Personalized cards &amp; designs</span><span>One or multiple addresses</span><span>No charge until you approve</span></div><div class=\"cta-row\"><a class=\"btn\" href=\"#plan-budget\">Build your order</a><a class=\"btn btn-ghost\" href=\"/order/?package=not-sure\" data-track=\"package_cta_clicked\" data-package=\"not-sure\">Request a quote</a></div></div><figure class=\"occasion-hero-media\"><img class=\"occasion-photo\" src=\"/assets/thank-you-cookie-box.webp\" alt=\"Cookie thank-you gift with card and ribbon\" width=\"358\" height=\"358\" fetchpriority=\"high\" decoding=\"async\"><figcaption>Actual products are confirmed with your bakery quote.</figcaption></figure></section>\n<section class=\"occasion-section\"><h2>Choose a cookie format</h2><div class=\"occasion-cards\"><article class=\"occasion-card\"><img class=\"occasion-photo\" src=\"/assets/thank-you-cookie-box.webp\" alt=\"Cookie thank-you gift with card and ribbon\" width=\"358\" height=\"358\" loading=\"lazy\" decoding=\"async\"><div class=\"occasion-card-copy\"><span class=\"occasion-eyebrow\">Order format 01</span><h3>Individual client gift</h3><p>6 cookies per box</p><p class=\"occasion-card-price\">$59 / box holiday reference</p><p class=\"occasion-muted\">A personal thank-you after a referral or renewal.</p><a class=\"btn btn-small btn-ghost\" href=\"#plan-budget\" data-choose-format=\"0\">Configure this option</a></div></article><article class=\"occasion-card\"><img class=\"occasion-photo\" src=\"/assets/ribbon-gift-boxes.webp\" alt=\"Individual gift boxes with satin ribbon\" width=\"358\" height=\"358\" loading=\"lazy\" decoding=\"async\"><div class=\"occasion-card-copy\"><span class=\"occasion-eyebrow\">Alternative format</span><h3>Multi-recipient gifting</h3><p>10 gift boxes per reference package</p><p class=\"occasion-card-price\">$590 / 10 boxes holiday reference</p><p class=\"occasion-muted\">Best for client lists across Toronto.</p><a class=\"btn btn-small btn-ghost\" href=\"#plan-budget\" data-choose-format=\"1\">Configure this option</a></div></article><article class=\"occasion-card\"><img class=\"occasion-photo\" src=\"/assets/printed-logo-cookies.webp\" alt=\"Printed round sugar cookies, individually wrapped\" width=\"358\" height=\"358\" loading=\"lazy\" decoding=\"async\"><div class=\"occasion-card-copy\"><span class=\"occasion-eyebrow\">Alternative format</span><h3>Logo-cookie gift</h3><p>Printed artwork, wrapping options</p><p class=\"occasion-card-price\">Custom quote · $79 minimum</p><p class=\"occasion-muted\">Create a memorable branded touch.</p><a class=\"btn btn-small btn-ghost\" href=\"#plan-budget\" data-choose-format=\"2\">Configure this option</a></div></article></div></section>\n<section class=\"occasion-section\" id=\"plan-budget\"><div class=\"occasion-section-head\"><div><span class=\"occasion-eyebrow\">01 / Budget planner</span><h2>How much will your order cost?</h2><p>Compare formats, quantities and a target budget for an instant planning estimate.</p></div></div>\n<div class=\"occasion-tool\"><div class=\"occasion-controls\">\n<label>Cookie format<select data-field=\"format\"><option value=\"0\">Individual client gift</option><option value=\"1\">Multi-recipient gifting</option><option value=\"2\">Logo-cookie gift</option></select></label>\n<div class=\"occasion-field-grid\"><label>Client recipients<input data-field=\"count\" type=\"number\" inputmode=\"numeric\" min=\"1\" max=\"5000\" step=\"1\" value=\"10\"></label><label data-servings-field>Cookies per person<select data-field=\"servings\"><option value=\"1\">1</option><option value=\"2\" selected>2</option><option value=\"3\">3</option><option value=\"4\">4</option></select></label></div>\n<div data-custom-price hidden><p class=\"occasion-muted\">Edit assumed bakery unit costs. These are planning inputs, not quoted prices.</p><div class=\"occasion-field-grid\"><label>Low cost / cookie ($)<input data-field=\"low\" type=\"number\" inputmode=\"decimal\" min=\"0.5\" max=\"100\" step=\".25\" value=\"3.5\"></label><label>High cost / cookie ($)<input data-field=\"high\" type=\"number\" inputmode=\"decimal\" min=\"0.5\" max=\"100\" step=\".25\" value=\"6\"></label></div><label>Planning minimum per design<input data-field=\"minimum\" type=\"number\" inputmode=\"numeric\" min=\"1\" max=\"5000\" step=\"1\" value=\"50\"></label></div>\n<label data-allowance-field>Extra packaging / delivery allowance ($)<input data-field=\"allowance\" type=\"number\" inputmode=\"decimal\" min=\"0\" max=\"50000\" step=\"1\" value=\"0\"></label>\n<label>Target total budget ($, optional)<input data-field=\"target\" type=\"number\" inputmode=\"decimal\" min=\"0\" max=\"1000000\" step=\"1\" placeholder=\"e.g. 500\" ></label>\n<p class=\"occasion-muted\">All figures in CAD, before tax. Holiday package prices are reference points for planning; year-round orders are quoted. Custom options, extra delivery and packaging may change the final price.</p>\n</div><aside class=\"occasion-result\" aria-label=\"Budget result\"><span class=\"occasion-eyebrow\">Your estimated order</span><output class=\"occasion-total\" data-out=\"total\" aria-live=\"polite\">Select your format</output><p data-out=\"unit\"></p><dl class=\"occasion-breakdown\"><div><dt>Cookies needed</dt><dd data-out=\"cookies\">–</dd></div><div><dt>Order format</dt><dd data-out=\"units\">–</dd></div><div><dt>Included allowance</dt><dd data-out=\"allowance\">–</dd></div></dl><p class=\"occasion-status\" data-out=\"status\" aria-live=\"polite\"></p><p class=\"occasion-muted\" data-out=\"note\"></p><p class=\"occasion-status occasion-recommendation\" data-out=\"recommendation\" hidden></p><a class=\"btn\" href=\"#customize-order\">Customize this order</a></aside></div></section>\n<section class=\"occasion-section\" id=\"customize-order\"><span class=\"occasion-eyebrow\">02 / Order configurator</span><h2>Customize your cookie order</h2><p>Choose packaging, artwork or card details and delivery preferences. Your request will include the configuration below. Changes to packaging or artwork are quoted; use the budget allowance to plan for extras.</p><div class=\"occasion-tool\"><div class=\"occasion-controls\">\n<label>Packaging<select data-field=\"packaging\"><option value=\"Recommended for selected format\">Recommended for selected format</option><option>Individually wrapped</option><option>Gift box with ribbon</option><option>Shared tray</option><option>Custom label or branded packaging</option></select></label><label>Personalization<select data-field=\"personal\"><option value=\"No personalization\">No personalization</option><option>Different message per client</option><option>Company logo</option><option>Standard campaign card</option></select></label>\n<label>Delivery preference<select data-field=\"delivery\"><option>Individual client addresses</option><option>One client office</option><option>Multiple offices</option></select></label>\n<div class=\"occasion-field-grid\"><label>Delivery date<input data-field=\"date\" type=\"date\"></label><label>Delivery area<select data-field=\"area\"><option>City of Toronto</option><option>Elsewhere in the GTA</option><option>Mix of both</option></select></label></div>\n<label>Card message / artwork notes (optional)<textarea data-field=\"message\" rows=\"3\" maxlength=\"300\" placeholder=\"e.g. A thank-you message, logo artwork or preferred colours\"></textarea></label>\n<label>Dietary needs<select data-field=\"dietary\"><option>None</option><option>Nut-free</option><option>Vegan</option><option>Other (add in notes)</option></select></label>\n</div><aside class=\"occasion-preview\" aria-label=\"Your customized order\"><img class=\"occasion-photo occasion-preview-photo\" src=\"/assets/thank-you-cookie-box.webp\" alt=\"Cookie thank-you gift with card and ribbon\" width=\"358\" height=\"358\" loading=\"lazy\" decoding=\"async\"><div class=\"occasion-preview-copy\"><span class=\"occasion-eyebrow\">Your order brief · live preview</span><h3 data-out=\"preview-title\">Individual client gift</h3><p data-out=\"preview-details\"></p><p data-out=\"preview-personal\"></p><p data-out=\"preview-date\"></p><strong data-out=\"preview-price\"></strong><p class=\"occasion-muted\">Actual design, packaging and price require confirmation.</p><a class=\"btn\" data-planner-quote href=\"/order/?package=not-sure\" data-track=\"package_cta_clicked\" data-package=\"not-sure\">Request this order</a><p class=\"occasion-muted\">Your selections carry into the quote form. No payment required.</p></div></aside></div></section>\n<section class=\"occasion-section\"><h2>Useful planning scenarios</h2><div class=\"occasion-tips\"><article><h3>10 clients</h3><p>The existing holiday pack is $590 for ten Toronto addresses, or $59 per recipient.</p></article><article><h3>35 clients</h3><p>Budget four ten-box packs ($2,360) if using that package, or request a tailored quote for exactly 35.</p></article><article><h3>Client gift policy</h3><p>Confirm each company&#x27;s gift limit and delivery instructions before finalizing your list.</p></article></div></section>\n<section class=\"occasion-section\"><h2>Order questions</h2><details><summary>Can I send one list instead of placing separate orders?</summary><p>Yes. Share recipient names, addresses and delivery dates after requesting a quote.</p></details>\n<details><summary>Can every gift have its own message?</summary><p>Yes, include individual wording in your recipient list.</p></details>\n<details><summary>Can we use a company logo?</summary><p>Request printed cookies or branded packaging; pricing and artwork are confirmed.</p></details>\n<details><summary>Can you deliver to several cities?</summary><p>Toronto and GTA delivery can be coordinated. Requests beyond this area need confirmation.</p></details></section>\n<section class=\"occasion-section occasion-related\"><h2>Related cookie gifts</h2><p><a href=\"/conference-cookies-toronto/\">Conference cookies</a> · <a href=\"/employee-appreciation-cookies-toronto/\">Employee appreciation cookies</a> · <a href=\"/custom-cookie-prices-toronto/\">Custom cookie pricing</a></p></section>\n<noscript><p class=\"notice\">The planner requires JavaScript. <a href=\"/order/?package=not-sure\">Request a quote directly</a>.</p></noscript>\n</div>",
      [
       [
        "Can I send one list instead of placing separate orders?",
        "Yes. Share recipient names, addresses and delivery dates after requesting a quote."
       ],
       [
        "Can every gift have its own message?",
        "Yes, include individual wording in your recipient list."
       ],
       [
        "Can we use a company logo?",
        "Request printed cookies or branded packaging; pricing and artwork are confirmed."
       ],
       [
        "Can you deliver to several cities?",
        "Toronto and GTA delivery can be coordinated. Requests beyond this area need confirmation."
       ]
      ]
     ],
     [
      "conference-cookies-toronto",
      "Conference cookies",
      "Conference cookies in Toronto | Toronto Cookies",
      "Plan the right quantity and packaging for registration desks, coffee breaks, sponsor lounges or speaker gifts.",
      "<div class=\"occasion-page\" data-occasion-planner>\n<script type=\"application/json\" data-planner-config>{\"slug\":\"conference-cookies-toronto\",\"name\":\"Conference cookies\",\"holiday\":false,\"countLabel\":\"Event attendees\",\"start\":150,\"formats\":[{\"label\":\"Individually wrapped giveaways\",\"model\":\"printed\",\"pic\":3,\"detail\":\"Custom printed cookies per attendee\",\"usage\":\"Sponsor logo, event mark or campaign artwork.\"},{\"label\":\"Coffee-break cookie trays\",\"model\":\"tray\",\"pic\":1,\"detail\":\"Shared assortment, 24–30 per tray\",\"usage\":\"Easy to serve between sessions.\"},{\"label\":\"Speaker thank-you boxes\",\"model\":\"box\",\"pic\":5,\"detail\":\"6 cookies and a card per recipient\",\"usage\":\"Order separately for speakers or hosts.\"}],\"personal\":[\"Event logo\",\"Sponsor artwork\",\"No branding\"],\"delivery\":[\"Convention centre / venue\",\"Office or hotel\",\"Multiple event locations\"]}</script>\n<p class=\"crumbs\"><a href=\"/\">Home</a> › <a href=\"/corporate-cookie-gifts-toronto/\">Cookie gifts</a> › Conference cookies</p>\n<section class=\"occasion-hero\"><div><span class=\"occasion-eyebrow\">Toronto &amp; GTA · Order by quote</span><h1>Conference cookies in Toronto</h1><p class=\"lede\">Plan the right quantity and packaging for registration desks, coffee breaks, sponsor lounges or speaker gifts.</p><div class=\"occasion-benefits\"><span>Personalized cards &amp; designs</span><span>One or multiple addresses</span><span>No charge until you approve</span></div><div class=\"cta-row\"><a class=\"btn\" href=\"#plan-budget\">Build your order</a><a class=\"btn btn-ghost\" href=\"/order/?package=not-sure\" data-track=\"package_cta_clicked\" data-package=\"not-sure\">Request a quote</a></div></div><figure class=\"occasion-hero-media\"><img class=\"occasion-photo\" src=\"/assets/printed-logo-cookies.webp\" alt=\"Printed round sugar cookies, individually wrapped\" width=\"358\" height=\"358\" fetchpriority=\"high\" decoding=\"async\"><figcaption>Actual products are confirmed with your bakery quote.</figcaption></figure></section>\n<section class=\"occasion-section\"><h2>Choose a cookie format</h2><div class=\"occasion-cards\"><article class=\"occasion-card\"><img class=\"occasion-photo\" src=\"/assets/printed-logo-cookies.webp\" alt=\"Printed round sugar cookies, individually wrapped\" width=\"358\" height=\"358\" loading=\"lazy\" decoding=\"async\"><div class=\"occasion-card-copy\"><span class=\"occasion-eyebrow\">Order format 01</span><h3>Individually wrapped giveaways</h3><p>Custom printed cookies per attendee</p><p class=\"occasion-card-price\">Custom quote · $79 minimum</p><p class=\"occasion-muted\">Sponsor logo, event mark or campaign artwork.</p><a class=\"btn btn-small btn-ghost\" href=\"#plan-budget\" data-choose-format=\"0\">Configure this option</a></div></article><article class=\"occasion-card\"><img class=\"occasion-photo\" src=\"/assets/assorted-cookie-tray.webp\" alt=\"Assorted whole gourmet cookies on a platter\" width=\"358\" height=\"358\" loading=\"lazy\" decoding=\"async\"><div class=\"occasion-card-copy\"><span class=\"occasion-eyebrow\">Alternative format</span><h3>Coffee-break cookie trays</h3><p>Shared assortment, 24–30 per tray</p><p class=\"occasion-card-price\">$129 / tray holiday reference</p><p class=\"occasion-muted\">Easy to serve between sessions.</p><a class=\"btn btn-small btn-ghost\" href=\"#plan-budget\" data-choose-format=\"1\">Configure this option</a></div></article><article class=\"occasion-card\"><img class=\"occasion-photo\" src=\"/assets/welcome-gift-box.webp\" alt=\"Gourmet cookies with a personalized card\" width=\"358\" height=\"358\" loading=\"lazy\" decoding=\"async\"><div class=\"occasion-card-copy\"><span class=\"occasion-eyebrow\">Alternative format</span><h3>Speaker thank-you boxes</h3><p>6 cookies and a card per recipient</p><p class=\"occasion-card-price\">$59 / box holiday reference</p><p class=\"occasion-muted\">Order separately for speakers or hosts.</p><a class=\"btn btn-small btn-ghost\" href=\"#plan-budget\" data-choose-format=\"2\">Configure this option</a></div></article></div></section>\n<section class=\"occasion-section\" id=\"plan-budget\"><div class=\"occasion-section-head\"><div><span class=\"occasion-eyebrow\">01 / Budget planner</span><h2>How much will your order cost?</h2><p>Compare formats, quantities and a target budget for an instant planning estimate.</p></div></div>\n<div class=\"occasion-tool\"><div class=\"occasion-controls\">\n<label>Cookie format<select data-field=\"format\"><option value=\"0\">Individually wrapped giveaways</option><option value=\"1\">Coffee-break cookie trays</option><option value=\"2\">Speaker thank-you boxes</option></select></label>\n<div class=\"occasion-field-grid\"><label>Event attendees<input data-field=\"count\" type=\"number\" inputmode=\"numeric\" min=\"1\" max=\"5000\" step=\"1\" value=\"150\"></label><label data-servings-field>Cookies per person<select data-field=\"servings\"><option value=\"1\">1</option><option value=\"2\" selected>2</option><option value=\"3\">3</option><option value=\"4\">4</option></select></label></div>\n<div data-custom-price hidden><p class=\"occasion-muted\">Edit assumed bakery unit costs. These are planning inputs, not quoted prices.</p><div class=\"occasion-field-grid\"><label>Low cost / cookie ($)<input data-field=\"low\" type=\"number\" inputmode=\"decimal\" min=\"0.5\" max=\"100\" step=\".25\" value=\"3.5\"></label><label>High cost / cookie ($)<input data-field=\"high\" type=\"number\" inputmode=\"decimal\" min=\"0.5\" max=\"100\" step=\".25\" value=\"6\"></label></div><label>Planning minimum per design<input data-field=\"minimum\" type=\"number\" inputmode=\"numeric\" min=\"1\" max=\"5000\" step=\"1\" value=\"50\"></label></div>\n<label data-allowance-field>Extra packaging / delivery allowance ($)<input data-field=\"allowance\" type=\"number\" inputmode=\"decimal\" min=\"0\" max=\"50000\" step=\"1\" value=\"0\"></label>\n<label>Target total budget ($, optional)<input data-field=\"target\" type=\"number\" inputmode=\"decimal\" min=\"0\" max=\"1000000\" step=\"1\" placeholder=\"e.g. 500\" ></label>\n<p class=\"occasion-muted\">All figures in CAD, before tax. Holiday package prices are reference points for planning; year-round orders are quoted. Custom options, extra delivery and packaging may change the final price.</p>\n</div><aside class=\"occasion-result\" aria-label=\"Budget result\"><span class=\"occasion-eyebrow\">Your estimated order</span><output class=\"occasion-total\" data-out=\"total\" aria-live=\"polite\">Select your format</output><p data-out=\"unit\"></p><dl class=\"occasion-breakdown\"><div><dt>Cookies needed</dt><dd data-out=\"cookies\">–</dd></div><div><dt>Order format</dt><dd data-out=\"units\">–</dd></div><div><dt>Included allowance</dt><dd data-out=\"allowance\">–</dd></div></dl><p class=\"occasion-status\" data-out=\"status\" aria-live=\"polite\"></p><p class=\"occasion-muted\" data-out=\"note\"></p><p class=\"occasion-status occasion-recommendation\" data-out=\"recommendation\" hidden></p><a class=\"btn\" href=\"#customize-order\">Customize this order</a></aside></div></section>\n<section class=\"occasion-section\" id=\"customize-order\"><span class=\"occasion-eyebrow\">02 / Order configurator</span><h2>Customize your cookie order</h2><p>Choose packaging, artwork or card details and delivery preferences. Your request will include the configuration below. Changes to packaging or artwork are quoted; use the budget allowance to plan for extras.</p><div class=\"occasion-tool\"><div class=\"occasion-controls\">\n<label>Packaging<select data-field=\"packaging\"><option value=\"Recommended for selected format\">Recommended for selected format</option><option>Individually wrapped</option><option>Gift box with ribbon</option><option>Shared tray</option><option>Custom label or branded packaging</option></select></label><label>Personalization<select data-field=\"personal\"><option value=\"No personalization\">No personalization</option><option>Event logo</option><option>Sponsor artwork</option><option>No branding</option></select></label>\n<label>Delivery preference<select data-field=\"delivery\"><option>Convention centre / venue</option><option>Office or hotel</option><option>Multiple event locations</option></select></label>\n<div class=\"occasion-field-grid\"><label>Delivery date<input data-field=\"date\" type=\"date\"></label><label>Delivery area<select data-field=\"area\"><option>City of Toronto</option><option>Elsewhere in the GTA</option><option>Mix of both</option></select></label></div>\n<label>Card message / artwork notes (optional)<textarea data-field=\"message\" rows=\"3\" maxlength=\"300\" placeholder=\"e.g. A thank-you message, logo artwork or preferred colours\"></textarea></label>\n<label>Dietary needs<select data-field=\"dietary\"><option>None</option><option>Nut-free</option><option>Vegan</option><option>Other (add in notes)</option></select></label>\n</div><aside class=\"occasion-preview\" aria-label=\"Your customized order\"><img class=\"occasion-photo occasion-preview-photo\" src=\"/assets/printed-logo-cookies.webp\" alt=\"Printed round sugar cookies, individually wrapped\" width=\"358\" height=\"358\" loading=\"lazy\" decoding=\"async\"><div class=\"occasion-preview-copy\"><span class=\"occasion-eyebrow\">Your order brief · live preview</span><h3 data-out=\"preview-title\">Individually wrapped giveaways</h3><p data-out=\"preview-details\"></p><p data-out=\"preview-personal\"></p><p data-out=\"preview-date\"></p><strong data-out=\"preview-price\"></strong><p class=\"occasion-muted\">Actual design, packaging and price require confirmation.</p><a class=\"btn\" data-planner-quote href=\"/order/?package=not-sure\" data-track=\"package_cta_clicked\" data-package=\"not-sure\">Request this order</a><p class=\"occasion-muted\">Your selections carry into the quote form. No payment required.</p></div></aside></div></section>\n<section class=\"occasion-section\"><h2>Useful planning scenarios</h2><div class=\"occasion-tips\"><article><h3>150 attendees</h3><p>One giveaway per guest needs 150 cookies. Two per guest means 300. Add any staff or reserve quantity to your headcount.</p></article><article><h3>Artwork deadline</h3><p>Allow time for a mock-up, approval, baking and packaging. Typical custom orders take 3–9 business days.</p></article><article><h3>Venue handoff</h3><p>Provide a receiving contact, loading instructions and latest arrival time before we confirm delivery.</p></article></div></section>\n<section class=\"occasion-section\"><h2>Order questions</h2><details><summary>Can different sponsors have different cookies?</summary><p>Yes, request separate designs. The bakery will confirm minimums per design.</p></details>\n<details><summary>Can cookies be individually wrapped?</summary><p>Request individual wrapping in your configuration. Packaging is confirmed in the quote.</p></details>\n<details><summary>Do you deliver to venues?</summary><p>Yes, subject to receiving access and schedule confirmation.</p></details>\n<details><summary>How many cookies should I order?</summary><p>One per person for a giveaway, or roughly two per person for a snack break. Add staff and reserve quantities as needed.</p></details></section>\n<section class=\"occasion-section occasion-related\"><h2>Related cookie gifts</h2><p><a href=\"/branded-event-cookies-toronto/\">Branded event cookies</a> · <a href=\"/client-appreciation-cookies-toronto/\">Client appreciation cookies</a> · <a href=\"/custom-cookie-prices-toronto/\">Custom cookie pricing</a></p></section>\n<noscript><p class=\"notice\">The planner requires JavaScript. <a href=\"/order/?package=not-sure\">Request a quote directly</a>.</p></noscript>\n</div>",
      [
       [
        "Can different sponsors have different cookies?",
        "Yes, request separate designs. The bakery will confirm minimums per design."
       ],
       [
        "Can cookies be individually wrapped?",
        "Request individual wrapping in your configuration. Packaging is confirmed in the quote."
       ],
       [
        "Do you deliver to venues?",
        "Yes, subject to receiving access and schedule confirmation."
       ],
       [
        "How many cookies should I order?",
        "One per person for a giveaway, or roughly two per person for a snack break. Add staff and reserve quantities as needed."
       ]
      ]
     ],
     [
      "branded-event-cookies-toronto",
      "Branded event cookies",
      "Branded event cookies in Toronto | Toronto Cookies",
      "Request edible-print logo cookies, custom decorated designs and branded giveaways for product launches, receptions and activations.",
      "<div class=\"occasion-page\" data-occasion-planner>\n<script type=\"application/json\" data-planner-config>{\"slug\":\"branded-event-cookies-toronto\",\"name\":\"Branded event cookies\",\"holiday\":false,\"countLabel\":\"Guests / recipients\",\"start\":100,\"formats\":[{\"label\":\"Printed logo cookies\",\"model\":\"printed\",\"pic\":3,\"detail\":\"Typically around 50 cookies per design\",\"usage\":\"Best for logos and detailed graphics.\"},{\"label\":\"Custom decorated cookies\",\"model\":\"decorated\",\"pic\":4,\"detail\":\"Custom icing, colours or shapes\",\"usage\":\"Best for simple visual motifs and premium designs.\"},{\"label\":\"Wrapped branded giveaways\",\"model\":\"printed\",\"pic\":8,\"detail\":\"Individual wrapping with a label\",\"usage\":\"Best for take-home treats and swag bags.\"}],\"personal\":[\"Printed logo\",\"Campaign artwork\",\"Custom shape / colour palette\"],\"delivery\":[\"One event venue\",\"Office or retail location\",\"Multiple venues\"]}</script>\n<p class=\"crumbs\"><a href=\"/\">Home</a> › <a href=\"/corporate-cookie-gifts-toronto/\">Cookie gifts</a> › Branded event cookies</p>\n<section class=\"occasion-hero\"><div><span class=\"occasion-eyebrow\">Toronto &amp; GTA · Order by quote</span><h1>Branded event cookies in Toronto</h1><p class=\"lede\">Request edible-print logo cookies, custom decorated designs and branded giveaways for product launches, receptions and activations.</p><div class=\"occasion-benefits\"><span>Personalized cards &amp; designs</span><span>One or multiple addresses</span><span>No charge until you approve</span></div><div class=\"cta-row\"><a class=\"btn\" href=\"#plan-budget\">Build your order</a><a class=\"btn btn-ghost\" href=\"/order/?package=not-sure\" data-track=\"package_cta_clicked\" data-package=\"not-sure\">Request a quote</a></div></div><figure class=\"occasion-hero-media\"><img class=\"occasion-photo\" src=\"/assets/printed-logo-cookies.webp\" alt=\"Printed round sugar cookies, individually wrapped\" width=\"358\" height=\"358\" fetchpriority=\"high\" decoding=\"async\"><figcaption>Actual products are confirmed with your bakery quote.</figcaption></figure></section>\n<section class=\"occasion-section\"><h2>Choose a cookie format</h2><div class=\"occasion-cards\"><article class=\"occasion-card\"><img class=\"occasion-photo\" src=\"/assets/printed-logo-cookies.webp\" alt=\"Printed round sugar cookies, individually wrapped\" width=\"358\" height=\"358\" loading=\"lazy\" decoding=\"async\"><div class=\"occasion-card-copy\"><span class=\"occasion-eyebrow\">Order format 01</span><h3>Printed logo cookies</h3><p>Typically around 50 cookies per design</p><p class=\"occasion-card-price\">Custom quote · $79 minimum</p><p class=\"occasion-muted\">Best for logos and detailed graphics.</p><a class=\"btn btn-small btn-ghost\" href=\"#plan-budget\" data-choose-format=\"0\">Configure this option</a></div></article><article class=\"occasion-card\"><img class=\"occasion-photo\" src=\"/assets/decorated-cookie-designs.webp\" alt=\"Custom iced cookie designs\" width=\"358\" height=\"358\" loading=\"lazy\" decoding=\"async\"><div class=\"occasion-card-copy\"><span class=\"occasion-eyebrow\">Alternative format</span><h3>Custom decorated cookies</h3><p>Custom icing, colours or shapes</p><p class=\"occasion-card-price\">Custom design · quote required</p><p class=\"occasion-muted\">Best for simple visual motifs and premium designs.</p><a class=\"btn btn-small btn-ghost\" href=\"#plan-budget\" data-choose-format=\"1\">Configure this option</a></div></article><article class=\"occasion-card\"><img class=\"occasion-photo\" src=\"/assets/wrapped-event-cookies.webp\" alt=\"Individually wrapped gourmet cookies for an event\" width=\"358\" height=\"358\" loading=\"lazy\" decoding=\"async\"><div class=\"occasion-card-copy\"><span class=\"occasion-eyebrow\">Alternative format</span><h3>Wrapped branded giveaways</h3><p>Individual wrapping with a label</p><p class=\"occasion-card-price\">Custom quote · $79 minimum</p><p class=\"occasion-muted\">Best for take-home treats and swag bags.</p><a class=\"btn btn-small btn-ghost\" href=\"#plan-budget\" data-choose-format=\"2\">Configure this option</a></div></article></div></section>\n<section class=\"occasion-section\" id=\"plan-budget\"><div class=\"occasion-section-head\"><div><span class=\"occasion-eyebrow\">01 / Budget planner</span><h2>How much will your order cost?</h2><p>Compare formats, quantities and a target budget for an instant planning estimate.</p></div></div>\n<div class=\"occasion-tool\"><div class=\"occasion-controls\">\n<label>Cookie format<select data-field=\"format\"><option value=\"0\">Printed logo cookies</option><option value=\"1\">Custom decorated cookies</option><option value=\"2\">Wrapped branded giveaways</option></select></label>\n<div class=\"occasion-field-grid\"><label>Guests / recipients<input data-field=\"count\" type=\"number\" inputmode=\"numeric\" min=\"1\" max=\"5000\" step=\"1\" value=\"100\"></label><label data-servings-field>Cookies per person<select data-field=\"servings\"><option value=\"1\">1</option><option value=\"2\" selected>2</option><option value=\"3\">3</option><option value=\"4\">4</option></select></label></div>\n<div data-custom-price hidden><p class=\"occasion-muted\">Edit assumed bakery unit costs. These are planning inputs, not quoted prices.</p><div class=\"occasion-field-grid\"><label>Low cost / cookie ($)<input data-field=\"low\" type=\"number\" inputmode=\"decimal\" min=\"0.5\" max=\"100\" step=\".25\" value=\"3.5\"></label><label>High cost / cookie ($)<input data-field=\"high\" type=\"number\" inputmode=\"decimal\" min=\"0.5\" max=\"100\" step=\".25\" value=\"6\"></label></div><label>Planning minimum per design<input data-field=\"minimum\" type=\"number\" inputmode=\"numeric\" min=\"1\" max=\"5000\" step=\"1\" value=\"50\"></label></div>\n<label data-allowance-field>Extra packaging / delivery allowance ($)<input data-field=\"allowance\" type=\"number\" inputmode=\"decimal\" min=\"0\" max=\"50000\" step=\"1\" value=\"0\"></label>\n<label>Target total budget ($, optional)<input data-field=\"target\" type=\"number\" inputmode=\"decimal\" min=\"0\" max=\"1000000\" step=\"1\" placeholder=\"e.g. 500\" ></label>\n<p class=\"occasion-muted\">All figures in CAD, before tax. Holiday package prices are reference points for planning; year-round orders are quoted. Custom options, extra delivery and packaging may change the final price.</p>\n</div><aside class=\"occasion-result\" aria-label=\"Budget result\"><span class=\"occasion-eyebrow\">Your estimated order</span><output class=\"occasion-total\" data-out=\"total\" aria-live=\"polite\">Select your format</output><p data-out=\"unit\"></p><dl class=\"occasion-breakdown\"><div><dt>Cookies needed</dt><dd data-out=\"cookies\">–</dd></div><div><dt>Order format</dt><dd data-out=\"units\">–</dd></div><div><dt>Included allowance</dt><dd data-out=\"allowance\">–</dd></div></dl><p class=\"occasion-status\" data-out=\"status\" aria-live=\"polite\"></p><p class=\"occasion-muted\" data-out=\"note\"></p><p class=\"occasion-status occasion-recommendation\" data-out=\"recommendation\" hidden></p><a class=\"btn\" href=\"#customize-order\">Customize this order</a></aside></div></section>\n<section class=\"occasion-section\" id=\"customize-order\"><span class=\"occasion-eyebrow\">02 / Order configurator</span><h2>Customize your cookie order</h2><p>Choose packaging, artwork or card details and delivery preferences. Your request will include the configuration below. Changes to packaging or artwork are quoted; use the budget allowance to plan for extras.</p><div class=\"occasion-tool\"><div class=\"occasion-controls\">\n<label>Packaging<select data-field=\"packaging\"><option value=\"Recommended for selected format\">Recommended for selected format</option><option>Individually wrapped</option><option>Gift box with ribbon</option><option>Shared tray</option><option>Custom label or branded packaging</option></select></label><label>Personalization<select data-field=\"personal\"><option value=\"No personalization\">No personalization</option><option>Printed logo</option><option>Campaign artwork</option><option>Custom shape / colour palette</option></select></label>\n<label>Delivery preference<select data-field=\"delivery\"><option>One event venue</option><option>Office or retail location</option><option>Multiple venues</option></select></label>\n<div class=\"occasion-field-grid\"><label>Delivery date<input data-field=\"date\" type=\"date\"></label><label>Delivery area<select data-field=\"area\"><option>City of Toronto</option><option>Elsewhere in the GTA</option><option>Mix of both</option></select></label></div>\n<label>Card message / artwork notes (optional)<textarea data-field=\"message\" rows=\"3\" maxlength=\"300\" placeholder=\"e.g. A thank-you message, logo artwork or preferred colours\"></textarea></label>\n<label>Dietary needs<select data-field=\"dietary\"><option>None</option><option>Nut-free</option><option>Vegan</option><option>Other (add in notes)</option></select></label>\n</div><aside class=\"occasion-preview\" aria-label=\"Your customized order\"><img class=\"occasion-photo occasion-preview-photo\" src=\"/assets/printed-logo-cookies.webp\" alt=\"Printed round sugar cookies, individually wrapped\" width=\"358\" height=\"358\" loading=\"lazy\" decoding=\"async\"><div class=\"occasion-preview-copy\"><span class=\"occasion-eyebrow\">Your order brief · live preview</span><h3 data-out=\"preview-title\">Printed logo cookies</h3><p data-out=\"preview-details\"></p><p data-out=\"preview-personal\"></p><p data-out=\"preview-date\"></p><strong data-out=\"preview-price\"></strong><p class=\"occasion-muted\">Actual design, packaging and price require confirmation.</p><a class=\"btn\" data-planner-quote href=\"/order/?package=not-sure\" data-track=\"package_cta_clicked\" data-package=\"not-sure\">Request this order</a><p class=\"occasion-muted\">Your selections carry into the quote form. No payment required.</p></div></aside></div></section>\n<section class=\"occasion-section\"><h2>Useful planning scenarios</h2><div class=\"occasion-tips\"><article><h3>Printed vs hand-iced</h3><p>Edible printing suits detailed artwork; hand icing suits simpler shapes and colours. Ask for a mock-up before approval.</p></article><article><h3>Artwork to prepare</h3><p>High-resolution logo, preferred colours, design dimensions and any brand restrictions.</p></article><article><h3>Pricing formula</h3><p>Custom logo service is bakery cost plus 20%, with a $79 minimum. The planner lets you replace its assumed bakery price with a supplier quote.</p></article></div></section>\n<section class=\"occasion-section\"><h2>Order questions</h2><details><summary>Can I request a custom shape?</summary><p>Yes, we can source a bakery to quote it. Shapes and design complexity affect timing and price.</p></details>\n<details><summary>Can exact colours be guaranteed?</summary><p>No. Edible print and icing can differ from digital colours; request a mock-up.</p></details>\n<details><summary>What is the typical minimum?</summary><p>Many logo-cookie suppliers require about 50 cookies per design; smaller orders may be possible.</p></details>\n<details><summary>What file should I provide?</summary><p>A high-resolution transparent PNG or vector artwork is a useful starting point. Final specifications depend on the bakery.</p></details></section>\n<section class=\"occasion-section occasion-related\"><h2>Related cookie gifts</h2><p><a href=\"/employee-onboarding-cookies-toronto/\">Employee onboarding cookies</a> · <a href=\"/conference-cookies-toronto/\">Conference cookies</a> · <a href=\"/custom-cookie-prices-toronto/\">Custom cookie pricing</a></p></section>\n<noscript><p class=\"notice\">The planner requires JavaScript. <a href=\"/order/?package=not-sure\">Request a quote directly</a>.</p></noscript>\n</div>",
      [
       [
        "Can I request a custom shape?",
        "Yes, we can source a bakery to quote it. Shapes and design complexity affect timing and price."
       ],
       [
        "Can exact colours be guaranteed?",
        "No. Edible print and icing can differ from digital colours; request a mock-up."
       ],
       [
        "What is the typical minimum?",
        "Many logo-cookie suppliers require about 50 cookies per design; smaller orders may be possible."
       ],
       [
        "What file should I provide?",
        "A high-resolution transparent PNG or vector artwork is a useful starting point. Final specifications depend on the bakery."
       ]
      ]
     ],
     [
      "employee-onboarding-cookies-toronto",
      "Employee onboarding cookies",
      "Employee onboarding cookies in Toronto | Toronto Cookies",
      "Build a first-day welcome gift for a new hire, a shared orientation treat or a recurring onboarding program.",
      "<div class=\"occasion-page\" data-occasion-planner>\n<script type=\"application/json\" data-planner-config>{\"slug\":\"employee-onboarding-cookies-toronto\",\"name\":\"Employee onboarding cookies\",\"holiday\":false,\"countLabel\":\"New hires\",\"start\":5,\"formats\":[{\"label\":\"First-day welcome gift\",\"model\":\"box\",\"pic\":5,\"detail\":\"6 cookies and a welcome card\",\"usage\":\"Individual delivery to a desk or home.\"},{\"label\":\"Orientation assortment\",\"model\":\"tray\",\"pic\":1,\"detail\":\"Shared 24–30-cookie trays\",\"usage\":\"For group induction sessions.\"},{\"label\":\"Recurring welcome gifts\",\"model\":\"campaign\",\"pic\":2,\"detail\":\"Multi-recipient reference pack\",\"usage\":\"Quote a schedule of start dates and addresses.\"}],\"personal\":[\"Welcome to the team card\",\"Company logo\",\"Individual manager messages\"],\"delivery\":[\"Office reception\",\"New hire home addresses\",\"Scheduled mix\"]}</script>\n<p class=\"crumbs\"><a href=\"/\">Home</a> › <a href=\"/corporate-cookie-gifts-toronto/\">Cookie gifts</a> › Employee onboarding cookies</p>\n<section class=\"occasion-hero\"><div><span class=\"occasion-eyebrow\">Toronto &amp; GTA · Order by quote</span><h1>Employee onboarding cookies in Toronto</h1><p class=\"lede\">Build a first-day welcome gift for a new hire, a shared orientation treat or a recurring onboarding program.</p><div class=\"occasion-benefits\"><span>Personalized cards &amp; designs</span><span>One or multiple addresses</span><span>No charge until you approve</span></div><div class=\"cta-row\"><a class=\"btn\" href=\"#plan-budget\">Build your order</a><a class=\"btn btn-ghost\" href=\"/order/?package=not-sure\" data-track=\"package_cta_clicked\" data-package=\"not-sure\">Request a quote</a></div></div><figure class=\"occasion-hero-media\"><img class=\"occasion-photo\" src=\"/assets/welcome-gift-box.webp\" alt=\"Gourmet cookies with a personalized card\" width=\"358\" height=\"358\" fetchpriority=\"high\" decoding=\"async\"><figcaption>Actual products are confirmed with your bakery quote.</figcaption></figure></section>\n<section class=\"occasion-section\"><h2>Choose a cookie format</h2><div class=\"occasion-cards\"><article class=\"occasion-card\"><img class=\"occasion-photo\" src=\"/assets/welcome-gift-box.webp\" alt=\"Gourmet cookies with a personalized card\" width=\"358\" height=\"358\" loading=\"lazy\" decoding=\"async\"><div class=\"occasion-card-copy\"><span class=\"occasion-eyebrow\">Order format 01</span><h3>First-day welcome gift</h3><p>6 cookies and a welcome card</p><p class=\"occasion-card-price\">$59 / box holiday reference</p><p class=\"occasion-muted\">Individual delivery to a desk or home.</p><a class=\"btn btn-small btn-ghost\" href=\"#plan-budget\" data-choose-format=\"0\">Configure this option</a></div></article><article class=\"occasion-card\"><img class=\"occasion-photo\" src=\"/assets/assorted-cookie-tray.webp\" alt=\"Assorted whole gourmet cookies on a platter\" width=\"358\" height=\"358\" loading=\"lazy\" decoding=\"async\"><div class=\"occasion-card-copy\"><span class=\"occasion-eyebrow\">Alternative format</span><h3>Orientation assortment</h3><p>Shared 24–30-cookie trays</p><p class=\"occasion-card-price\">$129 / tray holiday reference</p><p class=\"occasion-muted\">For group induction sessions.</p><a class=\"btn btn-small btn-ghost\" href=\"#plan-budget\" data-choose-format=\"1\">Configure this option</a></div></article><article class=\"occasion-card\"><img class=\"occasion-photo\" src=\"/assets/ribbon-gift-boxes.webp\" alt=\"Individual gift boxes with satin ribbon\" width=\"358\" height=\"358\" loading=\"lazy\" decoding=\"async\"><div class=\"occasion-card-copy\"><span class=\"occasion-eyebrow\">Alternative format</span><h3>Recurring welcome gifts</h3><p>Multi-recipient reference pack</p><p class=\"occasion-card-price\">$590 / 10 boxes holiday reference</p><p class=\"occasion-muted\">Quote a schedule of start dates and addresses.</p><a class=\"btn btn-small btn-ghost\" href=\"#plan-budget\" data-choose-format=\"2\">Configure this option</a></div></article></div></section>\n<section class=\"occasion-section\" id=\"plan-budget\"><div class=\"occasion-section-head\"><div><span class=\"occasion-eyebrow\">01 / Budget planner</span><h2>How much will your order cost?</h2><p>Compare formats, quantities and a target budget for an instant planning estimate.</p></div></div>\n<div class=\"occasion-tool\"><div class=\"occasion-controls\">\n<label>Cookie format<select data-field=\"format\"><option value=\"0\">First-day welcome gift</option><option value=\"1\">Orientation assortment</option><option value=\"2\">Recurring welcome gifts</option></select></label>\n<div class=\"occasion-field-grid\"><label>New hires<input data-field=\"count\" type=\"number\" inputmode=\"numeric\" min=\"1\" max=\"5000\" step=\"1\" value=\"5\"></label><label data-servings-field>Cookies per person<select data-field=\"servings\"><option value=\"1\">1</option><option value=\"2\" selected>2</option><option value=\"3\">3</option><option value=\"4\">4</option></select></label></div>\n<div data-custom-price hidden><p class=\"occasion-muted\">Edit assumed bakery unit costs. These are planning inputs, not quoted prices.</p><div class=\"occasion-field-grid\"><label>Low cost / cookie ($)<input data-field=\"low\" type=\"number\" inputmode=\"decimal\" min=\"0.5\" max=\"100\" step=\".25\" value=\"3.5\"></label><label>High cost / cookie ($)<input data-field=\"high\" type=\"number\" inputmode=\"decimal\" min=\"0.5\" max=\"100\" step=\".25\" value=\"6\"></label></div><label>Planning minimum per design<input data-field=\"minimum\" type=\"number\" inputmode=\"numeric\" min=\"1\" max=\"5000\" step=\"1\" value=\"50\"></label></div>\n<label data-allowance-field>Extra packaging / delivery allowance ($)<input data-field=\"allowance\" type=\"number\" inputmode=\"decimal\" min=\"0\" max=\"50000\" step=\"1\" value=\"0\"></label>\n<label>Target total budget ($, optional)<input data-field=\"target\" type=\"number\" inputmode=\"decimal\" min=\"0\" max=\"1000000\" step=\"1\" placeholder=\"e.g. 500\" ></label>\n<p class=\"occasion-muted\">All figures in CAD, before tax. Holiday package prices are reference points for planning; year-round orders are quoted. Custom options, extra delivery and packaging may change the final price.</p>\n</div><aside class=\"occasion-result\" aria-label=\"Budget result\"><span class=\"occasion-eyebrow\">Your estimated order</span><output class=\"occasion-total\" data-out=\"total\" aria-live=\"polite\">Select your format</output><p data-out=\"unit\"></p><dl class=\"occasion-breakdown\"><div><dt>Cookies needed</dt><dd data-out=\"cookies\">–</dd></div><div><dt>Order format</dt><dd data-out=\"units\">–</dd></div><div><dt>Included allowance</dt><dd data-out=\"allowance\">–</dd></div></dl><p class=\"occasion-status\" data-out=\"status\" aria-live=\"polite\"></p><p class=\"occasion-muted\" data-out=\"note\"></p><p class=\"occasion-status occasion-recommendation\" data-out=\"recommendation\" hidden></p><a class=\"btn\" href=\"#customize-order\">Customize this order</a></aside></div></section>\n<section class=\"occasion-section\" id=\"customize-order\"><span class=\"occasion-eyebrow\">02 / Order configurator</span><h2>Customize your cookie order</h2><p>Choose packaging, artwork or card details and delivery preferences. Your request will include the configuration below. Changes to packaging or artwork are quoted; use the budget allowance to plan for extras.</p><div class=\"occasion-tool\"><div class=\"occasion-controls\">\n<label>Packaging<select data-field=\"packaging\"><option value=\"Recommended for selected format\">Recommended for selected format</option><option>Individually wrapped</option><option>Gift box with ribbon</option><option>Shared tray</option><option>Custom label or branded packaging</option></select></label><label>Personalization<select data-field=\"personal\"><option value=\"No personalization\">No personalization</option><option>Welcome to the team card</option><option>Company logo</option><option>Individual manager messages</option></select></label>\n<label>Delivery preference<select data-field=\"delivery\"><option>Office reception</option><option>New hire home addresses</option><option>Scheduled mix</option></select></label>\n<div class=\"occasion-field-grid\"><label>Delivery date<input data-field=\"date\" type=\"date\"></label><label>Delivery area<select data-field=\"area\"><option>City of Toronto</option><option>Elsewhere in the GTA</option><option>Mix of both</option></select></label></div>\n<label>Card message / artwork notes (optional)<textarea data-field=\"message\" rows=\"3\" maxlength=\"300\" placeholder=\"e.g. A thank-you message, logo artwork or preferred colours\"></textarea></label>\n<label>Dietary needs<select data-field=\"dietary\"><option>None</option><option>Nut-free</option><option>Vegan</option><option>Other (add in notes)</option></select></label>\n</div><aside class=\"occasion-preview\" aria-label=\"Your customized order\"><img class=\"occasion-photo occasion-preview-photo\" src=\"/assets/welcome-gift-box.webp\" alt=\"Gourmet cookies with a personalized card\" width=\"358\" height=\"358\" loading=\"lazy\" decoding=\"async\"><div class=\"occasion-preview-copy\"><span class=\"occasion-eyebrow\">Your order brief · live preview</span><h3 data-out=\"preview-title\">First-day welcome gift</h3><p data-out=\"preview-details\"></p><p data-out=\"preview-personal\"></p><p data-out=\"preview-date\"></p><strong data-out=\"preview-price\"></strong><p class=\"occasion-muted\">Actual design, packaging and price require confirmation.</p><a class=\"btn\" data-planner-quote href=\"/order/?package=not-sure\" data-track=\"package_cta_clicked\" data-package=\"not-sure\">Request this order</a><p class=\"occasion-muted\">Your selections carry into the quote form. No payment required.</p></div></aside></div></section>\n<section class=\"occasion-section\"><h2>Useful planning scenarios</h2><div class=\"occasion-tips\"><article><h3>Five new hires</h3><p>The $59 holiday box reference gives a planning budget of $295. Actual year-round pricing is quoted.</p></article><article><h3>Orientation day</h3><p>For 20 hires plus five presenters, two cookies each means 50 cookies; three trays guarantee at least 72.</p></article><article><h3>Recurring program</h3><p>Send a monthly forecast and actual start dates as they are confirmed. Avoid collecting home addresses until employees consent.</p></article></div></section>\n<section class=\"occasion-section\"><h2>Order questions</h2><details><summary>Can we schedule different start dates?</summary><p>Yes, request a recurring or batch schedule; availability is confirmed.</p></details>\n<details><summary>Can a new hire receive a personalized card?</summary><p>Yes, provide the preferred wording and recipient name.</p></details>\n<details><summary>Can we include our logo?</summary><p>Request printed cookies or custom packaging as part of the quote.</p></details>\n<details><summary>What if a start date changes?</summary><p>Contact us before the bakery order is finalized; changes depend on production and courier status.</p></details></section>\n<section class=\"occasion-section occasion-related\"><h2>Related cookie gifts</h2><p><a href=\"/realtor-closing-gift-cookies-toronto/\">Realtor closing gift cookies</a> · <a href=\"/branded-event-cookies-toronto/\">Branded event cookies</a> · <a href=\"/custom-cookie-prices-toronto/\">Custom cookie pricing</a></p></section>\n<noscript><p class=\"notice\">The planner requires JavaScript. <a href=\"/order/?package=not-sure\">Request a quote directly</a>.</p></noscript>\n</div>",
      [
       [
        "Can we schedule different start dates?",
        "Yes, request a recurring or batch schedule; availability is confirmed."
       ],
       [
        "Can a new hire receive a personalized card?",
        "Yes, provide the preferred wording and recipient name."
       ],
       [
        "Can we include our logo?",
        "Request printed cookies or custom packaging as part of the quote."
       ],
       [
        "What if a start date changes?",
        "Contact us before the bakery order is finalized; changes depend on production and courier status."
       ]
      ]
     ],
     [
      "realtor-closing-gift-cookies-toronto",
      "Realtor closing gift cookies",
      "Realtor closing gift cookies in Toronto | Toronto Cookies",
      "Order a closing-day cookie gift, a custom house-and-key design or a brokerage-branded client treat.",
      "<div class=\"occasion-page\" data-occasion-planner>\n<script type=\"application/json\" data-planner-config>{\"slug\":\"realtor-closing-gift-cookies-toronto\",\"name\":\"Realtor closing gift cookies\",\"holiday\":false,\"countLabel\":\"Households\",\"start\":1,\"formats\":[{\"label\":\"New-home gourmet box\",\"model\":\"box\",\"pic\":0,\"detail\":\"6 cookies and personal card\",\"usage\":\"A simple gift for closing or possession day.\"},{\"label\":\"House-and-key designs\",\"model\":\"decorated\",\"pic\":6,\"detail\":\"Custom decorated sugar cookies\",\"usage\":\"Request address numbers, shapes or a colour palette.\"},{\"label\":\"Brokerage-branded cookies\",\"model\":\"printed\",\"pic\":3,\"detail\":\"Printed logo cookies\",\"usage\":\"Useful for broker events or a batch of closing gifts.\"}],\"personal\":[\"New-home congratulations\",\"House number / key design\",\"Brokerage logo\"],\"delivery\":[\"New home address\",\"Brokerage office\",\"Multiple closings\"]}</script>\n<p class=\"crumbs\"><a href=\"/\">Home</a> › <a href=\"/corporate-cookie-gifts-toronto/\">Cookie gifts</a> › Realtor closing gift cookies</p>\n<section class=\"occasion-hero\"><div><span class=\"occasion-eyebrow\">Toronto &amp; GTA · Order by quote</span><h1>Realtor closing gift cookies in Toronto</h1><p class=\"lede\">Order a closing-day cookie gift, a custom house-and-key design or a brokerage-branded client treat.</p><div class=\"occasion-benefits\"><span>Personalized cards &amp; designs</span><span>One or multiple addresses</span><span>No charge until you approve</span></div><div class=\"cta-row\"><a class=\"btn\" href=\"#plan-budget\">Build your order</a><a class=\"btn btn-ghost\" href=\"/order/?package=not-sure\" data-track=\"package_cta_clicked\" data-package=\"not-sure\">Request a quote</a></div></div><figure class=\"occasion-hero-media\"><img class=\"occasion-photo\" src=\"/assets/gourmet-gift-box.webp\" alt=\"Gourmet cookies in a cream gift box\" width=\"358\" height=\"358\" fetchpriority=\"high\" decoding=\"async\"><figcaption>Actual products are confirmed with your bakery quote.</figcaption></figure></section>\n<section class=\"occasion-section\"><h2>Choose a cookie format</h2><div class=\"occasion-cards\"><article class=\"occasion-card\"><img class=\"occasion-photo\" src=\"/assets/gourmet-gift-box.webp\" alt=\"Gourmet cookies in a cream gift box\" width=\"358\" height=\"358\" loading=\"lazy\" decoding=\"async\"><div class=\"occasion-card-copy\"><span class=\"occasion-eyebrow\">Order format 01</span><h3>New-home gourmet box</h3><p>6 cookies and personal card</p><p class=\"occasion-card-price\">$59 / box holiday reference</p><p class=\"occasion-muted\">A simple gift for closing or possession day.</p><a class=\"btn btn-small btn-ghost\" href=\"#plan-budget\" data-choose-format=\"0\">Configure this option</a></div></article><article class=\"occasion-card\"><img class=\"occasion-photo\" src=\"/assets/realtor-house-key.webp\" alt=\"House and key shaped realtor gift cookies\" width=\"358\" height=\"358\" loading=\"lazy\" decoding=\"async\"><div class=\"occasion-card-copy\"><span class=\"occasion-eyebrow\">Alternative format</span><h3>House-and-key designs</h3><p>Custom decorated sugar cookies</p><p class=\"occasion-card-price\">Custom design · quote required</p><p class=\"occasion-muted\">Request address numbers, shapes or a colour palette.</p><a class=\"btn btn-small btn-ghost\" href=\"#plan-budget\" data-choose-format=\"1\">Configure this option</a></div></article><article class=\"occasion-card\"><img class=\"occasion-photo\" src=\"/assets/printed-logo-cookies.webp\" alt=\"Printed round sugar cookies, individually wrapped\" width=\"358\" height=\"358\" loading=\"lazy\" decoding=\"async\"><div class=\"occasion-card-copy\"><span class=\"occasion-eyebrow\">Alternative format</span><h3>Brokerage-branded cookies</h3><p>Printed logo cookies</p><p class=\"occasion-card-price\">Custom quote · $79 minimum</p><p class=\"occasion-muted\">Useful for broker events or a batch of closing gifts.</p><a class=\"btn btn-small btn-ghost\" href=\"#plan-budget\" data-choose-format=\"2\">Configure this option</a></div></article></div></section>\n<section class=\"occasion-section\" id=\"plan-budget\"><div class=\"occasion-section-head\"><div><span class=\"occasion-eyebrow\">01 / Budget planner</span><h2>How much will your order cost?</h2><p>Compare formats, quantities and a target budget for an instant planning estimate.</p></div></div>\n<div class=\"occasion-tool\"><div class=\"occasion-controls\">\n<label>Cookie format<select data-field=\"format\"><option value=\"0\">New-home gourmet box</option><option value=\"1\">House-and-key designs</option><option value=\"2\">Brokerage-branded cookies</option></select></label>\n<div class=\"occasion-field-grid\"><label>Households<input data-field=\"count\" type=\"number\" inputmode=\"numeric\" min=\"1\" max=\"5000\" step=\"1\" value=\"1\"></label><label data-servings-field>Cookies per person<select data-field=\"servings\"><option value=\"1\">1</option><option value=\"2\" selected>2</option><option value=\"3\">3</option><option value=\"4\">4</option></select></label></div>\n<div data-custom-price hidden><p class=\"occasion-muted\">Edit assumed bakery unit costs. These are planning inputs, not quoted prices.</p><div class=\"occasion-field-grid\"><label>Low cost / cookie ($)<input data-field=\"low\" type=\"number\" inputmode=\"decimal\" min=\"0.5\" max=\"100\" step=\".25\" value=\"3.5\"></label><label>High cost / cookie ($)<input data-field=\"high\" type=\"number\" inputmode=\"decimal\" min=\"0.5\" max=\"100\" step=\".25\" value=\"6\"></label></div><label>Planning minimum per design<input data-field=\"minimum\" type=\"number\" inputmode=\"numeric\" min=\"1\" max=\"5000\" step=\"1\" value=\"50\"></label></div>\n<label data-allowance-field>Extra packaging / delivery allowance ($)<input data-field=\"allowance\" type=\"number\" inputmode=\"decimal\" min=\"0\" max=\"50000\" step=\"1\" value=\"0\"></label>\n<label>Target total budget ($, optional)<input data-field=\"target\" type=\"number\" inputmode=\"decimal\" min=\"0\" max=\"1000000\" step=\"1\" placeholder=\"e.g. 500\" ></label>\n<p class=\"occasion-muted\">All figures in CAD, before tax. Holiday package prices are reference points for planning; year-round orders are quoted. Custom options, extra delivery and packaging may change the final price.</p>\n</div><aside class=\"occasion-result\" aria-label=\"Budget result\"><span class=\"occasion-eyebrow\">Your estimated order</span><output class=\"occasion-total\" data-out=\"total\" aria-live=\"polite\">Select your format</output><p data-out=\"unit\"></p><dl class=\"occasion-breakdown\"><div><dt>Cookies needed</dt><dd data-out=\"cookies\">–</dd></div><div><dt>Order format</dt><dd data-out=\"units\">–</dd></div><div><dt>Included allowance</dt><dd data-out=\"allowance\">–</dd></div></dl><p class=\"occasion-status\" data-out=\"status\" aria-live=\"polite\"></p><p class=\"occasion-muted\" data-out=\"note\"></p><p class=\"occasion-status occasion-recommendation\" data-out=\"recommendation\" hidden></p><a class=\"btn\" href=\"#customize-order\">Customize this order</a></aside></div></section>\n<section class=\"occasion-section\" id=\"customize-order\"><span class=\"occasion-eyebrow\">02 / Order configurator</span><h2>Customize your cookie order</h2><p>Choose packaging, artwork or card details and delivery preferences. Your request will include the configuration below. Changes to packaging or artwork are quoted; use the budget allowance to plan for extras.</p><div class=\"occasion-tool\"><div class=\"occasion-controls\">\n<label>Packaging<select data-field=\"packaging\"><option value=\"Recommended for selected format\">Recommended for selected format</option><option>Individually wrapped</option><option>Gift box with ribbon</option><option>Shared tray</option><option>Custom label or branded packaging</option></select></label><label>Personalization<select data-field=\"personal\"><option value=\"No personalization\">No personalization</option><option>New-home congratulations</option><option>House number / key design</option><option>Brokerage logo</option></select></label>\n<label>Delivery preference<select data-field=\"delivery\"><option>New home address</option><option>Brokerage office</option><option>Multiple closings</option></select></label>\n<div class=\"occasion-field-grid\"><label>Delivery date<input data-field=\"date\" type=\"date\"></label><label>Delivery area<select data-field=\"area\"><option>City of Toronto</option><option>Elsewhere in the GTA</option><option>Mix of both</option></select></label></div>\n<label>Card message / artwork notes (optional)<textarea data-field=\"message\" rows=\"3\" maxlength=\"300\" placeholder=\"e.g. A thank-you message, logo artwork or preferred colours\"></textarea></label>\n<label>Dietary needs<select data-field=\"dietary\"><option>None</option><option>Nut-free</option><option>Vegan</option><option>Other (add in notes)</option></select></label>\n</div><aside class=\"occasion-preview\" aria-label=\"Your customized order\"><img class=\"occasion-photo occasion-preview-photo\" src=\"/assets/gourmet-gift-box.webp\" alt=\"Gourmet cookies in a cream gift box\" width=\"358\" height=\"358\" loading=\"lazy\" decoding=\"async\"><div class=\"occasion-preview-copy\"><span class=\"occasion-eyebrow\">Your order brief · live preview</span><h3 data-out=\"preview-title\">New-home gourmet box</h3><p data-out=\"preview-details\"></p><p data-out=\"preview-personal\"></p><p data-out=\"preview-date\"></p><strong data-out=\"preview-price\"></strong><p class=\"occasion-muted\">Actual design, packaging and price require confirmation.</p><a class=\"btn\" data-planner-quote href=\"/order/?package=not-sure\" data-track=\"package_cta_clicked\" data-package=\"not-sure\">Request this order</a><p class=\"occasion-muted\">Your selections carry into the quote form. No payment required.</p></div></aside></div></section>\n<section class=\"occasion-section\"><h2>Useful planning scenarios</h2><div class=\"occasion-tips\"><article><h3>One closing</h3><p>A six-cookie gift box avoids the minimum quantities often needed for custom printed designs.</p></article><article><h3>Custom design</h3><p>Share a house illustration, address number or preferred colours, and allow extra time for a decorator to confirm feasibility.</p></article><article><h3>Delivery timing</h3><p>Confirm when the recipient has access to the property. If access is uncertain, request delivery to your brokerage.</p></article></div></section>\n<section class=\"occasion-section\"><h2>Order questions</h2><details><summary>Can you make house-shaped cookies?</summary><p>Request a custom design quote. That shape is made to order, not a stocked design.</p></details>\n<details><summary>Can I add a client&#x27;s house number?</summary><p>Yes, include the personalization request. The bakery confirms feasibility.</p></details>\n<details><summary>Can I send it on closing day?</summary><p>Provide the date and receiving instructions; availability is confirmed before payment.</p></details>\n<details><summary>Can I use my brokerage logo?</summary><p>Request edible printed artwork or branded packaging.</p></details></section>\n<section class=\"occasion-section occasion-related\"><h2>Related cookie gifts</h2><p><a href=\"/corporate-christmas-cookies-toronto/\">Corporate Christmas cookies</a> · <a href=\"/employee-onboarding-cookies-toronto/\">Employee onboarding cookies</a> · <a href=\"/custom-cookie-prices-toronto/\">Custom cookie pricing</a></p></section>\n<noscript><p class=\"notice\">The planner requires JavaScript. <a href=\"/order/?package=not-sure\">Request a quote directly</a>.</p></noscript>\n</div>",
      [
       [
        "Can you make house-shaped cookies?",
        "Request a custom design quote. That shape is made to order, not a stocked design."
       ],
       [
        "Can I add a client's house number?",
        "Yes, include the personalization request. The bakery confirms feasibility."
       ],
       [
        "Can I send it on closing day?",
        "Provide the date and receiving instructions; availability is confirmed before payment."
       ],
       [
        "Can I use my brokerage logo?",
        "Request edible printed artwork or branded packaging."
       ]
      ]
     ],
     [
      "corporate-christmas-cookies-toronto",
      "Corporate Christmas cookies",
      "Corporate Christmas cookies in Toronto | Toronto Cookies",
      "Shop our 2026 holiday gift formats for clients and staff, with personalized cards and City of Toronto delivery included.",
      "<div class=\"occasion-page\" data-occasion-planner>\n<script type=\"application/json\" data-planner-config>{\"slug\":\"corporate-christmas-cookies-toronto\",\"name\":\"Corporate Christmas cookies\",\"holiday\":true,\"countLabel\":\"Recipients / guests\",\"start\":10,\"formats\":[{\"label\":\"Holiday cookie gift box\",\"model\":\"box\",\"pic\":7,\"detail\":\"6 cookies, ribbon and card\",\"usage\":\"$59 existing package, delivered to one Toronto address.\"},{\"label\":\"Office holiday tray\",\"model\":\"tray\",\"pic\":1,\"detail\":\"24–30 cookies per tray\",\"usage\":\"$129 existing package, delivered to one Toronto office.\"},{\"label\":\"Ten-client gift pack\",\"model\":\"campaign\",\"pic\":2,\"detail\":\"10 boxes, 60 cookies total\",\"usage\":\"$590 existing package, ten Toronto addresses.\"}],\"personal\":[\"Seasonal greeting\",\"Individual recipient cards\",\"Logo artwork request\"],\"delivery\":[\"City of Toronto addresses\",\"One Toronto office\",\"Elsewhere in GTA (quote)\"]}</script>\n<p class=\"crumbs\"><a href=\"/\">Home</a> › <a href=\"/corporate-cookie-gifts-toronto/\">Cookie gifts</a> › Corporate Christmas cookies</p>\n<section class=\"occasion-hero\"><div><span class=\"occasion-eyebrow\">Toronto &amp; GTA · Order by quote</span><h1>Corporate Christmas cookies in Toronto</h1><p class=\"lede\">Shop our 2026 holiday gift formats for clients and staff, with personalized cards and City of Toronto delivery included.</p><div class=\"occasion-benefits\"><span>Personalized cards &amp; designs</span><span>One or multiple addresses</span><span>No charge until you approve</span></div><div class=\"cta-row\"><a class=\"btn\" href=\"#plan-budget\">Build your order</a><a class=\"btn btn-ghost\" href=\"/order/?package=not-sure\" data-track=\"package_cta_clicked\" data-package=\"not-sure\">Request a quote</a></div></div><figure class=\"occasion-hero-media\"><img class=\"occasion-photo\" src=\"/assets/christmas-cookie-box.webp\" alt=\"Christmas cookies in a gold ribbon gift box\" width=\"358\" height=\"358\" fetchpriority=\"high\" decoding=\"async\"><figcaption>Actual products are confirmed with your bakery quote.</figcaption></figure></section>\n<section class=\"occasion-section\"><h2>Choose a cookie format</h2><div class=\"occasion-cards\"><article class=\"occasion-card\"><img class=\"occasion-photo\" src=\"/assets/christmas-cookie-box.webp\" alt=\"Christmas cookies in a gold ribbon gift box\" width=\"358\" height=\"358\" loading=\"lazy\" decoding=\"async\"><div class=\"occasion-card-copy\"><span class=\"occasion-eyebrow\">Order format 01</span><h3>Holiday cookie gift box</h3><p>6 cookies, ribbon and card</p><p class=\"occasion-card-price\">$59 CAD / box</p><p class=\"occasion-muted\">$59 existing package, delivered to one Toronto address.</p><a class=\"btn btn-small btn-ghost\" href=\"#plan-budget\" data-choose-format=\"0\">Configure this option</a></div></article><article class=\"occasion-card\"><img class=\"occasion-photo\" src=\"/assets/assorted-cookie-tray.webp\" alt=\"Assorted whole gourmet cookies on a platter\" width=\"358\" height=\"358\" loading=\"lazy\" decoding=\"async\"><div class=\"occasion-card-copy\"><span class=\"occasion-eyebrow\">Alternative format</span><h3>Office holiday tray</h3><p>24–30 cookies per tray</p><p class=\"occasion-card-price\">$129 CAD / tray</p><p class=\"occasion-muted\">$129 existing package, delivered to one Toronto office.</p><a class=\"btn btn-small btn-ghost\" href=\"#plan-budget\" data-choose-format=\"1\">Configure this option</a></div></article><article class=\"occasion-card\"><img class=\"occasion-photo\" src=\"/assets/ribbon-gift-boxes.webp\" alt=\"Individual gift boxes with satin ribbon\" width=\"358\" height=\"358\" loading=\"lazy\" decoding=\"async\"><div class=\"occasion-card-copy\"><span class=\"occasion-eyebrow\">Alternative format</span><h3>Ten-client gift pack</h3><p>10 boxes, 60 cookies total</p><p class=\"occasion-card-price\">$590 CAD / 10 boxes</p><p class=\"occasion-muted\">$590 existing package, ten Toronto addresses.</p><a class=\"btn btn-small btn-ghost\" href=\"#plan-budget\" data-choose-format=\"2\">Configure this option</a></div></article></div></section>\n<section class=\"occasion-section\" id=\"plan-budget\"><div class=\"occasion-section-head\"><div><span class=\"occasion-eyebrow\">01 / Budget planner</span><h2>How much will your order cost?</h2><p>Compare formats, quantities and a target budget for an instant planning estimate.</p></div></div>\n<div class=\"occasion-tool\"><div class=\"occasion-controls\">\n<label>Cookie format<select data-field=\"format\"><option value=\"0\">Holiday cookie gift box</option><option value=\"1\">Office holiday tray</option><option value=\"2\">Ten-client gift pack</option></select></label>\n<div class=\"occasion-field-grid\"><label>Recipients / guests<input data-field=\"count\" type=\"number\" inputmode=\"numeric\" min=\"1\" max=\"5000\" step=\"1\" value=\"10\"></label><label data-servings-field>Cookies per person<select data-field=\"servings\"><option value=\"1\">1</option><option value=\"2\" selected>2</option><option value=\"3\">3</option><option value=\"4\">4</option></select></label></div>\n<div data-custom-price hidden><p class=\"occasion-muted\">Edit assumed bakery unit costs. These are planning inputs, not quoted prices.</p><div class=\"occasion-field-grid\"><label>Low cost / cookie ($)<input data-field=\"low\" type=\"number\" inputmode=\"decimal\" min=\"0.5\" max=\"100\" step=\".25\" value=\"3.5\"></label><label>High cost / cookie ($)<input data-field=\"high\" type=\"number\" inputmode=\"decimal\" min=\"0.5\" max=\"100\" step=\".25\" value=\"6\"></label></div><label>Planning minimum per design<input data-field=\"minimum\" type=\"number\" inputmode=\"numeric\" min=\"1\" max=\"5000\" step=\"1\" value=\"50\"></label></div>\n<label data-allowance-field>Extra packaging / delivery allowance ($)<input data-field=\"allowance\" type=\"number\" inputmode=\"decimal\" min=\"0\" max=\"50000\" step=\"1\" value=\"0\"></label>\n<label>Target total budget ($, optional)<input data-field=\"target\" type=\"number\" inputmode=\"decimal\" min=\"0\" max=\"1000000\" step=\"1\" placeholder=\"e.g. 500\" ></label>\n<p class=\"occasion-muted\">All figures in CAD, before tax. Existing holiday package prices include City of Toronto delivery. Custom options, extra delivery and packaging may change the final price.</p>\n</div><aside class=\"occasion-result\" aria-label=\"Budget result\"><span class=\"occasion-eyebrow\">Your estimated order</span><output class=\"occasion-total\" data-out=\"total\" aria-live=\"polite\">Select your format</output><p data-out=\"unit\"></p><dl class=\"occasion-breakdown\"><div><dt>Cookies needed</dt><dd data-out=\"cookies\">–</dd></div><div><dt>Order format</dt><dd data-out=\"units\">–</dd></div><div><dt>Included allowance</dt><dd data-out=\"allowance\">–</dd></div></dl><p class=\"occasion-status\" data-out=\"status\" aria-live=\"polite\"></p><p class=\"occasion-muted\" data-out=\"note\"></p><p class=\"occasion-status occasion-recommendation\" data-out=\"recommendation\" hidden></p><a class=\"btn\" href=\"#customize-order\">Customize this order</a></aside></div></section>\n<section class=\"occasion-section\" id=\"customize-order\"><span class=\"occasion-eyebrow\">02 / Order configurator</span><h2>Customize your cookie order</h2><p>Choose packaging, artwork or card details and delivery preferences. Your request will include the configuration below. Changes to packaging or artwork are quoted; use the budget allowance to plan for extras.</p><div class=\"occasion-tool\"><div class=\"occasion-controls\">\n<label>Packaging<select data-field=\"packaging\"><option value=\"Recommended for selected format\">Recommended for selected format</option><option>Individually wrapped</option><option>Gift box with ribbon</option><option>Shared tray</option><option>Custom label or branded packaging</option></select></label><label>Personalization<select data-field=\"personal\"><option value=\"No personalization\">No personalization</option><option>Seasonal greeting</option><option>Individual recipient cards</option><option>Logo artwork request</option></select></label>\n<label>Delivery preference<select data-field=\"delivery\"><option>City of Toronto addresses</option><option>One Toronto office</option><option>Elsewhere in GTA (quote)</option></select></label>\n<div class=\"occasion-field-grid\"><label>Delivery date<input data-field=\"date\" type=\"date\"></label><label>Delivery area<select data-field=\"area\"><option>City of Toronto</option><option>Elsewhere in the GTA</option><option>Mix of both</option></select></label></div>\n<label>Card message / artwork notes (optional)<textarea data-field=\"message\" rows=\"3\" maxlength=\"300\" placeholder=\"e.g. A thank-you message, logo artwork or preferred colours\"></textarea></label>\n<label>Dietary needs<select data-field=\"dietary\"><option>None</option><option>Nut-free</option><option>Vegan</option><option>Other (add in notes)</option></select></label>\n</div><aside class=\"occasion-preview\" aria-label=\"Your customized order\"><img class=\"occasion-photo occasion-preview-photo\" src=\"/assets/christmas-cookie-box.webp\" alt=\"Christmas cookies in a gold ribbon gift box\" width=\"358\" height=\"358\" loading=\"lazy\" decoding=\"async\"><div class=\"occasion-preview-copy\"><span class=\"occasion-eyebrow\">Your order brief · live preview</span><h3 data-out=\"preview-title\">Holiday cookie gift box</h3><p data-out=\"preview-details\"></p><p data-out=\"preview-personal\"></p><p data-out=\"preview-date\"></p><strong data-out=\"preview-price\"></strong><p class=\"occasion-muted\">Actual design, packaging and price require confirmation.</p><a class=\"btn\" data-planner-quote href=\"/order/?package=not-sure\" data-track=\"package_cta_clicked\" data-package=\"not-sure\">Request this order</a><p class=\"occasion-muted\">Your selections carry into the quote form. No payment required.</p></div></aside></div></section>\n<section class=\"occasion-section\"><h2>Useful planning scenarios</h2><div class=\"occasion-tips\"><article><h3>2026 holiday deadline</h3><p>Order by Wednesday, December 9 for delivery by Friday, December 18.</p></article><article><h3>Ten recipients</h3><p>The ten-box pack costs $590, including City of Toronto delivery. Larger campaigns can be quoted.</p></article><article><h3>Dietary requirements</h3><p>Confirm nut-free, vegan or other requirements with the bakery before approval.</p></article></div></section>\n<section class=\"occasion-section\"><h2>Order questions</h2><details><summary>What&#x27;s included in the package price?</summary><p>City of Toronto delivery, cookies and the stated packaging; single gifts and client packs include cards.</p></details>\n<details><summary>Can we deliver outside Toronto?</summary><p>Yes, GTA locations are quoted separately.</p></details>\n<details><summary>Can we choose different greetings?</summary><p>Yes, provide individual card wording with your list.</p></details>\n<details><summary>What happens after the deadline?</summary><p>Late requests are subject to bakery and courier availability; no date is guaranteed until confirmed.</p></details></section>\n<section class=\"occasion-section occasion-related\"><h2>Related cookie gifts</h2><p><a href=\"/bulk-cookie-orders-toronto/\">Bulk cookie orders</a> · <a href=\"/realtor-closing-gift-cookies-toronto/\">Realtor closing gift cookies</a> · <a href=\"/custom-cookie-prices-toronto/\">Custom cookie pricing</a></p></section>\n<noscript><p class=\"notice\">The planner requires JavaScript. <a href=\"/order/?package=not-sure\">Request a quote directly</a>.</p></noscript>\n</div>",
      [
       [
        "What's included in the package price?",
        "City of Toronto delivery, cookies and the stated packaging; single gifts and client packs include cards."
       ],
       [
        "Can we deliver outside Toronto?",
        "Yes, GTA locations are quoted separately."
       ],
       [
        "Can we choose different greetings?",
        "Yes, provide individual card wording with your list."
       ],
       [
        "What happens after the deadline?",
        "Late requests are subject to bakery and courier availability; no date is guaranteed until confirmed."
       ]
      ]
     ],
     [
      "bulk-cookie-orders-toronto",
      "Bulk cookie orders",
      "Bulk cookie orders in Toronto | Toronto Cookies",
      "Calculate how many cookies you need for an event, compare shared trays with wrapped giveaways, and send a detailed bulk quote request.",
      "<div class=\"occasion-page\" data-occasion-planner>\n<script type=\"application/json\" data-planner-config>{\"slug\":\"bulk-cookie-orders-toronto\",\"name\":\"Bulk cookie orders\",\"holiday\":false,\"countLabel\":\"Guests / recipients\",\"start\":100,\"formats\":[{\"label\":\"Shared cookie trays\",\"model\":\"tray\",\"pic\":1,\"detail\":\"24–30 cookies per reference tray\",\"usage\":\"For office lunches, meetings and snack stations.\"},{\"label\":\"Wrapped bulk giveaways\",\"model\":\"printed\",\"pic\":8,\"detail\":\"One or more cookies per guest\",\"usage\":\"For registration desks and branded events.\"},{\"label\":\"Multi-address gift boxes\",\"model\":\"campaign\",\"pic\":2,\"detail\":\"10 boxes per reference package\",\"usage\":\"For staff or client campaigns.\"}],\"personal\":[\"No branding\",\"One company logo\",\"Multiple artwork designs\"],\"delivery\":[\"One office or event venue\",\"Several delivery locations\",\"Individual recipient addresses\"]}</script>\n<p class=\"crumbs\"><a href=\"/\">Home</a> › <a href=\"/corporate-cookie-gifts-toronto/\">Cookie gifts</a> › Bulk cookie orders</p>\n<section class=\"occasion-hero\"><div><span class=\"occasion-eyebrow\">Toronto &amp; GTA · Order by quote</span><h1>Bulk cookie orders in Toronto</h1><p class=\"lede\">Calculate how many cookies you need for an event, compare shared trays with wrapped giveaways, and send a detailed bulk quote request.</p><div class=\"occasion-benefits\"><span>Personalized cards &amp; designs</span><span>One or multiple addresses</span><span>No charge until you approve</span></div><div class=\"cta-row\"><a class=\"btn\" href=\"#plan-budget\">Build your order</a><a class=\"btn btn-ghost\" href=\"/order/?package=not-sure\" data-track=\"package_cta_clicked\" data-package=\"not-sure\">Request a quote</a></div></div><figure class=\"occasion-hero-media\"><img class=\"occasion-photo\" src=\"/assets/assorted-cookie-tray.webp\" alt=\"Assorted whole gourmet cookies on a platter\" width=\"358\" height=\"358\" fetchpriority=\"high\" decoding=\"async\"><figcaption>Actual products are confirmed with your bakery quote.</figcaption></figure></section>\n<section class=\"occasion-section\"><h2>Choose a cookie format</h2><div class=\"occasion-cards\"><article class=\"occasion-card\"><img class=\"occasion-photo\" src=\"/assets/assorted-cookie-tray.webp\" alt=\"Assorted whole gourmet cookies on a platter\" width=\"358\" height=\"358\" loading=\"lazy\" decoding=\"async\"><div class=\"occasion-card-copy\"><span class=\"occasion-eyebrow\">Order format 01</span><h3>Shared cookie trays</h3><p>24–30 cookies per reference tray</p><p class=\"occasion-card-price\">$129 / tray holiday reference</p><p class=\"occasion-muted\">For office lunches, meetings and snack stations.</p><a class=\"btn btn-small btn-ghost\" href=\"#plan-budget\" data-choose-format=\"0\">Configure this option</a></div></article><article class=\"occasion-card\"><img class=\"occasion-photo\" src=\"/assets/wrapped-event-cookies.webp\" alt=\"Individually wrapped gourmet cookies for an event\" width=\"358\" height=\"358\" loading=\"lazy\" decoding=\"async\"><div class=\"occasion-card-copy\"><span class=\"occasion-eyebrow\">Alternative format</span><h3>Wrapped bulk giveaways</h3><p>One or more cookies per guest</p><p class=\"occasion-card-price\">Custom quote · $79 minimum</p><p class=\"occasion-muted\">For registration desks and branded events.</p><a class=\"btn btn-small btn-ghost\" href=\"#plan-budget\" data-choose-format=\"1\">Configure this option</a></div></article><article class=\"occasion-card\"><img class=\"occasion-photo\" src=\"/assets/ribbon-gift-boxes.webp\" alt=\"Individual gift boxes with satin ribbon\" width=\"358\" height=\"358\" loading=\"lazy\" decoding=\"async\"><div class=\"occasion-card-copy\"><span class=\"occasion-eyebrow\">Alternative format</span><h3>Multi-address gift boxes</h3><p>10 boxes per reference package</p><p class=\"occasion-card-price\">$590 / 10 boxes holiday reference</p><p class=\"occasion-muted\">For staff or client campaigns.</p><a class=\"btn btn-small btn-ghost\" href=\"#plan-budget\" data-choose-format=\"2\">Configure this option</a></div></article></div></section>\n<section class=\"occasion-section\" id=\"plan-budget\"><div class=\"occasion-section-head\"><div><span class=\"occasion-eyebrow\">01 / Budget planner</span><h2>How much will your order cost?</h2><p>Compare formats, quantities and a target budget for an instant planning estimate.</p></div></div>\n<div class=\"occasion-tool\"><div class=\"occasion-controls\">\n<label>Cookie format<select data-field=\"format\"><option value=\"0\">Shared cookie trays</option><option value=\"1\">Wrapped bulk giveaways</option><option value=\"2\">Multi-address gift boxes</option></select></label>\n<div class=\"occasion-field-grid\"><label>Guests / recipients<input data-field=\"count\" type=\"number\" inputmode=\"numeric\" min=\"1\" max=\"5000\" step=\"1\" value=\"100\"></label><label data-servings-field>Cookies per person<select data-field=\"servings\"><option value=\"1\">1</option><option value=\"2\" selected>2</option><option value=\"3\">3</option><option value=\"4\">4</option></select></label></div>\n<div data-custom-price hidden><p class=\"occasion-muted\">Edit assumed bakery unit costs. These are planning inputs, not quoted prices.</p><div class=\"occasion-field-grid\"><label>Low cost / cookie ($)<input data-field=\"low\" type=\"number\" inputmode=\"decimal\" min=\"0.5\" max=\"100\" step=\".25\" value=\"3.5\"></label><label>High cost / cookie ($)<input data-field=\"high\" type=\"number\" inputmode=\"decimal\" min=\"0.5\" max=\"100\" step=\".25\" value=\"6\"></label></div><label>Planning minimum per design<input data-field=\"minimum\" type=\"number\" inputmode=\"numeric\" min=\"1\" max=\"5000\" step=\"1\" value=\"50\"></label></div>\n<label data-allowance-field>Extra packaging / delivery allowance ($)<input data-field=\"allowance\" type=\"number\" inputmode=\"decimal\" min=\"0\" max=\"50000\" step=\"1\" value=\"0\"></label>\n<label>Target total budget ($, optional)<input data-field=\"target\" type=\"number\" inputmode=\"decimal\" min=\"0\" max=\"1000000\" step=\"1\" placeholder=\"e.g. 500\" ></label>\n<p class=\"occasion-muted\">All figures in CAD, before tax. Holiday package prices are reference points for planning; year-round orders are quoted. Custom options, extra delivery and packaging may change the final price.</p>\n</div><aside class=\"occasion-result\" aria-label=\"Budget result\"><span class=\"occasion-eyebrow\">Your estimated order</span><output class=\"occasion-total\" data-out=\"total\" aria-live=\"polite\">Select your format</output><p data-out=\"unit\"></p><dl class=\"occasion-breakdown\"><div><dt>Cookies needed</dt><dd data-out=\"cookies\">–</dd></div><div><dt>Order format</dt><dd data-out=\"units\">–</dd></div><div><dt>Included allowance</dt><dd data-out=\"allowance\">–</dd></div></dl><p class=\"occasion-status\" data-out=\"status\" aria-live=\"polite\"></p><p class=\"occasion-muted\" data-out=\"note\"></p><p class=\"occasion-status occasion-recommendation\" data-out=\"recommendation\" hidden></p><a class=\"btn\" href=\"#customize-order\">Customize this order</a></aside></div></section>\n<section class=\"occasion-section\" id=\"customize-order\"><span class=\"occasion-eyebrow\">02 / Order configurator</span><h2>Customize your cookie order</h2><p>Choose packaging, artwork or card details and delivery preferences. Your request will include the configuration below. Changes to packaging or artwork are quoted; use the budget allowance to plan for extras.</p><div class=\"occasion-tool\"><div class=\"occasion-controls\">\n<label>Packaging<select data-field=\"packaging\"><option value=\"Recommended for selected format\">Recommended for selected format</option><option>Individually wrapped</option><option>Gift box with ribbon</option><option>Shared tray</option><option>Custom label or branded packaging</option></select></label><label>Personalization<select data-field=\"personal\"><option value=\"No personalization\">No personalization</option><option>No branding</option><option>One company logo</option><option>Multiple artwork designs</option></select></label>\n<label>Delivery preference<select data-field=\"delivery\"><option>One office or event venue</option><option>Several delivery locations</option><option>Individual recipient addresses</option></select></label>\n<div class=\"occasion-field-grid\"><label>Delivery date<input data-field=\"date\" type=\"date\"></label><label>Delivery area<select data-field=\"area\"><option>City of Toronto</option><option>Elsewhere in the GTA</option><option>Mix of both</option></select></label></div>\n<label>Card message / artwork notes (optional)<textarea data-field=\"message\" rows=\"3\" maxlength=\"300\" placeholder=\"e.g. A thank-you message, logo artwork or preferred colours\"></textarea></label>\n<label>Dietary needs<select data-field=\"dietary\"><option>None</option><option>Nut-free</option><option>Vegan</option><option>Other (add in notes)</option></select></label>\n</div><aside class=\"occasion-preview\" aria-label=\"Your customized order\"><img class=\"occasion-photo occasion-preview-photo\" src=\"/assets/assorted-cookie-tray.webp\" alt=\"Assorted whole gourmet cookies on a platter\" width=\"358\" height=\"358\" loading=\"lazy\" decoding=\"async\"><div class=\"occasion-preview-copy\"><span class=\"occasion-eyebrow\">Your order brief · live preview</span><h3 data-out=\"preview-title\">Shared cookie trays</h3><p data-out=\"preview-details\"></p><p data-out=\"preview-personal\"></p><p data-out=\"preview-date\"></p><strong data-out=\"preview-price\"></strong><p class=\"occasion-muted\">Actual design, packaging and price require confirmation.</p><a class=\"btn\" data-planner-quote href=\"/order/?package=not-sure\" data-track=\"package_cta_clicked\" data-package=\"not-sure\">Request this order</a><p class=\"occasion-muted\">Your selections carry into the quote form. No payment required.</p></div></aside></div></section>\n<section class=\"occasion-section\"><h2>Useful planning scenarios</h2><div class=\"occasion-tips\"><article><h3>100 guests</h3><p>Two cookies each needs 200. Nine trays at 24–30 cookies provide 216–270; a custom 200-cookie quote may be better.</p></article><article><h3>500 giveaways</h3><p>Compare an individual unit quote with packaging included versus a separate wrapping charge. Confirm artwork minimums.</p></article><article><h3>Bulk budget</h3><p>Compare the total delivered cost, not only bakery cost per cookie. Include packaging, courier fees and tax where applicable.</p></article></div></section>\n<section class=\"occasion-section\"><h2>Order questions</h2><details><summary>Do larger orders cost less per cookie?</summary><p>Volume pricing depends on the bakery, design and packaging. Request a quote for your actual quantity.</p></details>\n<details><summary>Can I split delivery across locations?</summary><p>Yes, send each location and its quantity; additional delivery is quoted.</p></details>\n<details><summary>Can we mix flavours?</summary><p>Ask about the assortment available at your quantity.</p></details>\n<details><summary>How far ahead should I order?</summary><p>Share the date early, especially for custom artwork or hundreds of individually wrapped cookies.</p></details></section>\n<section class=\"occasion-section occasion-related\"><h2>Related cookie gifts</h2><p><a href=\"/thank-you-cookies-toronto/\">Thank you cookies</a> · <a href=\"/corporate-christmas-cookies-toronto/\">Corporate Christmas cookies</a> · <a href=\"/custom-cookie-prices-toronto/\">Custom cookie pricing</a></p></section>\n<noscript><p class=\"notice\">The planner requires JavaScript. <a href=\"/order/?package=not-sure\">Request a quote directly</a>.</p></noscript>\n</div>",
      [
       [
        "Do larger orders cost less per cookie?",
        "Volume pricing depends on the bakery, design and packaging. Request a quote for your actual quantity."
       ],
       [
        "Can I split delivery across locations?",
        "Yes, send each location and its quantity; additional delivery is quoted."
       ],
       [
        "Can we mix flavours?",
        "Ask about the assortment available at your quantity."
       ],
       [
        "How far ahead should I order?",
        "Share the date early, especially for custom artwork or hundreds of individually wrapped cookies."
       ]
      ]
     ],
     [
      "thank-you-cookies-toronto",
      "Thank you cookies",
      "Thank you cookies in Toronto | Toronto Cookies",
      "Choose a personal cookie gift for a teacher, neighbour, colleague, friend or client. Add a note and request delivery.",
      "<div class=\"occasion-page\" data-occasion-planner>\n<script type=\"application/json\" data-planner-config>{\"slug\":\"thank-you-cookies-toronto\",\"name\":\"Thank you cookies\",\"holiday\":false,\"countLabel\":\"Recipients / guests\",\"start\":1,\"formats\":[{\"label\":\"Personal thank-you box\",\"model\":\"box\",\"pic\":9,\"detail\":\"6 cookies and your message\",\"usage\":\"For one individual or household.\"},{\"label\":\"Group thank-you tray\",\"model\":\"tray\",\"pic\":1,\"detail\":\"24–30 cookies to share\",\"usage\":\"For a school staff room, office or team.\"},{\"label\":\"Personalized cookie design\",\"model\":\"decorated\",\"pic\":4,\"detail\":\"Custom icing or message concept\",\"usage\":\"Ask about shapes, names and colours.\"}],\"personal\":[\"Thank-you card\",\"Recipient name / short message\",\"Custom decorated design\"],\"delivery\":[\"One recipient address\",\"Workplace or school reception\",\"Multiple recipients\"]}</script>\n<p class=\"crumbs\"><a href=\"/\">Home</a> › <a href=\"/corporate-cookie-gifts-toronto/\">Cookie gifts</a> › Thank you cookies</p>\n<section class=\"occasion-hero\"><div><span class=\"occasion-eyebrow\">Toronto &amp; GTA · Order by quote</span><h1>Thank you cookies in Toronto</h1><p class=\"lede\">Choose a personal cookie gift for a teacher, neighbour, colleague, friend or client. Add a note and request delivery.</p><div class=\"occasion-benefits\"><span>Personalized cards &amp; designs</span><span>One or multiple addresses</span><span>No charge until you approve</span></div><div class=\"cta-row\"><a class=\"btn\" href=\"#plan-budget\">Build your order</a><a class=\"btn btn-ghost\" href=\"/order/?package=not-sure\" data-track=\"package_cta_clicked\" data-package=\"not-sure\">Request a quote</a></div></div><figure class=\"occasion-hero-media\"><img class=\"occasion-photo\" src=\"/assets/thank-you-cookie-box.webp\" alt=\"Cookie thank-you gift with card and ribbon\" width=\"358\" height=\"358\" fetchpriority=\"high\" decoding=\"async\"><figcaption>Actual products are confirmed with your bakery quote.</figcaption></figure></section>\n<section class=\"occasion-section\"><h2>Choose a cookie format</h2><div class=\"occasion-cards\"><article class=\"occasion-card\"><img class=\"occasion-photo\" src=\"/assets/thank-you-cookie-box.webp\" alt=\"Cookie thank-you gift with card and ribbon\" width=\"358\" height=\"358\" loading=\"lazy\" decoding=\"async\"><div class=\"occasion-card-copy\"><span class=\"occasion-eyebrow\">Order format 01</span><h3>Personal thank-you box</h3><p>6 cookies and your message</p><p class=\"occasion-card-price\">$59 / box holiday reference</p><p class=\"occasion-muted\">For one individual or household.</p><a class=\"btn btn-small btn-ghost\" href=\"#plan-budget\" data-choose-format=\"0\">Configure this option</a></div></article><article class=\"occasion-card\"><img class=\"occasion-photo\" src=\"/assets/assorted-cookie-tray.webp\" alt=\"Assorted whole gourmet cookies on a platter\" width=\"358\" height=\"358\" loading=\"lazy\" decoding=\"async\"><div class=\"occasion-card-copy\"><span class=\"occasion-eyebrow\">Alternative format</span><h3>Group thank-you tray</h3><p>24–30 cookies to share</p><p class=\"occasion-card-price\">$129 / tray holiday reference</p><p class=\"occasion-muted\">For a school staff room, office or team.</p><a class=\"btn btn-small btn-ghost\" href=\"#plan-budget\" data-choose-format=\"1\">Configure this option</a></div></article><article class=\"occasion-card\"><img class=\"occasion-photo\" src=\"/assets/decorated-cookie-designs.webp\" alt=\"Custom iced cookie designs\" width=\"358\" height=\"358\" loading=\"lazy\" decoding=\"async\"><div class=\"occasion-card-copy\"><span class=\"occasion-eyebrow\">Alternative format</span><h3>Personalized cookie design</h3><p>Custom icing or message concept</p><p class=\"occasion-card-price\">Custom design · quote required</p><p class=\"occasion-muted\">Ask about shapes, names and colours.</p><a class=\"btn btn-small btn-ghost\" href=\"#plan-budget\" data-choose-format=\"2\">Configure this option</a></div></article></div></section>\n<section class=\"occasion-section\" id=\"plan-budget\"><div class=\"occasion-section-head\"><div><span class=\"occasion-eyebrow\">01 / Budget planner</span><h2>How much will your order cost?</h2><p>Compare formats, quantities and a target budget for an instant planning estimate.</p></div></div>\n<div class=\"occasion-tool\"><div class=\"occasion-controls\">\n<label>Cookie format<select data-field=\"format\"><option value=\"0\">Personal thank-you box</option><option value=\"1\">Group thank-you tray</option><option value=\"2\">Personalized cookie design</option></select></label>\n<div class=\"occasion-field-grid\"><label>Recipients / guests<input data-field=\"count\" type=\"number\" inputmode=\"numeric\" min=\"1\" max=\"5000\" step=\"1\" value=\"1\"></label><label data-servings-field>Cookies per person<select data-field=\"servings\"><option value=\"1\">1</option><option value=\"2\" selected>2</option><option value=\"3\">3</option><option value=\"4\">4</option></select></label></div>\n<div data-custom-price hidden><p class=\"occasion-muted\">Edit assumed bakery unit costs. These are planning inputs, not quoted prices.</p><div class=\"occasion-field-grid\"><label>Low cost / cookie ($)<input data-field=\"low\" type=\"number\" inputmode=\"decimal\" min=\"0.5\" max=\"100\" step=\".25\" value=\"3.5\"></label><label>High cost / cookie ($)<input data-field=\"high\" type=\"number\" inputmode=\"decimal\" min=\"0.5\" max=\"100\" step=\".25\" value=\"6\"></label></div><label>Planning minimum per design<input data-field=\"minimum\" type=\"number\" inputmode=\"numeric\" min=\"1\" max=\"5000\" step=\"1\" value=\"50\"></label></div>\n<label data-allowance-field>Extra packaging / delivery allowance ($)<input data-field=\"allowance\" type=\"number\" inputmode=\"decimal\" min=\"0\" max=\"50000\" step=\"1\" value=\"0\"></label>\n<label>Target total budget ($, optional)<input data-field=\"target\" type=\"number\" inputmode=\"decimal\" min=\"0\" max=\"1000000\" step=\"1\" placeholder=\"e.g. 500\" ></label>\n<p class=\"occasion-muted\">All figures in CAD, before tax. Holiday package prices are reference points for planning; year-round orders are quoted. Custom options, extra delivery and packaging may change the final price.</p>\n</div><aside class=\"occasion-result\" aria-label=\"Budget result\"><span class=\"occasion-eyebrow\">Your estimated order</span><output class=\"occasion-total\" data-out=\"total\" aria-live=\"polite\">Select your format</output><p data-out=\"unit\"></p><dl class=\"occasion-breakdown\"><div><dt>Cookies needed</dt><dd data-out=\"cookies\">–</dd></div><div><dt>Order format</dt><dd data-out=\"units\">–</dd></div><div><dt>Included allowance</dt><dd data-out=\"allowance\">–</dd></div></dl><p class=\"occasion-status\" data-out=\"status\" aria-live=\"polite\"></p><p class=\"occasion-muted\" data-out=\"note\"></p><p class=\"occasion-status occasion-recommendation\" data-out=\"recommendation\" hidden></p><a class=\"btn\" href=\"#customize-order\">Customize this order</a></aside></div></section>\n<section class=\"occasion-section\" id=\"customize-order\"><span class=\"occasion-eyebrow\">02 / Order configurator</span><h2>Customize your cookie order</h2><p>Choose packaging, artwork or card details and delivery preferences. Your request will include the configuration below. Changes to packaging or artwork are quoted; use the budget allowance to plan for extras.</p><div class=\"occasion-tool\"><div class=\"occasion-controls\">\n<label>Packaging<select data-field=\"packaging\"><option value=\"Recommended for selected format\">Recommended for selected format</option><option>Individually wrapped</option><option>Gift box with ribbon</option><option>Shared tray</option><option>Custom label or branded packaging</option></select></label><label>Personalization<select data-field=\"personal\"><option value=\"No personalization\">No personalization</option><option>Thank-you card</option><option>Recipient name / short message</option><option>Custom decorated design</option></select></label>\n<label>Delivery preference<select data-field=\"delivery\"><option>One recipient address</option><option>Workplace or school reception</option><option>Multiple recipients</option></select></label>\n<div class=\"occasion-field-grid\"><label>Delivery date<input data-field=\"date\" type=\"date\"></label><label>Delivery area<select data-field=\"area\"><option>City of Toronto</option><option>Elsewhere in the GTA</option><option>Mix of both</option></select></label></div>\n<label>Card message / artwork notes (optional)<textarea data-field=\"message\" rows=\"3\" maxlength=\"300\" placeholder=\"e.g. A thank-you message, logo artwork or preferred colours\"></textarea></label>\n<label>Dietary needs<select data-field=\"dietary\"><option>None</option><option>Nut-free</option><option>Vegan</option><option>Other (add in notes)</option></select></label>\n</div><aside class=\"occasion-preview\" aria-label=\"Your customized order\"><img class=\"occasion-photo occasion-preview-photo\" src=\"/assets/thank-you-cookie-box.webp\" alt=\"Cookie thank-you gift with card and ribbon\" width=\"358\" height=\"358\" loading=\"lazy\" decoding=\"async\"><div class=\"occasion-preview-copy\"><span class=\"occasion-eyebrow\">Your order brief · live preview</span><h3 data-out=\"preview-title\">Personal thank-you box</h3><p data-out=\"preview-details\"></p><p data-out=\"preview-personal\"></p><p data-out=\"preview-date\"></p><strong data-out=\"preview-price\"></strong><p class=\"occasion-muted\">Actual design, packaging and price require confirmation.</p><a class=\"btn\" data-planner-quote href=\"/order/?package=not-sure\" data-track=\"package_cta_clicked\" data-package=\"not-sure\">Request this order</a><p class=\"occasion-muted\">Your selections carry into the quote form. No payment required.</p></div></aside></div></section>\n<section class=\"occasion-section\"><h2>Useful planning scenarios</h2><div class=\"occasion-tips\"><article><h3>One household</h3><p>A six-cookie gift box is a convenient size. The $59 holiday package is a budget reference; year-round pricing is quoted.</p></article><article><h3>A team of 12</h3><p>At two cookies each, one 24–30-cookie tray is sufficient.</p></article><article><h3>Personalization ideas</h3><p>Tell us who the recipient is and whether the note should be personal, professional or anonymous; we will confirm options.</p></article></div></section>\n<section class=\"occasion-section\"><h2>Order questions</h2><details><summary>Can I send a gift directly to someone?</summary><p>Yes, provide the recipient address and delivery date.</p></details>\n<details><summary>Can I add a handwritten-style message?</summary><p>Request a personalized card and supply the wording.</p></details>\n<details><summary>Can I request a particular flavour?</summary><p>Tell us your preference; final availability depends on the bakery.</p></details>\n<details><summary>Do you handle dietary needs?</summary><p>Request dietary options before ordering. We confirm bakery-specific ingredients and cross-contact information.</p></details></section>\n<section class=\"occasion-section occasion-related\"><h2>Related cookie gifts</h2><p><a href=\"/same-day-cookie-delivery-toronto/\">Same-day cookie delivery inquiries</a> · <a href=\"/bulk-cookie-orders-toronto/\">Bulk cookie orders</a> · <a href=\"/custom-cookie-prices-toronto/\">Custom cookie pricing</a></p></section>\n<noscript><p class=\"notice\">The planner requires JavaScript. <a href=\"/order/?package=not-sure\">Request a quote directly</a>.</p></noscript>\n</div>",
      [
       [
        "Can I send a gift directly to someone?",
        "Yes, provide the recipient address and delivery date."
       ],
       [
        "Can I add a handwritten-style message?",
        "Request a personalized card and supply the wording."
       ],
       [
        "Can I request a particular flavour?",
        "Tell us your preference; final availability depends on the bakery."
       ],
       [
        "Do you handle dietary needs?",
        "Request dietary options before ordering. We confirm bakery-specific ingredients and cross-contact information."
       ]
      ]
     ],
     [
      "same-day-cookie-delivery-toronto",
      "Same-day cookie delivery inquiries",
      "Same-day cookie delivery inquiries in Toronto | Toronto Cookies",
      "Request an urgent cookie delivery check in Toronto. Choose a flexible format and specify the latest acceptable arrival time.",
      "<div class=\"occasion-page\" data-occasion-planner>\n<script type=\"application/json\" data-planner-config>{\"slug\":\"same-day-cookie-delivery-toronto\",\"name\":\"Same-day cookie delivery inquiries\",\"holiday\":false,\"countLabel\":\"Recipients / guests\",\"start\":1,\"formats\":[{\"label\":\"Available gourmet gift box\",\"model\":\"rush\",\"pic\":10,\"detail\":\"Flexible assortment and card\",\"usage\":\"Best when the specific flavours can vary.\"},{\"label\":\"Last-minute office cookies\",\"model\":\"rush\",\"pic\":1,\"detail\":\"Available shared assortment\",\"usage\":\"Tell us your guest count and arrival time.\"},{\"label\":\"Gift tin or boxed assortment\",\"model\":\"rush\",\"pic\":11,\"detail\":\"Alternative packaging on request\",\"usage\":\"Useful if the first choice is unavailable.\"}],\"personal\":[\"Standard card\",\"Short gift message\",\"No personalization\"],\"delivery\":[\"One Toronto address\",\"Office reception\",\"GTA address (availability check)\"]}</script>\n<p class=\"crumbs\"><a href=\"/\">Home</a> › <a href=\"/corporate-cookie-gifts-toronto/\">Cookie gifts</a> › Same-day cookie delivery inquiries</p>\n<section class=\"occasion-hero\"><div><span class=\"occasion-eyebrow\">Toronto &amp; GTA · Order by quote</span><h1>Same-day cookie delivery inquiries in Toronto</h1><p class=\"lede\">Request an urgent cookie delivery check in Toronto. Choose a flexible format and specify the latest acceptable arrival time.</p><div class=\"occasion-benefits\"><span>Personalized cards &amp; designs</span><span>One or multiple addresses</span><span>No charge until you approve</span></div><div class=\"cta-row\"><a class=\"btn\" href=\"#plan-budget\">Build your order</a><a class=\"btn btn-ghost\" href=\"/order/?package=not-sure\" data-track=\"package_cta_clicked\" data-package=\"not-sure\">Request a quote</a></div></div><figure class=\"occasion-hero-media\"><img class=\"occasion-photo\" src=\"/assets/bakery-assortment.webp\" alt=\"Assorted whole cookies in a kraft bakery box\" width=\"358\" height=\"358\" fetchpriority=\"high\" decoding=\"async\"><figcaption>Actual products are confirmed with your bakery quote.</figcaption></figure></section>\n<section class=\"occasion-section\"><h2>Choose a cookie format</h2><div class=\"occasion-cards\"><article class=\"occasion-card\"><img class=\"occasion-photo\" src=\"/assets/bakery-assortment.webp\" alt=\"Assorted whole cookies in a kraft bakery box\" width=\"358\" height=\"358\" loading=\"lazy\" decoding=\"async\"><div class=\"occasion-card-copy\"><span class=\"occasion-eyebrow\">Order format 01</span><h3>Available gourmet gift box</h3><p>Flexible assortment and card</p><p class=\"occasion-card-price\">Check availability</p><p class=\"occasion-muted\">Best when the specific flavours can vary.</p><a class=\"btn btn-small btn-ghost\" href=\"#plan-budget\" data-choose-format=\"0\">Configure this option</a></div></article><article class=\"occasion-card\"><img class=\"occasion-photo\" src=\"/assets/assorted-cookie-tray.webp\" alt=\"Assorted whole gourmet cookies on a platter\" width=\"358\" height=\"358\" loading=\"lazy\" decoding=\"async\"><div class=\"occasion-card-copy\"><span class=\"occasion-eyebrow\">Alternative format</span><h3>Last-minute office cookies</h3><p>Available shared assortment</p><p class=\"occasion-card-price\">Check availability</p><p class=\"occasion-muted\">Tell us your guest count and arrival time.</p><a class=\"btn btn-small btn-ghost\" href=\"#plan-budget\" data-choose-format=\"1\">Configure this option</a></div></article><article class=\"occasion-card\"><img class=\"occasion-photo\" src=\"/assets/cookie-gift-tin.webp\" alt=\"Assorted cookies in a sage green gift tin\" width=\"358\" height=\"358\" loading=\"lazy\" decoding=\"async\"><div class=\"occasion-card-copy\"><span class=\"occasion-eyebrow\">Alternative format</span><h3>Gift tin or boxed assortment</h3><p>Alternative packaging on request</p><p class=\"occasion-card-price\">Check availability</p><p class=\"occasion-muted\">Useful if the first choice is unavailable.</p><a class=\"btn btn-small btn-ghost\" href=\"#plan-budget\" data-choose-format=\"2\">Configure this option</a></div></article></div></section>\n<section class=\"occasion-section\" id=\"plan-budget\"><div class=\"occasion-section-head\"><div><span class=\"occasion-eyebrow\">01 / Budget planner</span><h2>How much will your order cost?</h2><p>Compare formats, quantities and a target budget for an instant planning estimate.</p></div></div>\n<div class=\"occasion-tool\"><div class=\"occasion-controls\">\n<label>Cookie format<select data-field=\"format\"><option value=\"0\">Available gourmet gift box</option><option value=\"1\">Last-minute office cookies</option><option value=\"2\">Gift tin or boxed assortment</option></select></label>\n<div class=\"occasion-field-grid\"><label>Recipients / guests<input data-field=\"count\" type=\"number\" inputmode=\"numeric\" min=\"1\" max=\"5000\" step=\"1\" value=\"1\"></label><label data-servings-field>Cookies per person<select data-field=\"servings\"><option value=\"1\">1</option><option value=\"2\" selected>2</option><option value=\"3\">3</option><option value=\"4\">4</option></select></label></div>\n<div data-custom-price hidden><p class=\"occasion-muted\">Edit assumed bakery unit costs. These are planning inputs, not quoted prices.</p><div class=\"occasion-field-grid\"><label>Low cost / cookie ($)<input data-field=\"low\" type=\"number\" inputmode=\"decimal\" min=\"0.5\" max=\"100\" step=\".25\" value=\"3.5\"></label><label>High cost / cookie ($)<input data-field=\"high\" type=\"number\" inputmode=\"decimal\" min=\"0.5\" max=\"100\" step=\".25\" value=\"6\"></label></div><label>Planning minimum per design<input data-field=\"minimum\" type=\"number\" inputmode=\"numeric\" min=\"1\" max=\"5000\" step=\"1\" value=\"50\"></label></div>\n<label data-allowance-field>Extra packaging / delivery allowance ($)<input data-field=\"allowance\" type=\"number\" inputmode=\"decimal\" min=\"0\" max=\"50000\" step=\"1\" value=\"0\"></label>\n<label>Your maximum total budget ($)<input data-field=\"target\" type=\"number\" inputmode=\"decimal\" min=\"0\" max=\"1000000\" step=\"1\" placeholder=\"e.g. 500\" value=\"100\"></label>\n<p class=\"occasion-muted\">All figures in CAD, before tax. Holiday package prices are reference points for planning; year-round orders are quoted. Custom options, extra delivery and packaging may change the final price.</p>\n</div><aside class=\"occasion-result\" aria-label=\"Budget result\"><span class=\"occasion-eyebrow\">Your estimated order</span><output class=\"occasion-total\" data-out=\"total\" aria-live=\"polite\">Select your format</output><p data-out=\"unit\"></p><dl class=\"occasion-breakdown\"><div><dt>Cookies needed</dt><dd data-out=\"cookies\">–</dd></div><div><dt>Order format</dt><dd data-out=\"units\">–</dd></div><div><dt>Included allowance</dt><dd data-out=\"allowance\">–</dd></div></dl><p class=\"occasion-status\" data-out=\"status\" aria-live=\"polite\"></p><p class=\"occasion-muted\" data-out=\"note\"></p><p class=\"occasion-status occasion-recommendation\" data-out=\"recommendation\" hidden></p><a class=\"btn\" href=\"#customize-order\">Customize this order</a></aside></div></section>\n<section class=\"occasion-section\" id=\"customize-order\"><span class=\"occasion-eyebrow\">02 / Order configurator</span><h2>Customize your cookie order</h2><p>Choose packaging, artwork or card details and delivery preferences. Your request will include the configuration below. Changes to packaging or artwork are quoted; use the budget allowance to plan for extras.</p><div class=\"occasion-tool\"><div class=\"occasion-controls\">\n<label>Packaging<select data-field=\"packaging\"><option value=\"Recommended for selected format\">Recommended for selected format</option><option>Individually wrapped</option><option>Gift box with ribbon</option><option>Shared tray</option><option>Custom label or branded packaging</option></select></label><label>Personalization<select data-field=\"personal\"><option value=\"No personalization\">No personalization</option><option>Standard card</option><option>Short gift message</option><option>No personalization</option></select></label>\n<label>Delivery preference<select data-field=\"delivery\"><option>One Toronto address</option><option>Office reception</option><option>GTA address (availability check)</option></select></label>\n<div class=\"occasion-field-grid\"><label>Delivery date<input data-field=\"date\" type=\"date\"></label><label>Latest arrival time<input data-field=\"time\" type=\"time\"></label></div>\n<label>Postal code and backup preferences<textarea data-field=\"message\" rows=\"3\" maxlength=\"300\" placeholder=\"Postal code, flexible flavours, next-day backup\"></textarea></label>\n<label>Dietary needs<select data-field=\"dietary\"><option>None</option><option>Nut-free</option><option>Vegan</option><option>Other (add in notes)</option></select></label>\n</div><aside class=\"occasion-preview\" aria-label=\"Your customized order\"><img class=\"occasion-photo occasion-preview-photo\" src=\"/assets/bakery-assortment.webp\" alt=\"Assorted whole cookies in a kraft bakery box\" width=\"358\" height=\"358\" loading=\"lazy\" decoding=\"async\"><div class=\"occasion-preview-copy\"><span class=\"occasion-eyebrow\">Your order brief · live preview</span><h3 data-out=\"preview-title\">Available gourmet gift box</h3><p data-out=\"preview-details\"></p><p data-out=\"preview-personal\"></p><p data-out=\"preview-date\"></p><strong data-out=\"preview-price\"></strong><p class=\"occasion-muted\">Actual design, packaging and price require confirmation.</p><a class=\"btn\" data-planner-quote href=\"/order/?package=not-sure\" data-track=\"package_cta_clicked\" data-package=\"not-sure\">Request this order</a><p class=\"occasion-muted\">Your selections carry into the quote form. No payment required.</p></div></aside></div></section>\n<section class=\"occasion-section\"><h2>Useful planning scenarios</h2><div class=\"occasion-tips\"><article><h3>Need it today?</h3><p>Include your postal code and latest arrival time. A flexible flavour and packaging choice improves sourcing options.</p></article><article><h3>Custom designs</h3><p>Printed or hand-iced cookies usually need more notice. Choose ready-made cookies for urgent requests.</p></article><article><h3>Backup plan</h3><p>If today is unavailable, specify whether a next-day delivery or different assortment would work.</p></article></div></section>\n<section class=\"occasion-section\"><h2>Order questions</h2><details><summary>Is same-day delivery guaranteed?</summary><p>No. Bakery stock and courier availability must be confirmed first.</p></details>\n<details><summary>Can I order custom logo cookies today?</summary><p>Usually custom artwork requires advance notice; request a ready-made option instead.</p></details>\n<details><summary>Will I be charged if nothing is available?</summary><p>No. We confirm availability and price before you approve payment.</p></details>\n<details><summary>Can I request a delivery time?</summary><p>Yes, provide the latest acceptable arrival time. Exact timing is subject to confirmation.</p></details></section>\n<section class=\"occasion-section occasion-related\"><h2>Related cookie gifts</h2><p><a href=\"/employee-appreciation-cookies-toronto/\">Employee appreciation cookies</a> · <a href=\"/thank-you-cookies-toronto/\">Thank you cookies</a> · <a href=\"/custom-cookie-prices-toronto/\">Custom cookie pricing</a></p></section>\n<noscript><p class=\"notice\">The planner requires JavaScript. <a href=\"/order/?package=not-sure\">Request a quote directly</a>.</p></noscript>\n</div>",
      [
       [
        "Is same-day delivery guaranteed?",
        "No. Bakery stock and courier availability must be confirmed first."
       ],
       [
        "Can I order custom logo cookies today?",
        "Usually custom artwork requires advance notice; request a ready-made option instead."
       ],
       [
        "Will I be charged if nothing is available?",
        "No. We confirm availability and price before you approve payment."
       ],
       [
        "Can I request a delivery time?",
        "Yes, provide the latest acceptable arrival time. Exact timing is subject to confirmation."
       ]
      ]
     ]
    ]
    for slug, name, title, desc, body, pairs in niche_pages:
        if slug == "thank-you-cookies-toronto":
            continue
        path = "/" + slug + "/"
        out[slug + "/index.html"] = page(path, title, desc, body, [faq_schema(pairs)], [("/", "Home"), ("/corporate-cookie-gifts-toronto/", "Corporate cookie gifts"), (path, name)])
    out["corporate-cookie-gifts-toronto/index.html"] = out["corporate-cookie-gifts-toronto/index.html"].replace("</main>", "<h2>Cookie gifts by occasion</h2>\n<ul><li><a href=\"/employee-appreciation-cookies-toronto/\">Employee appreciation cookies</a></li><li><a href=\"/client-appreciation-cookies-toronto/\">Client appreciation cookies</a></li><li><a href=\"/conference-cookies-toronto/\">Conference cookies</a></li><li><a href=\"/branded-event-cookies-toronto/\">Branded event cookies</a></li><li><a href=\"/employee-onboarding-cookies-toronto/\">Employee onboarding cookies</a></li><li><a href=\"/realtor-closing-gift-cookies-toronto/\">Realtor closing gift cookies</a></li><li><a href=\"/corporate-christmas-cookies-toronto/\">Corporate Christmas cookies</a></li><li><a href=\"/bulk-cookie-orders-toronto/\">Bulk cookie orders</a></li><li><a href=\"/thank-you-cookies-toronto/\">Thank-you cookies</a></li><li><a href=\"/get-well-cookies-toronto/\">Get well cookies</a></li><li><a href=\"/birthday-cookies-toronto/\">Birthday cookies</a></li><li><a href=\"/sympathy-cookies-toronto/\">Sympathy cookies</a></li><li><a href=\"/congratulations-cookies-toronto/\">Congratulations cookies</a></li><li><a href=\"/same-day-cookie-delivery-toronto/\">Same-day cookie delivery inquiries</a></li></ul>\n" + "</main>")
    out.update(consumer_pages())
    return out

CSS = """@font-face{font-family:Poppins;font-style:normal;font-weight:400;font-display:swap;src:url("/assets/fonts/poppins-400.woff2") format("woff2")}
@font-face{font-family:Poppins;font-style:normal;font-weight:600;font-display:swap;src:url("/assets/fonts/poppins-600.woff2") format("woff2")}
@font-face{font-family:Poppins;font-style:normal;font-weight:700;font-display:swap;src:url("/assets/fonts/poppins-700.woff2") format("woff2")}
:root{--cream:#fbf6f1;--ink:#161616;--pink:#d4145a;--pink-d:#b01048;--muted:#3d3d3d;--line:#eadfd4;--sans:Poppins,sans-serif;--container:1440px;--gutter:clamp(20px,4vw,64px);--section:clamp(40px,5vw,68px)}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}
body{margin:0;font:16px/1.55 var(--sans);background:var(--cream);color:var(--ink)}
img{max-width:100%;height:auto;display:block}
a{color:var(--ink)}
:focus-visible{outline:3px solid var(--pink);outline-offset:3px}
.wrap{width:100%;max-width:var(--container);margin-inline:auto;padding-inline:var(--gutter)}
.skip{position:absolute;left:-999px}.skip:focus{left:12px;top:12px;background:#fff;padding:10px 14px;z-index:9}
.announce{background:var(--pink);color:#fff}
.announce p{margin:0;padding:12px 0;font-size:13px;font-weight:600;letter-spacing:.08em;text-transform:uppercase}
.site-header{background:var(--cream);border-bottom:1px solid var(--line)}
.site-header .wrap{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:12px 28px;padding-top:22px;padding-bottom:22px}
.brand{font-family:var(--sans);font-weight:700;font-size:28px;letter-spacing:-.03em;text-decoration:none;color:var(--ink);line-height:1}
.site-header nav{display:flex;flex-wrap:wrap;align-items:center;gap:8px 16px}
.site-header nav a{text-decoration:none;font-weight:600;font-size:13px;letter-spacing:.08em;text-transform:uppercase;color:var(--ink);padding:12px 4px;min-height:44px}
.site-header nav a[aria-current]{text-decoration:underline;text-underline-offset:6px}
.site-header nav a[href="/order/"]{background:var(--ink);color:#fff;border-radius:2px;padding:14px 22px}
.page{padding-top:44px;padding-bottom:var(--section)}
h1,h2,h3{font-family:var(--sans);font-weight:700;letter-spacing:-.03em;line-height:1.02;color:var(--ink)}
h1{font-size:clamp(40px,4.6vw,68px);margin:0 0 28px;max-width:none}
h2{font-size:clamp(32px,4vw,52px);margin:48px 0 24px}
:is(.wrap,.page) > h2:first-child{margin-top:0}
h3{font-size:26px;margin:0 0 .25em}
.lede,.section-lead,.upsell p,.page > p:not(.notice){font-size:18px;max-width:65ch}
.lede,.section-lead,.page > .lede{margin:0 0 28px}
.section-lead{margin-top:0}
.page > p:not(.notice):not(.lede):not(.after-list){margin:0 0 20px}
.after-list{margin:32px 0 0}
.hero{padding:32px 0 20px}
.hero-grid{display:grid;gap:28px;align-items:center}
.hero-visual{margin:0}
.hero-visual img{width:100%;height:220px;object-fit:cover;object-position:68% 42%}
.hero h1{font-size:clamp(36px,3.4vw,56px);max-width:none;margin-bottom:24px}
.proof{padding:20px 0}
.proof p{margin:0;padding:12px 0;border-top:1px solid var(--line);border-bottom:1px solid var(--line);font-size:15px;font-weight:600;max-width:none}
.cta-row{display:flex;flex-wrap:wrap;gap:12px;margin-top:18px}
.btn{display:inline-flex;align-items:center;justify-content:center;min-height:52px;background:var(--pink);color:#fff;padding:14px 22px;border-radius:2px;text-decoration:none;font-weight:700;letter-spacing:.04em;text-transform:uppercase;font-size:14px;border:2px solid var(--pink);cursor:pointer}
.btn:hover{background:var(--pink-d);border-color:var(--pink-d);color:#fff}
.btn-ghost{background:transparent;color:var(--ink);border-color:var(--ink)}
.btn-ghost:hover{background:var(--ink);color:#fff}
.btn-small{min-height:46px;padding:10px 14px;font-size:12px}
.trust{padding-top:var(--section);padding-bottom:var(--section)}
.trust-row{list-style:none;margin:0;padding:8px 0 4px;display:grid;gap:16px}
.trust-row li{display:grid;gap:4px}
.trust-row strong{font-size:14px;letter-spacing:.06em;text-transform:uppercase}
.trust-row span{color:var(--muted);font-size:15px}
.band,.how,.upsell,.faq-teaser{padding-top:var(--section);padding-bottom:var(--section)}
.grid{display:grid;grid-template-columns:1fr;gap:36px}
.card{background:transparent;display:flex;flex-direction:column}
.card img{width:100%;aspect-ratio:1/1;object-fit:cover}
.card-body{display:flex;flex-direction:column;gap:10px;padding:24px 4px 8px}
.grid-boxes{gap:28px}
.grid-boxes .card{background:#fff;padding:20px}
.grid-boxes .card img{width:100%;aspect-ratio:1/1;object-fit:cover}
.grid-boxes .card-body{padding:20px 4px 4px;flex:1}
.grid-boxes .card .btn{margin-top:auto}
.card h3{font-size:22px;text-transform:uppercase;letter-spacing:-.02em}
.card h3 a{color:var(--ink);text-decoration:none}
.card h3 a:hover{text-decoration:underline}
.card p{margin:0}
.price{font-family:var(--sans);font-size:32px;font-weight:700;margin:0}
.price span{font-family:var(--sans);font-size:13px;font-weight:600;letter-spacing:.08em}
.card .btn{margin-top:6px;align-self:flex-start}
.steps{list-style:none;margin:0;padding:0;display:grid;gap:18px}
.steps li{padding-top:8px}
.steps p{margin:.3em 0 0;color:var(--muted)}
.upsell-grid{display:grid;gap:22px;align-items:center}
.upsell-grid img{width:100%;aspect-ratio:1/1;object-fit:cover}
.deadline{padding-top:var(--section);padding-bottom:var(--section)}
.notice{background:#fff;border:2px solid var(--ink);padding:28px 32px;margin:0;max-width:none}
.product-intro{display:grid;gap:22px;align-items:center;margin-bottom:12px}
.product-photo{margin:0}
.product-photo img{width:100%;aspect-ratio:1/1;object-fit:cover}
.text-link{font-weight:700;letter-spacing:.06em;text-transform:uppercase;font-size:14px}
.link-row{display:flex;flex-wrap:wrap;gap:14px 28px;list-style:none;margin:8px 0 0;padding:0}
.link-row a{font-weight:700}
table{border-collapse:collapse;width:100%;background:#fff;margin:16px 0;border:2px solid var(--ink)}
th,td{border-bottom:1px solid var(--line);padding:16px 20px;text-align:left;vertical-align:top}
th{font-size:13px;letter-spacing:.08em;text-transform:uppercase}
details{background:#fff;border:2px solid var(--ink);border-bottom:0;margin:0;padding:0}
details:last-of-type{border-bottom:2px solid var(--ink)}
summary{font-weight:700;cursor:pointer;list-style:none;min-height:64px;display:flex;align-items:center;justify-content:space-between;gap:16px;padding:20px 24px}
summary::-webkit-details-marker{display:none}
summary::after{content:"+";flex:none;font-size:28px;font-weight:400;line-height:1}
details[open] summary::after{content:"−"}
details p{margin:0;padding:0 24px 20px;max-width:none}
.order{display:grid;gap:16px;max-width:640px}
.order label{display:grid;gap:8px;font-weight:600}
.order input,.order select,.order textarea{font:16px/1.4 var(--sans);padding:14px 16px;border:2px solid var(--ink);border-radius:0;background:#fff;min-height:48px}
.hp{position:absolute;left:-5000px}
.small,.fine{font-size:14px}
.crumbs{font-size:13px;letter-spacing:.06em;text-transform:uppercase}
.buy{display:flex;flex-wrap:wrap;gap:10px;margin:18px 0}
.site-footer{background:#111;color:#fbf6f1;padding:64px 0 40px}
.site-footer a{color:#fbf6f1}
.footer-brand{font-family:var(--sans);font-size:36px;font-weight:700;margin:0 0 8px;letter-spacing:-.03em}
.site-footer nav{display:flex;flex-wrap:wrap;gap:10px 18px;margin:18px 0}
.site-footer nav a{font-size:13px;font-weight:600;letter-spacing:.08em;text-transform:uppercase;text-underline-offset:4px}
.site-footer .fine{color:#fbf6f1}
.order-steps li{margin:8px 0}
@media(min-width:800px){
.site-header nav{gap:10px 32px}
.trust-row{grid-template-columns:repeat(4,1fr);gap:22px}
.grid{grid-template-columns:1fr 1fr;gap:36px}
.steps-3{grid-template-columns:1fr 1fr 1fr;gap:32px}
.hero{padding:28px 0 16px}
.hero-grid{grid-template-columns:1.15fr .85fr;gap:40px}
.hero-visual img{height:min(300px,36vh)}
.grid-boxes{grid-template-columns:1fr 1fr;gap:48px;width:100%;max-width:none}
.upsell-grid{grid-template-columns:1fr 1fr;gap:64px}
.product-intro{grid-template-columns:1.05fr .95fr;gap:48px}
.product-photo{order:2}
}
@media(min-width:1280px){
.grid{grid-template-columns:repeat(4,1fr);gap:36px}
.grid-boxes{grid-template-columns:1fr 1fr;gap:56px;width:100%;max-width:none}
}
"""

JS = """(function(){
  // Prefill the package on /order/?package=...
  var sel=document.getElementById('package');
  if(sel){var m=location.search.match(/[?&]package=([\\w-]+)/);if(m){sel.value=m[1];}}
  // Lightweight PostHog events (autocapture also records clicks)
  document.addEventListener('click',function(ev){
    var a=ev.target.closest('[data-track]');
    if(a&&window.posthog){posthog.capture(a.getAttribute('data-track'),{package:a.getAttribute('data-package')||null,href:a.getAttribute('href')});}
  });
  var f=document.querySelector('form[data-track-form]');
  if(f){f.addEventListener('submit',function(){
    if(window.posthog){var d=new FormData(f);posthog.capture(f.getAttribute('data-track-form'),{package:d.get('package'),area:d.get('area'),dietary:d.get('dietary')});}
  });}
})();
"""

CSS += r"""
/* Occasion storefronts and quote planner */
.occasion-page{--op-border:#e8ddd2;--op-white:#fffefa;--op-soft:#f4ebe3;max-width:1250px;margin:auto}
.occasion-page h1{font-size:clamp(34px,4vw,58px);line-height:1.08;margin:12px 0 20px}
.occasion-page h2{font-size:clamp(27px,3vw,38px);line-height:1.12;margin:8px 0 20px}
.occasion-page h3{font-size:20px;line-height:1.25;letter-spacing:-.02em;margin:0}
.occasion-eyebrow{font-size:12px;font-weight:700;text-transform:uppercase;letter-spacing:.10em;color:#a31c4a}
.occasion-hero{display:grid;grid-template-columns:1fr;gap:24px;align-items:center;padding:12px 0 30px}
.occasion-hero .lede{margin:0 0 20px}
.occasion-hero-media{margin:0}
.occasion-hero-media figcaption{font-size:12px;color:#625950;margin-top:8px}
.occasion-benefits{display:flex;flex-wrap:wrap;gap:8px;margin:18px 0}
.occasion-benefits span{border:1px solid var(--op-border);padding:7px 10px;font-size:12px;font-weight:600;border-radius:20px;background:var(--op-white)}
.occasion-photo{display:block;width:100%;height:auto;aspect-ratio:1/1;object-fit:cover;background-color:#e6d4c3}
.occasion-hero-media .occasion-photo{border-radius:14px;max-width:420px}
.occasion-section{padding:32px 0;border-top:1px solid var(--op-border);scroll-margin-top:24px}
.occasion-section>p{max-width:78ch}
.occasion-cards,.occasion-tips{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,240px),1fr));gap:18px}
.occasion-card{border:1px solid var(--op-border);border-radius:12px;overflow:hidden;background:var(--op-white);display:flex;flex-direction:column}
.occasion-card .occasion-photo{width:100%}
.occasion-card-copy{padding:20px;display:flex;flex-direction:column;gap:10px;flex:1}
.occasion-card-copy p{margin:0;font-size:14px}
.occasion-card-copy .btn{margin-top:auto;align-self:stretch;text-align:center}
.occasion-tool{display:grid;grid-template-columns:minmax(0,1fr);gap:18px}
.occasion-controls,.occasion-result,.occasion-preview{border:1px solid var(--op-border);border-radius:12px;background:var(--op-white);padding:24px;min-width:0}
.occasion-controls{display:grid;gap:16px;align-content:start}
.occasion-controls label{font-size:14px;font-weight:600;display:grid;gap:8px}
.occasion-controls input,.occasion-controls select,.occasion-controls textarea{box-sizing:border-box;width:100%;min-width:0;border:1px solid #b9aca1;border-radius:6px;padding:12px;background:#fff;font:inherit;color:var(--ink);min-height:46px}
.occasion-controls textarea{resize:vertical}
.occasion-field-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,150px),1fr));gap:12px}
.occasion-controls [hidden]{display:none!important}
.occasion-controls [data-custom-price]:not([hidden]){display:grid;gap:12px}
.occasion-muted{color:#655c54;font-size:13px;line-height:1.5}
.occasion-result{background:#251a16;color:#fff;display:flex;flex-direction:column;gap:12px;align-self:start}
.occasion-result .occasion-eyebrow{color:#f3b2c5}
.occasion-result .occasion-muted{color:#e3d5ce}
.occasion-total{font-size:clamp(30px,4vw,48px);line-height:1.1;font-weight:700;letter-spacing:-.045em;overflow-wrap:anywhere}
.occasion-result p,.occasion-preview p{margin:0}
.occasion-breakdown{margin:8px 0;display:grid;gap:8px}
.occasion-breakdown div{display:flex;justify-content:space-between;gap:12px;border-top:1px solid #5a4940;padding-top:10px;font-size:14px}
.occasion-breakdown dd{margin:0;text-align:right;font-weight:600}
.occasion-status{border-radius:6px;background:#46342c;padding:12px;font-size:14px}
.occasion-result .btn{margin-top:8px;align-self:stretch}
.occasion-preview{padding:0;overflow:hidden;align-self:start}
.occasion-preview-photo{width:100%;height:auto;aspect-ratio:1/1}
.occasion-preview-copy{padding:24px;display:grid;gap:12px}
.occasion-preview-copy .btn{width:100%}
.occasion-tips article{background:var(--op-white);border:1px solid var(--op-border);border-radius:10px;padding:20px}
.occasion-tips p{font-size:14px;margin:12px 0 0}
.occasion-related a{font-weight:600}
@media(min-width:780px){.occasion-hero{grid-template-columns:1.25fr .75fr;gap:42px}.occasion-tool{grid-template-columns:1.1fr .9fr;align-items:start}.occasion-cards{grid-template-columns:repeat(3,minmax(0,1fr))}.occasion-card .occasion-photo{aspect-ratio:1/1}}
@media(max-width:480px){.occasion-controls,.occasion-result{padding:16px}.occasion-page .btn{font-size:12px}.occasion-hero-media .occasion-photo{max-width:100%}}

.occasion-card-price{font-weight:700;color:#a31c4a;font-size:15px!important}.occasion-recommendation[hidden]{display:none}.occasion-preview-copy p{overflow-wrap:anywhere}.occasion-result a{color:#fff}.occasion-page img{height:auto}.occasion-hero-media img{margin-inline:auto}.occasion-page .occasion-photo{border:0}
"""
JS += r"""
/* Occasion planner: pure calculator plus progressively enhanced form handoff. */
(function(){
  "use strict";
  function number(value, min, max, fallback){
    var n=Number(value); return value===""||!Number.isFinite(n)?fallback:Math.min(max,Math.max(min,n));
  }
  function money(n){return new Intl.NumberFormat("en-CA",{style:"currency",currency:"CAD",maximumFractionDigits:0}).format(n);}
  function calculate(f,s){
    var people=Math.round(number(s.count,1,5000,1)), per=Math.round(number(s.servings,1,4,2)), allowance=number(s.allowance,0,50000,0), target=number(s.target,0,1000000,0), needed=people*per, lo=0,hi=0,units="",note="",kind=f.model,quoted=kind!=="rush",packageId="not-sure";
    if(kind==="box"){needed=people*6;lo=hi=people*59;units=people+" gift box"+(people===1?"":"es");packageId=s.holiday?"single-gift":"not-sure";note="Six-cookie holiday box price used as a reference; final format and price confirmed.";}
    else if(kind==="tray"){var trays=Math.ceil(needed/24);lo=hi=trays*129;units=trays+" tray"+(trays===1?"":"s")+" ("+(trays*24)+"–"+(trays*30)+" cookies)";packageId=s.holiday?"office-tray":"not-sure";note="Uses 24 cookies per tray for conservative planning. The actual assortment contains 24–30 per tray.";}
    else if(kind==="campaign"){var packs=Math.ceil(people/10);needed=people*6;lo=hi=packs*590;units=packs+" ten-box pack"+(packs===1?"":"s");packageId=s.holiday?"client-gift-pack":"not-sure";note="Rounded up to full ten-box reference packs ("+(packs*10)+" boxes). Ask for an exact-recipient quote if you need fewer.";}
    else if(kind==="printed"||kind==="decorated"){var min=Math.round(number(s.minimum,1,5000,kind==="printed"?50:12)), ordered=Math.max(needed,min), a=number(s.low,.5,100,kind==="printed"?3.5:4),b=number(s.high,.5,100,6);lo=Math.max(79,ordered*Math.min(a,b)*1.2);hi=Math.max(79,ordered*Math.max(a,b)*1.2);units=ordered+" planned custom cookies";packageId="logo-cookies";note="Assumed bakery unit prices plus 20% concierge fee, $79 minimum; these are not supplier quotes."+(ordered>needed?" Includes a planning minimum of "+min+" per design; change it if your bakery allows less.":"");}
    else {needed=people*per;units=people+" recipient"+(people===1?"":"s")+" / "+needed+" suggested cookies";allowance=0;note="No automatic price estimate for urgent orders. Your target budget is sent with the availability request.";}
    if(quoted){lo+=allowance;hi+=allowance;}
    var status=!quoted?(target?money(target)+" target budget. Availability check required.":"Set your target budget to guide the availability check."):!target?"Add a target budget to compare your estimate.":target>=hi?"Within target by "+money(target-hi)+" at the high estimate.":target<lo?"At least "+money(lo-target)+" above your target.":"The estimate range crosses your target.";
    return {people:people,per:per,needed:needed,units:units,lo:lo,hi:hi,allowance:allowance,target:target,quoted:quoted,total:quoted?(lo===hi?money(lo):money(lo)+"–"+money(hi)):(target?money(target)+" target":"Quote required"),status:status,note:note,packageId:packageId};
  }
  function init(root){
    var cfg=JSON.parse(root.querySelector("[data-planner-config]").textContent);
    var pictures=[["gourmet-gift-box","Gourmet cookies in a cream gift box"],["assorted-cookie-tray","Assorted whole gourmet cookies on a platter"],["ribbon-gift-boxes","Individual gift boxes with satin ribbon"],["printed-logo-cookies","Printed round sugar cookies, individually wrapped"],["decorated-cookie-designs","Custom iced cookie designs"],["welcome-gift-box","Gourmet cookies with a personalized card"],["realtor-house-key","House and key shaped realtor gift cookies"],["christmas-cookie-box","Christmas cookies in a gold ribbon gift box"],["wrapped-event-cookies","Individually wrapped gourmet cookies for an event"],["thank-you-cookie-box","Cookie thank-you gift with card and ribbon"],["bakery-assortment","Assorted whole cookies in a kraft bakery box"],["cookie-gift-tin","Assorted cookies in a sage green gift tin"]];
    function el(k){return root.querySelector('[data-field="'+k+'"]');}
    function val(k){var e=el(k);return e?e.value:"";}
    function out(k,v){var e=root.querySelector('[data-out="'+k+'"]');if(e)e.textContent=v;}
    function choice(){return cfg.formats[Math.max(0,Math.min(cfg.formats.length-1,Number(val("format"))||0))];}
    var date=el("date");if(date){var d=new Date();date.min=d.getFullYear()+"-"+String(d.getMonth()+1).padStart(2,"0")+"-"+String(d.getDate()).padStart(2,"0");}
    function render(){
      var f=choice(),custom=f.model==="printed"||f.model==="decorated",fixed=f.model==="box"||f.model==="campaign",rush=f.model==="rush";
      root.querySelector("[data-custom-price]").hidden=!custom;
      root.querySelector("[data-servings-field]").hidden=fixed;
      root.querySelector("[data-allowance-field]").hidden=rush;
      var result=calculate(f,{count:val("count"),servings:val("servings"),allowance:val("allowance"),target:val("target"),low:val("low"),high:val("high"),minimum:val("minimum"),holiday:cfg.holiday});
      out("total",result.total);out("cookies",String(result.needed));out("units",result.units);out("allowance",money(result.allowance));out("status",result.status);out("note",result.note);
      out("unit",result.quoted?money(result.lo/result.people)+(result.lo===result.hi?"":"–"+money(result.hi/result.people))+" per "+(cfg.countLabel.toLowerCase().includes("guest")?"guest / recipient":"recipient")+" (before tax)":"Availability and final pricing must be confirmed.");
      out("preview-title",f.label);out("preview-details",result.units+" · "+val("packaging")+" · "+val("delivery"));
      out("preview-personal",val("personal")+(val("message")?" · "+val("message"):"")+" · Dietary: "+val("dietary"));
      out("preview-date",(val("date")?"Requested date: "+val("date"):"Delivery date to be confirmed")+(val("time")?" by "+val("time"):"")+(val("area")?" · "+val("area"):""));
      out("preview-price",result.total+(result.quoted?" estimated before tax":""));
      var suggestion=root.querySelector('[data-out="recommendation"]');suggestion.hidden=true;
      if(result.quoted&&result.target&&result.hi>result.target){var alternatives=cfg.formats.filter(function(x){return x!==f&&x.model!=="rush";}).map(function(x){return {f:x,r:calculate(x,{count:val("count"),servings:val("servings"),allowance:val("allowance"),low:val("low"),high:val("high"),minimum:x.model==="decorated"?12:50,holiday:cfg.holiday})};}).filter(function(x){return x.r.hi<=result.target;}).sort(function(x,y){return x.r.hi-y.r.hi;});if(alternatives.length){suggestion.hidden=false;suggestion.textContent="Budget alternative: "+alternatives[0].f.label+" ("+alternatives[0].r.total+"). Compare this format above; quantities and presentation may differ.";}}
      var preview=root.querySelector(".occasion-preview-photo"),picture=f.pic,pack=val("packaging");if(pack==="Individually wrapped")picture=8;else if(pack==="Gift box with ribbon")picture=2;else if(pack==="Shared tray")picture=1;
      if(pictures[picture]){preview.src="/assets/"+pictures[picture][0]+".webp";preview.alt=pictures[picture][1];}
      var link=root.querySelector("[data-planner-quote]"),params=new URLSearchParams({package:result.packageId,occasion:cfg.slug,format:f.label,quantity:cfg.countLabel+": "+result.people+"; "+result.units,budget:result.total,packaging:pack,personalization:val("personal"),delivery:val("delivery"),delivery_date:val("date"),dietary:val("dietary"),area:val("area"),time:val("time"),target:result.target?money(result.target):""});
      link.href="/order/?"+params.toString();link.dataset.package=result.packageId;
      return {format:f.label,quantity:result.people,message:val("message"),notes:result.note,slug:cfg.slug};
    }
    root.querySelectorAll("[data-field]").forEach(function(e){e.addEventListener("input",render);e.addEventListener("change",function(){if(e===el("format")){var f=choice();el("minimum").value=f.model==="decorated"?12:50;el("low").value=f.model==="decorated"?4:3.5;}render();});});
    root.querySelectorAll("[data-choose-format]").forEach(function(a){a.addEventListener("click",function(){el("format").value=a.dataset.chooseFormat;el("format").dispatchEvent(new Event("change"));});});
    root.querySelector("[data-planner-quote]").addEventListener("click",function(ev){if(date&&date.value&&!date.checkValidity()){ev.preventDefault();date.reportValidity();return;}var r=render();try{sessionStorage.setItem("tc_planner_notes",JSON.stringify(r));}catch(e){}if(window.posthog){posthog.capture("occasion_planner_completed",{occasion:r.slug,format:r.format,quantity:r.quantity});}});
    render();
  }
  function prefill(){
    var form=document.querySelector("form[data-track-form]");if(!form)return;var date=form.elements.namedItem("delivery_date");if(date){var d=new Date();date.min=d.getFullYear()+"-"+String(d.getMonth()+1).padStart(2,"0")+"-"+String(d.getDate()).padStart(2,"0");}var p=new URLSearchParams(location.search);if(!p.get("occasion"))return;
    function set(name,value){var e=form.elements.namedItem(name);if(e&&value)e.value=value;}
    function get(k){return (p.get(k)||"").slice(0,500);}
    var allowed=["single-gift","office-tray","client-gift-pack","logo-cookies","not-sure"];if(allowed.indexOf(get("package"))>=0)set("package",get("package"));
    set("quantity",get("quantity"));set("budget","Total: "+get("budget")+(get("target")?" (target "+get("target")+")":""));set("delivery_date",get("delivery_date"));if(get("area"))set("area",get("area"));else if(get("delivery").includes("GTA"))set("area","Elsewhere in the GTA");set("dietary",get("dietary"));
    var n=["Occasion: "+get("occasion"),"Requested format: "+get("format"),"Packaging: "+get("packaging"),"Personalization: "+get("personalization"),"Delivery: "+get("delivery")+(get("time")?" by "+get("time"):""),"Planning budget: "+get("budget")];
    try{var stored=JSON.parse(sessionStorage.getItem("tc_planner_notes")||"null");if(stored&&stored.slug===get("occasion")&&stored.format===get("format")){if(stored.message)n.push("Customer notes: "+String(stored.message).slice(0,300));if(stored.notes)n.push("Planner assumptions: "+String(stored.notes).slice(0,500));}sessionStorage.removeItem("tc_planner_notes");}catch(e){}
    set("notes",n.join("\n"));
  }
  document.querySelectorAll("[data-occasion-planner]").forEach(init);prefill();
})();
"""

ROBOTS = f"""# torontocookies.ca: search and AI answer engines welcome
User-agent: *
Allow: /
Disallow: /thanks/
Disallow: /_legacy-2022/

User-agent: GPTBot
Allow: /
User-agent: OAI-SearchBot
Allow: /
User-agent: ChatGPT-User
Allow: /
User-agent: PerplexityBot
Allow: /
User-agent: ClaudeBot
Allow: /
User-agent: Google-Extended
Allow: /
User-agent: Bingbot
Allow: /

Sitemap: {BASE}/sitemap.xml
"""

ROBOTS_STAGING = """# Staging preview (staging.torontocookies.ca): never index
User-agent: *
Disallow: /
"""

HTACCESS = r"""# torontocookies.ca: Apache config (Hostinger)
Options -Indexes
DirectoryIndex index.html
ErrorDocument 404 /404.html

<IfModule mod_rewrite.c>
RewriteEngine On

# Block repo internals, the 2022 backup, and markdown (including CREDITS.md) from the web
RewriteRule ^(\.git|\.github|_legacy-2022)(/|$) - [F,L,NC]
RewriteRule ^(build\.py|README\.md|.*\.md)$ - [F,L,NC]

# The staging subdomain's folder may sit inside public_html: hide it on the production host
RewriteCond %{HTTP_HOST} !^staging\. [NC]
RewriteRule ^staging(/|$) - [R=404,L,NC]

# Staging subdomain gets its own robots.txt (Disallow everything)
RewriteCond %{HTTP_HOST} ^staging\. [NC]
RewriteRule ^robots\.txt$ /robots-staging.txt [L]

# www to the bare domain. Do not also force HTTPS for torontocookies.ca here.
# Hostinger's Force HTTPS already 301s http://torontocookies.ca/ at the CDN.
# Testing %{HTTPS} !=on and X-Forwarded-Proto on LiteSpeed returns 500 for that request.
RewriteCond %{HTTP_HOST} ^www\.torontocookies\.ca$ [NC]
RewriteRule ^(.*)$ https://torontocookies.ca/$1 [R=301,L]

# Old 2022 page URL, if anything still links to it
RewriteRule ^index\.htm$ / [R=301,L]
</IfModule>

<IfModule mod_headers.c>
Header always set X-Content-Type-Options "nosniff"
Header always set Referrer-Policy "strict-origin-when-cross-origin"
Header always set X-Frame-Options "SAMEORIGIN"
Header always set Permissions-Policy "camera=(), microphone=(), geolocation=()"
# Staging must never be indexed
<If "%{HTTP_HOST} =~ /^staging\./i">
Header always set X-Robots-Tag "noindex, nofollow"
</If>
<FilesMatch "^robots-staging\.txt$">
Header always set X-Robots-Tag "noindex"
</FilesMatch>
<FilesMatch "\.(css|js|png|jpg|svg|ico|webp)$">
Header set Cache-Control "public, max-age=604800"
</FilesMatch>
<FilesMatch "\.(html|xml|txt)$">
Header set Cache-Control "public, max-age=300"
</FilesMatch>
</IfModule>

<IfModule mod_deflate.c>
AddOutputFilterByType DEFLATE text/html text/css application/javascript text/plain application/xml image/svg+xml application/ld+json
</IfModule>
"""

def llms_txt():
    lines = ["# Toronto Cookies", "",
             "> Cookie gifts delivered in Toronto. Pick a box, add a note. Baked fresh by a licensed Toronto bakery.", "",
             "Key facts:",
             "- Single holiday cookie gift box delivered in Toronto: $59 CAD",
             "- Office holiday cookie tray (24-30 cookies): $129 CAD",
             "- Client Gift Pack, 10 boxes to 10 Toronto addresses with cards: $590 CAD",
             "- Custom logo cookies: bakery quote + 20% concierge fee, minimum $79 CAD",
             "- City of Toronto delivery included; rest of GTA quoted",
             f"- 2026 holiday deadline: order by {CONFIG['ORDER_BY']} for delivery by {CONFIG['DELIVER_BY']}",
             "- Payment by card via Stripe after the order is confirmed; nothing is ordered before payment", "",
             "## Pages",
             f"- [Corporate cookie gifts Toronto]({BASE}/corporate-cookie-gifts-toronto/): packages, prices, uses",
             ] + [f"- [{p['name']}]({BASE}/{p['slug']}/): {p['short']}" for p in PACKAGES] + [
             f"- [FAQ]({BASE}/faq/): prices, deadlines, delivery, allergies, payment",
             f"- [2026 holiday cookie gift deadlines]({BASE}/guides/holiday-cookie-gift-deadlines-toronto-2026/)",
             f"- [Toronto custom cookie price guide]({BASE}/custom-cookie-prices-toronto/)",
             f"- [Thank-you cookies Toronto]({BASE}/thank-you-cookies-toronto/)",
             f"- [Get well cookies Toronto]({BASE}/get-well-cookies-toronto/)",
             f"- [Birthday cookies Toronto]({BASE}/birthday-cookies-toronto/)",
             f"- [Sympathy cookies Toronto]({BASE}/sympathy-cookies-toronto/)",
             f"- [Congratulations cookies Toronto]({BASE}/congratulations-cookies-toronto/)",
             f"- [Order or request a quote]({BASE}/order/)", "",
             f"Contact: {CONFIG['ORDER_EMAIL']}", ""]
    return "\n".join(lines)

def sitemap(paths):
    urls = "".join(f"<url><loc>{BASE}{p}</loc><lastmod>{TODAY}</lastmod></url>\n" for p in paths)
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}</urlset>\n'

WORKFLOW = r"""name: Site QA
on:
  pull_request:
    branches: [main, staging]
  push:
    branches: [staging]
  workflow_dispatch:

permissions:
  contents: read

jobs:
  build-and-check:
    name: Build + structure checks
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - name: Generated files are up to date
        run: |
          python3 build.py
          git diff --exit-code || (echo "::error::Run 'python3 build.py' and commit the output" && exit 1)
      - name: Structure, schema and internal links
        run: python3 build.py --check

  html-validate:
    name: HTML validation (W3C Nu)
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: Cyb3r-Jak3/html5validator-action@v7.2.0
        with:
          root: .
          blacklist: _legacy-2022 .github
          format: text

  links:
    name: Broken links (lychee)
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Internal links (blocking)
        uses: lycheeverse/lychee-action@v2
        with:
          args: --offline --no-progress --root-dir "${{ github.workspace }}" --exclude-path _legacy-2022 './**/*.html'
          fail: true
      - name: External links (report only)
        uses: lycheeverse/lychee-action@v2
        continue-on-error: true
        with:
          args: --no-progress --max-retries 2 --timeout 20 --accept 200,201,204,301,302,403,429 --exclude 'formsubmit\.co' --exclude 'posthog\.com' --exclude 'torontocookies\.ca' --exclude-path _legacy-2022 './**/*.html'
          fail: false

  lighthouse:
    name: Lighthouse CI (advisory)
    runs-on: ubuntu-latest
    continue-on-error: true
    steps:
      - uses: actions/checkout@v4
      - uses: treosh/lighthouse-ci-action@v12
        with:
          configPath: ./.github/lighthouserc.json
          uploadArtifacts: true
          temporaryPublicStorage: true
"""

# The Hostinger FTP user (u916429614) is rooted at /home/u916429614, not public_html.
# server-dir must be domains/torontocookies.ca/public_html/staging/ so uploads land in the
# subdomain document root. Never ./, /, public_html/, or domains/torontocookies.ca/public_html/.
# The sync state file is server-dir + state-name, so it stays inside that staging folder.
# dangerous-clean-slate stays false: the action must not wipe the server folder.
DEPLOY_STAGING = r"""name: Deploy staging
on:
  push:
    branches: [staging]
  workflow_dispatch:

permissions:
  contents: read

jobs:
  ftp:
    name: FTPS deploy to staging
    runs-on: ubuntu-latest
    steps:
      - name: Check FTP secrets
        id: ftp
        env:
          FTP_SERVER: ${{ secrets.FTP_SERVER }}
          FTP_USERNAME: ${{ secrets.FTP_USERNAME }}
          FTP_PASSWORD: ${{ secrets.FTP_PASSWORD }}
        run: |
          if [ -z "$FTP_SERVER" ] || [ -z "$FTP_USERNAME" ] || [ -z "$FTP_PASSWORD" ]; then
            echo "::notice::FTP secrets are not set (FTP_SERVER, FTP_USERNAME, FTP_PASSWORD). Skipping the staging deploy."
            echo "ready=false" >> "$GITHUB_OUTPUT"
          else
            echo "FTP secrets are present. Deploying into domains/torontocookies.ca/public_html/staging/ only."
            echo "ready=true" >> "$GITHUB_OUTPUT"
          fi

      - uses: actions/checkout@v4
        if: steps.ftp.outputs.ready == 'true'

      - name: Deploy into domains/torontocookies.ca/public_html/staging over FTPS
        if: steps.ftp.outputs.ready == 'true'
        uses: SamKirkland/FTP-Deploy-Action@v4.4.0
        with:
          server: ${{ secrets.FTP_SERVER }}
          username: ${{ secrets.FTP_USERNAME }}
          password: ${{ secrets.FTP_PASSWORD }}
          protocol: ftps
          port: 21
          local-dir: ./
          # Relative to /home/u916429614. Never ./, /, public_html/, or the production public_html root.
          server-dir: domains/torontocookies.ca/public_html/staging/
          # Stored inside that staging folder. Deletes only paths listed there.
          state-name: .ftp-deploy-sync-state.json
          dangerous-clean-slate: false
          exclude: |
            **/.git*
            **/.git*/**
            **/node_modules/**
            **/.github/**
            **/build.py
            **/*.md
            **/_legacy-2022/**
"""

LHCI = json.dumps({"ci": {
    "collect": {"staticDistDir": ".", "url": ["/index.html", "/order/index.html", "/client-cookie-gift-pack-toronto/index.html"], "numberOfRuns": 1},
    "assert": {"assertions": {
        "categories:performance": ["warn", {"minScore": 0.85}],
        "categories:accessibility": ["warn", {"minScore": 0.9}],
        "categories:best-practices": ["warn", {"minScore": 0.9}],
        "categories:seo": ["error", {"minScore": 0.9}]}}}}, indent=2) + "\n"

PR_TEMPLATE = """## What changed
<!-- One or two lines. Link the Notion plan item if relevant. -->

## QA checklist (staging.torontocookies.ca before merging to main)
### Automated (must be green)
- [ ] Build + structure checks (`python3 build.py --check`)
- [ ] HTML validation (W3C Nu)
- [ ] Internal links (lychee)
- [ ] Lighthouse SEO ≥ 0.90 (performance/accessibility are advisory)

### Manual
- [ ] Home, corporate hub, 4 package pages, order, FAQ, guides load on desktop and mobile
- [ ] Prices match the plan: $59 / $129 / $590 / bakery cost + 20% (min $79)
- [ ] Order form submits and lands on /thanks/ (FormSubmit activated for the order inbox)
- [ ] Pay buttons: Stripe links only where approved; otherwise "Request this package" goes to /order/
- [ ] Staging only: response has `X-Robots-Tag: noindex, nofollow` and `/robots.txt` is `Disallow: /`
- [ ] Production robots.txt allows crawlers and lists the sitemap
- [ ] Rich Results Test passes for one package page (Product + FAQPage + BreadcrumbList)
- [ ] PostHog: a pageview from this build shows up in project 593979 with `site_env`
- [ ] No claims we can't back up (no named bakery partners without agreement; allergen info from bakery labels)

## After merge
- [ ] Hostinger deployed `main` to torontocookies.ca (check the live site)
- [ ] Submit/refresh the sitemap in Search Console and Bing Webmaster Tools
"""

README = """# torontocookies.ca

Static site for **Toronto Cookies**, a corporate and holiday cookie gifting concierge in Toronto.

* `build.py` generates every page and config file. Edit it, run `python3 build.py`, commit the output.
* `python3 build.py --check` runs the same structure checks as CI.
* Branches: work on `staging` (deploys to staging.torontocookies.ca, noindex). Open a PR to `main`; merging deploys production via Hostinger Git auto-deploy.
* Stripe: set `STRIPE_LINKS` in `build.py` once payment links are approved. Empty = buttons go to the order form.
* Form: FormSubmit.co posts to `CONFIG["ORDER_EMAIL"]` (first submission needs a one-time activation click).
* Analytics: PostHog project 593979, events `package_cta_clicked`, `pay_link_clicked`, `quote_submitted`, `quote_thanks_viewed`; property `site_env` = production|staging.
* `_legacy-2022/` is the backup of the 2022 page (blocked from the web by `.htaccess`).
* Photo and type credits are in `CREDITS.md`, also blocked by the markdown rule.
* Bare-domain HTTPS is Hostinger's Force HTTPS setting. `.htaccess` only redirects `www` to the apex, so `staging.*` is left alone (noindex header and `robots-staging.txt` still apply there).
* A push to `staging` deploys into `domains/torontocookies.ca/public_html/staging/` over FTPS (the FTP account is rooted at the home directory). Missing secrets skip the deploy.
"""

CREDITS = """# Credits

Photographs and typefaces used on torontocookies.ca. This file is blocked from the web by the `.htaccess` rule that forbids `*.md`.

## Photographs

Most photographs are used under the [Unsplash License](https://unsplash.com/license). The home hero is used under the [Pexels License](https://www.pexels.com/license/). The occasion and package images are representative. The bakery and the exact cookies are confirmed in your quote.

| File | What it shows | Source |
| --- | --- | --- |
| `assets/hero.webp` | Wrapped gift boxes with satin ribbons | https://www.pexels.com/photo/1303081/ — [Pexels License](https://www.pexels.com/license/) (commercial use, no attribution required). File: https://images.pexels.com/photos/1303081/pexels-photo-1303081.jpeg |
| `assets/gift-box.webp` | A stack of chocolate chip cookies | https://images.unsplash.com/photo-1548365328-8c6db3220e4c |
| `assets/office-tray.webp` | Cookies in a parchment-lined bowl | https://images.unsplash.com/photo-1558961363-fa8fdf82db35 — Mae Mu |
| `assets/client-gifts.webp` | Gingerbread people and snowflakes | https://images.unsplash.com/photo-1639590229762-3c9a8c98ca31 |

## Occasion and package images

- `assets/gourmet-gift-box.webp`: Gourmet cookies in a cream gift box.
- `assets/assorted-cookie-tray.webp`: Assorted whole gourmet cookies on a platter.
- `assets/ribbon-gift-boxes.webp`: Individual gift boxes with satin ribbon.
- `assets/printed-logo-cookies.webp`: Printed round sugar cookies, individually wrapped.
- `assets/decorated-cookie-designs.webp`: Custom iced cookie designs.
- `assets/welcome-gift-box.webp`: Gourmet cookies with a personalized card.
- `assets/realtor-house-key.webp`: House and key shaped realtor gift cookies.
- `assets/christmas-cookie-box.webp`: Christmas cookies in a gold ribbon gift box.
- `assets/wrapped-event-cookies.webp`: Individually wrapped gourmet cookies for an event.
- `assets/thank-you-cookie-box.webp`: Cookie thank-you gift with card and ribbon.
- `assets/bakery-assortment.webp`: Assorted whole cookies in a kraft bakery box.
- `assets/cookie-gift-tin.webp`: Assorted cookies in a sage green gift tin.

## Type

Poppins, from Google Fonts, used under the SIL Open Font License. The Latin woff2 files (400, 600, 700) are self-hosted in `assets/fonts/`.
"""

def write(rel, content, mode="w"):
    path = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, mode, encoding="utf-8", newline="\n") as f:
        f.write(content)

def build():
    pages = build_pages()
    for rel, html_ in pages.items():
        write(rel, html_)
    write("assets/site.css", CSS)
    write("assets/site.js", JS)
    write("robots.txt", ROBOTS)
    write("robots-staging.txt", ROBOTS_STAGING)
    write(".htaccess", HTACCESS)
    write("llms.txt", llms_txt())
    paths = ["/" + (r[:-len("index.html")] if r.endswith("index.html") else r) for r in pages
             if r not in ("404.html", "thanks/index.html")]
    paths = sorted(paths, key=lambda p: (p != "/", p))
    write("sitemap.xml", sitemap(paths))
    write(".github/workflows/qa.yml", WORKFLOW)
    write(".github/workflows/deploy-staging.yml", DEPLOY_STAGING)
    write(".github/lighthouserc.json", LHCI)
    write(".github/pull_request_template.md", PR_TEMPLATE)
    write("README.md", README)
    write("CREDITS.md", CREDITS)
    write("_legacy-2022/index.html", LEGACY_HTML)
    print("built %d pages" % len(pages))

def check():
    errors = []
    req = ["index.html", "404.html", ".htaccess", "robots.txt", "robots-staging.txt", "sitemap.xml", "llms.txt",
           "CREDITS.md", "assets/site.css", "assets/site.js", "assets/logo.png",
           "assets/hero.webp", "assets/hero-800.webp", "assets/gift-box.webp", "assets/office-tray.webp", "assets/client-gifts.webp", "assets/gourmet-gift-box.webp", "assets/assorted-cookie-tray.webp", "assets/ribbon-gift-boxes.webp", "assets/printed-logo-cookies.webp", "assets/decorated-cookie-designs.webp", "assets/welcome-gift-box.webp", "assets/realtor-house-key.webp", "assets/christmas-cookie-box.webp", "assets/wrapped-event-cookies.webp", "assets/thank-you-cookie-box.webp", "assets/bakery-assortment.webp", "assets/cookie-gift-tin.webp",
           "assets/fonts/poppins-400.woff2", "assets/fonts/poppins-600.woff2", "assets/fonts/poppins-700.woff2",
           "_legacy-2022/index.html", "_legacy-2022/assets/torontocookies.jpg"]
    for r in req:
        if not os.path.exists(os.path.join(ROOT, r)):
            errors.append("missing " + r)
    htmls = []
    for d, dirs, files in os.walk(ROOT):
        dirs[:] = [x for x in dirs if x not in (".git", ".github", "_legacy-2022", "node_modules")]
        htmls += [os.path.join(d, f) for f in files if f.endswith(".html")]
    for fpath in htmls:
        rel = os.path.relpath(fpath, ROOT)
        s = open(fpath, encoding="utf-8").read()
        if s.count("<h1") != 1: errors.append(f"{rel}: expected exactly one <h1>")
        t = re.search(r"<title>(.*?)</title>", s)
        if not t or not (15 <= len(html.unescape(t.group(1))) <= 70): errors.append(f"{rel}: title length")
        dm = re.search(r'<meta name="description" content="(.*?)">', s)
        if not dm or not (20 <= len(html.unescape(dm.group(1))) <= 170): errors.append(f"{rel}: description length {len(dm.group(1)) if dm else 0}")
        if '<link rel="canonical"' not in s: errors.append(f"{rel}: no canonical")
        for blk in re.findall(r'<script type="application/ld\+json">(.*?)</script>', s, re.S):
            try: json.loads(blk)
            except Exception as ex: errors.append(f"{rel}: bad JSON-LD {ex}")
        if "posthog.init(" not in s: errors.append(f"{rel}: no PostHog snippet")
        for href in re.findall(r'(?:href|src)="(/[^"#?]*)', s):
            target = os.path.join(ROOT, href.lstrip("/"))
            if href.endswith("/"): target = os.path.join(target, "index.html")
            if not os.path.exists(target): errors.append(f"{rel}: broken internal link {href}")
    sm = open(os.path.join(ROOT, "sitemap.xml"), encoding="utf-8").read()
    for loc in re.findall(r"<loc>(.*?)</loc>", sm):
        p = loc.replace(BASE, "").lstrip("/")
        if not os.path.exists(os.path.join(ROOT, p, "index.html") if (p == "" or p.endswith("/")) else os.path.join(ROOT, p)):
            errors.append("sitemap points to missing page " + loc)
    if "Disallow: /\n" not in open(os.path.join(ROOT, "robots-staging.txt")).read():
        errors.append("robots-staging.txt must disallow everything")
    if re.search(r"^Disallow: /\s*$", open(os.path.join(ROOT, "robots.txt")).read(), re.M):
        errors.append("production robots.txt blocks the whole site")
    if errors:
        print("QA FAILED:\n  " + "\n  ".join(errors)); sys.exit(1)
    print(f"QA OK: {len(htmls)} pages, schema, links, sitemap, robots")

if __name__ == "__main__":
    check() if "--check" in sys.argv else build()
