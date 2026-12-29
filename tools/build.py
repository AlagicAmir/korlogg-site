#!/usr/bin/env python3
"""Build korlogg.com: plain HTML into the repo root (served by GitHub Pages from main).

    python3 tools/build.py

Sources: tools/content.py (marketing copy), src/legal/<lang>/*.html (privacy,
terms, support, deletion – ported from korklar-legal), src/guides/*.html,
src/help/help.json (tools/extract_help.py), assets/ (tools/images.py).
Switches: tools/config.py (KORLOGG_2_0_RELEASED and the support email).
"""
import html, json, pathlib, re, shutil, sys
from datetime import date

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import config as C
from content import LANGS, LEGAL_ONLY, UI, HOME, HELP_LANG, ANDROID_HELP, BEACON_SHOTS, BEACON_HERO_SHOT, COUNTRY_LIST, TAX, STORE_LABEL, SOURCE_WORD, SAVE, REDEEM, US_HOME, US_GUIDE_STEMS, ALTERNATIVES

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
# The build date. Guides with a later `<!-- publish: YYYY-MM-DD -->` are left out
# entirely (no page, no index entry, no sitemap, no hreflang) until that day;
# `--as-of YYYY-MM-DD` builds the site as it will look on another day (preview only).
TODAY = (sys.argv[sys.argv.index("--as-of") + 1] if "--as-of" in sys.argv else date.today().isoformat())
# Every language with a page: the full sites (LANGS) and the legal-only French (LEGAL_ONLY).
ALL_LANGS = {**LANGS, **LEGAL_ONLY}
GENERATED = [l["prefix"].strip("/") for k, l in ALL_LANGS.items() if k != "en"] + \
            ["us", "mileiq-alternative", "driversnote-alternative", "vimcar-alternative",
             "help", "support", "privacy", "terms", "delete-data", "guides", "code", "download"]

def hreflang_for(key):
    return ALL_LANGS[key]["hreflang"] if key in ALL_LANGS else key

# --------------------------------------------------------------------- pages
PAGES = []          # dicts: lang, cluster, path, title, desc, body, noindex, canonical, jsonld, og
CLUSTERS = {}       # cluster -> {lang: path}  (only indexable pages)

def add(lang, cluster, path, title, desc, body, noindex=False, canonical=None, jsonld=None, main_class="", store_page=None, cluster_key=None, **extra):
    pg = dict(lang=lang, cluster=cluster, path=path, title=title, desc=desc, body=body,
              noindex=noindex, canonical=canonical or path, jsonld=jsonld or [], main_class=main_class,
              store_page=store_page)
    pg.update(extra)
    PAGES.append(pg)
    if not noindex and cluster:
        CLUSTERS.setdefault(cluster, {})[cluster_key or lang] = path

def P(lang, page):
    """Path of a standard page in a language."""
    pre = ALL_LANGS[lang]["prefix"]
    return pre if page == "home" else f"{pre}{page}/"

GUIDES = {   # file stem -> (lang, path, cluster)
    "en-hmrc-mileage-calculator": ("en", "/guides/hmrc-mileage-calculator/", None),
    "sv-milersattning-kalkylator": ("sv", "/se/milersattning-kalkylator/", None),
    "nl-kilometervergoeding-calculator": ("nl", "/nl/kilometervergoeding-calculator/", None),
    "en-which-ibeacon": ("en", "/guides/which-ibeacon/", "guide-beacon"),
    "sv-vilken-ibeacon": ("sv", "/se/guider/vilken-ibeacon/", "guide-beacon"),
    "de-welcher-ibeacon": ("de", "/de/ratgeber/welcher-ibeacon/", "guide-beacon"),
    "sv-korjournal-innehall": ("sv", "/se/guider/vad-ska-en-korjournal-innehalla/", None),
    "sv-formansbil-ringa-omfattning": ("sv", "/se/guider/formansbil-privat-korning-ringa-omfattning/", None),
    "de-fahrtenbuch-inhalt": ("de", "/de/ratgeber/was-muss-ein-fahrtenbuch-enthalten/", None),
    "de-fahrtenbuch-oesterreich": ("de", "/de/ratgeber/fahrtenbuch-oesterreich-sachbezug-kilometergeld/", None),
    "en-hmrc-mileage-log": ("en", "/guides/hmrc-mileage-log/", None),
    "en-hmrc-mileage-rates": ("en", "/guides/hmrc-mileage-rates-2026-27/", None),
    "en-commuting-vs-business": ("en", "/guides/commuting-vs-business-mileage/", None),
    "nl-rittenregistratie-inhoud": ("nl", "/nl/gidsen/rittenregistratie-wat-moet-erin/", None),
    "nl-500-km-prive": ("nl", "/nl/gidsen/500-km-prive-bewijzen/", None),
    "nl-kilometervergoeding-2026": ("nl", "/nl/gidsen/kilometervergoeding-2026/", None),
    "sv-automatisk-korjournal": ("sv", "/se/guider/automatisk-korjournal/", None),
    "sv-korlogg-vs-driversnote": ("sv", "/se/guider/korlogg-vs-driversnote/", None),
    "de-korlogg-vs-vimcar": ("de", "/de/ratgeber/korlogg-vs-vimcar/", None),
    "en-korlogg-vs-driversnote": ("en", "/guides/korlogg-vs-driversnote/", None),
    "no-korlogg-vs-driversnote": ("no", "/no/guider/korlogg-vs-driversnote/", None),
    "da-korlogg-vs-driversnote": ("da", "/da/guides/korlogg-vs-driversnote/", None),
    "fi-korlogg-vs-driversnote": ("fi", "/fi/oppaat/korlogg-vs-driversnote/", None),
    "de-korlogg-vs-driversnote-oesterreich": ("de", "/de/ratgeber/korlogg-vs-driversnote-oesterreich/", None),
    "de-korlogg-vs-driversnote-schweiz": ("de", "/de/ratgeber/korlogg-vs-driversnote-schweiz/", None),
    "sv-korjournal-enskild-firma": ("sv", "/se/guider/korjournal-enskild-firma/", None),
    "sv-milersattning": ("sv", "/se/guider/milersattning/", None),
    "de-fahrtenbuch-oder-1-prozent": ("de", "/de/ratgeber/fahrtenbuch-oder-1-prozent-regelung/", None),
    "de-kilometerpauschale-2026": ("de", "/de/ratgeber/kilometerpauschale-2026/", None),
    "de-fahrtenbuch-vorlage-oder-app": ("de", "/de/ratgeber/fahrtenbuch-vorlage-oder-app/", None),
    "en-hmrc-mileage-log-template": ("en", "/guides/hmrc-mileage-log-template/", None),
    "en-irs-mileage-calculator": ("en", "/guides/irs-mileage-deduction-calculator/", None),
    "en-irs-mileage-log-requirements": ("en", "/guides/irs-mileage-log-requirements/", None),
    "en-mileage-log-template": ("en", "/guides/mileage-log-template/", None),
    "de-elektronisches-fahrtenbuch": ("de", "/de/ratgeber/elektronisches-fahrtenbuch-anforderungen/", None),
    "nl-rittenregistratie-bijhouden": ("nl", "/nl/gidsen/rittenregistratie-bijhouden/", None),
    "nl-zzp-zakelijke-kilometers": ("nl", "/nl/gidsen/zakelijke-kilometers-zzp/", None),
    "nl-automatische-rittenregistratie": ("nl", "/nl/gidsen/automatische-rittenregistratie/", None),
    "no-kjoregodtgjorelse": ("no", "/no/guider/kjoregodtgjorelse/", None),
    "da-korselsgodtgorelse": ("da", "/da/guides/korselsgodtgorelse/", None),
    "fi-kilometrikorvaus": ("fi", "/fi/oppaat/kilometrikorvaus/", None),
    # 2027 rate pages (one URL per year, like the UK 2026-27 page). Pages whose authority has
    # not decided yet are held with `publish: 2099-12-31` and ⟦…⟧ placeholders; see
    # docs/CONTENT_QUEUE.md, "Waiting for the 2027 announcements".
    "en-hmrc-mileage-rates-2027-28": ("en", "/guides/hmrc-mileage-rates-2027-28/", None),
    "fi-kilometrikorvaus-2027": ("fi", "/fi/oppaat/kilometrikorvaus-2027/", None),
    "hu-utnyilvantartas": ("hu", "/hu/utmutatok/utnyilvantartas/", None),
    "de-kilometergeld-2027-oesterreich": ("de", "/de/ratgeber/kilometergeld-2027-oesterreich/", None),
    "de-kilometerpauschale-2027": ("de", "/de/ratgeber/kilometerpauschale-2027/", None),
    "de-fahrtenbuch-2027-starten": ("de", "/de/ratgeber/fahrtenbuch-2027-starten/", None),
    "sv-milersattning-2027": ("sv", "/se/guider/milersattning-2027/", None),
    "sv-borja-korjournal-2027": ("sv", "/se/guider/borja-korjournal-2027/", None),
    "no-kjoregodtgjorelse-2027": ("no", "/no/guider/kjoregodtgjorelse-2027/", None),
    "da-korselsgodtgorelse-2027": ("da", "/da/guides/korselsgodtgorelse-2027/", None),
    "en-irs-mileage-rate-2027": ("en", "/guides/irs-mileage-rate-2027/", None),
    # The 2027 calculator (written and live 2026-12-29, Amir: "Yes, publish"; the 2026 one stays as it is).
    "en-irs-mileage-calculator-2027": ("en", "/guides/irs-mileage-deduction-calculator-2027/", None),
    # US guides answering search questions (Amir 2026-11-18); a new one is held with publish 2099-12-31 until he approves it.
    "en-track-mileage-for-taxes": ("en", "/guides/how-to-track-mileage-for-taxes/", None),
    "en-forgot-to-track-mileage": ("en", "/guides/forgot-to-track-mileage/", None),
    "en-mileage-deduction-money-back": ("en", "/guides/mileage-deduction-how-much-money/", None),
    "en-korlogg-vs-mileiq-everlance": ("en", "/guides/korlogg-vs-mileiq-everlance/", None),
    "nl-kilometervergoeding-2027": ("nl", "/nl/gidsen/kilometervergoeding-2027/", None),
    # Guides from the competitor audit of 2026-11-03
    "de-fahrtenbuch-app-finanzamt-prueft": ("de", "/de/ratgeber/fahrtenbuch-app-was-das-finanzamt-prueft/", None),
    "de-fahrtenbuch-schweiz-privatanteil": ("de", "/de/ratgeber/fahrtenbuch-schweiz-privatanteil/", None),
    "de-fahrtenbuch-rechner": ("de", "/de/ratgeber/fahrtenbuch-rechner/", None),
    # Queue refill of 2026-11-15 (Tue/Fri slots 17 Nov – 4 Dec) and the en/de/nl app comparisons
    "en-temporary-workplace-24-month-rule": ("en", "/guides/temporary-workplace-24-month-rule/", None),
    "en-director-mileage-limited-company": ("en", "/guides/limited-company-director-mileage/", None),
    "en-how-far-back-mileage-claim": ("en", "/guides/how-far-back-can-you-claim-mileage/", None),
    "en-mileage-vs-actual-costs": ("en", "/guides/simplified-mileage-vs-actual-costs/", None),
    "en-passenger-payments-5p": ("en", "/guides/passenger-payments-5p/", None),
    "en-advisory-electric-rate": ("en", "/guides/advisory-electric-rate/", None),
    "de-fahrtenbuch-mehrere-fahrer": ("de", "/de/ratgeber/fahrtenbuch-mehrere-fahrer/", None),
    "de-fahrtenbuch-erleichterungen-aussendienst": ("de", "/de/ratgeber/fahrtenbuch-erleichterungen-kundendienst-handelsvertreter/", None),
    "de-50-prozent-betriebliche-nutzung": ("de", "/de/ratgeber/50-prozent-betriebliche-nutzung-nachweisen/", None),
    "de-fahrtenbuch-vorlage-oesterreich": ("de", "/de/ratgeber/fahrtenbuch-vorlage-oesterreich/", None),
    "nl-bijtelling-2026": ("nl", "/nl/gidsen/bijtelling-2026/", None),
    # "Money back" pages (Amir 2026-11-19): the employer pays less than the official rate, how to deduct the rest and how far back
    "sv-milersattning-skillnaden": ("sv", "/se/guider/arbetsgivaren-betalar-mindre-an-25-kr-per-mil/", None),
    "de-arbeitgeber-zahlt-weniger-als-30-cent": ("de", "/de/ratgeber/arbeitgeber-zahlt-weniger-als-30-cent/", None),
    "de-kilometergeld-arbeitgeber-zahlt-weniger": ("de", "/de/ratgeber/kilometergeld-arbeitgeber-zahlt-weniger/", None),
    # Start/End trip with CarPlay or car Bluetooth through Apple's Shortcuts (written 2026-11-19 after a customer's mail; Amir 2026-11-19: schedule it): sv 20 Nov, en 24 Nov, de 1 Dec
    "en-start-trips-carplay-bluetooth": ("en", "/guides/start-trips-with-carplay-or-bluetooth/", "guide-shortcuts"),
    # Australia, live with Körlogg 3.5 (2026-11-23).
    # "Apps compared 2026", one per market (Amir 2026-12-01: "for all different languages … we have to push"); facts in docs/research/COMPETITORS_2026-12-01.md
    "en-mileage-apps-compared-uk": ("en", "/guides/mileage-tracker-apps-compared-uk/", None),
    "en-mileage-apps-compared-us": ("en", "/guides/mileage-tracker-apps-compared-us/", None),
    "en-logbook-apps-compared-au": ("en", "/guides/car-logbook-apps-compared-australia/", None),
    "de-fahrtenbuch-apps-vergleich": ("de", "/de/ratgeber/fahrtenbuch-apps-vergleich/", None),
    "de-fahrtenbuch-apps-oesterreich": ("de", "/de/ratgeber/fahrtenbuch-apps-oesterreich-vergleich/", None),
    "de-fahrtenbuch-apps-schweiz": ("de", "/de/ratgeber/fahrtenbuch-apps-schweiz-vergleich/", None),
    "sv-korjournal-appar-jamforda": ("sv", "/se/guider/korjournal-appar-jamforda/", None),
    "fi-ajopaivakirjasovellukset": ("fi", "/fi/oppaat/ajopaivakirjasovellukset-vertailu/", None),
    "nl-rittenregistratie-apps": ("nl", "/nl/gidsen/rittenregistratie-apps-vergelijken/", None),
    "da-korebogs-apps": ("da", "/da/guides/korebogs-apps-sammenlignet/", None),
    "no-kjorebok-apper": ("no", "/no/guider/kjorebok-apper-sammenlignet/", None),
    "pl-aplikacje-kilometrowka": ("pl", "/pl/poradniki/aplikacje-kilometrowka-porownanie/", None),
    "hu-utnyilvantarto-alkalmazasok": ("hu", "/hu/utmutatok/utnyilvantarto-alkalmazasok-osszehasonlitas/", None),
    "en-ato-12-week-logbook": ("en", "/guides/ato-12-week-logbook/", None),
    "en-ato-cents-per-kilometre-2026-27": ("en", "/guides/ato-cents-per-kilometre-2026-27/", None),
    # 2027 rate pages for the countries that had none (Amir 2026-12-01: "make it for the other countries too").
    # Switzerland and Poland are fixed by standing rules; Hungary waits for NAV's January fuel price (by 25 Dec);
    # Canada goes live with Körlogg 3.6 once Finance has announced the 2027 rates. The French Canadian page
    # (src/guides/fr-taux-allocation-kilometrage-2027.html) is written but not registered: the site has no
    # French guide section yet (docs/CONTENT_QUEUE.md).
    "de-kilometerentschaedigung-2027-schweiz": ("de", "/de/ratgeber/kilometerentschaedigung-2027-schweiz/", None),
    "pl-kilometrowka-2027": ("pl", "/pl/poradniki/kilometrowka-2027/", None),
    "hu-kikuldetesi-rendelveny-2027": ("hu", "/hu/utmutatok/kikuldetesi-rendelveny-2027/", None),
    "en-cra-mileage-rate-2027": ("en", "/guides/cra-mileage-rate-2027/", None),
    "en-cents-per-kilometre-or-logbook-method": ("en", "/guides/cents-per-kilometre-or-logbook-method/", None),
    "de-fahrtenbuch-starten-carplay-bluetooth": ("de", "/de/ratgeber/fahrtenbuch-automatisch-starten-carplay-bluetooth/", "guide-shortcuts"),
    "sv-starta-resan-carplay-bluetooth": ("sv", "/se/guider/starta-resan-med-carplay-eller-bluetooth/", "guide-shortcuts"),
    # "Where is my log stored, and how do I keep it for N years?" (Amir 2026-12-06), one page per country edition, each with
    # that country's own retention period (TaxRegime.recordRetentionYears in the app). HELD with `publish: 2099-12-31`: way 4,
    # the backup file, is not released; the pages go live when Android 3.6.1 and iPhone 3.7 with the backup file are released
    # (Amir decides). See docs/CONTENT_QUEUE.md, "Held for the backup file". The French Canadian edition
    # (src/guides/fr-ou-est-mon-registre.html) is written but not registered: the site has no French guide section yet.
    # Making Tax Digital and mileage (UK, written 2026-12-11, Amir: "Yes, write them"). HELD with `publish: 2099-12-31`
    # until iPhone 3.8, which has Making Tax Digital, is released (Amir decides). See docs/CONTENT_QUEUE.md, "Held for iPhone 3.8".
    "en-making-tax-digital-mileage": ("en", "/guides/making-tax-digital-mileage/", None),
    "en-where-mileage-log-stored-uk": ("en", "/guides/where-is-my-mileage-log-stored/", None),
    "en-where-mileage-log-stored-us": ("en", "/guides/where-is-my-mileage-log-stored-us/", None),
    "en-where-logbook-stored-au": ("en", "/guides/where-is-my-logbook-stored-australia/", None),
    "en-where-logbook-stored-ca": ("en", "/guides/where-is-my-logbook-stored-canada/", None),
    "sv-var-sparas-korjournalen": ("sv", "/se/guider/var-sparas-korjournalen/", None),
    # Two körjournal pages from Search Console's Swedish searches (Amir 2026-12-10: "yes, write the two körjournal pages"):
    # "körjournal företagsbil / förmånsbil / måste man ha körjournal på företagsbil" and "elektronisk körjournal".
    # Live 2026-12-10 (Amir: "Yes, publish").
    "sv-korjournal-foretagsbil": ("sv", "/se/guider/korjournal-foretagsbil/", None),
    "sv-elektronisk-korjournal": ("sv", "/se/guider/elektronisk-korjournal/", None),
    "de-wo-ist-mein-fahrtenbuch-gespeichert": ("de", "/de/ratgeber/wo-ist-mein-fahrtenbuch-gespeichert/", None),
    "de-wo-ist-mein-fahrtenbuch-gespeichert-oesterreich": ("de", "/de/ratgeber/wo-ist-mein-fahrtenbuch-gespeichert-oesterreich/", None),
    "de-wo-ist-mein-fahrtenbuch-gespeichert-schweiz": ("de", "/de/ratgeber/wo-ist-mein-fahrtenbuch-gespeichert-schweiz/", None),
    "nl-waar-staat-mijn-rittenregistratie": ("nl", "/nl/gidsen/waar-staat-mijn-rittenregistratie/", None),
    "da-hvor-gemmes-min-korebog": ("da", "/da/guides/hvor-gemmes-min-korebog/", None),
    "no-hvor-lagres-kjoreboken": ("no", "/no/guider/hvor-lagres-kjoreboken/", None),
    "fi-missa-ajopaivakirja-sailyy": ("fi", "/fi/oppaat/missa-ajopaivakirja-sailyy/", None),
    "pl-gdzie-jest-ewidencja-przebiegu": ("pl", "/pl/poradniki/gdzie-jest-ewidencja-przebiegu/", None),
    "hu-hol-van-az-utnyilvantartasom": ("hu", "/hu/utmutatok/hol-van-az-utnyilvantartasom/", None),
}
GUIDE_INDEX = {"en": "/guides/", "sv": "/se/guider/", "de": "/de/ratgeber/", "nl": "/nl/gidsen/",
               "no": "/no/guider/", "da": "/da/guides/", "fi": "/fi/oppaat/", "hu": "/hu/utmutatok/", "pl": "/pl/poradniki/"}   # trimmed below to languages with a live guide
