# Toronto Cookies directory

Edit assets/catalog.json, assets/home.inc, assets/browse.js and assets/directory.css. Run python3 build.py and python3 build.py --check. The generator writes the pages, sitemap, llms.txt and listings.js. Bump cache keys in home.inc when changing a script, stylesheet or catalogue. The staging branch publishes through the existing FTPS workflow. Keep production separate.

The brand array fields are name, pipe-separated areas, source URL, editorial note and services. Each item holds a zero-based brand index, title, price in CAD (0 means unknown), unit, search tags and product URL (blank uses brand URL). Keep brand order stable. Refresh the date in the templates and the week expiry in browse.js when rechecking menus. Images are illustrative. Only publish owner photos with permission.

The map shows area centres. Saved cookies and personal ratings use the browser. Order matching, review of bakery profiles and referrals are manual through the orders inbox. The match API accepts same-origin submissions from staging and production. Merging staging into main deploys through Hostinger. Add ?demo=1 to try it without email. Never forward a private buyer link to a baker.

## Toronto Cookie Drop

Run python3 .github/drop_scan.py from the repository root. The report is a review queue. A product missing from a partial feed, rate limit or blocked page is never proof of removal. Use verified listing IDs in assets/drop.json and run python3 build.py followed by python3 build.py --check. The date is the edition identifier. Keep draft content on staging until reviewed.

api/drop.php uses Hostinger PDO SQLite outside public_html in tc-drop-private. Separate test and subscriber databases. Keep these files private with restricted backups. Staging accepts synthetic test addresses only. No real mail in staging. The public signup form stays hidden until ADDRESS is supplied and LIVE is enabled. Before enabling, check sender identity, mailbox, DNS, test inbox delivery and provider limits. Never commit private addresses, tokens, or subscriber lists. Confirm that anonymous status checks expose no records. Remove stale pending requests and review retention periodically.

For the server owner only, php api/drop-send.php preview renders a text proof. Production sending requires explicit edition approval and php api/drop-send.php send YYYY-MM-DD on the issue date in Toronto. Each call queues at most 25 emails. The delivery ledger blocks duplicate sends. Review failed or reserved entries manually before retrying. Mail acceptance does not verify inbox delivery. No unattended send job is installed. Keep unsubscribe operational after closing signup.
