#!/usr/bin/env python3
"""Static site generator for torontocookies.ca (no dependencies, Python 3.8+).

Usage:
  python3 build.py          # (re)generate every page and config file in place
  python3 build.py --check  # QA: required files, JSON-LD parses, internal links resolve,
                            #     one <h1>, title/description lengths, no unreplaced tokens

Edit CONFIG / PACKAGES / FAQ below, re-run, commit. Hostinger serves the repo root.
"""
import json, os, re, sys, html, urllib.parse
from datetime import date

ROOT = os.path.dirname(os.path.abspath(__file__))
BASE = "https://torontocookies.ca"
TODAY = "2026-11-23"

CONFIG = {
    # Where order/inquiry form submissions go (emailed by api/order.php on our own Hostinger hosting).
    # The first submission triggers a one-time activation email to this address.
    "ORDER_EMAIL": "orders@torontocookies.ca",
    # PostHog project "Default project" (593979). Public client token, safe in HTML.
    "POSTHOG_KEY": "phc_sKd9PxBNJ2WvbEzjkErxoSaaoBCikwiSHFm4xSyjnF9r",
    "POSTHOG_HOST": "https://us.i.posthog.com",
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
        "kw": "A gift box of cookies, delivered in Toronto",
        "short": "Six bakery-fresh cookies in a ribboned box, with your note on a card, delivered to one person in Toronto.",
        "includes": ["6 gourmet cookies, baked fresh by a licensed Toronto bakery",
                     "Gift box with ribbon",
                     "Your message printed on a card, with their name",
                     "Delivery to their door anywhere in the City of Toronto",
                     "Nut-free or vegan on request (just tick the box at checkout)"],
        "best_for": "One person: a birthday, a thank-you, get well, congratulations, the holidays, or just because.",
        "image": "/assets/gourmet-gift-box.webp", "iw": 358, "ih": 358,
        "alt": "Six chocolate chip cookies in a gift box with a pink ribbon",
    },
    {
        "id": "office-tray", "slug": "office-cookie-tray-toronto",
        "name": "The sharing box", "price": 129, "price_label": "$129",
        "kw": "A big box of cookies to share, delivered in Toronto",
        "short": "24 to 30 assorted cookies for a household, a party, or an office, with your note, delivered to one Toronto address.",
        "includes": ["24 to 30 assorted cookies, baked fresh by a licensed Toronto bakery",
                     "Ready to put out: platter or box presentation",
                     "Your message printed on a card",
                     "Delivery to one address anywhere in the City of Toronto",
                     "Nut-free or vegan on request"],
        "best_for": "A family, a holiday party, a team at the office, or anyone hosting this week. About 2 cookies each for 12 to 15 people.",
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

HOLIDAY_AVAILABILITY = "Holiday delivery subject to availability."
HOLIDAY_CONFIRMATION = HOLIDAY_AVAILABILITY + " Choose a date and we’ll confirm it by email, or refund you in full if we can’t make it."

FAQ = [
    ("How does Toronto Cookies work?",
     "Pick a box, write your note, and tell us who it is for and when it should arrive. You pay by card at checkout. A licensed Toronto bakery bakes the cookies fresh, we add your card, and the box is delivered to their door. We email you to confirm the delivery date within one business day."),
    ("Who bakes the cookies?",
     "Established, licensed and inspected Toronto bakeries. We match each order to the right one, for example a dedicated nut-free bakery when you ask for nut-free, and coordinate the card and delivery so you do not have to."),
    ("How much does it cost?",
     "The gift box (6 cookies) is $59 and the sharing box (24 to 30 cookies) is $129, both with delivery anywhere in the City of Toronto and a printed card included. There is no extra delivery or service fee. Prices are in Canadian dollars. For businesses, ten boxes to ten addresses is $590, and logo cookies are quoted."),
    ("Can I still order holiday cookie gifts for 2026?",
     HOLIDAY_CONFIRMATION),
    ("Can I send cookies to more than one person?",
     "Yes. Each box goes to one address, so check out once per person, or send us the list and we will set it up for you in one payment: ten boxes to ten Toronto addresses is $590, the same $59 per box. Businesses with longer lists can use the business quote form."),
    ("Do you have nut-free or allergy-friendly options?",
     "Yes. Tick nut-free or vegan at checkout and we source from a bakery that makes it, including a dedicated nut-free bakery. Allergen information always comes from the bakery's own labels; we pass your dietary notes on but cannot guarantee against cross-contact."),
    ("Can I put my company logo on the cookies?",
     "Yes. Logo cookies are printed with edible ink or hand-iced by a Toronto specialist bakery, usually with a free mock-up first. Most bakeries need around 50 cookies per design and 3 to 9 business days. We quote bakery cost plus 20%, minimum $79."),
    ("How do I pay?",
     "By credit or debit card on Stripe's secure checkout, right after you fill in the recipient and your note. Businesses can also ask for an invoice."),
    ("Where do you deliver?",
     "Anywhere in the City of Toronto, including North York, Scarborough, Etobicoke, East York and York, with delivery included in the price. Elsewhere in the GTA (Mississauga, Markham, Vaughan, Richmond Hill and more) is quoted for single boxes and larger orders: use the quote form."),
    ("What if something goes wrong?",
     "If we cannot deliver on the date you picked, we email you within one business day with another date or a full refund, your choice. If a box arrives damaged, send a photo the same day and we will replace it."),
    ("Can I choose the flavours?",
     "Each bakery has its own holiday and everyday assortment, so the exact cookies vary. Tell us any preferences in the notes at checkout (more chocolate, no raisins, something festive) and we pass them on."),
    ("Will they know it is from me?",
     "Yes. Your message is printed on a card in the box, with their name and yours. We never add advertising or a price."),
]

NAV = [("/#boxes", "Gift boxes"),
       ("/#occasions", "Occasions"),
       ("/holiday-cookies-toronto/", "Holidays"),
       ("/corporate-cookie-gifts-toronto/", "For business"),
       ("/faq/", "FAQ"),
       ("/send/", "Send cookies")]

# Consumer occasions: (slug, short label, key used in /send/?occasion=, image, alt)
OCCASIONS = [
    ("holiday-cookies-toronto", "Holidays", "holidays", "christmas-cookie-box", "Holiday cookies in a gift box with a gold ribbon"),
    ("birthday-cookies-toronto", "Birthdays", "birthday", "decorated-cookie-designs", "Iced sugar cookies with simple designs"),
    ("thank-you-cookies-toronto", "Thank you", "thank-you", "thank-you-cookie-box", "A box of cookies with a blank thank-you card"),
    ("get-well-cookies-toronto", "Get well", "get-well", "cookie-gift-tin", "Assorted cookies in a sage green tin"),
    ("congratulations-cookies-toronto", "Congratulations", "congratulations", "ribbon-gift-boxes", "Gift boxes tied with pink ribbon"),
    ("sympathy-cookies-toronto", "Sympathy", "sympathy", "bakery-assortment", "Whole cookies in a plain kraft bakery box"),
    ("cookies-for-family-in-toronto", "Family in Toronto", "family", "welcome-gift-box", "Cookies in a box with a personal card"),
    ("just-because-cookies-toronto", "Just because", "just-because", "gift-box", "A stack of chocolate chip cookies"),
]
OCC_BY_SLUG = {o[0]: o for o in OCCASIONS}
CARD_IDEAS = {
    "holidays": ["Warm wishes for the holidays!", "Happy holidays from our home to yours.", "Thinking of you this season. Enjoy!"],
    "birthday": ["Happy birthday! Wish I could be there to eat these with you.", "Another trip around the sun. Treat yourself.", "Hope today is full of good things, starting with these."],
    "thank-you": ["Thank you for everything this year. You made a difference.", "Dinner was wonderful. Thank you for having us.", "You went above and beyond. Thank you."],
    "get-well": ["Thinking of you. No need to reply.", "Rest up. These are for whenever you feel like it.", "Sending a hug in cookie form."],
    "congratulations": ["Congratulations! So well deserved.", "Welcome home! Here's to the new place.", "You did it! So proud of you."],
    "sympathy": ["We are thinking of you and your family.", "With love and sympathy. No need to write back.", "Holding you close in our thoughts."],
    "family": ["Wish I were at the table. These will have to do!", "From far away, with love.", "Miss you. Call you Sunday."],
    "just-because": ["Saw these and thought of you.", "No reason. Just hope your week gets better.", "You've been on my mind. Enjoy!"],
}

ICONS = {
 "heart": '<path d="M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.6-7 10-7 10z"/>',
 "star": '<path d="M12 3l2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1L3.2 9.5l6.1-.9z"/>',
 "sparkle": '<path d="M12 3c.6 4.4 2.6 6.4 7 7-4.4.6-6.4 2.6-7 7-.6-4.4-2.6-6.4-7-7 4.4-.6 6.4-2.6 7-7z"/><path d="M19 16v4M17 18h4"/>',
 "house": '<path d="M4 11l8-7 8 7"/><path d="M6 9.5V20h12V9.5"/><path d="M10 20v-5h4v5"/>',
 "utensils": '<path d="M7 3v8M5 3v5a2 2 0 0 0 4 0V3M7 11v10"/><path d="M17 21V3c-2 1.5-3 4-3 7v3h3"/>',
 "moon": '<path d="M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5z"/>',
 "cookie": '<circle cx="12" cy="12" r="9"/><circle cx="9" cy="9" r="1"/><circle cx="15" cy="10" r="1"/><circle cx="10" cy="15" r="1"/><circle cx="15.5" cy="15" r="1"/>',
 "sun": '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M2 12h2M20 12h2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
 "cake": '<path d="M4 21h16"/><path d="M5 21v-7a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2v7"/><path d="M5 16c1.2 1 2.3 1 3.5 0s2.3-1 3.5 0 2.3 1 3.5 0 2.3-1 3.5 0"/><path d="M12 12V8"/><path d="M12 4.5c.8.8.8 1.7 0 2.5-.8-.8-.8-1.7 0-2.5z"/>',
 "balloon": '<path d="M12 3a5.5 5.5 0 0 0-5.5 5.5c0 3.6 3 6.5 5.5 6.5s5.5-2.9 5.5-6.5A5.5 5.5 0 0 0 12 3z"/><path d="M11 15l1 1.5 1-1.5"/><path d="M12 16.5c-1.5 1.5 1 2.5 0 4.5"/>',
 "gift": '<rect x="3.5" y="8" width="17" height="4" rx="1"/><path d="M5 12v8h14v-8M12 8v12"/><path d="M12 8C10.5 4.5 7 4.5 7 6.5S10 8 12 8zM12 8c1.5-3.5 5-3.5 5-1.5S14 8 12 8z"/>',
 "leaf": '<path d="M5 19c0-8 5-14 15-14 0 10-6 15-14 15"/><path d="M5 19l7-7"/>',
 "mug": '<path d="M5 8h11v8a4 4 0 0 1-4 4H9a4 4 0 0 1-4-4z"/><path d="M16 10h1.5a2.5 2.5 0 0 1 0 5H16"/><path d="M9 3c-.6 1 .6 2 0 3M12.5 3c-.6 1 .6 2 0 3"/>',
 "flower": '<path d="M12 21v-9"/><path d="M7 4c0 4.5 2.2 8 5 8s5-3.5 5-8l-2.5 2.2L12 3 9.5 6.2z"/><path d="M12 18c-2-2.2-4.2-2.5-5.5-2 1.2 2 3.5 2.6 5.5 2zM12 16c2-2.2 4.2-2.5 5.5-2-1.2 2-3.5 2.6-5.5 2z"/>',
 "briefcase": '<rect x="3" y="7" width="18" height="13" rx="2"/><path d="M9 7V5a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2"/><path d="M3 12h18"/>',
 "key": '<circle cx="8" cy="15" r="4"/><path d="M11 12l8-8M16 7l2 2M14 9l1.5 1.5"/>',
 "confetti": '<path d="M4 20l4.5-11 6.5 6.5z"/><path d="M14 4c0 1.5 1 2 2 2M19 9c-1 0-2 .5-2 2M20 4l-3 3M11 3v2M21 13h-2"/>',
 "snowflake": '<path d="M12 2v20M3.3 7l17.4 10M3.3 17L20.7 7"/><path d="M9.5 3.5L12 6l2.5-2.5M9.5 20.5L12 18l2.5 2.5"/>',
 "tree": '<path d="M12 3l5 6h-3l4 5h-3.5L19 18H5l3.5-4H5l4-5H6z"/><path d="M12 18v3"/>',
 "trophy": '<path d="M8 4h8v5a4 4 0 0 1-8 0z"/><path d="M8 6H5a3 3 0 0 0 3 4M16 6h3a3 3 0 0 1-3 4"/><path d="M12 13v4M8.5 20h7M10 17h4v3h-4z"/>',
 "plane": '<path d="M21 4L3 11l6 2.5L11.5 20 21 4z"/><path d="M9 13.5L21 4"/>',
 "phone": '<rect x="7" y="2.5" width="10" height="19" rx="2"/><path d="M11 18.5h2"/>',
}
def icon(name, cls="icon"):
    return ('<svg class="%s" viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" '
            'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">%s</svg>'
            % (cls, ICONS[name]))

# Icon for each card idea on the occasion pages (names from ICONS).
IDEA_ICONS = {
    "Thank you for everything this year. You made a difference.": "star",
    "Thanks for keeping an eye on the place while we were away.": "house",
    "Dinner was wonderful. Thank you for having us.": "utensils",
    "You went above and beyond. Thank you.": "sparkle",
    "Thinking of you. No need to reply.": "heart",
    "Rest up. These are for whenever you feel like it.": "moon",
    "Sending a hug in cookie form.": "cookie",
    "We're covering everything here. Just get better.": "sun",
    "Happy birthday! Wish I could be there to eat these with you.": "cake",
    "Another trip around the sun. Treat yourself.": "sun",
    "Happy birthday from all of us. Don't share unless you want to.": "balloon",
    "Hope today is full of good things, starting with these.": "gift",
    "We are thinking of you and your family.": "leaf",
    "With love and sympathy. No need to write back.": "heart",
    "Something small for a hard week.": "mug",
    "Holding you close in our thoughts.": "flower",
    "Congratulations on the new role. So well deserved!": "briefcase",
    "Welcome home! Here's to many happy years in the new place.": "key",
    "Congratulations to all three of you. Enjoy every minute.": "star",
    "You did it! So proud of you.": "confetti",
    "Warm wishes for the holidays!": "snowflake",
    "Happy holidays from our home to yours.": "house",
    "Merry Christmas! Save me one.": "tree",
    "Thinking of you this season. Enjoy!": "star",
    "Saw these and thought of you.": "cookie",
    "No reason. Just hope your week gets better.": "sun",
    "You've been on my mind. Enjoy!": "heart",
    "For finishing the big thing. Proud of you.": "trophy",
    "Wish I were at the table. These will have to do!": "utensils",
    "From far away, with love.": "plane",
    "Miss you. Call you Sunday.": "phone",
    "A little taste of home, from me.": "house",
}

# The two boxes a person can buy online at /send/.
SHOP_BOXES = ("single-gift", "office-tray")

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
    "description": "Cookie gift delivery in Toronto. Fresh cookies from licensed Toronto bakeries, with your note on a card, delivered to their door. Gift boxes from $59 with delivery included.",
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
            "image": BASE + p["image"], "brand": {"@type": "Brand", "name": "Toronto Cookies"},
            "category": "Corporate cookie gifts" if p["id"] not in SHOP_BOXES else "Cookie gifts", "offers": offer}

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
<link rel="stylesheet" href="{assets}site.css?v=18">
<script type="application/ld+json">
{ld}
</script>
{POSTHOG}
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<div class="announce"><div class="wrap"><p>{HOLIDAY_AVAILABILITY[:-1]}<span class="hide-s"> · Toronto delivery included</span></p></div></div>
<header class="site-header"><div class="wrap">
<a class="brand" href="/"><img src="{assets}toronto-cookies.webp" alt="Toronto Cookies" width="660" height="219" style="width:clamp(156px,17vw,202px);height:auto"></a>
<nav aria-label="Main">{nav}</nav>
</div></header>
<main id="main"{main_attr}>
{body}
</main>
<footer class="site-footer"><div class="wrap">
<div class="footer-grid">
<div class="footer-about">
<p class="footer-brand">Toronto Cookies</p>
<p>Fresh cookies from a Toronto bakery, with your note, delivered to their door.</p>
<p><a class="btn" href="/send/">Send cookies</a></p>
</div>
<nav class="footer-col" aria-label="Shop"><p class="footer-h">Shop</p><ul>
<li><a href="/send/">Send cookies</a></li>
<li><a href="/holiday-cookie-gift-box-toronto/">Gift box · $59</a></li>
<li><a href="/office-cookie-tray-toronto/">Sharing box · $129</a></li>
<li><a href="/holiday-cookies-toronto/">Holiday cookies</a></li>
</ul></nav>
<nav class="footer-col" aria-label="Occasions"><p class="footer-h">Occasions</p><ul>
{"".join(f'<li><a href="/{o[0]}/">{e(o[1])}</a></li>' for o in OCCASIONS if o[2] != "holidays")}
</ul></nav>
<nav class="footer-col" aria-label="For business"><p class="footer-h">For business</p><ul>
<li><a href="/corporate-cookie-gifts-toronto/">Cookies for business</a></li>
<li><a href="/client-cookie-gift-pack-toronto/">10 boxes, 10 addresses</a></li>
<li><a href="/logo-cookies-toronto/">Logo cookies</a></li>
<li><a href="/order/">Send us your list</a></li>
</ul></nav>
<nav class="footer-col" aria-label="Help"><p class="footer-h">Help</p><ul>
<li><a href="/faq/">FAQ</a></li>
<li><a href="/about/">About us</a></li>
<li><a href="/guides/holiday-cookie-gift-deadlines-toronto-2026/">2026 order deadlines</a></li>
<li><a href="/custom-cookie-prices-toronto/">Toronto cookie prices</a></li>
<li><a href="mailto:{CONFIG['ORDER_EMAIL']}" title="{CONFIG['ORDER_EMAIL']}">Email us</a></li>
</ul></nav>
</div>
<div class="footer-bottom"><p>Prices in CAD · Delivery included anywhere in the City of Toronto · {CONFIG['ORDER_EMAIL']}</p><p>© 2026 Toronto Cookies</p></div>
</div></footer>
<script src="{assets}site.js?v=12" defer></script>
</body>
</html>
"""

def pay_button(p):
    """Soft payment link for lower on the page. Empty when the package has no fixed Stripe link."""
    link = STRIPE_LINKS.get(p["id"], "")
    if not link:
        return (f'<!-- STRIPE_PAYMENT_LINK_PLACEHOLDER:{p["id"]} - set STRIPE_LINKS["{p["id"]}"] in build.py -->')
    return f'<a class="text-link" href="{e(link)}" data-track="pay_link_clicked" data-package="{p["id"]}">Ready to order? Pay securely</a>'

def send_url(box=None, occasion=None):
    q = []
    if box: q.append("box=" + box)
    if occasion: q.append("occasion=" + occasion)
    return "/send/" + ("?" + "&amp;".join(q) if q else "")

def card(p, show_pay=True):
    """Package card. Shop boxes buy straight through /send/; business packages go to their page."""
    if p["id"] in SHOP_BOXES:
        ctas = (f'<p class="card-ctas"><a class="btn btn-small" href="{send_url(p["id"])}" data-track="send_cta_clicked" data-package="{p["id"]}">Send this box</a> '
                f'<a class="text-link" href="/{p["slug"]}/">Details</a></p>')
    else:
        ctas = f'<p><a class="btn btn-small" href="/{p["slug"]}/" data-track="package_viewed_from_card" data-package="{p["id"]}">See what\'s included</a></p>'
    pay = pay_button(p) if (show_pay and p["id"] not in SHOP_BOXES) else ""
    pay_p = f"<p>{pay}</p>" if "buy.stripe.com" in pay else ""
    return f"""<article class="card">