LEGAL_LANGS = {"en", "sv", "de", "nl", "fi", "fr"}  # privacy/terms exist in these languages
DELETE_LANGS = {"en", "sv", "de"}
REDEEM_LANGS = set(REDEEM)                        # "redeem a code" page (en, sv, de, nl)

def esc(s): return html.escape(s, quote=True)

def store_url(lang, campaign=None, store_page=None, store_cc=None):
    """With a campaign, App Store Connect counts the downloads from that link:
    web_<lang>_<position>, e.g. web_de_hero (40 characters at most).
    store_page ("ch", "at"): that country's store and, once Apple has approved it
    (config.PRODUCT_PAGES_APPROVED), its custom product page (?ppid=…)."""
    cc = store_cc if store_cc is not None else ALL_LANGS[lang]["store"]
    ppid = C.PRODUCT_PAGES.get(store_page) if C.PRODUCT_PAGES_APPROVED else None
    if ppid: cc = store_page
    url = f"https://apps.apple.com/{cc + '/' if cc else ''}app/id{C.APP_ID}"
    query = ([f"ppid={ppid}"] if ppid else []) + ([f"pt={C.PROVIDER_ID}", f"ct={campaign[:40]}", "mt=8"] if campaign else [])
    return f"{url}?{'&'.join(query)}" if query else url

def guide_store_page(stem):
    """The custom product page a guide's App Store links go to, or None."""
    return next((page for page, stems in C.PRODUCT_PAGE_GUIDES.items() if stem in stems), None)

def v2_label(lang):
    return UI[lang]["v2_released" if C.KORLOGG_2_0_RELEASED else "v2_pending"]

BADGE_W = {}   # badge width per language at height 40 (from Apple's SVG)

def badge_width(lang):
    if lang not in BADGE_W:
        svg = (ROOT / f"assets/badges/{lang}-black.svg").read_text()
        BADGE_W[lang] = float(re.search(r'width="([0-9.]+)"', svg).group(1))
    return BADGE_W[lang]

PLAY_BADGE = {"en": "en", "sv": "sv", "de": "de", "nl": "nl", "da": "da", "no": "no", "fi": "fi", "pl": "pl",
              "hu": "hu"}

def play_button(lang, extra="", position="other", campaign=None, play_hl=None):
    """Google's official localized Play badge (transparent margin trimmed), shown once
    the Android app is live (config.PLAY_RELEASED). Same height as the App Store badge."""
    if not C.PLAY_RELEASED: return ""
    h = 44 if "small" in extra else 54
    w = round(646 * h / 192) if lang != "en" else round(564 * h / 168)
    return (f'<a class="store-badge play{extra}" href="{esc(play_url(lang, campaign or f"web_{lang}_play_{position}", hl=play_hl))}" data-position="play_{position}">'
            f'<img src="/assets/badges/play-{PLAY_BADGE[lang]}.png" width="{w}" height="{h}" alt="Google Play"></a>')

def play_attr(lang, position, campaign=None, play_hl=None):
    """data-play on a store link: stats.js points it at Google Play for Android visitors."""
    return f' data-play="{esc(play_url(lang, campaign or f"web_{lang}_play_{position}", hl=play_hl))}"' if C.PLAY_RELEASED else ""

def store_button(lang, extra="", dark_bg=False, position="other", campaign=None, store_page=None, store_cc=None):
    """Apple's official localized badge, unmodified. Black on light backgrounds, white
    in dark mode; always black on the blue hero (dark_bg=False keeps black)."""
    h = 44 if "small" in extra else 54
    w = round(badge_width(lang) * h / 40)
    black, white = f"/assets/badges/{lang}-black.svg", f"/assets/badges/{lang}-white.svg"
    alt = esc(UI[lang]["store_btn"])
    dark = "" if dark_bg else f'<source srcset="{white}" media="(prefers-color-scheme: dark)">'
    camp = campaign or f"web_{lang}_{position}"
    return (f'<a class="store-badge ios{extra}" href="{esc(store_url(lang, camp, store_page, store_cc=store_cc))}" data-position="{position}"><picture>{dark}'
            f'<img src="{black}" width="{w}" height="{h}" alt="{alt}"></picture></a>')

def placeholders(text, lang):
    def link(page, l):
        if page == "delete":
            l = l if l in DELETE_LANGS else "en"; return P(l, "delete-data")
        if page in ("privacy", "terms"):
            l = l if l in LEGAL_LANGS else "en"
        return P(l, page)
    for page in ("privacy", "terms", "support", "delete", "home", "help"):
        text = text.replace("{{%s}}@en" % page, link(page, "en"))
        text = text.replace("{{%s}}" % page, link(page, lang))
    return text

