<!doctype html>
<html lang="en-CA">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{{title}}</title>
<meta name="description" content="{{desc}}">
<link rel="canonical" href="{{url}}">
<meta property="og:title" content="{{title}}">
<meta property="og:image" content="https://torontocookies.ca/assets/banner.webp">
<link rel="icon" href="/assets/logo.png">
<link rel="stylesheet" href="/assets/directory.css?v=10">
<link rel="stylesheet" href="/assets/drop.css?v=2">
{{extra}}
<script defer src="/assets/drop.js?v=2"></script>
{{tracking}}
<script defer src="/assets/listings.js?v=7"></script>
<script defer src="/assets/browse.js?v=9"></script>
<script defer src="/assets/market.js?v=2"></script>
</head>
<body data-page="{{page}}" data-mode="{{mode}}" data-pick="{{pick}}">
<a class="skip" href="#main">Skip to content</a>
<header><div class="wrap top">
<a href="/"><img src="/assets/toronto-cookies.webp" width="160" height="53" alt="Toronto Cookies"></a>
<nav id="nav"><a href="/">Explore</a><a href="/bakeries/">Bakeries</a><a href="/map/">Cookie map</a><a href="/this-week/">This week</a><a href="/custom-cookies/">Custom orders</a></nav>
<div class="tools"><a href="/saved/" class="saved"><span data-i="heart"></span> Saved <span id="count"></span></a><button id="menu" aria-expanded="false" aria-controls="nav" aria-label="Menu" data-i="menu"></button></div>
</div></header>
<main id="main">
<div id="home">
{{intro}}
<div class="wrap">
{{content}}
<div id="directory" {{hidden}}>
<form id="finder" role="search">
<div class="textinput"><span data-i="search"></span><input id="q" type="search" aria-label="Cookie, flavour or bakery" placeholder="Search cookies, flavours or bakeries" maxlength="90"></div>
<label class="region"><span data-i="pin"></span><select id="area" aria-label="Location"><option value="">All locations</option></select></label>
<button class="go">Search</button>
</form>
<div id="source" hidden></div>
<div id="results">
<div class="heading"><h2 id="resultHeading">Explore cookies</h2><div class="counts"><span id="total" aria-live="polite"></span><span id="fresh">Updated {{updated}}</span></div><div class="actions"><button id="toggle" aria-expanded="false" aria-controls="filters"><span data-i="tune"></span>Filters</button><label class="sort"><span data-i="sort"></span><select id="sort" aria-label="Sort results"><option value="">Featured</option><option value="az">Name A–Z</option><option value="low">Lowest price</option><option value="high">Highest price</option></select></label></div></div>
<div id="filters" role="region" aria-label="Filters">
<div class="filtertop"><strong><span data-i="tune"></span>Filters</strong><button class="reset">Reset all</button></div>
<div class="nearbar">
<form id="near"><label for="postal">Postal code</label><input id="postal" class="ph-no-capture" placeholder="e.g. L4G" maxlength="7" autocomplete="off" aria-describedby="locationHint"><button type="submit">Find closest</button><button type="button" id="forget" hidden>Clear</button></form>
<span id="locationHint" role="status">Only the first 3 characters are used.</span>
</div>
<label>Distance<select id="radius" disabled><option value="">Any distance</option><option value="5">Within 5 km</option><option value="10">Within 10 km</option><option value="25">Within 25 km</option><option value="50">Within 50 km</option></select></label>
<label>Price per cookie<select id="cost"><option value="">Any price</option><option value="4">$4 or less</option><option value="6">$6 or less</option><option value="8">$8 or less</option></select></label>
<label>Sold as<select id="pack"><option value="">Any size</option><option>Single</option><option>Pack</option><option>Dozen</option><option>Custom</option></select></label>
<label>Bakery service<select id="service"><option value="">Any service</option><option>Delivery</option><option>Pickup</option><option>Custom</option></select></label>
<label>Dietary options<select id="diet"><option value="">Any</option><option>Vegan</option><option>Gluten-free</option></select></label>

<label>Nutrition<select id="nutrition"><option value="">Any</option><option value="yes">Calories listed</option></select></label>
<label>Availability<select id="stock"><option value="">All listings</option><option value="hide">Hide sold out</option></select></label>
</div>
<div class="feed">
<div class="chips" id="chips"></div>
<div id="summary"></div>
<div id="grid">{{fallback}}</div>
<button id="more" hidden>Show more</button>
<p id="fine">Prices in CAD before delivery. Per-cookie prices use known pack sizes. Check ingredients and allergy precautions with the bakery. Distances use postal area or city centres from <a href="https://www.geonames.org/" rel="external">GeoNames</a> (<a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>), not driving routes. Bakery examples show sample designs or assortments. Check availability with the bakery.</p>
</div></div></div>
{{reading}}
{{drop_link}}
{{after}}
</div></div>
<div class="panel" id="panel" hidden tabindex="-1"></div>
<form id="search" hidden>
<label>Cookie style<select name="style"><option>Decorated</option><option>Printed logo</option><option>Classic</option><option>Other</option></select></label>
<label>Needed by<input required type="date" name="date"></label>
<label>How many?<input required type="number" name="quantity" min="1" max="100000" placeholder="48"></label>
<label>City or town<input required name="city" maxlength="75" placeholder="Aurora" autocomplete="address-level2"></label>
<button class="btn">Find a baker <span aria-hidden="true">→</span></button>
</form>

</main>
<dialog id="detail" aria-labelledby="dish"><button class="close" aria-label="Close" data-i="close"></button><div id="inside"><h2 id="dish">Cookie details</h2></div></dialog>
<footer>{{newsletter}}<div class="wrap"><div><a href="/"><img src="/assets/toronto-cookies.webp" alt="Toronto Cookies" width="145"></a><p>An independent guide to cookies across the GTA.</p></div>
<div><b>Explore</b><a href="/cookie-drop/">The Cookie Drop</a><a href="/bakeries/">Bakery directory</a><a href="/map/">Cookie map</a><a href="/this-week/">This week</a><a href="/saved/">Saved cookies</a></div>
<div><b>Plan an order</b><a href="/gift-boxes/">Gift boxes</a><a href="/custom-cookie-prices-toronto/">Custom prices</a><a href="/logo-cookies-toronto/">Logo cookies</a><a href="/bulk-cookie-orders-toronto/">Bulk orders</a></div>
<div><b>Toronto Cookies</b><a href="/about/">About this guide</a><a href="/faq/">Common questions</a><a href="/for-bakers/">List or update a bakery</a><a href="mailto:orders@torontocookies.ca">Contact us</a></div></div></footer>
</body></html>