<img src="{p['image']}" alt="{e(p['alt'])}" width="{p['iw']}" height="{p['ih']}" loading="lazy" decoding="async">
<div class="card-body">
<h3><a href="/{p['slug']}/">{e(p['name'])}</a></h3>
<p class="price">{e(p['price_label'])}<span> CAD</span></p>
<p>{e(p['short'])}</p>
{ctas}
{pay_p}
</div>
</article>"""

def occasion_tiles(exclude=None):
    tiles = "".join(
        f'<li><a href="/{slug}/"><img src="/assets/{img}.webp" alt="" width="358" height="358" loading="lazy" decoding="async"><span>{e(label)}</span></a></li>'
        for slug, label, key, img, alt in OCCASIONS if slug != exclude)
    return f'<ul class="tiles">{tiles}</ul>'

def faq_html(pairs):
    return "\n".join(f'<details><summary>{e(q)}</summary><p>{e(a)}</p></details>' for q, a in pairs)

DEADLINE = f'<p class="notice"><strong>{HOLIDAY_AVAILABILITY}</strong> We’ll confirm your date by email.</p>'

# ---------------------------------------------------------------- pages
def consumer_pages():
    """Occasion pages: one gift box, card ideas you can tap, straight to checkout."""
    nutfree = ("Can the box be nut-free?",
               "Yes. Tick nut-free at checkout and we source from a bakery that makes it, including a dedicated nut-free bakery. Allergen information comes from the bakery's own labels, and we cannot guarantee against cross-contact.")
    when = ("How soon can it arrive?",
            "Most orders need about 2 business days. Pick the day at checkout and we confirm it by email within one business day. If we cannot make it, you choose another day or get a full refund.")
    specs = [
        ("thank-you-cookies-toronto", "Thank-you cookies",
         "Thank-You Cookies Delivered in Toronto ($59) | Toronto Cookies",
         "Send thank-you cookies in Toronto: six bakery-fresh cookies and your note in a gift box, delivered to their door. $59, delivery included.",
         "Thank-you cookies, delivered in Toronto",
         "A thank-you means more at their door than in a text. Six bakery-fresh cookies in a gift box, with your note on a card, delivered anywhere in Toronto for $59.",
         "Who it's for",
         "A teacher at the end of term. The neighbour who took in your parcels. The friend who drove you to the airport at 5 a.m. The colleague who covered your week. A host after a great dinner. If you're thanking a whole team in one room, the $129 sharing box feeds 12 to 15 people.",
         ["Thank you for everything this year. You made a difference.",
          "Thanks for keeping an eye on the place while we were away.",
          "Dinner was wonderful. Thank you for having us.",
          "You went above and beyond. Thank you."],
         [("Can I send thank-you cookies to a teacher at school?",
           "Yes, if the school accepts deliveries. Add the school name and the teacher's name, and we'll deliver to the front office."),
          ("Who writes the card?", "You do. We print your message exactly as you write it, with their name and yours."),
          nutfree]),
        ("get-well-cookies-toronto", "Get well cookies",
         "Get Well Cookies Delivered in Toronto ($59) | Toronto Cookies",
         "Send get well cookies in Toronto: a gift box of six bakery-fresh cookies and a kind note, delivered to their door. $59, delivery included.",
         "Get well cookies, delivered in Toronto",
         "When you can't visit, send something that says you're thinking of them. Six bakery-fresh cookies and a short, kind note, delivered anywhere in Toronto for $59.",
         "Sending it well",
         "Keep the note short and warm, and let them off the hook for replying. If they're recovering at home, send it there. If they're in hospital, check with family first that the ward accepts food, and add the room details in the delivery notes. A household looking after someone? The $129 sharing box is one less thing for everyone to think about.",
         ["Thinking of you. No need to reply.",
          "Rest up. These are for whenever you feel like it.",
          "Sending a hug in cookie form.",
          "We're covering everything here. Just get better."],
         [("Can you deliver to a hospital?",
           "Many Toronto hospitals accept deliveries at the front desk. Check with family that food is allowed, then add the patient's name, unit and room in the delivery notes."),
          when, nutfree]),
        ("birthday-cookies-toronto", "Birthday cookies",
         "Birthday Cookies Delivered in Toronto ($59) | Toronto Cookies",
         "Send birthday cookies in Toronto: six bakery-fresh cookies in a gift box with your birthday note, delivered to their door. $59, delivery included.",
         "Birthday cookies, delivered in Toronto",
         "Forgot to plan something? Not anymore. Six bakery-fresh cookies in a gift box, with your birthday message on a card, at their door anywhere in Toronto for $59.",
         "Make it a good one",
         "Pick the day of their birthday at checkout and we'll aim for it. For a surprise at work, add the company name and a note for reception. For a birthday party or a family celebration, the $129 sharing box has 24 to 30 cookies to put out on the table.",
         ["Happy birthday! Wish I could be there to eat these with you.",
          "Another trip around the sun. Treat yourself.",
          "Happy birthday from all of us. Don't share unless you want to.",
          "Hope today is full of good things, starting with these."],
         [("Can you deliver birthday cookies to an office?",
           "Yes. Add the company name and a note for reception so the box reaches the right desk."),
          ("Can I keep it a surprise?",
           "Yes. We only contact the recipient if the courier can't get in, and the card just says what you wrote."),
          nutfree]),
        ("sympathy-cookies-toronto", "Sympathy cookies",
         "Sympathy Cookies Delivered in Toronto ($59) | Toronto Cookies",
         "Send sympathy cookies in Toronto: a simple box of six bakery-fresh cookies and a short note, delivered to the family's home. $59, delivery included.",
         "Sympathy cookies, delivered in Toronto",
         "When there are no right words, a small kindness helps. A simple box of six bakery-fresh cookies and a short note, delivered to the family's home anywhere in Toronto for $59.",
         "Sending it gently",
         "Families in a hard week often have a house full of visitors and no time to cook, so something to put out with tea is welcome. Keep the note brief. If you'd like plain packaging without bows or festive designs, say so at checkout and we'll ask the bakery. For a larger household, the $129 sharing box goes further.",
         ["We are thinking of you and your family.",
          "With love and sympathy. No need to write back.",
          "Something small for a hard week.",
          "Holding you close in our thoughts."],
         [("Is a cookie box appropriate as a sympathy gift?",
           "Food is one of the most common ways people show support, because it's one less thing for the family to think about. If you're unsure, ask someone close to the family first."),
          ("Can you avoid festive packaging?",
           "Yes. Write \"plain packaging\" in the notes at checkout and we'll pass it to the bakery."),
          nutfree]),
        ("congratulations-cookies-toronto", "Congratulations cookies",
         "Congratulations Cookies Delivered in Toronto ($59) | Toronto Cookies",
         "Send congratulations cookies in Toronto for a new job, new home, new baby or graduation. Six bakery-fresh cookies and your note, $59 delivered.",
         "Congratulations cookies, delivered in Toronto",
         "New job, new home, new baby, engagement, graduation: big news deserves something better than a thumbs-up emoji. Six bakery-fresh cookies and your note, delivered anywhere in Toronto for $59.",
         "Big news ideas",
         "For a new home, send it once they've moved in and add the buzzer or concierge details. For new parents, keep it simple: they'll be glad of a snack that doesn't need cooking. For a promotion, their office works if reception accepts deliveries. Celebrating with a crowd? The $129 sharing box has 24 to 30 cookies.",
         ["Congratulations on the new role. So well deserved!",
          "Welcome home! Here's to many happy years in the new place.",
          "Congratulations to all three of you. Enjoy every minute.",
          "You did it! So proud of you."],
         [("Can you deliver to a new condo?",
           "Yes. Add the unit number and any concierge or buzzer details in the delivery notes."),
          when, nutfree]),
        ("holiday-cookies-toronto", "Holiday cookies",
         "Holiday Cookie Gifts Delivered in Toronto (from $59)",
         "Send holiday cookies in Toronto: a $59 gift box of six or a $129 sharing box, with your note. Holiday delivery subject to availability.",
         "Holiday cookie gifts, delivered in Toronto",
         "The easiest gift on your list. A festive box of six bakery-fresh cookies with your note for $59, or a $129 sharing box for a household, delivered anywhere in Toronto.",
         "Who's on your list?",
         f"Family across town. The neighbour who shovels your walk. Your kid's teacher. The friend who hosts every year. Your doorman or building staff. One box each, one note each. {HOLIDAY_CONFIRMATION}",
         ["Warm wishes for the holidays!",
          "Happy holidays from our home to yours.",
          "Merry Christmas! Save me one.",
          "Thinking of you this season. Enjoy!"],
         [("Can I still order holiday cookies?",
           HOLIDAY_CONFIRMATION),
          ("What's the difference between the two boxes?",
           "The $59 gift box is six cookies for one person. The $129 sharing box is 24 to 30 cookies for a household or a party. Both include your card and delivery."),
          FAQ[4]]),
        ("just-because-cookies-toronto", "Just because",
         "Just Because Cookies Delivered in Toronto ($59) | Toronto Cookies",
         "Send just-because cookies in Toronto: six bakery-fresh cookies and a note, delivered to their door. No occasion needed. $59, delivery included.",
         "Just-because cookies, delivered in Toronto",
         "No birthday required. Six bakery-fresh cookies and a note to someone you've been thinking about, delivered anywhere in Toronto for $59.",
         "Little reasons count",
         "A friend having a rough week. Someone who just finished exams, a big project or a move. A long-distance partner. Someone you miss. Write one line about why you thought of them and that's the whole gift.",
         ["Saw these and thought of you.",
          "No reason. Just hope your week gets better.",
          "You've been on my mind. Enjoy!",
          "For finishing the big thing. Proud of you."],
         [("Do I need an occasion?", "Nope. Their name, their address and your note is the whole order."),
          when, nutfree]),
        ("cookies-for-family-in-toronto", "Family in Toronto",
         "Send Cookies to Family in Toronto from Anywhere | Toronto Cookies",
         "Live far away? Send cookies to family in Toronto: six bakery-fresh cookies and your note, delivered to their door. $59, delivery included.",
         "Send cookies to family in Toronto",
         "Live in Vancouver, London or down the 401? You can still put something on their table. Six bakery-fresh cookies with your note, delivered to their Toronto door for $59.",
         "From wherever you are",
         "Checkout works from anywhere and Stripe takes cards from any country. Add a backup in the delivery notes (a buzzer code, a partner, a neighbour) in case they're out. Whole family together for Sunday dinner? The $129 sharing box has 24 to 30 cookies.",
         ["Wish I were at the table. These will have to do!",
          "From far away, with love.",
          "Miss you. Call you Sunday.",
          "A little taste of home, from me."],
         [("Do I have to live in Toronto to send this?",
           "No. You just need their Toronto address. Delivery anywhere in the City of Toronto is included."),
          ("What if they're not home?",
           "Add a backup in the delivery notes: a buzzer code, a concierge, or a neighbour. We don't leave the box anywhere you didn't name."),
          nutfree]),
    ]
    out = {}
    for slug, name, title, desc, h1, lede, h2, what, ideas, faqs in specs:
        occ = OCC_BY_SLUG[slug]
        key, img, alt = occ[2], occ[3], occ[4]
        buy = send_url("single-gift", key)
        items = "".join(
            f'<li><a href="{buy}&amp;message={urllib.parse.quote(line)}" data-track="idea_clicked" data-package="single-gift"><span class="idea-icon">{icon(IDEA_ICONS.get(line, "heart"))}</span><span class="idea-text">{e(line)}</span><span class="idea-cta">Use this card →</span></a></li>'
            for line in ideas)
        path = "/" + slug + "/"
        body = f"""<p class="crumbs"><a href="/">Home</a> › <a href="/#occasions">Occasions</a> › {e(name)}</p>