def shot_img(lang, n, alt, sizes="(min-width: 900px) 260px, 62vw", eager=False):
    base = f"/assets/shots/{lang}/{n}"
    load = 'fetchpriority="high"' if eager else 'loading="lazy"'
    return (f'<img src="{base}-400.webp" srcset="{base}-400.webp 400w, {base}-800.webp 800w" sizes="{sizes}" '
            f'width="400" height="869" alt="{esc(alt)}" {load} decoding="async">')

def shot_numbers(lang):
    return sorted(int(p.name.split("-")[0]) for p in (ROOT / "assets/shots" / lang).glob("*-400.webp"))

# ------------------------------------------------------------------- layout
# One class on <html> before the first paint: "ios" (iPhone, iPad – iPadOS calls itself a Mac,
# hence the touch test) or "android". site.css then shows only that store's badge in the page;
# computers and anything unrecognised keep both, and so does the footer everywhere.
DEVICE_JS = ('(function(d,n){var u=n.userAgent;d.className=/Android/i.test(u)?"android":'
             '/iPhone|iPad|iPod/.test(u)||(/Macintosh/.test(u)&&n.maxTouchPoints>1)?"ios":""})'
             '(document.documentElement,navigator)')

# Front page only: on the first visit from a browser set to one of our non-English languages,
# open that edition instead (once; the visitor's own pick in the menu or banner always wins).
# Crawlers (Googlebot, Bingbot, GPTBot, ClaudeBot …) announce English or no language, so they
# always get the page itself – no IP lookups, nothing hidden from search engines or AI.
ROOT_SWITCH_JS = ('(function(l,n){try{if(l.pathname!=="/"||localStorage.getItem("korlogg_edition")'
                  '||localStorage.getItem("korlogg_auto"))return;var r=document.referrer;'
                  'if(r&&r.indexOf(l.origin)===0)return;'
                  'var p=String((n.languages&&n.languages[0])||n.language||"").toLowerCase().split("-")[0],'
                  'm={sv:"/se/",de:"/de/",nb:"/no/",no:"/no/",nn:"/no/",da:"/da/",nl:"/nl/",fi:"/fi/",pl:"/pl/",hu:"/hu/"}[p];'
                  'if(m){localStorage.setItem("korlogg_auto","1");l.replace(m+l.search+l.hash)}}catch(e){}})(location,navigator)')

def layout(pg):
    lang, ui = pg["lang"], UI[pg["lang"]]
    L = ALL_LANGS[lang]
    # A legal-only language (French) has no home, help or support page: link the English ones.
    site = lang if lang in LANGS else "en"
    is_us = pg["path"] == "/us/"
    html_lang = pg.get("html_lang") or L["html"]
    og_locale = pg.get("og_locale") or {"en": "en_GB", "sv": "sv_SE", "de": "de_DE", "da": "da_DK", "no": "nb_NO", "nl": "nl_NL", "fi": "fi_FI", "pl": "pl_PL", "hu": "hu_HU", "fr": "fr_CA"}[lang]
    store_cc = pg.get("store_cc")
    play_hl = pg.get("play_hl")
    camp_lang = pg.get("campaign_lang") or lang
    url = C.SITE + pg["path"]
    alts = ""
    if not pg["noindex"] and pg["cluster"]:
        group = CLUSTERS[pg["cluster"]]
        for l, p in group.items():
            alts += f'<link rel="alternate" hreflang="{hreflang_for(l)}" href="{C.SITE}{p}">\n'
            if l == "de":
                alts += f'<link rel="alternate" hreflang="de-AT" href="{C.SITE}{p}">\n'
        if "en" in group:
            alts += f'<link rel="alternate" hreflang="x-default" href="{C.SITE}{group["en"]}">\n'
    robots = '<meta name="robots" content="noindex, follow">\n' if pg["noindex"] else ""
    og_img = f"{C.SITE}/assets/og/{site}.png"
    jsonld = "".join(f'<script type="application/ld+json">{json.dumps(j, ensure_ascii=False)}</script>\n' for j in pg["jsonld"])
    home = "/us/" if is_us else P(site, "home")
    guides_link = f'<a href="{GUIDE_INDEX[site]}">{esc(ui["nav_guides"])}</a>' if site in GUIDE_INDEX else ""
    # language switcher: same page in other languages when it exists, else that language's home
    group = CLUSTERS.get(pg["cluster"], {}) if pg["cluster"] else {}
    # Legal-only languages are offered only where that page exists in them.
    switch = {**LANGS, **{l: v for l, v in LEGAL_ONLY.items() if l in group or l == lang}}
    items_list = []
    for l, v in switch.items():
        href = group.get(l, P(l, pg["cluster"]) if pg["cluster"] in ("help", "support", "privacy", "terms") else P(l, "home"))
        curr = ' aria-current="true"' if (l == lang and not is_us) else ""
        items_list.append(f'<li><a href="{href}" hreflang="{v["hreflang"]}" lang="{v["html"]}"{curr}>{v["name"]}</a></li>')
        if l == "en":
            us_curr = ' aria-current="true"' if is_us else ""
            items_list.append(f'<li><a href="/us/" hreflang="en-US" lang="en-US"{us_curr}>English (US)</a></li>')
    items = "".join(items_list)
    foot_langs_list = []
    for l, v in LANGS.items():
        foot_langs_list.append(f'<li><a href="{P(l, "home")}" hreflang="{v["hreflang"]}" lang="{v["html"]}">{v["name"]}</a></li>')
        if l == "en":
            foot_langs_list.append('<li><a href="/us/" hreflang="en-US" lang="en-US">English (US)</a></li>')
    foot_langs = "".join(foot_langs_list)
    foot_legal = (f'<a href="{P(lang, "privacy")}">{esc(ui["privacy"])}</a>'
                  f'<a href="{P(lang, "terms")}">{esc(ui["terms"])}</a>'
                  f'<a href="{P(site, "support")}">{esc(ui["support"])}</a>'
                  f'<a href="{P(site, "help")}">{esc(ui["help"])}</a>'
                  + (f'<a href="{GUIDE_INDEX[site]}">{esc(ui["guides"])}</a>' if site in GUIDE_INDEX else ""))
    foot_compare = ""
    lang_badge = pg.get("lang_badge") or lang.upper()
    return f"""<!doctype html>
<html lang="{html_lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(pg["title"])}</title>
<meta name="description" content="{esc(pg["desc"])}">
{robots}<meta name="msvalidate.01" content="5FF1FF39E13E2AFE59F82628C0224226">
<link rel="canonical" href="{C.SITE}{pg["canonical"]}">
{alts}<meta name="apple-itunes-app" content="app-id={C.APP_ID}">
<meta name="color-scheme" content="light dark">
<meta name="theme-color" content="#1669d9" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#0b1220" media="(prefers-color-scheme: dark)">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Körlogg">
<meta property="og:title" content="{esc(pg["title"])}">
<meta property="og:description" content="{esc(pg["desc"])}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{og_img}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:locale" content="{og_locale}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(pg["title"])}">
<meta name="twitter:description" content="{esc(pg["desc"])}">
<meta name="twitter:image" content="{og_img}">
<link rel="icon" href="/favicon.ico" sizes="any">
<link rel="icon" href="/assets/favicon-32.png" type="image/png">
<link rel="apple-touch-icon" href="/assets/apple-touch-icon.png">
<link rel="manifest" href="/site.webmanifest">
<script>{DEVICE_JS}</script>{f"{chr(10)}<script>{ROOT_SWITCH_JS}</script>" if pg["path"] == "/" else ""}
<link rel="stylesheet" href="/assets/site.css?v={CSS_VERSION}">
<link rel="preconnect" href="https://nom.telemetrydeck.com" crossorigin>
<script src="https://cdn.telemetrydeck.com/websdk/telemetrydeck.min.js" data-app-id="{C.TELEMETRYDECK_APP_ID}" defer></script>
<script src="/assets/stats.js?v={STATS_VERSION}" defer></script>
<script src="/assets/locale-banner.js?v={BANNER_VERSION}" defer></script>
{pg.get("head", "")}{jsonld}</head>
<body>
<a class="skip" href="#main">{esc(ui["skip"])}</a>
<header class="site-header">
<div class="wrap bar">
<a class="brand" href="{home}"><img src="/assets/logo-96.webp" width="32" height="32" alt=""><span>Körlogg</span></a>
<nav class="nav" aria-label="Körlogg">
<a href="{home}#features">{esc(ui["nav_features"])}</a>
<a href="{P(site, "help")}">{esc(ui["nav_help"])}</a>
{guides_link}
<a href="{P(site, "support")}">{esc(ui["nav_support"])}</a>
</nav>
<a class="get-app" href="{esc(store_url(lang, f"web_{camp_lang}_header", pg.get("store_page"), store_cc=store_cc))}" data-position="header"{play_attr(site, "header", campaign=f"web_{camp_lang}_play_header", play_hl=play_hl)}>{esc(ui["get_app"])}</a>
<details class="lang">
<summary aria-label="{esc(ui["lang_label"])}"><svg aria-hidden="true" viewBox="0 0 24 24" width="18" height="18"><path fill="none" stroke="currentColor" stroke-width="1.8" d="M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zm-9 9h18M12 3c2.5 2.6 3.8 5.6 3.8 9s-1.3 6.4-3.8 9c-2.5-2.6-3.8-5.6-3.8-9S9.5 5.6 12 3z"/></svg><span>{lang_badge}</span></summary>
<ul>{items}</ul>
</details>
</div>
</header>
<main id="main" class="{pg["main_class"]}">
{pg["body"]}
</main>
<footer class="site-footer">
<div class="wrap">
<div class="foot-top">
<a class="brand" href="{home}"><img src="/assets/logo-96.webp" width="28" height="28" alt="" loading="lazy"><span>Körlogg</span></a>
<span class="badges">{store_button(site, " small", position="footer", campaign=f"web_{camp_lang}_footer", store_page=pg.get("store_page"), store_cc=store_cc)}{play_button(site, " small", position="footer", campaign=f"web_{camp_lang}_play_footer", play_hl=play_hl)}</span>
</div>
<nav class="foot-links" aria-label="{esc(ui["support"])}">{foot_legal}</nav>
{foot_compare}<p>{esc(ui["publisher"])} <a href="mailto:{C.SUPPORT_EMAIL}">{C.SUPPORT_EMAIL}</a></p>
<ul class="foot-langs">{foot_langs}</ul>
<p class="small">Apple, the Apple logo, iPhone and iPad are trademarks of Apple Inc., registered in the U.S. and other countries. App Store is a service mark of Apple Inc. Google Play and the Google Play logo are trademarks of Google LLC.</p>
</div>
</footer>
</body>
</html>
"""

# ------------------------------------------------------------------ helpers
def app_jsonld(lang):
    h = HOME[lang]
    app_store = f"https://apps.apple.com/app/id{C.APP_ID}"
    play = f"https://play.google.com/store/apps/details?id={C.PLAY_PACKAGE}"
    stores = [app_store, play] if C.PLAY_RELEASED else [app_store]
    # The channels and pages that are Körlogg's own: this language's, and on the root page all of them.
    profiles = list(C.PROFILES.get(lang, []))
    if lang == "en":
        profiles += [u for l, us in C.PROFILES.items() if l != "en" for u in us]
    return {"@context": "https://schema.org", "@type": "SoftwareApplication", "name": "Körlogg",
            "alternateName": ["Korlogg", "Körlogg app"],
            "operatingSystem": "iOS, iPadOS, Android" if C.PLAY_RELEASED else "iOS, iPadOS",
            "applicationCategory": "BusinessApplication",
            "description": h["desc"], "url": C.SITE + P(lang, "home"), "inLanguage": LANGS[lang]["html"],
            "image": f"{C.SITE}/assets/icon-512.png", "installUrl": stores, "downloadUrl": stores, "sameAs": stores + profiles,
            "screenshot": [f"{C.SITE}/assets/shots/{lang}/{n}-800.webp" for n in shot_numbers(lang)[:4]],
            "author": {"@type": "Person", "name": "Amir Alagic"},
            "publisher": {"@type": "Person", "name": "Amir Alagic"}}

def site_jsonld():
    """WebSite: tells search engines the site's name is the brand "Körlogg" (site name in results)."""
    return {"@context": "https://schema.org", "@type": "WebSite", "name": "Körlogg",
            "alternateName": ["Korlogg", "korlogg.com"], "url": C.SITE + "/"}

