# Toronto Cookies directory

Edit assets/catalog.json, assets/home.inc, assets/browse.js and assets/directory.css. Run python3 build.py and python3 build.py --check. The generator writes the pages, sitemap, llms.txt and listings.js. Bump cache keys in home.inc when changing a script, stylesheet or catalogue. The staging branch publishes through the existing FTPS workflow. Keep production separate.

The brand array fields are name, pipe-separated areas, source URL, editorial note and services. Each item holds a zero-based brand index, title, price in CAD (0 means unknown), unit, search tags and product URL (blank uses brand URL). Keep brand order stable. Refresh the date in the templates and the week expiry in browse.js when rechecking menus. Images are illustrative. Only publish owner photos with permission.

The map shows area centres. Saved cookies and personal ratings use the browser. Order matching, review of bakery profiles and referrals are manual through the orders inbox. The match API accepts same-origin submissions from staging and production. Merging staging into main deploys through Hostinger. Add ?demo=1 to try it without email. Never forward a private buyer link to a baker.