<div class="product-intro">
<figure class="product-photo"><img src="/assets/{img}.webp" alt="{e(alt)}" width="358" height="358" fetchpriority="high" decoding="async"></figure>
<div>
<h1>{e(h1)}</h1>
<p class="lede">{e(lede)}</p>
<p class="price">$59<span> CAD · delivery included</span></p>
<div class="buy"><a class="btn" href="{buy}" data-track="send_cta_clicked" data-package="single-gift">Send this box</a> <a class="btn btn-ghost" href="{send_url("office-tray", key)}" data-track="send_cta_clicked" data-package="office-tray">Sharing box · $129</a></div>
<ul class="ticks small"><li>Baked fresh by a licensed Toronto bakery</li><li>Your note printed on a card</li><li>Your date, or a full refund</li></ul>
</div>
</div>
<h2>{e(h2)}</h2>
<p>{e(what)}</p>
<h2>Card ideas</h2>
<p>Pick one to start your order with it. You can edit the words at checkout.</p>
<ul class="ideas">{items}</ul>
<h2>Questions</h2>
{faq_html(faqs)}
<h2>Other occasions</h2>
{occasion_tiles(exclude=slug)}
<p class="after-list"><a class="btn" href="{buy}" data-track="send_cta_clicked" data-package="single-gift">Send this box · $59</a></p>"""
        out[slug + "/index.html"] = page(path, title, desc, body, [faq_schema(faqs)],
            [("/", "Home"), (path, name)], preload="/assets/%s.webp" % img)
    return out

def build_pages():
    out = {}
    boxes = [next(p for p in PACKAGES if p["id"] == i) for i in ("single-gift", "office-tray")]
    box_cards = "\n".join(card(p, show_pay=False) for p in boxes)
    cards = "\n".join(card(p) for p in PACKAGES)

    # Home
    gift = next(p for p in PACKAGES if p["id"] == "single-gift")
    home_faq = [FAQ[0], FAQ[2], FAQ[8], FAQ[3], FAQ[9], FAQ[4]]
    body = f"""<section class="hero"><div class="wrap hero-grid">
<div>
<h1>Fresh cookies, delivered to someone in Toronto</h1>
<p class="lede">Six bakery-fresh cookies in a gift box, with your note on a card, at their door. <strong>$59, delivery included</strong> anywhere in the city.</p>
<p class="cta-row"><a class="btn" href="{send_url("single-gift")}" data-track="hero_cta_clicked" data-package="single-gift">Send a box</a> <a class="btn btn-ghost" href="#occasions">Shop by occasion</a></p>
<p class="small">Delivering outside the city? <a href="/order/?area=gta&amp;package=single-gift">Get a GTA delivery quote</a> for one box or more.</p>
<ul class="ticks"><li>Baked fresh by licensed Toronto bakeries</li><li>Your words on a card, never an ad</li><li>Your date, or a full refund</li></ul>
</div>
<figure class="hero-visual"><img src="{HERO['src']}" srcset="{HERO['srcset']}" sizes="{HERO['sizes']}" alt="{e(HERO['alt'])}" width="{HERO['w']}" height="{HERO['h']}" fetchpriority="high" decoding="async"></figure>
</div></section>
<section class="holiday-band" aria-label="Holiday delivery"><div class="wrap holiday-grid">
<img src="/assets/christmas-cookie-box.webp" alt="Holiday cookies in a gift box with a gold ribbon" width="358" height="358" loading="lazy" decoding="async">
<div>
<p class="eyebrow">Holiday delivery</p>
<h2>Still on your list? Cookies are easier than shipping a gift.</h2>
<p>{HOLIDAY_AVAILABILITY} We’ll confirm your date by email. Family across town, a neighbour, your kid's teacher, the friend who hosts every year: one box each, one note each.</p>
<p class="cta-row"><a class="btn" href="{send_url("single-gift", "holidays")}" data-track="holiday_cta_clicked" data-package="single-gift">Send a holiday box</a> <a class="btn btn-ghost btn-ghost-light" href="/holiday-cookies-toronto/">Holiday ideas</a></p>
</div>
</div></section>
<section class="band band-alt" aria-label="New Year client thank-you run"><div class="wrap">
<p class="eyebrow">For business · January run</p>
<h2>Missed your client gifts in December? Send the January thank-you run.</h2>
<p>One dated run for firms that ran out of December: order by <strong>Friday, January 8</strong>, and boxes land <strong>Thursday, January 14 and Friday, January 15</strong>. A $59 gift box per client, your note in every box, delivery included anywhere in the city. Ten clients? The ten-box pack is $590, one payment, we handle the list.</p>
<p><strong>How the run works:</strong> it goes ahead once 10 boxes are spoken for. If we don't get there by January 8, every payment is refunded in full, automatically. No quote forms, no waiting on an email reply: you pay, we bake and deliver, or you get your money back.</p>
<p class="cta-row"><a class="btn" href="{send_url("single-gift")}" data-track="jan_run_cta_clicked" data-package="single-gift">Order a thank-you box · $59</a> <a class="btn btn-ghost" href="/order/?package=client-gift-pack" data-track="jan_run_list_clicked" data-package="client-gift-pack">Send the ten-box list · $590</a></p>
<p class="small">Questions before you order? Email <a href="mailto:orders@torontocookies.ca">orders@torontocookies.ca</a>.</p>
</div></section>
<section id="boxes" class="band"><div class="wrap">
<h2>Choose a box</h2>
<p class="section-lead">Both come with a printed card and delivery anywhere in the City of Toronto. No extra fees at checkout.</p>
<div class="grid grid-boxes">{box_cards}</div>
</div></section>
<section class="band band-alt" id="occasions"><div class="wrap">
<h2>Send cookies for any occasion</h2>
<p class="section-lead">Start with the reason. Each page has card ideas you can tap to use.</p>
{occasion_tiles()}
</div></section>
<section class="how"><div class="wrap">
<h2>How it works</h2>
<ol class="steps steps-3">
<li><span class="step-n">1</span><h3>Pick a box and write a note</h3><p>Add their name, their Toronto address, and the day it should arrive. About two minutes.</p></li>
<li><span class="step-n">2</span><h3>Pay securely</h3><p>Card checkout on Stripe. You get a receipt right away and a date confirmation from us within one business day.</p></li>
<li><span class="step-n">3</span><h3>They get cookies</h3><p>A licensed Toronto bakery bakes them fresh. We add your card and deliver to their door.</p></li>
</ol>
<p class="after-list"><a class="btn" href="{send_url("single-gift")}" data-track="how_cta_clicked" data-package="single-gift">Send a box</a></p>
</div></section>
<section class="band promise"><div class="wrap">
<h2>Our promise</h2>
<ul class="trust-row">
<li><strong>Fresh from Toronto</strong><span>Baked by established, inspected Toronto bakeries for your order, not pulled from a warehouse.</span></li>
<li><strong>Delivery included</strong><span>Anywhere in the City of Toronto. The price you see is the price you pay.</span></li>
<li><strong>Your words only</strong><span>We print your message with their name. No logos, no prices, no ads in the box.</span></li>
<li><strong>Your date or your money back</strong><span>If we can't make the day you picked, you choose a new date or a full refund.</span></li>
</ul>
</div></section>
<section class="band band-alt"><div class="wrap split">
<div>
<h2>Sending to a few people?</h2>
<p>Each box goes to its own address with its own note. Check out once per person, or send us your list and pay once: ten boxes to ten Toronto addresses is $590, the same $59 a box.</p>
<p><a class="btn btn-ghost" href="/order/?package=client-gift-pack" data-track="list_cta_clicked" data-package="client-gift-pack">Send us your list</a></p>
</div>
<div>
<h2>Ordering for work?</h2>
<p>Client and staff gifts, office trays, logo cookies and one invoice for the whole list. We handle the spreadsheet.</p>
<p><a class="btn btn-ghost" href="/corporate-cookie-gifts-toronto/" data-track="business_cta_clicked">Cookies for business</a></p>
</div>
</div></section>
<section class="faq-teaser"><div class="wrap">
<h2>Common questions</h2>
{faq_html(home_faq)}
<p class="after-list"><a class="text-link" href="/faq/">All questions</a></p>
</div></section>"""
    out["index.html"] = page("/", "Cookies Toronto: Cookie Gifts Delivered from $59 | Toronto Cookies",
        "Cookies in Toronto, baked fresh by licensed bakeries and delivered with your note. Gift boxes $59, office trays $129, ten-box client packs $590. Delivery included.",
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
        shop = p["id"] in SHOP_BOXES
        inc = "".join(f"<li>{e(i)}</li>" for i in p["includes"])
        if shop:
            pfaq = [FAQ[3], FAQ[10], FAQ[8], FAQ[5], FAQ[9]]
            other = next(q for q in PACKAGES if q["id"] in SHOP_BOXES and q is not p)
            crumb_html = f'<a href="/">Home</a> › <a href="/#boxes">Gift boxes</a> › {e(p["name"])}'
            h_crumbs = [("/", "Home"), (path, p["name"])]
            cta = f'<a class="btn" href="{send_url(p["id"])}" data-track="send_cta_clicked" data-package="{p["id"]}">Send this box · {e(p["price_label"])}</a>'
            caption = "Representative photo. The assortment depends on the bakery and the season."
            steps = ("<li>Pick the box, write your note, add their address and the day.</li>"
                     "<li>Pay by card on Stripe's secure checkout.</li>"
                     "<li>We confirm the date by email within one business day, or refund you in full.</li>"
                     "<li>A Toronto bakery bakes fresh, we add your card, and it arrives at their door.</li>")
            more = (f'<h2>Popular reasons to send it</h2>{occasion_tiles()}'
                    f'<p class="after-list">Prefer the other size? <a href="/{other["slug"]}/">{e(other["name"])} ({e(other["price_label"])})</a> · '
                    f'Ordering for a company? <a href="/corporate-cookie-gifts-toronto/">Cookies for business</a></p>')
            pay_block = ""
        else:
            pfaq = [FAQ[3], FAQ[7], FAQ[8], FAQ[5]]
            if p["id"] == "logo-cookies":
                pfaq = [FAQ[6], FAQ[3], FAQ[7], FAQ[8]]
            crumb_html = f'<a href="/">Home</a> › <a href="/corporate-cookie-gifts-toronto/">For business</a> › {e(p["name"])}'
            h_crumbs = [("/", "Home"), ("/corporate-cookie-gifts-toronto/", "Cookies for business"), (path, p["name"])]
            cta = f'<a class="btn" href="/order/?package={p["id"]}" data-track="quote_cta_clicked" data-package="{p["id"]}">Get a free quote</a>'
            caption = "Final bakery selection is confirmed in your quote."
            steps = ("<li>Send the order form (2 minutes).</li><li>We confirm the bakery, date and final price within one business day.</li>"
                     "<li>You pay by card through a secure Stripe link or invoice. Nothing is ordered before payment.</li><li>We place the order, add cards and confirm delivery.</li>")
            links = " · ".join('<a href="/%s/">%s</a>' % (q["slug"], e(q["name"])) for q in PACKAGES if q is not p)
            more = '<p class="after-list">Other options: ' + links + '</p>'
            pay_html = pay_button(p)
            pay_block = f'<p class="after-list">{pay_html}</p>\n' if "buy.stripe.com" in pay_html else ""
        body = f"""<div class="product-intro">