def breadcrumb(lang, items):
    return {"@context": "https://schema.org", "@type": "BreadcrumbList",
            "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": C.SITE + u}
                                for i, (n, u) in enumerate(items)]}

def _parse_guide(path):
    raw = path.read_text()
    meta = dict(re.findall(r"<!-- (\w+): (.*?) -->", raw))
    body = re.sub(r"<!-- \w+: .*? -->\n?", "", raw)
    return meta, body

def read_guide(stem):
    """The version of a guide that is live on TODAY. `src/guides/<stem>.html` is the
    guide; a queued rewrite of a live guide sits next to it as `<stem>@YYYY-MM-DD.html`
    with the same `publish` date and replaces it from that day (same URL)."""
    meta, body = _parse_guide(SRC / "guides" / f"{stem}.html")
    for rev in sorted((SRC / "guides").glob(f"{stem}@*.html")):
        m, b = _parse_guide(rev)
        if m.get("publish", rev.stem.split("@")[1]) <= TODAY:
            meta, body = m, b
    return meta, body

def is_live(stem):
    """False until the guide's own publish date (a guide without one is live)."""
    return _parse_guide(SRC / "guides" / f"{stem}.html")[0].get("publish", "") <= TODAY

# A language gets its guide index, the Guides link and the home-page guide block
# only once one of its guides is live (no empty index for no/da/fi before then).
GUIDE_INDEX = {l: p for l, p in GUIDE_INDEX.items() if any(gl == l and is_live(st) for st, (gl, _, _) in GUIDES.items())}

def play_url(lang, campaign=None, hl=None):
    """Google Play listing; the campaign goes into the install referrer (utm_campaign)."""
    hl = hl or {"en": "en_GB", "sv": "sv", "de": "de", "nl": "nl", "da": "da", "no": "no", "fi": "fi", "pl": "pl", "hu": "hu"}[lang]
    ref = f"&referrer=utm_source%3Dkorlogg.com%26utm_medium%3Dweb%26utm_campaign%3D{campaign}" if campaign else ""
    return f"https://play.google.com/store/apps/details?id={C.PLAY_PACKAGE}&hl={hl}{ref}"

def alts(lang):
    h = HOME[lang]
    return h["alts_2_0_2"] if C.UK_RELEASED and "alts_2_0_2" in h else h["alts"]

def gallery(lang):
    h = HOME[lang]
    beacon = set(BEACON_SHOTS[lang])
    nums = [n for n in shot_numbers(lang) if C.KORLOGG_2_0_RELEASED or n not in beacon]
    figs = "".join(f'<li>{shot_img(lang, n, alts(lang)[n - 1])}</li>' for n in nums)
    return f'<ul class="gallery" role="list">{figs}</ul>'

# --------------------------------------------------------------------- home
def device(lang, alt, eager=True):
    base = f"/assets/hero/{lang}"
    load = 'fetchpriority="high" decoding="sync"' if eager else 'loading="lazy" decoding="async"'
    return (f'<div class="device"><img src="{base}-360.webp" srcset="{base}-360.webp 360w, {base}-720.webp 720w" '
            f'sizes="(min-width: 900px) 340px, 72vw" width="360" height="782" alt="{esc(alt)}" {load}></div>')

ICON_CLOCK = '<svg aria-hidden="true" viewBox="0 0 24 24" width="28" height="28"><circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" stroke-width="2"/><path d="M12 7v5l3.5 2" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>'
ICON_COIN = '<svg aria-hidden="true" viewBox="0 0 24 24" width="28" height="28"><circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" stroke-width="2"/><circle cx="12" cy="12" r="5.5" fill="none" stroke="currentColor" stroke-width="1.6"/><path d="M12 9.5v5" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>'

def save_block(lang):
    s = SAVE[lang]
    def card(icon, item):
        big, line, calc = item
        return (f'<li class="save-card"><span class="save-icon">{icon}</span><p class="save-big">{esc(big)}</p>'
                f'<p class="save-line">{esc(line)}</p><p class="save-calc">{esc(calc)}</p></li>')
    src = " · ".join(f'<a href="{u}">{esc(n.split(" – ")[0])}</a>' for n, u in s["sources"])
    return (f'<div class="save" id="save"><h3>{esc(s["h2"])}</h3><ul class="save-cards" role="list">'
            f'{card(ICON_CLOCK, s["time"])}{card(ICON_COIN, s["money"])}</ul>'
            f'<p class="src">{esc(SOURCE_WORD[lang])}: {src}</p></div>')

def erechnung_section():
    """/de/ only: Amir's invoice app, for the self-employed who drive to their customers. Facts as on nettum.de."""
    points = "".join(f"<li>{t}</li>" for t in [
        "ZUGFeRD und XRechnung nach EN&nbsp;16931, direkt am Handy geschrieben",
        "Die App zeigt, welche Pflichtangabe noch fehlt, und rechnet Summen und Umsatzsteuer",
        "Erhaltene <span class='nb'>E-Rechnungen</span> öffnen und prüfen, ohne Grenze",
        "Kein Konto, Ihre Daten bleiben auf Ihrem Gerät"])
    base = "/assets/erechnung/phone"
    return f"""<section class="section" id="e-rechnung">
<div class="wrap split">
<div>
<p class="badge">Vom selben Entwickler</p>
<h2>Die Fahrt ist erfasst. Jetzt die Rechnung.</h2>
<p>Sie fahren zum Kunden und schreiben Ihre Rechnungen selbst? Mit unserer App Nettum ist die Rechnung fertig, bevor Sie wieder losfahren – im Format für die <span class="nb">E-Rechnungspflicht</span> in Deutschland.</p>
<ul class="ticks">{points}</ul>
<p class="sister-link"><img src="/assets/erechnung/icon-192.png" width="52" height="52" alt="" loading="lazy"><span><a class="more" href="{esc(C.ERECHNUNG)}">Zur <span class="nb">E-Rechnung-App</span> Nettum →</a><br><span class="muted">Für iPhone, iPad und Android. Die erste Rechnung ist kostenlos.</span></span></p>
</div>
<div class="split-shot"><img src="{base}-720.webp" srcset="{base}-360.webp 360w, {base}-720.webp 720w" sizes="(min-width: 900px) 280px, 62vw" width="720" height="1564" loading="lazy" alt="App Nettum: Übersicht mit offenen Rechnungen und den Tasten Neue Rechnung und E-Rechnung prüfen"></div>
</div>
</section>"""

def erechnung_card():
    """Below a German guide whose head has `<!-- sister: erechnung -->`."""
    return (f'<aside class="card guide-cta sister-card"><img src="/assets/erechnung/icon-192.png" width="56" height="56" alt="" loading="lazy">'
            f'<div><p><strong>Auch die Rechnung am Handy schreiben?</strong> Unsere App Nettum erstellt und prüft ZUGFeRD und XRechnung, '
            f'für die <span class="nb">E-Rechnungspflicht</span> in Deutschland.</p><a class="more" href="{esc(C.ERECHNUNG)}">Zur <span class="nb">E-Rechnung-App</span> Nettum →</a> · <a class="more" href="{esc(C.ERECHNUNG_FAHRTKOSTEN)}">Fahrtkosten auf die Rechnung setzen →</a></div></aside>')

def build_home(lang):
    h, ui, tx = HOME[lang], UI[lang], TAX[lang]
    full = lang in ("en", "sv", "de")
    trust = "".join(f'<li><svg aria-hidden="true" viewBox="0 0 20 20" width="18" height="18"><path fill="currentColor" d="M8.2 13.6 4.6 10l-1.2 1.2 4.8 4.8 9-9-1.2-1.2z"/></svg>{esc(t)}</li>' for t in h["trust"])
    at_store = (store_url("de", "web_de_at", "at") if C.PRODUCT_PAGES_APPROVED
                else f"https://apps.apple.com/at/app/id{C.APP_ID}?pt={C.PROVIDER_ID}&ct=web_de_at&mt=8")
    at = (f'<p class="hero-note">{esc(h["at_note"])} <a href="{esc(at_store)}">{esc(h["at_link"])}</a></p>'
          if lang == "de" else "")
    hero = f"""<section class="hero">
<div class="wrap hero-grid">
<div class="hero-text">
<h1>{esc(tx["h1"])}</h1>
<p class="lede">{esc(tx["lede"])}</p>
<div class="cta-row"><span class="badges">{store_button(lang, dark_bg=True, position="hero")}{play_button(lang, position="hero")}</span>{qr_block(lang)}</div>
<p class="hero-note">{esc(ui["platform"])}</p>
{at}
</div>
<div class="hero-shot">{device(lang, alts(lang)[0])}</div>
</div>
<div class="wrap"><ul class="trust" role="list">{trust}</ul></div>
</section>"""
    who = "".join(f'<li class="card who-card"><span class="who-n" aria-hidden="true">{i + 1}</span><h3>{esc(t)}</h3><p>{esc(x)}</p></li>'
                  for i, (t, x) in enumerate(tx["who"]["cards"]))
    whosec = f"""<section class="section" id="who">
<div class="wrap">
<h2 class="center">{esc(tx["who"]["h2"])}</h2>
<ul class="cards three" role="list">{who}</ul>
</div>
</section>"""
    probsec = ""
    if "problems" in h:
        pr = h["problems"]
        cards = "".join(f'<li class="card"><h3>{esc(t)}</h3><p>{esc(x)}</p></li>' for t, x in pr["items"])
        probsec = f"""<section class="section alt" id="problems">
<div class="wrap">
<h2 class="center">{esc(pr["h2"])}</h2>
<ul class="cards two" role="list">{cards}</ul>
</div>
</section>"""
    m = tx["money"]
    if "rows" in m:
        rows = "".join(f'<tr><th scope="row">{esc(c)}</th><td>{esc(r)}</td><td><a href="{s[1]}">{esc(s[0].split(" – ")[0])}</a></td></tr>' for c, r, s in m["rows"])
        figures = (f'<div class="table-wrap"><table class="facts rates"><thead><tr><th scope="col">{esc(m["head"][0])}</th>'
                   f'<th scope="col">{esc(m["head"][1])}</th><th scope="col">{esc(SOURCE_WORD[lang])}</th></tr></thead><tbody>{rows}</tbody></table></div>')
        srcs = ""
    else:
        figures = '<ul class="stats" role="list">' + "".join(f'<li><span class="stat-v">{esc(v)}</span><span class="stat-l">{esc(l)}</span></li>' for v, l in m["stats"]) + "</ul>"
        srcs = f'<p class="src">{esc(SOURCE_WORD[lang])}: ' + " · ".join(f'<a href="{u}">{esc(t)}</a>' for t, u in m["sources"]) + "</p>"
    calc_cta = (f'<p class="calc-cta"><a class="more" href="{m["calc_cta"][1]}">{esc(m["calc_cta"][0])} →</a></p>'
                if m.get("calc_cta") else "")
    money = f"""<section class="section money" id="rates">
<div class="wrap narrow center">
<h2>{esc(m["h2"])}</h2>
<p class="section-intro">{esc(m["intro"])}</p>
{figures}
<p class="example">{esc(m["example"])}</p>
<p class="muted small-note">{esc(m["note"])}</p>
{srcs}
{calc_cta}
{save_block(lang)}
</div>
</section>"""
    feats = "".join(f'<li class="card"><h3>{esc(t)}</h3><p>{esc(x)}</p></li>' for t, x in h["features"])
    features = f"""<section id="features" class="section alt">
<div class="wrap">
<h2 class="center">{esc(h["features_h2"])}</h2>
<ul class="cards" role="list">{feats}</ul>
</div>
</section>"""
    b = h["beacon"]
    bshot = BEACON_HERO_SHOT.get(lang, 2)
    blist = "".join(f"<li>{esc(x)}</li>" for x in b["bullets"])
    blink = (f'<p><a class="more" href="{[p for s, (l, p, c) in GUIDES.items() if l == lang and c == "guide-beacon"][0]}">{esc(b["link"])} →</a></p>'
             if b.get("link") else "")
    beacon = f"""<section class="section" id="ibeacon">
<div class="wrap split">
<div>
<p class="badge">{esc(v2_label(lang))}</p>
<h2>{esc(b["h2"])}</h2>
<p>{esc(b["text"])}</p>
{f'<ul class="ticks">{blist}</ul>' if blist else ""}
{blink}
</div>
<div class="split-shot">{shot_img(lang, bshot, alts(lang)[bshot - 1], sizes="(min-width: 900px) 280px, 62vw")}</div>
</div>
</section>"""
    report = build_report_table(lang) if full else ""
    shots = f"""<section class="section alt" aria-label="Screenshots">
<div class="wrap">{gallery(lang)}</div>
</section>"""
    privacy = ""
    if "privacy" in h:
        privacy = f"""<section class="section privacy-band">
<div class="wrap narrow">
<h2>{esc(h["privacy"]["h2"])}</h2>
<p>{esc(h["privacy"]["text"])}</p>
<p><a class="more" href="{P(lang, "privacy")}">{esc(ui["privacy"])} →</a></p>
</div>
</section>"""
    if "pro" in h:
        pl = "".join(f"<li>{esc(x)}</li>" for x in h["pro"]["bullets"])
        pro = f"""<section class="section">
<div class="wrap narrow">
<h2>{esc(h["pro"]["h2"])}</h2>
<ul class="ticks cols">{pl}</ul>
<p class="muted">{esc(h["pro"]["note"])}</p>
</div>
</section>"""
    else:
        pro = f'<section class="section"><div class="wrap narrow"><h2>Körlogg Pro</h2><p>{esc(h["pro_note"])}</p></div></section>'
    guides = ""
    if lang in GUIDE_INDEX:
        items = ""
        for stem, (l, path, _) in GUIDES.items():
            if l != lang or not is_live(stem): continue
            meta, _b = read_guide(stem)
            items += f'<li class="card link-card"><a href="{path}"><h3>{re.search(r"<h1>(.*?)</h1>", _b).group(1)}</h3><p>{esc(meta["description"])}</p><span class="more">{esc(UI[lang]["read_more"])} <span aria-hidden="true">→</span></span></a></li>'
        guides = f"""<div class="guides-block">
<h2>{esc(h["guides_h2"])}</h2>
<ul class="cards" role="list">{items}</ul>
</div>"""
    faq = build_home_faq(lang)
    helpsec = f"""<section class="section alt">
<div class="wrap">
<div class="narrow faq-block">
<h2>{esc(h["help_h2"])}</h2>
{faq}
<p>{esc(h["help_text"])} <a class="more" href="{P(lang, "help")}">{esc(ui["help"])} →</a></p>
</div>
{guides}
</div>
</section>"""
    cta = f"""<section class="section cta-band">
<div class="wrap narrow center">
<h2>{esc(h["cta_h2"])}</h2>
<p>{esc(h["cta_text"])}</p>
<p class="badges">{store_button(lang, position="end")}{play_button(lang, position="end")}</p>
<p class="hero-note">{esc(ui["platform"])}</p>
</div>
</section>"""
    mid = f"""<section class="section mid-cta">
<div class="wrap narrow center">
<p class="badges">{store_button(lang, position="mid")}{play_button(lang, position="mid")}</p>
<p class="hero-note">{esc(ui["platform"])}</p>
</div>
</section>"""
    body = hero + probsec + whosec + money + features + report + reviews_block(lang) + mid + shots + beacon + privacy + pro + helpsec + (erechnung_section() if lang == "de" else "") + cta
    add(lang, "home", P(lang, "home"), h["title"], h["desc"], body, jsonld=[site_jsonld(), app_jsonld(lang), home_faq_jsonld(lang)], main_class="home")
    base = f"/assets/hero/{lang}"
    PAGES[-1]["head"] = (f'<link rel="preload" as="image" href="{base}-360.webp" imagesrcset="{base}-360.webp 360w, {base}-720.webp 720w" '
                         f'imagesizes="(min-width: 900px) 340px, 72vw" fetchpriority="high">\n')

