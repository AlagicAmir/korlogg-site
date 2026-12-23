"""Site-wide switches. Edit here, run `python3 tools/build.py`, commit, push."""

# ---------------------------------------------------------------------------
# Körlogg 2.0 (iBeacon) wording.
# False: iBeacon sections say "New in Körlogg 2.0 – coming soon" and the
#        iBeacon screenshots stay out of the main gallery.
# True:  they say "New in Körlogg 2.0 – available now" and the iBeacon
#        screenshots join the gallery.
# Flip to True the day Amir releases 2.0 in App Store Connect.
# ---------------------------------------------------------------------------
KORLOGG_2_0_RELEASED = True
# The UK edition ships in 2.0.2. Until then the English pages keep the 2.0
# screenshots (the 2.0.2 English set shows the UK edition).
UK_RELEASED = True

SITE = "https://korlogg.com"
APP_ID = "6809322275"
# App Store Connect provider ID: campaign links (pt=…&ct=…) count downloads per
# button in App Analytics → Acquisition → Campaigns. Not secret.
PROVIDER_ID = "127865703"

# Custom product pages in the App Store (own screenshots and promotional text for
# Switzerland and Austria; ids from App Store Connect, Körlogg docs/CUSTOM_PRODUCT_PAGES.md).
# Sent to App Review on 2026-11-26 and approved the same day; switched on then. PRODUCT_PAGES_APPROVED was to be True the day Apple
# has approved both (Amir 2026-11-26: "Yes, link them"): the App Store links of the
# guides below, and the "In Österreich" link of the German home page, then open that
# country's page (apps.apple.com/ch|at/…?ppid=…). Until then nothing changes.
PRODUCT_PAGES = {"ch": "add026ea-4f63-4598-a3c8-33e1eef599b7",
                 "at": "44434dea-1c5e-484b-8db6-1dbc71ea86dc"}
PRODUCT_PAGES_APPROVED = True
PRODUCT_PAGE_GUIDES = {
    "ch": ["de-fahrtenbuch-schweiz-privatanteil", "de-korlogg-vs-driversnote-schweiz", "de-fahrtenbuch-apps-schweiz",
           "de-kilometerentschaedigung-2027-schweiz", "de-wo-ist-mein-fahrtenbuch-gespeichert-schweiz"],
    "at": ["de-fahrtenbuch-oesterreich", "de-korlogg-vs-driversnote-oesterreich",
           "de-kilometergeld-2027-oesterreich", "de-fahrtenbuch-vorlage-oesterreich", "de-fahrtenbuch-apps-oesterreich",
           "de-wo-ist-mein-fahrtenbuch-gespeichert-oesterreich"],
}

# support@korlogg.com is being set up; the support page also lists the old
# address until SUPPORT_EMAIL_LIVE is True.
SUPPORT_EMAIL = "support@korlogg.com"
FALLBACK_EMAIL = "avelan.sverige@gmail.com"
SUPPORT_EMAIL_LIVE = True

# Anonymous, cookieless visitor statistics (Amir 2026-10-11). TelemetryDeck web
# app "korlogg.com", namespace se.avelan. Page views come from TelemetryDeck's
# Web SDK; App Store badge clicks from assets/stats.js.
TELEMETRYDECK_APP_ID = "22120ED7-73AC-47F1-8E16-CAF4203EE530"

# Körlogg for Android (Google Play). Guides show their Play link ({{play}}…{{/play}})
# only when this is True. Flip it the day the Play listing is live.
PLAY_PACKAGE = "se.mobix.korlogg"
PLAY_RELEASED = True

# Real App Store reviews shown on the home pages ("What users say"), newest first.
# Copy each one verbatim from App Store Connect / the store, in its own language;
# never edit, translate or shorten the reviewer's words. `country` is the App Store
# country code, `date` the day Apple shows. No review JSON-LD (self-serving reviews
# are not eligible for rich results).
REVIEWS = [
    dict(author="bösches501", country="at", rating=5, date="2026-10-08", lang="en",
         title="Fantastic!",
         text="Great app for company car drivers in Austria! Easy to use, affordable compared to "
              "alternatives, and the developer really listens to user feedback. Looking forward to "
              "the new beacon feature. Highly recommended! 👍"),
]
INDEXNOW_KEY = "9f1c02629638730410e41824c4d32468"   # IndexNow (Bing, Yandex, Seznam…): key file /9f1c02629638730410e41824c4d32468.txt in the repo root

# Körlogg's own YouTube channels and Facebook pages, per site language (read from the accounts on 2026-12-03).
# The home pages name them in the app's JSON-LD ("sameAs"), so a search engine knows they are the same Körlogg;
# the English home page (the site's root) names them all. A new channel or page is added here.
_YT = "https://www.youtube.com/channel/"
_FB = "https://www.facebook.com/profile.php?id="
PROFILES = {
    "sv": [_YT + "UCPX9EHrmMv3pGj8O6BarVaQ", _FB + "61595170858129"],
    "de": [_YT + "UCemtUDqzWiyv4lEr0hX_Rdg", _FB + "61595165750710"],
    "no": [_YT + "UCUxnFBTGp5CaQyVTatafmkQ", _FB + "61595862970351"],
    "da": [_YT + "UCKYr3MqUzjoLiFPSeAwyHDA", _FB + "61594926513728"],
    "nl": [_YT + "UCef5GmZ889fAWj80H3cAs6g", _FB + "61595278049099"],
    "fi": [_YT + "UC6eWlEzBEVst02abLxZoSkA"],
    "en": [_YT + "UCMq4sdLU0mQkGwDlo7MrnBQ", _FB + "61595651930240",      # Mileage Log
           _YT + "UCmawJRhNQWivoQEOVCEr5-Q", _FB + "61596908442039",      # USA
           _YT + "UCC-WQQvfL8sBVLLVF5QDkZg", _FB + "61596872743532",      # Canada
           _YT + "UCKr_vVxHrWrVmSVKeCyB7mw", _FB + "61596941680558"],     # UK
}

# Amir's invoice app for Germany, shown on /de/ and in the German guides with `<!-- sister: erechnung -->`.
# Name the Mac there only once the Mac app is public in the Mac App Store.
ERECHNUNG = "https://nettum.de/?utm_source=korlogg.com&utm_medium=web"   # the app is called Nettum since version 1.5 (December 2026); before: E-Rechnung, e-rechnung-mobil.de
ERECHNUNG_FAHRTKOSTEN = "https://nettum.de/fahrtkosten-rechnung-fahrtenbuch/?utm_source=korlogg.com&utm_medium=web"   # Nettum's guide on travel costs on the invoice