<figure class="product-photo"><img src="{p['image']}" alt="{e(p['alt'])}" width="{p['iw']}" height="{p['ih']}" fetchpriority="high" decoding="async"><figcaption class="fine">{caption}</figcaption></figure>
<div>
<p class="crumbs">{crumb_html}</p>
<h1>{e(p['kw'])}</h1>
<p class="lede"><strong>{e(p['name'])}: {e(p['price_label'])} CAD.</strong> {e(p['short'])}</p>
<div class="buy">{cta}</div>
{DEADLINE}
</div>
</div>
<h2>What's included</h2><ul class="ticks">{inc}</ul>
<h2>Best for</h2><p>{e(p['best_for'])}</p>
<h2>How ordering works</h2>
<ol class="order-steps">{steps}</ol>
{pay_block}<h2>Questions</h2>{faq_html(pfaq)}
{more}"""
        title = {"single-gift": "Cookie Gift Box Delivered in Toronto ($59) | Toronto Cookies",
                 "office-tray": "Big Cookie Box to Share, Delivered in Toronto ($129)",
                 "client-gift-pack": "Client Cookie Gifts Toronto: 10 Boxes, 10 Addresses ($590)",
                 "logo-cookies": "Custom Logo Cookies Toronto for Corporate Gifts | Toronto Cookies"}[p["id"]]
        desc = p["short"][:155].rsplit(" ", 1)[0] + "."
        out[p["slug"] + "/index.html"] = page(path, title, desc, body, [product_schema(p), faq_schema(pfaq)],
            h_crumbs, preload=p["image"])

    # Consumer checkout: details go to the order inbox, then the buyer pays on the box's Stripe link.
    shop = [p for p in PACKAGES if p["id"] in SHOP_BOXES]
    links_json = e(json.dumps({p["id"]: STRIPE_LINKS.get(p["id"], "") for p in shop}))
    prices_json = e(json.dumps({p["id"]: {"name": p["name"], "price": p["price"]} for p in shop}))
    box_radios = "".join(f"""<label class="box-option"><input type="radio" name="box" value="{p['id']}" required{' checked' if i == 0 else ''}>
<img src="{p['image']}" alt="" width="120" height="120" loading="lazy" decoding="async">
<span><strong>{e(p['name'])}</strong> <span class="box-price">{e(p['price_label'])}</span><small>{e(p['short'])}</small></span></label>""" for i, p in enumerate(shop))
    occ_opts = "".join(f'<option value="{o[2]}">{e(o[1])}</option>' for o in OCCASIONS)
    body = f"""<p class="crumbs"><a href="/">Home</a> › Send cookies</p>
<h1>Send cookies</h1>
<p class="lede">Tell us who they're for and what the card should say, then pay on Stripe's secure checkout. Delivery anywhere in the City of Toronto is included.</p>
<p class="notice"><strong>Sending outside the city?</strong> <a href="/order/?area=gta">Get a GTA delivery quote</a>. We’ll confirm delivery and price before you pay.</p>
<form class="checkout" id="checkout" action="/api/order.php" method="POST" data-checkout data-inbox="{CONFIG['ORDER_EMAIL']}" data-links="{links_json}" data-prices="{prices_json}" data-ideas="{e(json.dumps(CARD_IDEAS))}">
<input type="hidden" name="form" value="checkout">
<input type="hidden" name="_next" value="/thanks/?details=1">
<input type="hidden" name="order_ref" value="">
<input type="text" name="_honey" class="hp" tabindex="-1" autocomplete="off" aria-hidden="true">
<div class="checkout-grid">
<div class="checkout-main">
<fieldset><legend><span class="step-n">1</span> Choose a box</legend>
<div class="box-options">{box_radios}</div>
</fieldset>
<fieldset><legend><span class="step-n">2</span> Who is it for?</legend>
<label>Their name<input name="recipient_name" autocomplete="off" required></label>
<label>Street address, with unit or apartment<input name="recipient_address" autocomplete="off" placeholder="e.g. 120 Harbord St, Unit 4" required></label>
<div class="field-row">
<label>Postal code<input name="recipient_postal" autocomplete="off" placeholder="M5S 1G6" pattern="[Mm]\\d[A-Za-z] ?\\d[A-Za-z]\\d" title="A City of Toronto postal code starts with M, like M5S 1G6" maxlength="7" required></label>
<label>Delivery date<input type="date" name="delivery_date" required></label>
</div>
<p class="hint">Toronto checkout needs at least two days’ notice. Need it sooner? <a href="mailto:{CONFIG['ORDER_EMAIL']}?subject=Cookie%20delivery%20question">Email us</a> and we'll check.</p>
<label>Buzzer code or delivery notes <span class="opt">optional</span><input name="delivery_notes" autocomplete="off" placeholder="e.g. Buzz 402, or leave with the concierge"></label>
<label>Their phone, for the courier <span class="opt">optional</span><input type="tel" name="recipient_phone" autocomplete="off"></label>
</fieldset>
<fieldset><legend><span class="step-n">3</span> Write the card</legend>
<label>Occasion <span class="opt">optional</span><select name="occasion"><option value="">Choose one</option>{occ_opts}<option value="other">Something else</option></select></label>
<label>Your message<textarea name="card_message" rows="4" maxlength="300" placeholder="Happy birthday! Hope the day is as good as these cookies." required></textarea></label>
<p class="hint"><span data-count>0</span>/300 · Printed on a card in the box, exactly as you write it.</p>
<div class="chips" data-ideas hidden></div>
<label>Sign it from<input name="card_from" placeholder="e.g. Love, Sam and Priya" required></label>
</fieldset>
<fieldset><legend><span class="step-n">4</span> Your details</legend>
<div class="field-row">
<label>Your name<input name="name" autocomplete="name" required></label>
<label>Your email<input type="email" name="email" autocomplete="email" required></label>
</div>
<label>Your phone <span class="opt">optional</span><input type="tel" name="phone" autocomplete="tel"></label>
<label>Dietary needs<select name="dietary"><option>None</option><option>Nut-free</option><option>Vegan</option><option>Other (add below)</option></select></label>
<label>Anything else? <span class="opt">optional</span><textarea name="notes" rows="2" placeholder="Flavour preferences, allergies, a surprise to keep quiet"></textarea></label>
</fieldset>
</div>
<aside class="summary" aria-label="Order summary">
<h2>Your order</h2>
<dl>
<div><dt data-sum-name>{e(shop[0]['name'])}</dt><dd data-sum-price>${shop[0]['price']}</dd></div>
<div><dt>Card with your message</dt><dd>Included</dd></div>
<div><dt>Delivery in Toronto</dt><dd>Included</dd></div>
<div class="total"><dt>Total (CAD)</dt><dd data-sum-total>${shop[0]['price']}</dd></div>
</dl>
<button class="btn" type="submit" data-submit>Continue to secure payment</button>
<p class="small" data-status role="status" aria-live="polite"></p>
<ul class="ticks small">
<li>Pay by card on Stripe. We never see your card number.</li>
<li>We confirm the date by email within one business day.</li>
<li>Can't make your date? Full refund, or pick another day.</li>
</ul>
<p class="small">Sending to several people or ordering for work? <a href="/order/">Send us your list</a>.</p>
</aside>
</div>
</form>"""
    out["send/index.html"] = page("/send/", "Send Cookies in Toronto: Checkout | Toronto Cookies",
        "Send a $59 cookie gift box or a $129 sharing box to anyone in Toronto. Add your note, pick the day, and pay securely. Delivery included.",
        body, [], [("/", "Home"), ("/send/", "Send cookies")])

    # Business orders, lists and quotes
    opts = "".join(f'<option value="{p["id"]}">{e(p["name"])} ({e(p["price_label"])})</option>' for p in PACKAGES)
    body = f"""<p class="crumbs"><a href="/">Home</a> › <a href="/corporate-cookie-gifts-toronto/">For business</a> › Lists and quotes</p>