def build_us_home():
    """Dedicated US landing page at /us/, localized for US drivers (miles, USD, 2026 IRS rates)."""
    u, ui = US_HOME, UI["en"]
    trust = "".join(f'<li><svg aria-hidden="true" viewBox="0 0 20 20" width="18" height="18"><path fill="currentColor" d="M8.2 13.6 4.6 10l-1.2 1.2 4.8 4.8 9-9-1.2-1.2z"/></svg>{esc(t)}</li>' for t in u["trust"])
    hero_links = "".join(f'<a href="{href}">{esc(label)} →</a>' for label, href in u["hero_links"])
    hero = f"""<section class="hero">
<div class="wrap hero-grid">
<div class="hero-text">
<h1>{esc(u["h1"])}</h1>
<p class="lede">{esc(u["lede"])}</p>
<div class="cta-row"><span class="badges">{store_button("en", dark_bg=True, position="hero", campaign="web_us_hero", store_cc="us")}{play_button("en", position="hero", campaign="web_us_play_hero", play_hl="en_US")}</span>{qr_block("en")}</div>
<p class="hero-note">{esc(ui["platform"])}</p>
<p class="hero-links">{hero_links}</p>
</div>
<div class="hero-shot">{device("en", alts("en")[0])}</div>
</div>
<div class="wrap"><ul class="trust" role="list">{trust}</ul></div>
</section>"""
    pr = u["problems"]
    prob_cards = "".join(f'<li class="card"><h3>{esc(t)}</h3><p>{esc(x)}</p></li>' for t, x in pr["items"])
    probsec = f"""<section class="section alt" id="problems">
<div class="wrap">
<h2 class="center">{esc(pr["h2"])}</h2>
<ul class="cards two" role="list">{prob_cards}</ul>
</div>
</section>"""
    who = "".join(f'<li class="card who-card"><span class="who-n" aria-hidden="true">{i + 1}</span><h3>{esc(t)}</h3><p>{esc(x)}</p></li>'
                  for i, (t, x) in enumerate(u["who"]["cards"]))
    whosec = f"""<section class="section" id="who">
<div class="wrap">
<h2 class="center">{esc(u["who"]["h2"])}</h2>
<ul class="cards three" role="list">{who}</ul>
</div>
</section>"""
    m = u["money"]
    figures = '<ul class="stats" role="list">' + "".join(f'<li><span class="stat-v">{esc(v)}</span><span class="stat-l">{esc(l)}</span></li>' for v, l in m["stats"]) + "</ul>"
    srcs = f'<p class="src">{esc(SOURCE_WORD["en"])}: ' + " · ".join(f'<a href="{href}">{esc(t)}</a>' for t, href in m["sources"]) + "</p>"
    calc_label, calc_href = m["calc_cta"]
    s = u["save"]
    def save_card(icon, item):
        big, line, calc = item
        return (f'<li class="save-card"><span class="save-icon">{icon}</span><p class="save-big">{esc(big)}</p>'
                f'<p class="save-line">{esc(line)}</p><p class="save-calc">{esc(calc)}</p></li>')
    save_src = " · ".join(f'<a href="{href}">{esc(n.split(" – ")[0])}</a>' for n, href in s["sources"])
    save_html = (f'<div class="save" id="save"><h3>{esc(s["h2"])}</h3><ul class="save-cards" role="list">'
                 f'{save_card(ICON_CLOCK, s["time"])}{save_card(ICON_COIN, s["money"])}</ul>'
                 f'<p class="src">{esc(SOURCE_WORD["en"])}: {save_src}</p></div>')
    money = f"""<section class="section money" id="rates">
<div class="wrap narrow center">
<h2>{esc(m["h2"])}</h2>
<p class="section-intro">{esc(m["intro"])}</p>
{figures}
<p class="example">{esc(m["example"])}</p>
<p class="muted small-note">{esc(m["note"])}</p>
{srcs}
<p class="calc-cta"><a class="more" href="{calc_href}">{esc(calc_label)} →</a></p>
{save_html}
</div>
</section>"""
    feats = "".join(f'<li class="card"><h3>{esc(t)}</h3><p>{esc(x)}</p></li>' for t, x in u["features"])
    features = f"""<section id="features" class="section alt">
<div class="wrap">
<h2 class="center">{esc(u["features_h2"])}</h2>
<ul class="cards two" role="list">{feats}</ul>
</div>
</section>"""
    r = u["report"]
    tr = "".join(f'<tr><th scope="row">{esc(a)}</th><td>{esc(b)}</td></tr>' for a, b in r["rows"])
    report = f"""<section class="section">
<div class="wrap narrow">
<h2>{esc(r["h2"])}</h2>
<div class="table-wrap"><table class="facts"><thead><tr><th scope="col">{esc(r["head"][0])}</th><th scope="col">{esc(r["head"][1])}</th></tr></thead><tbody>{tr}</tbody></table></div>
<p class="muted">{esc(r["note"])}</p>
</div>
</section>"""
    mid = f"""<section class="section mid-cta">
<div class="wrap narrow center">
<p class="badges">{store_button("en", position="mid", campaign="web_us_mid", store_cc="us")}{play_button("en", position="mid", campaign="web_us_play_mid", play_hl="en_US")}</p>
<p class="hero-note">{esc(ui["platform"])}</p>
</div>
</section>"""
    shots = f"""<section class="section alt" aria-label="Screenshots">
<div class="wrap">{gallery("en")}</div>
</section>"""
    b = u["beacon"]
    bshot = BEACON_HERO_SHOT.get("en", 2)
    blist = "".join(f"<li>{esc(x)}</li>" for x in b["bullets"])
    blink = f'<p><a class="more" href="/guides/which-ibeacon/">{esc(b["link"])} →</a></p>'
    beacon = f"""<section class="section" id="ibeacon">
<div class="wrap split">
<div>
<p class="badge">{esc(v2_label("en"))}</p>
<h2>{esc(b["h2"])}</h2>
<p>{esc(b["text"])}</p>
<ul class="ticks">{blist}</ul>
{blink}
</div>
<div class="split-shot">{shot_img("en", bshot, alts("en")[bshot - 1], sizes="(min-width: 900px) 280px, 62vw")}</div>
</div>
</section>"""
    privacy = f"""<section class="section privacy-band">
<div class="wrap narrow">
<h2>{esc(u["privacy"]["h2"])}</h2>
<p>{esc(u["privacy"]["text"])}</p>
<p><a class="more" href="{P("en", "privacy")}">{esc(ui["privacy"])} →</a></p>
</div>
</section>"""
    pl = "".join(f"<li>{esc(x)}</li>" for x in u["pro"]["bullets"])
    pro = f"""<section class="section">
<div class="wrap narrow">
<h2>{esc(u["pro"]["h2"])}</h2>
<ul class="ticks cols">{pl}</ul>
<p class="muted">{esc(u["pro"]["note"])}</p>
</div>
</section>"""
    guide_items = ""
    for stem in US_GUIDE_STEMS:
        if stem not in GUIDES or not is_live(stem):
            continue
        _l, path, _ = GUIDES[stem]
        meta, _b = read_guide(stem)
        guide_items += f'<li class="card link-card"><a href="{path}"><h3>{re.search(r"<h1>(.*?)</h1>", _b).group(1)}</h3><p>{esc(meta["description"])}</p><span class="more">{esc(ui["read_more"])} <span aria-hidden="true">→</span></span></a></li>'
    guides = f"""<div class="guides-block">
<h2>{esc(u["guides_h2"])}</h2>
<ul class="cards" role="list">{guide_items}</ul>
</div>"""
    faq = build_home_faq("en", authority="the IRS")
    helpsec = f"""<section class="section alt">
<div class="wrap">
<div class="narrow faq-block">
<h2>{esc(u["help_h2"])}</h2>
{faq}
<p>{esc(u["help_text"])} <a class="more" href="{P("en", "help")}">{esc(ui["help"])} →</a></p>
</div>
{guides}
</div>
</section>"""
    cta = f"""<section class="section cta-band">
<div class="wrap narrow center">
<h2>{esc(u["cta_h2"])}</h2>
<p>{esc(u["cta_text"])}</p>
<p class="badges">{store_button("en", position="end", campaign="web_us_end", store_cc="us")}{play_button("en", position="end", campaign="web_us_play_end", play_hl="en_US")}</p>
<p class="hero-note">{esc(ui["platform"])}</p>
</div>
</section>"""
    body = hero + probsec + whosec + money + features + report + mid + shots + beacon + privacy + pro + helpsec + cta
    app_ld = app_jsonld("en")
    app_ld["description"] = u["desc"]
    app_ld["url"] = C.SITE + "/us/"
    app_ld["inLanguage"] = "en-US"
    add("en", "home", "/us/", u["title"], u["desc"], body,
        jsonld=[site_jsonld(), app_ld, home_faq_jsonld("en", authority="the IRS", in_language="en-US")],
        main_class="home", cluster_key="en-US", html_lang="en-US", og_locale="en_US",
        store_cc="us", play_hl="en_US", campaign_lang="us", lang_badge="US")
    base = "/assets/hero/en"
    PAGES[-1]["head"] = (f'<link rel="preload" as="image" href="{base}-360.webp" imagesrcset="{base}-360.webp 360w, {base}-720.webp 720w" '
                         f'imagesizes="(min-width: 900px) 340px, 72vw" fetchpriority="high">\n')

def build_alternatives():
    """Competitor-comparison ('Alternative To') landing pages (en and de)."""
    for a in ALTERNATIVES:
        lang = a["lang"]
        ui = UI[lang]
        cc = a["store_cc"]
        hl = a["play_hl"]
        camp = a["campaign"]
        home_url = P(lang, "home")
        hero = f"""<section class="hero">
<div class="wrap narrow">
<p class="hero-crumb"><a href="{home_url}">Körlogg</a> › {esc(a["competitor"])}</p>
<h1>{esc(a["h1"])}</h1>
<p class="lede">{esc(a["lede"])}</p>
<div class="cta-row"><span class="badges">{store_button(lang, dark_bg=True, position="hero", campaign=f"web_{camp}_hero", store_cc=cc)}{play_button(lang, position="hero", campaign=f"web_{camp}_play_hero", play_hl=hl)}</span>{qr_block(lang)}</div>
<p class="hero-note">{esc(ui["platform"])} · {esc(a["checked"])}</p>
</div>
</section>"""
        rows_html = "".join(
            f'<tr><th scope="row">{esc(feat)}</th><td><strong>{esc(kor)}</strong></td><td>{esc(comp)}</td></tr>'
            for feat, kor, comp in a["rows"]
        )
        table_sec = f"""<section class="section" id="compare">
<div class="wrap narrow">
<h2>{esc(a["table_h2"])}</h2>
<div class="table-wrap"><table class="facts"><thead><tr><th scope="col"></th><th scope="col">Körlogg</th><th scope="col">{esc(a["competitor"])}</th></tr></thead><tbody>{rows_html}</tbody></table></div>
<p class="muted small-note">{esc(a["table_note"])}</p>
</div>
</section>"""
        reason_cards = "".join(
            f'<li class="card"><h3>{esc(t)}</h3><p>{esc(x)}</p></li>'
            for t, x in a["reasons"]
        )
        reasons_sec = f"""<section class="section alt" id="features">
<div class="wrap">
<h2 class="center">{esc(a["reasons_h2"])}</h2>
<ul class="cards three" role="list">{reason_cards}</ul>
</div>
</section>"""
        fit_ps = "".join(f"<p>{p}</p>" for p in a.get("fit_paragraphs", []))
        steps_li = "".join(f"<li>{esc(s)}</li>" for s in a["switch_steps"])
        rel_links = "".join(f'<li><a class="more" href="{href}">{esc(label)} →</a></li>' for label, href in a["links"])
        fit_sec = f"""<section class="section">
<div class="wrap narrow">
{f'<h2>{esc(a["fit_h2"])}</h2>' + fit_ps + chr(10) if a.get("fit_h2") else ""}<h2>{esc(a["switch_h2"])}</h2>
<ol class="switch-steps">{steps_li}</ol>
<ul class="alt-links" role="list">{rel_links}</ul>
</div>
</section>"""
        faq_items = "".join(
            f'<details><summary>{esc(q)}</summary><p>{esc(ans)}</p></details>'
            for q, ans in a["faqs"]
        )
        faq_sec = f"""<section class="section alt" id="faq">
<div class="wrap narrow">
<h2>{esc(a["faq_h2"])}</h2>
<div class="faq">{faq_items}</div>
</div>
</section>"""
        cta_sec = f"""<section class="section cta-band">
<div class="wrap narrow center">
<h2>{esc(a["cta_h2"])}</h2>
<p>{esc(a["cta_text"])}</p>
<p class="badges">{store_button(lang, position="end", campaign=f"web_{camp}_end", store_cc=cc)}{play_button(lang, position="end", campaign=f"web_{camp}_play_end", play_hl=hl)}</p>
<p class="hero-note">{esc(ui["platform"])}</p>
<p class="small muted">{esc(a["trademark"])}</p>
</div>
</section>"""
        body = hero + table_sec + reasons_sec + fit_sec + faq_sec + cta_sec
        faq_ld = {
            "@context": "https://schema.org",
            "@type": "FAQPage",
            "inLanguage": LANGS[lang]["html"],
            "mainEntity": [
                {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": ans}}
                for q, ans in a["faqs"]
            ],
        }
        app_ld = app_jsonld(lang)
        bc_ld = breadcrumb(lang, [("Körlogg", home_url), (a["h1"], a["path"])])
        add(lang, a["cluster"], a["path"], a["title"], a["desc"], body,
            jsonld=[app_ld, bc_ld, faq_ld], main_class="home",
            store_cc=cc, play_hl=hl, campaign_lang=camp)

def build_report_table(lang):
    """What the exported log contains – the facts, not a promise (en/sv/de)."""
    T = {
        "en": ("What the exported log contains", ["Field", "In Körlogg"], [
            ("Date, start and end time", "Every trip"), ("Start and end address", "Every trip"),
            ("Distance and odometer at start and end", "Every trip; calculated readings marked ≈"),
            ("Purpose, places, companies and people visited", "Business trips"),
            ("Driver and car (registration number)", "Every trip"),
            ("Changes made afterwards", "Listed in the export"),
            ("Business and private totals", "Per month and year")],
            "Körlogg is built to the details the tax authorities list for a mileage log."),
        "sv": ("Det här innehåller den exporterade körjournalen", ["Uppgift", "I Körlogg"], [
            ("Datum, start- och sluttid", "Varje resa"), ("Start- och slutadress", "Varje resa"),
            ("Sträcka och mätarställning vid start och slut", "Varje resa; beräknade värden märks ≈"),
            ("Ärende, besökta platser, företag och kontaktpersoner", "Tjänsteresor"),
            ("Förare och bil (registreringsnummer)", "Varje resa"),
            ("Ändringar i efterhand", "Redovisas i exporten"),
            ("Summa tjänst och privat", "Per månad och år")],
            "Körlogg är byggd efter de uppgifter Skatteverket rekommenderar."),
        "de": ("Das steht im exportierten Fahrtenbuch", ["Angabe", "In Körlogg"], [
            ("Datum, Beginn und Ende", "Jede Fahrt"), ("Start- und Zieladresse", "Jede Fahrt"),
            ("Strecke und Kilometerstand zu Beginn und Ende", "Jede Fahrt; berechnete Werte mit ≈ markiert"),
            ("Reisezweck, besuchte Orte, Firmen und Personen", "Dienstfahrten"),
            ("Fahrer und Fahrzeug (Kennzeichen)", "Jede Fahrt"),
            ("Nachträgliche Änderungen", "Im Änderungsprotokoll des Exports"),
            ("Summen dienstlich und privat", "Pro Monat und Jahr")],
            "Körlogg ist nach den Vorgaben der Finanzverwaltung gebaut."),
    }
    h2, head, rows, note = T[lang]
    tr = "".join(f"<tr><th scope=\"row\">{esc(a)}</th><td>{esc(b)}</td></tr>" for a, b in rows)
    return f"""<section class="section">
<div class="wrap narrow">
<h2>{esc(h2)}</h2>
<div class="table-wrap"><table class="facts"><thead><tr><th scope="col">{esc(head[0])}</th><th scope="col">{esc(head[1])}</th></tr></thead><tbody>{tr}</tbody></table></div>
<p class="muted">{esc(note)}</p>
</div>
</section>"""

# --------------------------------------------------------------------- help
HELP = json.loads((SRC / "help/help.json").read_text())

def help_text(lang, key, authority=None):
    t = HELP["strings"][HELP_LANG.get(lang, lang)][key]
    t = t.replace("{authority}", authority or LANGS[lang]["authority"])
    if lang == "hu":   # Hungarian needs the article: "a NAV" (nominative only, see docs/HUNGARY_FACTS.md in the app repo)
        t = t.replace("{aAuthority}", "a NAV").replace("{AAuthority}", "A NAV")
    if lang == "de":   # the site speaks to Germany and Austria at once
        t = t.replace("das Kilometergeld des Autos", "die Kilometerpauschale bzw. das Kilometergeld des Autos")
        t = t.replace("Kilometergeld und Abgleich", "Kilometerpauschale bzw. Kilometergeld und Abgleich")
    if lang == "sv":
        t = t.replace("Skatteverket frågar efter", "Skatteverket frågar efter")
    return t

HELP_ANDROID = json.loads((SRC / "help/help_android.json").read_text())["strings"]

def android_answer(lang, key):
    """The Android paragraph for an iPhone-only answer, or "" (help_android.json, then content.ANDROID_HELP)."""
    l = HELP_LANG.get(lang, lang)
    return HELP_ANDROID.get(l, {}).get(key) or ANDROID_HELP.get(l, {}).get(key, "")

def answer_html(lang, key, authority=None):
    a = f'<p>{esc(help_text(lang, key, authority=authority))}</p>'
    android = android_answer(lang, key)
    return a + (f'<p><strong>Android:</strong> {esc(android)}</p>' if android else "")

def answer_text(lang, key, authority=None):
    android = android_answer(lang, key)
    return help_text(lang, key, authority=authority) + (f" Android: {android}" if android else "")

HOME_FAQ_KEYS = ["faqStartHow", "faqOdoHow", "faqStartMissed", "faqProWhat", "faqPrivacyWhere", "faqProCancel"]

def home_faq_jsonld(lang, authority=None, in_language=None):
    """FAQPage for the home page: exactly the questions and answers shown in its FAQ."""
    return {"@context": "https://schema.org", "@type": "FAQPage", "inLanguage": in_language or LANGS[lang]["html"],
            "mainEntity": [{"@type": "Question", "name": help_text(lang, k + "Q", authority=authority),
                            "acceptedAnswer": {"@type": "Answer", "text": answer_text(lang, k + "A", authority=authority)}} for k in HOME_FAQ_KEYS]}

def download_url(lang):
    return f"/download/?l={lang}"

def build_download():
    """/download/?l=<lang>: the address in the QR codes. A phone goes straight on to its own
    store (App Store campaign web_<lang>_qr, Play campaign web_<lang>_play_qr); a computer
    stays and gets both badges."""
    stores = {l: [store_url(l, f"web_{l}_qr"), play_url(l, f"web_{l}_play_qr")] for l in LANGS}
    js = ("(function(){var S=" + json.dumps(stores, separators=(",", ":")).replace("&", "\\u0026") +
          ",l=(location.search.match(/[?&]l=([a-z]{2})/)||[])[1],s=S[l]||S.en,u=navigator.userAgent;"
          "if(/Android/i.test(u))location.replace(s[1]);"
          "else if(/iPhone|iPad|iPod/.test(u)||(/Macintosh/.test(u)&&navigator.maxTouchPoints>1))location.replace(s[0])})()")
    ui = UI["en"]
    body = (f'<div class="wrap narrow page center"><h1>{esc(ui["get_app"])}</h1><p class="lede">{esc(HOME["en"]["h1"])}.</p>'
            f'<p><span class="badges">{store_button("en", position="download")}{play_button("en", position="download")}</span></p></div>')
    PAGES.append(dict(lang="en", cluster=None, path="/download/", title="Get Körlogg for iPhone and Android",
                      desc="Download Körlogg from the App Store or Google Play.", body=body, noindex=True,
                      canonical="/download/", jsonld=[], main_class="", head=f"<script>{js}</script>\n"))

def qr_block(lang):
    """QR code to /download/ (which sends an iPhone to the App Store and an Android phone to
    Google Play), beside the badges; CSS shows it on desktop widths only."""
    return (f'<a class="qr" href="{download_url(lang)}" data-position="qr">'
            f'<img src="/assets/qr/{lang}.svg" width="96" height="96" alt="" loading="lazy">'
            f'<span>{esc(UI[lang]["qr_note"])}</span></a>')

REVIEW_TEXT = {   # heading, "App Store <country>", months
    "en": ("What users say", "App Store {c}", "January February March April May June July August September October November December"),
    "sv": ("Det säger användarna", "App Store {c}", "januari februari mars april maj juni juli augusti september oktober november december"),
    "de": ("Das sagen Nutzer", "App Store {c}", "Januar Februar März April Mai Juni Juli August September Oktober November Dezember"),
    "da": ("Det siger brugerne", "App Store {c}", "januar februar marts april maj juni juli august september oktober november december"),
    "no": ("Dette sier brukerne", "App Store {c}", "januar februar mars april mai juni juli august september oktober november desember"),
    "nl": ("Wat gebruikers zeggen", "App Store {c}", "januari februari maart april mei juni juli augustus september oktober november december"),
    "fi": ("Käyttäjät kertovat", "App Store, {c}", "tammikuu helmikuu maaliskuu huhtikuu toukokuu kesäkuu heinäkuu elokuu syyskuu lokakuu marraskuu joulukuu"),
    "pl": ("Co mówią użytkownicy", "App Store {c}", "styczeń luty marzec kwiecień maj czerwiec lipiec sierpień wrzesień październik listopad grudzień"),
    "hu": ("Ezt mondják a felhasználók", "App Store, {c}", "január február március április május június július augusztus szeptember október november december"),
}
REVIEW_COUNTRY = {   # App Store country names per site language
    "at": {"en": "Austria", "sv": "Österrike", "de": "Österreich", "da": "Østrig", "no": "Østerrike",
           "nl": "Oostenrijk", "fi": "Itävalta", "pl": "Austria", "hu": "Ausztria"},
}

def reviews_block(lang):
    """Real App Store reviews (config.REVIEWS), quoted verbatim in their own language,
    with a localised source line. Empty when there are none."""
    if not C.REVIEWS: return ""
    h2, store, months = REVIEW_TEXT[lang]
    items = ""
    for r in C.REVIEWS:
        y, m, _d = r["date"].split("-")
        when = f'{months.split()[int(m) - 1]} {y}'
        stars = "★" * r["rating"] + "☆" * (5 - r["rating"])
        src = f'{stars} – {esc(r["author"])}, {esc(store.format(c=REVIEW_COUNTRY[r["country"]][lang]))}, <time datetime="{r["date"]}">{esc(when)}</time>'
        items += (f'<li><figure class="review"><blockquote lang="{r["lang"]}"><p class="review-title">{esc(r["title"])}</p>'
                  f'<p>{esc(r["text"])}</p></blockquote><figcaption><span class="stars" aria-label="{r["rating"]}/5">{stars}</span>'
                  f'{src[len(stars):]}</figcaption></figure></li>')
    return f"""<section class="section reviews">
<div class="wrap narrow">
<h2 class="center">{esc(h2)}</h2>
<ul class="review-list" role="list">{items}</ul>
</div>
</section>"""

def build_home_faq(lang, authority=None):
    keys = HOME_FAQ_KEYS
    return '<div class="faq">' + "".join(
        f'<details><summary>{esc(help_text(lang, k + "Q", authority=authority))}</summary>{answer_html(lang, k + "A", authority=authority)}</details>'
        for k in keys) + "</div>"

def build_help(lang):
    ui = UI[lang]
    sections, qa = "", []
    for tp in HELP["topics"]:
        badge = f'<p class="badge">{esc(v2_label(lang))}</p>' if tp["key"] == "faqBeacon" else ""
        items = ""
        for q in tp["questions"]:
            Q, A = help_text(lang, q + "Q"), answer_text(lang, q + "A")
            anchor = re.sub(r"(?<!^)(?=[A-Z])", "-", q[3:]).lower()
            items += f'<details id="{anchor}"><summary>{esc(Q)}</summary>{answer_html(lang, q + "A")}</details>'
            qa.append({"@type": "Question", "name": Q, "acceptedAnswer": {"@type": "Answer", "text": A}})
        sections += f'<section class="help-topic">{badge}<h2>{esc(help_text(lang, tp["key"] + "Title"))}</h2><div class="faq">{items}</div></section>'
    contact = (f'<section class="card contact"><h2>{esc(help_text(lang, "faqContactTitle"))}</h2>'
               f'<p><a class="btn" href="{P(lang, "support")}">{esc(help_text(lang, "faqContactButton"))}</a></p></section>')
    body = f"""<div class="wrap narrow page">
<h1>{esc(help_text(lang, "faqRow"))}</h1>
<p class="lede">{esc(ui["help_intro"])}</p>{redeem_pointer(lang)}
{sections}
{contact}
</div>"""
    jl = [{"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": qa}]
    add(lang, "help", P(lang, "help"), ui["help_title"], ui["help_desc"], body, jsonld=jl)

# ------------------------------------------------------------------ redeem
def redeem_path(lang):
    return P(lang, REDEEM[lang]["slug"])

def redeem_pointer(lang):
    """One line on the help and support pages that leads to the redeem page."""
    if lang not in REDEEM_LANGS: return ""
    r = REDEEM[lang]
    return f'<p class="help-pointer">{esc(r["pointer"])} <a href="{redeem_path(lang)}">{esc(r["h1"])}</a>.</p>'

def build_redeem(lang):
    """How to redeem an offer code (iPhone and Android). Not in the main nav;
    linked from the help and support pages. No Apple redemption URLs here."""
    r, ui = REDEEM[lang], UI[lang]
    steps = lambda items, first="": "<ol>" + "".join(
        f"<li>{t}{first if i == 0 else ''}</li>" for i, t in enumerate(items)) + "</ol>"
    badge = f'<p>{store_button(lang, " small", position="code")}</p>'
    email = f'<a href="mailto:{C.SUPPORT_EMAIL}?subject=K%C3%B6rlogg%20code">{C.SUPPORT_EMAIL}</a>'
    support = f'<a href="{P(lang, "support")}">{esc(ui["support"])}</a>'
    inner = (f'<h1>{esc(r["h1"])}</h1>\n<p class="lede">{esc(r["lede"])}</p>\n'
             f'<h2>iPhone</h2>\n{steps(r["ios"], badge)}\n'
             f'<h2>Android</h2>\n{steps(r["android"])}\n'
             f'<h2>{esc(r["after_h"])}</h2>\n' + "".join(f"<p>{t}</p>" for t in r["after"]) + "\n"
             f'<p class="note">{r["contact"].format(email=email, support=support)}</p>')
    jl = [breadcrumb(lang, [("Körlogg", P(lang, "home")), (r["h1"], redeem_path(lang))])]
    add(lang, "code", redeem_path(lang), r["title"], r["desc"],
        f'<div class="wrap narrow page"><article class="card legal">{inner}</article></div>', jsonld=jl)

# ------------------------------------------------------------------ support
def contact_block(lang):
    ui = UI[lang]
    s = f'<p>{esc(ui["support_email_intro"])} <a href="mailto:{C.SUPPORT_EMAIL}?subject=K%C3%B6rlogg%20support">{C.SUPPORT_EMAIL}</a>. {esc(ui["support_email_note"])}</p>'
    if not C.SUPPORT_EMAIL_LIVE:
        s += f'<p>{esc(ui["support_email_fallback"])} <a href="mailto:{C.FALLBACK_EMAIL}?subject=K%C3%B6rlogg%20support">{C.FALLBACK_EMAIL}</a>.</p>'
    return s

def build_support(lang):
    ui = UI[lang]
    src = SRC / "legal" / lang / "support.html"
    if src.exists():
        inner = placeholders(src.read_text(), lang).replace("{{contact}}", contact_block(lang))
        inner = inner.replace("</h1>", f'</h1>\n<p class="help-pointer">{esc(ui["support_help"])} <a href="{P(lang, "help")}">{esc(ui["help"])}</a>.</p>{redeem_pointer(lang)}', 1)
    else:
        inner = (f'<h1>{esc(ui["support_title"].split(" – ")[0])}</h1>{contact_block(lang)}'
                 f'<p>{esc(ui["support_help"])} <a href="{P(lang, "help")}">{esc(ui["help"])}</a>.</p>{redeem_pointer(lang)}'
                 f'<ul><li><a href="{P(lang if lang in LEGAL_LANGS else "en", "privacy")}">{esc(ui["privacy"])}</a></li>'
                 f'<li><a href="{P(lang if lang in LEGAL_LANGS else "en", "terms")}">{esc(ui["terms"])}</a></li>'
                 f'<li><a href="{P("en", "delete-data")}">{esc(ui["delete"])}</a></li></ul>')
    inner, qa = support_faq(inner)
    jl = [{"@context": "https://schema.org", "@type": "FAQPage", "inLanguage": LANGS[lang]["html"], "mainEntity": qa}] if qa else None
    add(lang, "support", P(lang, "support"), ui["support_title"], ui["support_desc"],
        f'<div class="wrap narrow page"><article class="card legal">{inner}</article></div>', jsonld=jl)

def support_faq(inner):
    """The support page's FAQ (<h3> question + <p> answer pairs after the first <h2>) as tap-to-open
    <details>, the same pattern as the help page. Answers stay in the HTML, so search engines and
    AI assistants still read them; returns the FAQPage entries for JSON-LD too."""
    m = re.search(r"(?s)(<h2>[^<]*</h2>)\s*((?:<h3>.*?</h3>\s*<p>.*?</p>\s*)+)", inner)
    if not m:
        return inner, []
    pairs = re.findall(r"(?s)<h3>(.*?)</h3>\s*<p>(.*?)</p>", m.group(2))
    items = "".join(f"<details><summary>{q}</summary><p>{a}</p></details>" for q, a in pairs)
    qa = [{"@type": "Question", "name": html.unescape(re.sub(r"<[^>]+>", "", q)),
           "acceptedAnswer": {"@type": "Answer", "text": html.unescape(re.sub(r"<[^>]+>", "", a))}} for q, a in pairs]
    return inner[:m.start(2)] + f'<div class="faq">{items}</div>\n' + inner[m.end(2):], qa

# -------------------------------------------------------------------- legal
def build_legal(lang, page):
    ui = UI[lang]
    key = {"privacy": "privacy", "terms": "terms", "delete-data": "delete"}[page]
    title_key = {"privacy": "privacy_title", "terms": "terms_title", "delete-data": "delete_title"}[page]
    desc_key = {"privacy": "privacy_desc", "terms": "terms_desc", "delete-data": "delete_desc"}[page]
    note = ""
    src = SRC / "legal" / lang / f"{page}.html"
    if src.exists():
        inner, noindex, canonical, src_lang = src.read_text(), False, None, lang
        if ui.get("translation_note"):
            note = f'<p class="note">{esc(ui["translation_note"])} <a href="{P("en", page)}" hreflang="en" lang="en">English</a></p>'
    else:   # da/no/pl: localized header, English text below, canonical to the English page
        inner, noindex, canonical, src_lang = (SRC / "legal/en" / f"{page}.html").read_text(), True, P("en", page), "en"
        others = " · ".join(f'<a href="{P(l, page)}" hreflang="{LANGS[l]["hreflang"]}">{LANGS[l]["name"]}</a>' for l in ("en", "nl", "fi"))
        note = f'<p class="note">{esc(ui["en_only"])} {others}</p>'
    inner = placeholders(inner, src_lang if src_lang != lang else lang)
    site_note = ""
    if page == "privacy":
        site_note = f'<aside class="site-note"><h2>{esc(ui["site_note_h"])}</h2><p>{ui["site_note"]}</p></aside>'
    body_lang = f' lang="en"' if src_lang != lang else ""
    title = ui[title_key] or UI["en"][title_key]
    desc = ui[desc_key] or UI["en"][desc_key]
    add(lang, page, P(lang, page), title, desc,
        f'<div class="wrap narrow page">{note}<article class="card legal"{body_lang}>{inner}</article>{site_note}</div>',
        noindex=noindex, canonical=canonical)

# ------------------------------------------------------------------- guides
def build_guides():
    for stem, (lang, path, cluster) in GUIDES.items():
        if not is_live(stem): continue
        meta, body = read_guide(stem)
        # A held rate page still carries ⟦…⟧ placeholders; it must never reach the live site.
        # `--as-of` previews only warn, so the held page can be looked at before its day.
        if "⟦" in body or "⟦" in meta.get("title", "") or "⟦" in meta.get("description", ""):
            if "--as-of" in sys.argv:
                print(f"warning: {stem} still has ⟦…⟧ placeholders (preview only)")
            else:
                raise SystemExit(f"{stem}: ⟦…⟧ placeholders in a live guide – fill them in or move its publish date")
        body = placeholders(body, lang)
        # a guide may name its own App Store campaign (guide_<slug>); {{store}} in the text links with it
        campaign = meta.get("campaign")
        store_page = guide_store_page(stem)
        body = body.replace("{{store}}", esc(store_url(lang, campaign, store_page)))
        # a guide that writes its country's store link out in full gets the page too
        if store_page and C.PRODUCT_PAGES_APPROVED:
            own = f"https://apps.apple.com/{store_page}/app/id{C.APP_ID}?"
            body = body.replace(own + "pt=", f"{own}ppid={C.PRODUCT_PAGES[store_page]}&amp;pt=")
        # {{play}} … {{/play}}: the Google Play link, shown only once the Android app is live
        body = body.replace("{{playurl}}", esc(play_url(lang, campaign)))
        body = re.sub(r"(?s)\{\{play\}\}(.*?)\{\{/play\}\}", r"\1" if C.PLAY_RELEASED else "", body)
        badge = f'<p class="badge">{esc(v2_label(lang))}</p>' if meta.get("v2") == "true" else ""
        h1 = re.search(r"<h1>(.*?)</h1>", body).group(1)
        crumbs = f'<nav class="crumbs" aria-label="Breadcrumb"><a href="{P(lang, "home")}">Körlogg</a> › <a href="{GUIDE_INDEX[lang]}">{esc(UI[lang]["guides"])}</a></nav>'
        cta = (f'<aside class="card guide-cta"><img src="/assets/logo-96.webp" width="56" height="56" alt="" loading="lazy">'
               f'<div><p><strong>Körlogg</strong> – {esc(HOME[lang]["h1"])}.</p><span class="badges">{store_button(lang, " small", position="middle", campaign=campaign, store_page=store_page)}'
               f'{play_button(lang, " small", position="middle", campaign=campaign)}</span></div>{qr_block(lang)}</aside>')
        if meta.get("sister") == "erechnung":
            cta += erechnung_card()
        in_lang = meta.get("html_lang") or LANGS[lang]["html"]
        article = {"@context": "https://schema.org", "@type": "Article", "headline": re.sub("<[^>]+>", "", h1),
                   "description": meta["description"], "inLanguage": in_lang, "dateModified": meta.get("modified", "2026-10-10"),
                   "author": {"@type": "Person", "name": "Amir Alagic"}, "mainEntityOfPage": C.SITE + path,
                   "image": f"{C.SITE}/assets/og/{lang}.png"}
        jl = [article, breadcrumb(lang, [("Körlogg", P(lang, "home")), (UI[lang]["guides"], GUIDE_INDEX[lang]), (re.sub("<[^>]+>", "", h1), path)])]
        if meta.get("webapp_currency"):
            jl.append({
                "@context": "https://schema.org",
                "@type": "WebApplication",
                "name": re.sub("<[^>]+>", "", h1),
                "description": meta["description"],
                "url": C.SITE + path,
                "inLanguage": in_lang,
                "applicationCategory": "FinanceApplication",
                "operatingSystem": "Any",
                "browserRequirements": "Requires JavaScript",
                "offers": {"@type": "Offer", "price": "0", "priceCurrency": meta["webapp_currency"]},
                "author": {"@type": "Person", "name": "Amir Alagic"},
            })
        faq = re.search(r'(?s)<section class="guide-faq">(.*?)</section>', body)
        if faq:   # questions as <h3>, each answered by the <p> after it
            plain = lambda s: html.unescape(re.sub("<[^>]+>", "", s)).strip()
            qa = [{"@type": "Question", "name": plain(q), "acceptedAnswer": {"@type": "Answer", "text": plain(a)}}
                  for q, a in re.findall(r"(?s)<h3>(.*?)</h3>\s*<p>(.*?)</p>", faq.group(1))]
            jl.append({"@context": "https://schema.org", "@type": "FAQPage", "inLanguage": in_lang, "mainEntity": qa})
            # shown as tap-to-open questions, like the support and help pages (answers stay in the HTML)
            items = re.sub(r"(?s)<h3>(.*?)</h3>\s*<p>(.*?)</p>", r"<details><summary>\1</summary><p>\2</p></details>", faq.group(1))
            body = body[:faq.start(1)] + re.sub(r"(?s)(<h2>.*?</h2>)", r'\1<div class="faq">', items, count=1) + "</div>" + body[faq.end(1):]
        add(lang, cluster, path, meta["title"], meta["description"],
            f'<div class="wrap narrow page">{crumbs}{badge}<article class="guide">{body}</article>{cta}</div>',
            jsonld=jl, store_page=store_page, html_lang=meta.get("html_lang"))
    for lang, path in GUIDE_INDEX.items():
        ui = UI[lang]
        items = ""
        for stem, (l, p, _) in GUIDES.items():
            if l != lang or not is_live(stem): continue
            meta, _b = read_guide(stem)
            h1 = re.search(r"<h1>(.*?)</h1>", _b).group(1)
            items += f'<li class="card link-card"><a href="{p}"><h2>{h1}</h2><p>{esc(meta["description"])}</p><span class="more">{esc(ui["read_more"])} <span aria-hidden="true">→</span></span></a></li>'
        others = " · ".join(f'<a href="{p}" hreflang="{LANGS[l]["hreflang"]}">{LANGS[l]["name"]}</a>' for l, p in GUIDE_INDEX.items() if l != lang)
        body = (f'<div class="wrap narrow page"><h1>{esc(ui["guides_h1"])}</h1><p class="lede">{esc(ui["guides_intro"])}</p>'
                f'<ul class="cards one" role="list">{items}</ul><p class="muted">{esc(ui["other_lang_guides"])}: {others}</p></div>')
        add(lang, "guides", path, ui["guides_title"], ui["guides_desc"], body)

# ---------------------------------------------------------------------- 404
def build_404():
    blocks = "".join(f'<section lang="{LANGS[l]["html"]}"><h2>{esc(UI[l]["nf_h1"])}</h2><p>{esc(UI[l]["nf_text"])} <a href="{P(l, "home")}">{esc(UI[l]["nf_home"])}</a></p></section>'
                     for l in ("en", "sv", "de"))
    body = (f'<div class="wrap narrow page center"><h1>404</h1>{blocks}'
            f'<p class="muted">{" · ".join(f"<a href=\"{P(l, "home")}\">{v["name"]}</a>" for l, v in LANGS.items())}</p></div>')
    PAGES.append(dict(lang="en", cluster=None, path="/404.html", title=UI["en"]["nf_title"], desc=UI["en"]["nf_text"],
                      body=body, noindex=True, canonical="/", jsonld=[], main_class=""))

# --------------------------------------------------------------------- main
def clean():
    for d in GENERATED:
        p = ROOT / d
        if p.is_dir(): shutil.rmtree(p)
    for f in ("index.html", "404.html", "sitemap.xml", "robots.txt"):
        (ROOT / f).unlink(missing_ok=True)

def write(path, text):
    out = ROOT / (path.lstrip("/") + ("index.html" if path.endswith("/") else ""))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text)