<h1>Request a cookie delivery quote</h1>
<p class="lede">Request delivery for one box or many across the Greater Toronto Area. Tell us where it’s going and when you need it. We’ll confirm availability and the total, including any delivery fee, before you pay.</p>
<p class="notice"><strong>Sending one box within the City of Toronto?</strong> <a href="/send/">Check out online</a> with delivery included.</p>
<form class="order" action="/api/order.php" method="POST" data-track-form="quote_submitted" data-inbox="{CONFIG['ORDER_EMAIL']}">
<input type="hidden" name="form" value="quote">
<input type="hidden" name="_next" value="/thanks/">
<input type="text" name="_honey" class="hp" tabindex="-1" autocomplete="off">
<label>What are you sending?<select name="package" id="package" required><option value="">Choose one</option>{opts}<option value="not-sure">Not sure yet, help me choose</option></select></label>
<label>Your name<input name="name" autocomplete="name" required></label>
<label>Company <span class="opt">optional</span><input name="company" autocomplete="organization"></label>
<label>Email<input type="email" name="email" autocomplete="email" required></label>
<label>Phone <span class="opt">optional</span><input type="tel" name="phone" autocomplete="tel"></label>
<label>How many recipients or cookies?<input name="quantity" placeholder="e.g. 12 friends and family, or 1 tray for 15 people"></label>
<label>Delivery date needed<input type="date" name="delivery_date"></label>
<label>Delivery area<select name="area"><option>City of Toronto</option><option>Elsewhere in the GTA</option><option>Mix of both</option></select></label>
<label>Delivery city or town and postal code(s) <span class="opt">optional if not known yet</span><input name="delivery_location" maxlength="200" placeholder="e.g. Mississauga, L5B 1M5"></label>
<label>Dietary needs<select name="dietary"><option>None</option><option>Nut-free</option><option>Vegan</option><option>Other (add in notes)</option></select></label>
<label>Budget, per recipient or total <span class="opt">optional</span><input name="budget" placeholder="e.g. $59 each or $600 total"></label>
<label>Recipients, card messages, logo, anything else<textarea name="notes" rows="6" placeholder="Paste names, addresses and messages, or say you'll email a spreadsheet"></textarea></label>
<button class="btn" type="submit">Send my request</button>
<p class="small">Prefer email? Send the spreadsheet to <a href="mailto:{CONFIG['ORDER_EMAIL']}?subject=Cookie%20gift%20list">{CONFIG['ORDER_EMAIL']}</a>. We use your details only to handle this order.</p>
</form>"""
    out["order/index.html"] = page("/order/", "Send a List or Request a Quote | Toronto Cookies",
        "Request a cookie delivery quote for one gift box, an office or an event in the Greater Toronto Area. Confirm the date and total before paying.",
        body, [], [("/", "Home"), ("/order/", "Lists and quotes")])

    out["thanks/index.html"] = page("/thanks/", "Thanks, we've got your request | Toronto Cookies",
        "Thanks for your Toronto Cookies order.",
        """<h1 id="thx-h">Thanks, your request is in</h1><p class="lede" id="thx-p">We'll reply within one business day with the bakery, delivery date, final price and a secure payment link. Nothing is ordered until you approve and pay.</p>
<p><a class="btn" href="/send/">Send another box</a> <a class="text-link" href="/">Back to home</a></p>
<script>(function(){var q=location.search,m=q.match(/[?&]paid=([\\w-]+)/),d=/[?&]details=1/.test(q);
var h=document.getElementById('thx-h'),p=document.getElementById('thx-p');
if(m){h.textContent='Thank you! Your cookies are booked.';
p.textContent='Stripe has emailed your receipt. Within one business day we will email you to confirm the delivery date. If we cannot make the day you picked, you choose a new date or get a full refund.';}
else if(d){h.textContent='Got it, thank you.';
p.textContent='We have the recipient and your note. Within one business day we will email you the confirmed date and a secure payment link. Nothing is ordered until you pay.';}
window.addEventListener('load',function(){if(window.posthog){posthog.capture(m?'order_paid_thanks_viewed':(d?'checkout_details_thanks_viewed':'quote_thanks_viewed'),{package:m?m[1]:null});}});})();</script>""", [])

    # FAQ
    out["faq/index.html"] = page("/faq/", "Cookie Gift FAQ: Prices, Deadlines and Delivery in Toronto",
        "Answers about sending cookie gifts in Toronto: the $59 gift box, the $129 sharing box, holiday availability, delivery, refunds and payment.",
        "<h1>Frequently asked questions</h1>" + faq_html(FAQ) + "<p class='after-list'><a class='btn' href='/send/'>Send cookies</a></p>",
        [faq_schema(FAQ)], [("/", "Home"), ("/faq/", "FAQ")])

    # About
    out["about/index.html"] = page("/about/", "About Toronto Cookies | Cookie Gifts from Local Bakeries",
        "Toronto Cookies sends fresh cookies from licensed Toronto bakeries to people across the city, with your note on a card and delivery included.",
        """<h1>About Toronto Cookies</h1>
<p class="lede">Toronto Cookies is the easy way to send someone in the city a box of really good cookies. You write the note. A local bakery bakes. We bring it to their door.</p>
<p>Toronto has wonderful bakeries, but most of them aren't set up to take a gift order for someone else: a card, a delivery date, a buzzer code, a nut-free request. That part is what we do. We match every order to an established, licensed and inspected Toronto bakery that suits it, add your card, and handle the delivery, so the person on the other end just opens the door to cookies.</p>
<p>We don't run a kitchen and we don't handle the food ourselves. We never put a logo, a price or an ad in the box: just the cookies and your words.</p>
<p>Offices with a long list can use <a href="/corporate-cookie-gifts-toronto/">Cookies for business</a>. Toronto bakeries interested in working with us are welcome at the email below.</p>
<p><a class="btn" href="/send/">Send cookies</a></p>""",
        [{"@type": "AboutPage", "url": BASE + "/about/", "about": {"@id": BASE + "/#org"}}], [("/", "Home"), ("/about/", "About")])

    # Guide: deadlines (AEO)
    g = "/guides/holiday-cookie-gift-deadlines-toronto-2026/"
    body = f"""<p class="crumbs"><a href="/">Home</a> › Guides › 2026 holiday deadlines</p>