def main():
    global CSS_VERSION, STATS_VERSION, BANNER_VERSION
    import hashlib
    CSS_VERSION = hashlib.sha1((ROOT / "assets/site.css").read_bytes()).hexdigest()[:8]
    STATS_VERSION = hashlib.sha1((ROOT / "assets/stats.js").read_bytes()).hexdigest()[:8]
    BANNER_VERSION = hashlib.sha1((ROOT / "assets/locale-banner.js").read_bytes()).hexdigest()[:8]
    clean()
    for lang in LANGS:
        build_home(lang); build_help(lang); build_support(lang)
        build_legal(lang, "privacy"); build_legal(lang, "terms")
        if lang in DELETE_LANGS: build_legal(lang, "delete-data")
        if lang in REDEEM_LANGS: build_redeem(lang)
    build_us_home()
    build_alternatives()
    for lang in LEGAL_ONLY:
        build_legal(lang, "privacy"); build_legal(lang, "terms")
    build_guides(); build_404(); build_download()
    for pg in PAGES:
        write(pg["path"], layout(pg))
    # sitemap with hreflang alternates
    urls = ""
    for pg in PAGES:
        if pg["noindex"]: continue
        alt = ""
        if pg["cluster"]:
            for l, p in CLUSTERS[pg["cluster"]].items():
                alt += f'<xhtml:link rel="alternate" hreflang="{hreflang_for(l)}" href="{C.SITE}{p}"/>'
                if l == "de": alt += f'<xhtml:link rel="alternate" hreflang="de-AT" href="{C.SITE}{p}"/>'
            if "en" in CLUSTERS[pg["cluster"]]:
                alt += f'<xhtml:link rel="alternate" hreflang="x-default" href="{C.SITE}{CLUSTERS[pg["cluster"]]["en"]}"/>'
        urls += f"<url><loc>{C.SITE}{pg['path']}</loc><lastmod>{TODAY}</lastmod>{alt}</url>\n"
    (ROOT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
                                      'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + urls + "</urlset>\n")
    # AI assistants (ChatGPT, Claude, Gemini, Perplexity, Apple, Grok's fetcher) are welcome: the
    # catch-all already allows them; naming them makes the choice explicit for their crawlers.
    ai_bots = ["GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Claude-SearchBot", "Claude-User",
               "Google-Extended", "PerplexityBot", "Perplexity-User", "Applebot-Extended", "xAI-Bot"]
    private = "Disallow: /src/\nDisallow: /tools/\nDisallow: /docs/\n"
    (ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n{private}\n"
                                     + "".join(f"User-agent: {b}\n" for b in ai_bots) + f"Allow: /\n{private}\n"
                                     f"Sitemap: {C.SITE}/sitemap.xml\n")
    write_llms_txt()
    print(f"{len(PAGES)} pages; 2.0 released: {C.KORLOGG_2_0_RELEASED}")

def write_llms_txt():
    """/llms.txt: a plain-text map of the site for AI assistants (llmstxt.org). Facts only, no claims
    the app cannot back; the page list is generated from PAGES, so new guides appear by themselves."""
    platforms = "iPhone and iPad (App Store) and Android (Google Play)" if C.PLAY_RELEASED else "iPhone and iPad (App Store)"
    out = [
        "# Körlogg",
        "",
        "> Körlogg is an automatic mileage log app (driving log; Swedish körjournal, German Fahrtenbuch, "
        "Dutch rittenregistratie, Danish kørebog, Norwegian kjørebok, Finnish ajopäiväkirja, Polish "
        "ewidencja przebiegu pojazdu, Hungarian útnyilvántartás). It records car trips by itself; the driver swipes each trip "
        "business or private and exports a log with date, start and end address, distance, purpose and "
        "odometer readings as PDF or Excel.",
        "",
        "How it works:",
        "- Automatic: the app notices from the phone's motion sensor and location when a drive starts, measures the "
        "trip with GPS in the background and ends it when the car has stood still for a few minutes. The driver "
        "does not start or stop anything.",
        "- Each trip is marked business or private with one swipe (commute as well where the country's rules use it); "
        "purpose, companies visited and people met can be added.",
        "- The app calculates the mileage allowance or reimbursement with the country's rates and builds the yearly "
        "and monthly report for tax and employer; export as PDF, Excel or CSV.",
        "- Odometer readings are filled in for every trip from one reading; changes made to a trip afterwards are listed in the export.",
        "- Optional Bluetooth beacon (iBeacon) in the car: logging starts when the phone is in that car, and trips are assigned to the right car.",
        "- The driver reviews the log and can correct or add trips; phone settings such as location access \"Always\" are needed for background logging.",
        "",
        "Key facts:",
        f"- Platforms: {platforms}.",
        f"- Country rules and mileage rates built in for {COUNTRY_LIST['en']}.",
        "- App languages: Swedish, English, Danish, Norwegian, German, Dutch, Finnish, Polish and Hungarian (iPhone; the Android app has no Hungarian yet).",
        "- Privacy: no account and no Körlogg server. Trips stay on the phone, or in the user's own iCloud "
        "if they turn on sync. No ads.",
        "- Free download with unlimited automatic logging. Körlogg Pro (subscription or one-time purchase) "
        "adds PDF and Excel export, several cars and drivers, the mileage allowance and odometer check, "
        "preset routes, iCloud sync and Bluetooth beacon logging.",
        "- The log contains the details the tax authorities list for "
        "a mileage log in each country.",
        "- Made in Sweden by Amir Alagic.",
        f"- App Store: {store_url('en')}",
        *([f"- Google Play: https://play.google.com/store/apps/details?id={C.PLAY_PACKAGE}"] if C.PLAY_RELEASED else []),
        "",
    ]
    names = {"home": "Home", "help": "Help and FAQ", "support": "Support"}
    for lang in LANGS:
        pages = [p for p in PAGES if p["lang"] == lang and not p["noindex"] and p["path"] != "/404.html"
                 and p["cluster"] not in ("privacy", "terms", "delete-data", "code")]
        if not pages:
            continue
        out.append(f"## {LANGS[lang]['name']}")
        out.append("")
        for p in sorted(pages, key=lambda p: (p["cluster"] not in names, p["path"])):
            out.append(f"- [{p['title']}]({C.SITE}{p['path']}): {p['desc']}")
        out.append("")
    (ROOT / "llms.txt").write_text("\n".join(out))

CSS_VERSION = "0"
STATS_VERSION = "0"
BANNER_VERSION = "0"
if __name__ == "__main__":
    main()