<h1>When to order holiday cookie gifts in Toronto (2026 deadlines)</h1>
<p class="lede"><strong>Short answer:</strong> {HOLIDAY_AVAILABILITY} For a specific date, ask us to confirm bakery and courier capacity before making plans. Custom logo cookies need more lead time: aim for 2 weeks, although some Toronto bakeries offer 48-hour rush printing for a fee of about 20%.</p>
<table><thead><tr><th>What you're sending</th><th>Typical lead time</th><th>Planning guidance</th></tr></thead><tbody>
<tr><td>Gourmet cookie gift boxes</td><td>2–5 business days</td><td>Ask about remaining dates</td></tr>
<tr><td>Office trays for a party</td><td>3–5 business days</td><td>3–5 days before the event</td></tr>
<tr><td>10+ boxes to different addresses</td><td>5–7 business days</td><td>Confirm capacity before sending your list</td></tr>
<tr><td>Printed logo cookies</td><td>3–9 business days (48h rush at some bakeries)</td><td>Ask about rush capacity</td></tr>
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
        "Check typical lead times and holiday availability for Toronto gift boxes, office trays, multi-address orders and logo cookies.",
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
      "<div class=\"occasion-page\" data-occasion-planner>\n<script type=\"application/json\" data-planner-config>{\"slug\":\"corporate-christmas-cookies-toronto\",\"name\":\"Corporate Christmas cookies\",\"holiday\":true,\"countLabel\":\"Recipients / guests\",\"start\":10,\"formats\":[{\"label\":\"Holiday cookie gift box\",\"model\":\"box\",\"pic\":7,\"detail\":\"6 cookies, ribbon and card\",\"usage\":\"$59 existing package, delivered to one Toronto address.\"},{\"label\":\"Office holiday tray\",\"model\":\"tray\",\"pic\":1,\"detail\":\"24–30 cookies per tray\",\"usage\":\"$129 existing package, delivered to one Toronto office.\"},{\"label\":\"Ten-client gift pack\",\"model\":\"campaign\",\"pic\":2,\"detail\":\"10 boxes, 60 cookies total\",\"usage\":\"$590 existing package, ten Toronto addresses.\"}],\"personal\":[\"Seasonal greeting\",\"Individual recipient cards\",\"Logo artwork request\"],\"delivery\":[\"City of Toronto addresses\",\"One Toronto office\",\"Elsewhere in GTA (quote)\"]}</script>\n<p class=\"crumbs\"><a href=\"/\">Home</a> › <a href=\"/corporate-cookie-gifts-toronto/\">Cookie gifts</a> › Corporate Christmas cookies</p>\n<section class=\"occasion-hero\"><div><span class=\"occasion-eyebrow\">Toronto &amp; GTA · Order by quote</span><h1>Corporate Christmas cookies in Toronto</h1><p class=\"lede\">Shop our 2026 holiday gift formats for clients and staff, with personalized cards and City of Toronto delivery included.</p><div class=\"occasion-benefits\"><span>Personalized cards &amp; designs</span><span>One or multiple addresses</span><span>No charge until you approve</span></div><div class=\"cta-row\"><a class=\"btn\" href=\"#plan-budget\">Build your order</a><a class=\"btn btn-ghost\" href=\"/order/?package=not-sure\" data-track=\"package_cta_clicked\" data-package=\"not-sure\">Request a quote</a></div></div><figure class=\"occasion-hero-media\"><img class=\"occasion-photo\" src=\"/assets/christmas-cookie-box.webp\" alt=\"Christmas cookies in a gold ribbon gift box\" width=\"358\" height=\"358\" fetchpriority=\"high\" decoding=\"async\"><figcaption>Actual products are confirmed with your bakery quote.</figcaption></figure></section>\n<section class=\"occasion-section\"><h2>Choose a cookie format</h2><div class=\"occasion-cards\"><article class=\"occasion-card\"><img class=\"occasion-photo\" src=\"/assets/christmas-cookie-box.webp\" alt=\"Christmas cookies in a gold ribbon gift box\" width=\"358\" height=\"358\" loading=\"lazy\" decoding=\"async\"><div class=\"occasion-card-copy\"><span class=\"occasion-eyebrow\">Order format 01</span><h3>Holiday cookie gift box</h3><p>6 cookies, ribbon and card</p><p class=\"occasion-card-price\">$59 CAD / box</p><p class=\"occasion-muted\">$59 existing package, delivered to one Toronto address.</p><a class=\"btn btn-small btn-ghost\" href=\"#plan-budget\" data-choose-format=\"0\">Configure this option</a></div></article><article class=\"occasion-card\"><img class=\"occasion-photo\" src=\"/assets/assorted-cookie-tray.webp\" alt=\"Assorted whole gourmet cookies on a platter\" width=\"358\" height=\"358\" loading=\"lazy\" decoding=\"async\"><div class=\"occasion-card-copy\"><span class=\"occasion-eyebrow\">Alternative format</span><h3>Office holiday tray</h3><p>24–30 cookies per tray</p><p class=\"occasion-card-price\">$129 CAD / tray</p><p class=\"occasion-muted\">$129 existing package, delivered to one Toronto office.</p><a class=\"btn btn-small btn-ghost\" href=\"#plan-budget\" data-choose-format=\"1\">Configure this option</a></div></article><article class=\"occasion-card\"><img class=\"occasion-photo\" src=\"/assets/ribbon-gift-boxes.webp\" alt=\"Individual gift boxes with satin ribbon\" width=\"358\" height=\"358\" loading=\"lazy\" decoding=\"async\"><div class=\"occasion-card-copy\"><span class=\"occasion-eyebrow\">Alternative format</span><h3>Ten-client gift pack</h3><p>10 boxes, 60 cookies total</p><p class=\"occasion-card-price\">$590 CAD / 10 boxes</p><p class=\"occasion-muted\">$590 existing package, ten Toronto addresses.</p><a class=\"btn btn-small btn-ghost\" href=\"#plan-budget\" data-choose-format=\"2\">Configure this option</a></div></article></div></section>\n<section class=\"occasion-section\" id=\"plan-budget\"><div class=\"occasion-section-head\"><div><span class=\"occasion-eyebrow\">01 / Budget planner</span><h2>How much will your order cost?</h2><p>Compare formats, quantities and a target budget for an instant planning estimate.</p></div></div>\n<div class=\"occasion-tool\"><div class=\"occasion-controls\">\n<label>Cookie format<select data-field=\"format\"><option value=\"0\">Holiday cookie gift box</option><option value=\"1\">Office holiday tray</option><option value=\"2\">Ten-client gift pack</option></select></label>\n<div class=\"occasion-field-grid\"><label>Recipients / guests<input data-field=\"count\" type=\"number\" inputmode=\"numeric\" min=\"1\" max=\"5000\" step=\"1\" value=\"10\"></label><label data-servings-field>Cookies per person<select data-field=\"servings\"><option value=\"1\">1</option><option value=\"2\" selected>2</option><option value=\"3\">3</option><option value=\"4\">4</option></select></label></div>\n<div data-custom-price hidden><p class=\"occasion-muted\">Edit assumed bakery unit costs. These are planning inputs, not quoted prices.</p><div class=\"occasion-field-grid\"><label>Low cost / cookie ($)<input data-field=\"low\" type=\"number\" inputmode=\"decimal\" min=\"0.5\" max=\"100\" step=\".25\" value=\"3.5\"></label><label>High cost / cookie ($)<input data-field=\"high\" type=\"number\" inputmode=\"decimal\" min=\"0.5\" max=\"100\" step=\".25\" value=\"6\"></label></div><label>Planning minimum per design<input data-field=\"minimum\" type=\"number\" inputmode=\"numeric\" min=\"1\" max=\"5000\" step=\"1\" value=\"50\"></label></div>\n<label data-allowance-field>Extra packaging / delivery allowance ($)<input data-field=\"allowance\" type=\"number\" inputmode=\"decimal\" min=\"0\" max=\"50000\" step=\"1\" value=\"0\"></label>\n<label>Target total budget ($, optional)<input data-field=\"target\" type=\"number\" inputmode=\"decimal\" min=\"0\" max=\"1000000\" step=\"1\" placeholder=\"e.g. 500\" ></label>\n<p class=\"occasion-muted\">All figures in CAD, before tax. Existing holiday package prices include City of Toronto delivery. Custom options, extra delivery and packaging may change the final price.</p>\n</div><aside class=\"occasion-result\" aria-label=\"Budget result\"><span class=\"occasion-eyebrow\">Your estimated order</span><output class=\"occasion-total\" data-out=\"total\" aria-live=\"polite\">Select your format</output><p data-out=\"unit\"></p><dl class=\"occasion-breakdown\"><div><dt>Cookies needed</dt><dd data-out=\"cookies\">–</dd></div><div><dt>Order format</dt><dd data-out=\"units\">–</dd></div><div><dt>Included allowance</dt><dd data-out=\"allowance\">–</dd></div></dl><p class=\"occasion-status\" data-out=\"status\" aria-live=\"polite\"></p><p class=\"occasion-muted\" data-out=\"note\"></p><p class=\"occasion-status occasion-recommendation\" data-out=\"recommendation\" hidden></p><a class=\"btn\" href=\"#customize-order\">Customize this order</a></aside></div></section>\n<section class=\"occasion-section\" id=\"customize-order\"><span class=\"occasion-eyebrow\">02 / Order configurator</span><h2>Customize your cookie order</h2><p>Choose packaging, artwork or card details and delivery preferences. Your request will include the configuration below. Changes to packaging or artwork are quoted; use the budget allowance to plan for extras.</p><div class=\"occasion-tool\"><div class=\"occasion-controls\">\n<label>Packaging<select data-field=\"packaging\"><option value=\"Recommended for selected format\">Recommended for selected format</option><option>Individually wrapped</option><option>Gift box with ribbon</option><option>Shared tray</option><option>Custom label or branded packaging</option></select></label><label>Personalization<select data-field=\"personal\"><option value=\"No personalization\">No personalization</option><option>Seasonal greeting</option><option>Individual recipient cards</option><option>Logo artwork request</option></select></label>\n<label>Delivery preference<select data-field=\"delivery\"><option>City of Toronto addresses</option><option>One Toronto office</option><option>Elsewhere in GTA (quote)</option></select></label>\n<div class=\"occasion-field-grid\"><label>Delivery date<input data-field=\"date\" type=\"date\"></label><label>Delivery area<select data-field=\"area\"><option>City of Toronto</option><option>Elsewhere in the GTA</option><option>Mix of both</option></select></label></div>\n<label>Card message / artwork notes (optional)<textarea data-field=\"message\" rows=\"3\" maxlength=\"300\" placeholder=\"e.g. A thank-you message, logo artwork or preferred colours\"></textarea></label>\n<label>Dietary needs<select data-field=\"dietary\"><option>None</option><option>Nut-free</option><option>Vegan</option><option>Other (add in notes)</option></select></label>\n</div><aside class=\"occasion-preview\" aria-label=\"Your customized order\"><img class=\"occasion-photo occasion-preview-photo\" src=\"/assets/christmas-cookie-box.webp\" alt=\"Christmas cookies in a gold ribbon gift box\" width=\"358\" height=\"358\" loading=\"lazy\" decoding=\"async\"><div class=\"occasion-preview-copy\"><span class=\"occasion-eyebrow\">Your order brief · live preview</span><h3 data-out=\"preview-title\">Holiday cookie gift box</h3><p data-out=\"preview-details\"></p><p data-out=\"preview-personal\"></p><p data-out=\"preview-date\"></p><strong data-out=\"preview-price\"></strong><p class=\"occasion-muted\">Actual design, packaging and price require confirmation.</p><a class=\"btn\" data-planner-quote href=\"/order/?package=not-sure\" data-track=\"package_cta_clicked\" data-package=\"not-sure\">Request this order</a><p class=\"occasion-muted\">Your selections carry into the quote form. No payment required.</p></div></aside></div></section>\n<section class=\"occasion-section\"><h2>Useful planning scenarios</h2><div class=\"occasion-tips\"><article><h3>Holiday availability</h3><p>Holiday delivery subject to availability. We’ll confirm your date by email.</p></article><article><h3>Ten recipients</h3><p>The ten-box pack costs $590, including City of Toronto delivery. Larger campaigns can be quoted.</p></article><article><h3>Dietary requirements</h3><p>Confirm nut-free, vegan or other requirements with the bakery before approval.</p></article></div></section>\n<section class=\"occasion-section\"><h2>Order questions</h2><details><summary>What&#x27;s included in the package price?</summary><p>City of Toronto delivery, cookies and the stated packaging; single gifts and client packs include cards.</p></details>\n<details><summary>Can we deliver outside Toronto?</summary><p>Yes, GTA locations are quoted separately.</p></details>\n<details><summary>Can we choose different greetings?</summary><p>Yes, provide individual card wording with your list.</p></details>\n<details><summary>What happens after the deadline?</summary><p>Holiday requests are subject to bakery and courier availability; no date is guaranteed until confirmed.</p></details></section>\n<section class=\"occasion-section occasion-related\"><h2>Related cookie gifts</h2><p><a href=\"/bulk-cookie-orders-toronto/\">Bulk cookie orders</a> · <a href=\"/realtor-closing-gift-cookies-toronto/\">Realtor closing gift cookies</a> · <a href=\"/custom-cookie-prices-toronto/\">Custom cookie pricing</a></p></section>\n<noscript><p class=\"notice\">The planner requires JavaScript. <a href=\"/order/?package=not-sure\">Request a quote directly</a>.</p></noscript>\n</div>",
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
        "Can you confirm a holiday delivery date?",
        "Holiday requests are subject to bakery and courier availability; no date is guaranteed until confirmed."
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
.site-footer{background:#111;color:#fbf6f1;padding:72px 0 32px}
.site-footer a{color:#fbf6f1}
.footer-brand{font-family:var(--sans);font-size:32px;font-weight:700;margin:0 0 10px;letter-spacing:-.03em;line-height:1.05}
.footer-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:40px 24px}
.footer-about{grid-column:1/-1}
.footer-about p{margin:0 0 18px;max-width:34ch;color:#d9d0c8}
.footer-about .footer-brand{color:#fbf6f1}
.footer-h{font-size:12px;font-weight:700;letter-spacing:.12em;text-transform:uppercase;color:#f3b2c5;margin:0 0 14px}
.footer-col ul{list-style:none;margin:0;padding:0;display:grid;gap:10px}
.footer-col a{text-decoration:none;font-size:15px;color:#e9e1d9;overflow-wrap:anywhere}
.footer-col a:hover{color:#fff;text-decoration:underline;text-underline-offset:4px}
.footer-bottom{display:flex;flex-wrap:wrap;justify-content:space-between;gap:8px 24px;margin-top:56px;padding-top:20px;border-top:1px solid #333;font-size:13px;color:#a8a097}
.footer-bottom p{margin:0}
@media(min-width:900px){.footer-grid{grid-template-columns:1.6fr 1fr 1fr 1fr 1.2fr;gap:40px}.footer-about{grid-column:auto}}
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

CSS += r"""
/* Consumer storefront (Dec 2026) */
.site-header nav a[href="/send/"]{background:var(--pink);color:#fff;border-radius:2px;padding:14px 20px}
.site-header nav a[href="/send/"]:hover{background:var(--pink-d)}
.ticks{list-style:none;padding:0;margin:18px 0 0;display:grid;gap:8px}
.ticks li{position:relative;padding-left:28px}
.ticks li::before{content:"";position:absolute;left:2px;top:.35em;width:14px;height:8px;border-left:3px solid var(--pink);border-bottom:3px solid var(--pink);transform:rotate(-45deg)}
.hero .ticks{font-size:15px;font-weight:600}
.hero{padding:clamp(40px,6vw,72px) 0 clamp(44px,6vw,80px)}
.hero .cta-row{margin-top:28px}
.hero .ticks{margin-top:24px}
.hero-visual img{height:auto;aspect-ratio:4/3;object-position:50% 50%}
.eyebrow{font-size:13px;font-weight:700;letter-spacing:.1em;text-transform:uppercase;margin:0 0 10px;color:#f3b2c5}
.holiday-band{background:#2b1b16;color:#fbf6f1;padding:var(--section) 0}
.holiday-band h2{color:#fbf6f1;margin-top:0;font-size:clamp(28px,3.2vw,44px)}
.holiday-band p{max-width:60ch;font-size:17px}
.holiday-grid{display:grid;gap:28px;align-items:center}
.holiday-grid img{width:100%;max-width:420px;aspect-ratio:1/1;object-fit:cover}
.btn-ghost-light{color:#fbf6f1;border-color:#fbf6f1}
.btn-ghost-light:hover{background:#fbf6f1;color:var(--ink);border-color:#fbf6f1}
.band-alt{background:#fff}
.tiles{list-style:none;margin:8px 0 0;padding:0;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}
.tiles a{display:block;text-decoration:none;color:var(--ink);background:var(--cream);border:1px solid var(--line)}
.tiles img{width:100%;aspect-ratio:1/1;object-fit:cover;transition:transform .25s}
.tiles a:hover img{transform:scale(1.03)}
.tiles a{overflow:hidden}
.tiles span{display:block;padding:12px 14px;font-weight:700;font-size:15px;position:relative;background:inherit}
.tiles a:hover span{color:var(--pink)}
.step-n{display:inline-flex;align-items:center;justify-content:center;width:34px;height:34px;border-radius:50%;background:var(--pink);color:#fff;font-weight:700;font-size:15px;margin-bottom:12px;flex:none}
.split{display:grid;gap:40px}
.split h2{margin-top:0;font-size:clamp(28px,3vw,40px)}
.split p{max-width:55ch;font-size:17px}
.card-ctas{display:flex;flex-wrap:wrap;align-items:center;gap:12px 20px;margin-top:auto!important}
.grid-boxes .card .card-ctas .btn{margin-top:0}
.ideas{list-style:none;padding:0;margin:8px 0 0;display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,230px),1fr));gap:20px}
.ideas a{position:relative;display:flex;flex-direction:column;justify-content:flex-start;gap:0;height:100%;min-height:210px;background:#fff;padding:30px 26px 22px;text-decoration:none;color:var(--ink);box-shadow:0 1px 2px rgba(22,22,22,.06),0 10px 28px rgba(22,22,22,.07);transition:transform .2s,box-shadow .2s}
.ideas a::before{content:"";position:absolute;inset:9px;border:1px solid var(--line);pointer-events:none}
.ideas a::after{content:"";position:absolute;top:0;left:26px;width:36px;height:4px;background:var(--pink)}
.ideas li:nth-child(odd) a:hover{transform:translateY(-4px) rotate(-1deg)}
.ideas li:nth-child(even) a:hover{transform:translateY(-4px) rotate(1deg)}
.ideas a:hover{box-shadow:0 2px 4px rgba(22,22,22,.08),0 18px 40px rgba(22,22,22,.12)}
.idea-text{font-size:19px;font-weight:600;line-height:1.35;letter-spacing:-.01em}
.idea-icon{display:inline-flex;align-items:center;justify-content:center;width:52px;height:52px;border-radius:50%;background:#fde7ee;color:var(--pink);margin-bottom:16px;transition:transform .25s,background .25s,color .25s}
.idea-icon svg{width:28px;height:28px}
.ideas a:hover .idea-icon{background:var(--pink);color:#fff;transform:rotate(-8deg) scale(1.06)}
.idea-text{display:block}
.idea-cta{margin-top:auto;padding-top:22px;font-size:12px;font-weight:700;letter-spacing:.1em;text-transform:uppercase;color:var(--pink)}
.ideas a:hover .idea-cta{text-decoration:underline;text-underline-offset:4px}
.product-intro .ticks{margin-top:4px}
.product-intro .buy .btn-ghost{min-height:52px}
/* Checkout */
.checkout-grid{display:grid;gap:32px;align-items:start}
.checkout fieldset{border:0;border-top:2px solid var(--ink);margin:0 0 12px;padding:22px 0 8px;display:grid;gap:16px;min-width:0}
.checkout legend{display:flex;align-items:center;gap:12px;font-size:22px;font-weight:700;letter-spacing:-.02em;padding:0 0 4px}
.checkout legend .step-n{margin:0}
.checkout label,.order label{display:flex;flex-wrap:wrap;align-items:baseline;gap:8px 6px;font-weight:600}
.checkout label>input,.checkout label>select,.checkout label>textarea,.order label>input,.order label>select,.order label>textarea{flex:1 0 100%}
.checkout input:not([type=radio]),.checkout select,.checkout textarea{font:16px/1.4 var(--sans);padding:13px 14px;border:2px solid var(--ink);border-radius:0;background:#fff;min-height:50px;width:100%}
.checkout input:focus,.checkout select:focus,.checkout textarea:focus{border-color:var(--pink);outline:none;box-shadow:0 0 0 3px rgba(212,20,90,.2)}
.checkout input:user-invalid,.checkout textarea:user-invalid{border-color:#b3261e}
.opt{font-weight:400;color:var(--muted);font-size:14px}
.hint{margin:-6px 0 0;font-size:14px;color:var(--muted)}
.field-row{display:grid;gap:16px}
.box-options{display:grid;gap:12px}
.box-option{display:grid!important;grid-template-columns:auto 84px 1fr;gap:14px!important;align-items:center;background:#fff;border:2px solid var(--line);padding:12px;cursor:pointer;font-weight:400!important}
.box-option:has(input:checked){border-color:var(--pink);box-shadow:0 0 0 1px var(--pink)}
.box-option input{width:20px;height:20px;accent-color:var(--pink);margin:0}
.box-option img{width:84px;height:84px;object-fit:cover}
.box-option strong{font-size:17px}
.box-price{font-weight:700;color:var(--pink);margin-left:6px}
.box-option small{display:block;color:var(--muted);font-size:14px;margin-top:4px;line-height:1.4}
.chips{display:flex;flex-wrap:wrap;gap:8px}
.chips[hidden]{display:none}
.chips button{font:600 13px/1.3 var(--sans);background:#fff;border:1px solid var(--ink);border-radius:999px;padding:8px 12px;cursor:pointer;text-align:left}
.chips button:hover{border-color:var(--pink);color:var(--pink)}
.summary{background:#fff;border:2px solid var(--ink);padding:24px;display:grid;gap:14px}
.summary h2{font-size:24px;margin:0}
.summary dl{margin:0;display:grid;gap:0}
.summary dl div{display:flex;justify-content:space-between;gap:12px;padding:10px 0;border-bottom:1px solid var(--line);font-size:15px}
.summary dt{margin:0}.summary dd{margin:0;font-weight:600}
.summary .total{border-bottom:0;font-size:18px;font-weight:700}
.summary .btn{width:100%}
.summary .btn[disabled]{opacity:.7;cursor:progress}
.summary .ticks{margin:0;gap:6px}
.summary p{margin:0}
[data-status]:empty{display:none}
.status-error{background:#fdecef;border-left:4px solid var(--pink);padding:12px 14px!important;color:var(--ink)}
.status-error .text-link{display:inline-block;margin-top:6px}
@media(min-width:800px){
.hero{padding:clamp(64px,7vw,112px) 0}
.hero-visual img{height:auto;aspect-ratio:1/1;max-height:520px}
.hero-grid{gap:64px}
.holiday-grid{grid-template-columns:.7fr 1.3fr;gap:56px}
.tiles{grid-template-columns:repeat(4,minmax(0,1fr));gap:20px}
.split{grid-template-columns:1fr 1fr;gap:64px}
.field-row{grid-template-columns:1fr 1fr}
.checkout-grid{grid-template-columns:minmax(0,1fr) 360px;gap:56px}
.summary{position:sticky;top:24px}
}
@media(max-width:640px){
.site-header .wrap{padding-top:14px;padding-bottom:14px}
.site-header nav{gap:2px 10px}
.site-header nav a{font-size:12px;padding:10px 2px;min-height:40px}
.site-header nav a[href="/send/"]{padding:10px 14px}
.announce p{font-size:11px;padding:9px 0}
.hide-s{display:none}
.hero{padding:40px 0 44px}
.hero h1{font-size:34px}
.cta-row .btn{flex:1 1 auto}
}
"""

JS = """// Compute the Toronto calendar date, then add whole calendar days across DST.
function tcTorontoDate(days, now){
  var parts=new Intl.DateTimeFormat("en-US",{timeZone:"America/Toronto",year:"numeric",month:"2-digit",day:"2-digit"})
    .formatToParts(now||new Date());
  var date={};parts.forEach(function(p){date[p.type]=Number(p.value);});
  return new Date(Date.UTC(date.year,date.month-1,date.day+days)).toISOString().slice(0,10);
}
(function(){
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
    var date=el("date");if(date)date.min=tcTorontoDate(0);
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
    var form=document.querySelector("form[data-track-form]");if(!form)return;var date=form.elements.namedItem("delivery_date");if(date)date.min=tcTorontoDate(0);var p=new URLSearchParams(location.search);
    function set(name,value){var e=form.elements.namedItem(name);if(e&&value)e.value=value;}
    function get(k){return (p.get(k)||"").slice(0,500);}
    var allowed=["single-gift","office-tray","client-gift-pack","logo-cookies","not-sure"];if(allowed.indexOf(get("package"))>=0)set("package",get("package"));
    if(get("area")==="gta")set("area","Elsewhere in the GTA");
    if(!get("occasion"))return;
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

# The staging subdomain's folder sits inside public_html: hide it on the production host.
# The staging folder carries its own copy of this file, and the server applies that copy (not this one)
# to /staging/..., so the second rule is the one that matters there. It is a no-op at the site root.
RewriteCond %{HTTP_HOST} !^staging\. [NC]
RewriteRule ^staging(/|$) - [R=404,L,NC]
RewriteCond %{HTTP_HOST} !^staging\. [NC]
RewriteCond %{REQUEST_URI} ^/staging(/|$) [NC]
RewriteRule ^ - [R=404,L]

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
# Staging must never be indexed, by subdomain or by path
<If "%{HTTP_HOST} =~ /^staging\./i || %{REQUEST_URI} =~ m#^/staging(/|$)#i">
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

JS += r"""
/* Order inbox (/api/order.php emails orders@): save in the background; if it fails, keep the buyer on our page. */
function inboxOf(f){return f.dataset.inbox||"";}
function saveOrder(f,data,ok,fail){
  var url=f.getAttribute("action");
  var done=false,finish=function(good,message){if(done)return;done=true;clearTimeout(t);(good?ok:fail)(message);};
  var t=setTimeout(function(){finish(false);},12000);
  fetch(url,{method:"POST",body:data,headers:{Accept:"application/json"}})
    .then(function(r){return r.json().then(function(j){finish(!!(j&&j.ok===true),r.status===422&&j?j.message:null);});})
    .catch(function(){finish(false);});
}
function showFailure(status,f,subject,extra){
  var lines=[];new FormData(f).forEach(function(v,k){v=String(v).trim();if(k.charAt(0)!=="_"&&k!=="box"&&v)lines.push(k.replace(/_/g," ")+": "+v);});
  var box=f.querySelector('input[name="box"]:checked');if(box)lines.unshift("box: "+box.value);
  var mail="mailto:"+inboxOf(f)+"?subject="+encodeURIComponent(subject)+"&body="+encodeURIComponent(lines.join("\n"));
  status.innerHTML="";
  var p=document.createElement("span");p.textContent="We couldn't save your order just now: our order inbox isn't responding. "+(extra?extra+" ":"")+"Try again in a minute, or email it to us and we'll reply within one business day. ";
  var a=document.createElement("a");a.href=mail;a.textContent="Email us this order";a.className="text-link";
  status.appendChild(p);status.appendChild(a);status.classList.add("status-error");
  if(window.posthog)posthog.capture("order_save_failed",{form:f.id||f.getAttribute("data-track-form")});
}
/* Business list / quote form on /order/ */
(function(){
  var f=document.querySelector("form.order[data-track-form]");if(!f||!window.fetch)return;
  var btn=f.querySelector('button[type="submit"]'),status=document.createElement("p");
  status.className="small";status.setAttribute("role","status");status.setAttribute("aria-live","polite");btn.insertAdjacentElement("afterend",status);
  f.addEventListener("submit",function(ev){
    ev.preventDefault();if(f.elements.namedItem("_honey").value)return;
    btn.disabled=true;btn.textContent="Sending…";status.textContent="";status.classList.remove("status-error");
    var data=new FormData(f);data.delete("_next");data.delete("_honey");
    saveOrder(f,data,function(){location.href="/thanks/";},function(message){btn.disabled=false;btn.textContent="Try again";if(message){status.textContent=message;status.classList.add("status-error");}else{showFailure(status,f,"Cookie list or quote request","");}});
  });
})();

/* Consumer checkout on /send/: save the details to the order inbox, then hand off to Stripe. */
(function(){
  "use strict";
  var f=document.querySelector("form[data-checkout]");if(!f)return;
  var links={},prices={},ideas={};
  try{links=JSON.parse(f.dataset.links);prices=JSON.parse(f.dataset.prices);ideas=JSON.parse(f.dataset.ideas||"{}");}catch(e){}
  var q=new URLSearchParams(location.search),el=function(n){return f.elements.namedItem(n);};
  function box(){var r=f.querySelector('input[name="box"]:checked');return r?r.value:"single-gift";}
  // Prefill from links: ?box= (or legacy ?package=), ?occasion=, ?message=
  var want=q.get("box")||q.get("package");
  if(want&&prices[want]){var r=f.querySelector('input[name="box"][value="'+want+'"]');if(r)r.checked=true;}
  var occ=q.get("occasion");if(occ&&el("occasion").querySelector('option[value="'+occ+'"]'))el("occasion").value=occ;
  var msg=q.get("message");if(msg)el("card_message").value=msg.slice(0,300);
  // Keep the existing two-calendar-day checkout lead time in Toronto.
  el("delivery_date").min=tcTorontoDate(2);
  // Order reference shared by the inbox email and the Stripe payment.
  var ref="TC-"+Date.now().toString(36).toUpperCase().slice(-5)+Math.random().toString(36).slice(2,5).toUpperCase();
  el("order_ref").value=ref;
  var count=f.querySelector("[data-count]"),chips=f.querySelector("[data-ideas]");
  function render(){
    var p=prices[box()];
    if(p){f.querySelector("[data-sum-name]").textContent=p.name;f.querySelector("[data-sum-price]").textContent="$"+p.price;f.querySelector("[data-sum-total]").textContent="$"+p.price;}
    count.textContent=el("card_message").value.length;
    var list=ideas[el("occasion").value]||[];
    chips.innerHTML="";chips.hidden=!list.length;
    list.forEach(function(t){var b=document.createElement("button");b.type="button";b.textContent=t;
      b.addEventListener("click",function(){el("card_message").value=t;render();el("card_message").focus();});chips.appendChild(b);});
  }
  f.addEventListener("input",render);f.addEventListener("change",render);render();
  var started=false;
  f.addEventListener("focusin",function(){if(!started&&window.posthog){started=true;posthog.capture("checkout_started",{package:box()});}});
  var pc=el("recipient_postal");
  pc.addEventListener("blur",function(){var v=pc.value.replace(/\s+/g,"").toUpperCase();if(v.length===6)pc.value=v.slice(0,3)+" "+v.slice(3);});
  f.addEventListener("submit",function(ev){
    var link=links[box()];if(!link)return; // no payment link: plain submit, we email one
    ev.preventDefault();
    if(el("_honey").value)return;
    var btn=f.querySelector("[data-submit]"),status=f.querySelector("[data-status]");
    btn.disabled=true;btn.textContent="Saving your order…";
    var email=el("email").value.trim();
    var pay=link+(link.indexOf("?")<0?"?":"&")+"prefilled_email="+encodeURIComponent(email)+"&client_reference_id="+encodeURIComponent(ref);
    if(window.posthog)posthog.capture("checkout_submitted",{package:box(),occasion:el("occasion").value||null});
    var data=new FormData(f);data.delete("_next");data.delete("_honey");status.classList.remove("status-error");
    saveOrder(f,data,function(){status.textContent="Taking you to secure payment…";location.href=pay;},function(message){
      btn.disabled=false;btn.textContent="Try again";
      if(message){status.textContent=message;status.classList.add("status-error");}
      else{showFailure(status,f,"Cookie order "+ref,"Nothing has been charged.");}
    });
  });
})();
"""

ORDER_PHP = r"""<?php
// torontocookies.ca order inbox.
// The checkout (/send/) and the list/quote form (/order/) post here. We email the order to
// ORDER_TO from our own domain, then the browser goes on to Stripe (checkout) or /thanks/.
// Generated by build.py: edit it there, not here.
const ORDER_TO = '__ORDER_EMAIL__';
const ORDER_FROM = '__ORDER_EMAIL__';
const ALLOWED_HOSTS = ['torontocookies.ca', 'www.torontocookies.ca', 'staging.torontocookies.ca'];
const RATE_MAX = 8;          // submissions per visitor...
const RATE_WINDOW = 600;     // ...per 10 minutes
const MAX_BYTES = 30000;

header('X-Robots-Tag: noindex');
header('Cache-Control: no-store');

$WANTS_JSON = stripos($_SERVER['HTTP_ACCEPT'] ?? '', 'application/json') !== false;

function reply($ok, $message, $status, $next = '/thanks/') {
    global $WANTS_JSON;
    http_response_code($status);
    if ($WANTS_JSON) {
        header('Content-Type: application/json; charset=utf-8');
        echo json_encode(['ok' => $ok, 'message' => $message]);
    } elseif ($ok) {
        header('Location: ' . $next, true, 303);
    } else {
        header('Content-Type: text/html; charset=utf-8');
        $to = htmlspecialchars(ORDER_TO);
        echo '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
           . '<title>Your order was not sent</title><body style="font:18px/1.5 system-ui,sans-serif;max-width:560px;margin:60px auto;padding:0 20px">'
           . '<h1>Your order was not sent</h1><p>' . htmlspecialchars($message) . '</p>'
           . '<p>Nothing has been charged. Go back to try again, or email <a href="mailto:' . $to . '">' . $to . '</a>.</p></body></html>';
    }
    exit;
}

// One line, no control characters (stops header injection), capped.
function cut($v, $max) {
    return function_exists('mb_substr') ? mb_substr($v, 0, $max, 'UTF-8') : substr($v, 0, $max);
}
function one_line($v, $max) {
    $v = preg_replace('/[\x00-\x1F\x7F]+/u', ' ', (string)$v);
    return cut(trim((string)$v), $max);
}
// Multi-line text: keep line breaks, drop other control characters, capped.
function multi_line($v, $max) {
    $v = str_replace(["\r\n", "\r"], "\n", (string)$v);
    $v = preg_replace('/[\x00-\x09\x0B-\x1F\x7F]+/u', ' ', $v);
    return cut(trim((string)$v), $max);
}

if (($_SERVER['REQUEST_METHOD'] ?? '') !== 'POST') {
    header('Allow: POST');
    reply(false, 'This address only accepts orders from the website.', 405);
}
if ((int)($_SERVER['CONTENT_LENGTH'] ?? 0) > MAX_BYTES) {
    reply(false, 'That order is too long to send. Please shorten the notes.', 413);
}
$origin = $_SERVER['HTTP_ORIGIN'] ?? '';
$originHost = strtolower((string)parse_url($origin, PHP_URL_HOST));
$selfHost = strtolower((string)preg_replace('/:\d+$/', '', (string)($_SERVER['HTTP_HOST'] ?? '')));
if ($origin !== '' && $originHost !== $selfHost && !in_array($originHost, ALLOWED_HOSTS, true)) {
    reply(false, 'Orders can only be sent from torontocookies.ca.', 403);
}

$next = (string)($_POST['_next'] ?? '/thanks/');
if (!preg_match('#^/(?!/)[A-Za-z0-9/_\-?=&.]*$#', $next)) { $next = '/thanks/'; }

// Bots fill the hidden field. Tell them it worked and send nothing.
if (trim((string)($_POST['_honey'] ?? '')) !== '') { reply(true, 'Thanks.', 200, $next); }

// Simple per-visitor rate limit, kept in the server's temp folder.
$ip = (string)($_SERVER['REMOTE_ADDR'] ?? 'unknown');
$rateFile = rtrim(sys_get_temp_dir(), '/') . '/tc-orders-' . hash('sha256', 'torontocookies|' . $ip);
$now = time();
$hits = [];
if (is_readable($rateFile)) {
    $hits = array_values(array_filter((array)json_decode((string)file_get_contents($rateFile), true),
        function ($t) use ($now) { return is_int($t) && $t > $now - RATE_WINDOW; }));
}
if (count($hits) >= RATE_MAX) {
    reply(false, 'Too many orders from your connection in the last few minutes. Please wait a little and try again.', 429);
}

$kind = ($_POST['form'] ?? '') === 'checkout' ? 'checkout' : 'quote';
$BOXES = ['single-gift' => 'Gift box ($59)', 'office-tray' => 'Sharing box ($129)'];

// [field => [label, max length, required, multi-line]]
$FIELDS = $kind === 'checkout' ? [
    'order_ref'         => ['Order reference', 24, false, false],
    'box'               => ['Box', 24, true, false],
    'recipient_name'    => ['Recipient', 100, true, false],
    'recipient_address' => ['Address', 200, true, false],
    'recipient_postal'  => ['Postal code', 8, true, false],
    'delivery_date'     => ['Delivery date', 11, true, false],
    'delivery_notes'    => ['Buzzer / delivery notes', 300, false, true],
    'recipient_phone'   => ["Recipient's phone", 30, false, false],
    'occasion'          => ['Occasion', 30, false, false],
    'card_message'      => ['Card message', 300, true, true],
    'card_from'         => ['Signed from', 100, true, false],
    'name'              => ['Buyer', 100, true, false],
    'email'             => ['Buyer email', 150, true, false],
    'phone'             => ['Buyer phone', 30, false, false],
    'dietary'           => ['Dietary', 40, false, false],
    'notes'             => ['Notes', 1000, false, true],
] : [
    'package'       => ['Sending', 40, true, false],
    'name'          => ['Name', 100, true, false],
    'company'       => ['Company', 120, false, false],
    'email'         => ['Email', 150, true, false],
    'phone'         => ['Phone', 30, false, false],
    'quantity'      => ['Recipients / quantity', 200, false, false],
    'delivery_date' => ['Delivery date', 11, false, false],
    'area'          => ['Delivery area', 40, false, false],
    'delivery_location' => ['Delivery city / postal code(s)', 200, false, false],
    'dietary'       => ['Dietary', 40, false, false],
    'budget'        => ['Budget', 100, false, false],
    'notes'         => ['Recipients, messages, notes', 6000, false, true],
];

$data = [];
foreach ($FIELDS as $key => $f) {
    list($label, $max, $required, $multi) = $f;
    $raw = (string)($_POST[$key] ?? '');
    $val = $multi ? multi_line($raw, $max) : one_line($raw, $max);
    if ($required && $val === '') { reply(false, "Please fill in: $label.", 422); }
    $data[$key] = $val;
}
if (!filter_var($data['email'], FILTER_VALIDATE_EMAIL)) { reply(false, 'Please check your email address.', 422); }
$tz = new DateTimeZone('America/Toronto');
if ($data['delivery_date'] !== '') {
    $date = $data['delivery_date'];
    $d = DateTimeImmutable::createFromFormat('!Y-m-d', $date, $tz);
    if (!preg_match('/^[0-9]{4}-[0-9]{2}-[0-9]{2}$/D', $date) || !$d || $d->format('Y-m-d') !== $date) {
        reply(false, 'Please pick a valid delivery date.', 422);
    }
    $today = new DateTimeImmutable('today', $tz);
    $min = $kind === 'checkout' ? $today->modify('+2 days') : $today;
    if ($d < $min) {
        $when = $min->format('D M j, Y');
        reply(false, "Please choose a delivery date on or after $when (Toronto time).", 422);
    }
    $data['delivery_date'] = $d->format('D M j, Y');
}
if ($kind === 'checkout') {
    if (!isset($BOXES[$data['box']])) { reply(false, 'Please choose a box.', 422); }
    if (!preg_match('/^[Mm]\d[A-Za-z] ?\d[A-Za-z]\d$/', $data['recipient_postal'])) {
        reply(false, 'Please use a City of Toronto postal code (it starts with M).', 422);
    }
    if (!preg_match('/^TC-[A-Z0-9]{4,12}$/', $data['order_ref'])) { $data['order_ref'] = 'TC-' . strtoupper(bin2hex(random_bytes(3))); }
    $data['box'] = $BOXES[$data['box']];
    $pc = strtoupper(str_replace(' ', '', $data['recipient_postal']));
    $data['recipient_postal'] = substr($pc, 0, 3) . ' ' . substr($pc, 3);
}

$staging = stripos((string)($_SERVER['HTTP_HOST'] ?? ''), 'staging.') === 0;
$subject = ($staging ? '[STAGING] ' : '') . ($kind === 'checkout'
    ? "New order {$data['order_ref']}: {$data['box']} for {$data['recipient_name']}, {$data['delivery_date']}"
    : "New list/quote request: {$data['package']} from {$data['name']}");
$subject = one_line($subject, 180);

$lines = [];
$lines[] = $kind === 'checkout'
    ? "New cookie order. The buyer is now paying on Stripe; match it by the reference below (Stripe: Payments > client reference ID)."
    : "New list or quote request from the website. Reply with the bakery, date, price and a payment link.";
$lines[] = '';
foreach ($FIELDS as $key => $f) {
    $label = $f[0]; $multi = $f[3];
    if ($data[$key] === '') { continue; }
    $lines[] = $multi
        ? $label . ":\n    " . str_replace("\n", "\n    ", $data[$key])
        : str_pad($label . ':', 26) . $data[$key];
}
$lines[] = '';
$lines[] = 'Received ' . (new DateTime('now', $tz))->format('D M j, Y g:i A T') . ($staging ? ' on STAGING (test)' : '') . '.';
$body = implode("\n", $lines) . "\n";

$headers = [
    'From: Toronto Cookies orders <' . ORDER_FROM . '>',
    'Reply-To: "' . str_replace(['"', '\\', '<', '>'], '', one_line($data['name'], 80)) . '" <' . $data['email'] . '>',
    'MIME-Version: 1.0',
    'Content-Type: text/plain; charset=UTF-8',
    'Content-Transfer-Encoding: 8bit',
    'X-Mailer: torontocookies.ca order form',
];
$encodedSubject = '=?UTF-8?B?' . base64_encode($subject) . '?=';

$sent = @mail(ORDER_TO, $encodedSubject, $body, implode("\r\n", $headers), '-f' . ORDER_FROM);
if (!$sent) {
    error_log('torontocookies order mail() failed for ' . ($data['order_ref'] ?? $kind));
    reply(false, "We couldn't send your order just now.", 502);
}

$hits[] = $now;
@file_put_contents($rateFile, json_encode($hits), LOCK_EX);
reply(true, 'Order received.', 200, $next);
"""

def llms_txt():
    lines = ["# Toronto Cookies", "",
             "> Cookie gifts delivered in Toronto. Pick a box, add a note. Baked fresh by a licensed Toronto bakery.", "",
             "Key facts:",
             "- Gift box: 6 bakery-fresh cookies, gift box, printed card, delivered to one City of Toronto address: $59 CAD",
             "- Sharing box: 24-30 cookies with a card, delivered to one Toronto address: $129 CAD",
             "- Buy online at https://torontocookies.ca/send/ (card payment via Stripe); date confirmed within one business day or full refund",
             "- Occasions: holidays, birthdays, thank-you, get well, congratulations, sympathy, family in Toronto, just because",
             "- For business: 10 boxes to 10 Toronto addresses $590; custom logo cookies bakery quote + 20% (min $79)",
             "- City of Toronto delivery included; rest of GTA quoted",
             f"- {HOLIDAY_AVAILABILITY} Delivery dates are confirmed by email.", "",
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
             f"- [Send cookies (checkout)]({BASE}/send/)",
             f"- [Lists and business quotes]({BASE}/order/)", "",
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
          args: --no-progress --max-retries 2 --timeout 20 --accept 200,201,204,301,302,403,429 --exclude 'posthog\.com' --exclude 'torontocookies\.ca' --exclude-path _legacy-2022 './**/*.html'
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
- [ ] Checkout email arrives in the order inbox and the buyer lands on Stripe; list form email arrives and lands on /thanks/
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
* Forms: `/send/` and `/order/` post to `api/order.php` (generated by build.py), which emails `CONFIG["ORDER_EMAIL"]` with PHP `mail()` on Hostinger. Staging emails are tagged `[STAGING]`.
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
    with open(os.path.join(ROOT, 'assets/home.inc'),encoding='utf-8') as src:
        tracking = POSTHOG.replace("person_profiles:", "autocapture:false,disable_session_recording:true,capture_pageview:false,capture_pageleave:false,person_profiles:")
        tracking = tracking.replace('<script>',"<script>if(!location.hash.includes('/') && !location.search.includes('demo=1')){").replace('</script>','}</script>')
        pages['index.html'] = src.read().replace('{{guard}}', STAGING_GUARD).replace('{{tracking}}', tracking)

    for rel, html_ in pages.items():
        write(rel, html_)
    write("assets/site.css", CSS)
    write("assets/site.js", JS)
    write("robots.txt", ROBOTS)
    write("robots-staging.txt", ROBOTS_STAGING)
    write(".htaccess", HTACCESS)
    write("api/order.php", ORDER_PHP.replace("__ORDER_EMAIL__", CONFIG["ORDER_EMAIL"]))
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
           "CREDITS.md", "api/order.php", "assets/site.css", "assets/site.js", "assets/logo.png",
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
