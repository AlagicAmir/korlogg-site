/* korlogg.com – country/language suggestion.
   Every page keeps its own URL and the same content for everyone (search engines and AI
   crawlers see exactly what a visitor sees). Visitors whose browser language or time zone
   points to another edition get one dismissible line that links to the same page there.
   No cookies; the visitor's choice is kept in localStorage. The one automatic switch
   (front page only, first visit, non-English browsers) is inline in the front page's head. */
(function () {
  "use strict";
  var CHOICE = "korlogg_edition";     // edition the visitor picked (menu, banner link)
  var DISMISS = "korlogg_banner_off"; // visitor closed the banner

  function get(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function set(k, v) { try { localStorage.setItem(k, v); } catch (e) {} }

  // hreflang value -> edition key
  function editionOf(hl) {
    hl = String(hl || "").toLowerCase();
    if (hl === "en-us") return "us";
    if (hl === "x-default") return null;
    var p = hl.split("-")[0];
    if (p === "en") return "gb";
    if (p === "nn" || p === "no") return "nb";
    return p;
  }

  // Remember the edition whenever the visitor picks one in a language menu or the banner.
  document.addEventListener("click", function (e) {
    var a = e.target && e.target.closest && e.target.closest("a[data-edition], .lang a[hreflang], .foot-langs a[hreflang]");
    if (!a) return;
    var ed = a.getAttribute("data-edition") || editionOf(a.getAttribute("hreflang"));
    if (ed) set(CHOICE, ed);
  });

  var path = location.pathname || "/";
  if (path === "/download/" || path === "/404.html") return;

  var E = {
    sv: { home: "/se/", hl: "sv-SE", text: "Körlogg finns på svenska.", cta: "Till svenska sidan", close: "Stäng" },
    de: { home: "/de/", hl: "de", text: "Körlogg gibt es auch auf Deutsch.", cta: "Zur deutschen Seite", close: "Schließen" },
    nb: { home: "/no/", hl: "nb", text: "Körlogg finnes på norsk.", cta: "Til norsk side", close: "Lukk" },
    da: { home: "/da/", hl: "da", text: "Körlogg findes på dansk.", cta: "Til dansk side", close: "Luk" },
    nl: { home: "/nl/", hl: "nl", text: "Körlogg is er ook in het Nederlands.", cta: "Naar de Nederlandse pagina", close: "Sluiten" },
    fi: { home: "/fi/", hl: "fi", text: "Körlogg on saatavilla suomeksi.", cta: "Suomenkieliselle sivulle", close: "Sulje" },
    pl: { home: "/pl/", hl: "pl", text: "Körlogg jest dostępny po polsku.", cta: "Przejdź do polskiej strony", close: "Zamknij" },
    hu: { home: "/hu/", hl: "hu", text: "A Körlogg magyarul is elérhető.", cta: "Tovább a magyar oldalra", close: "Bezárás" },
    us: { home: "/us/", hl: "en-US", text: "In the United States?", cta: "See the US version with IRS rates", close: "Dismiss" },
    gb: { home: "/", hl: "en", text: "In the UK?", cta: "See the UK version with HMRC rules", close: "Dismiss" }
  };

  // Which edition is this page?
  var current = path === "/us/" ? "us" : editionOf(document.documentElement.lang);
  if (current === "en") current = "gb";

  // Which edition suits the visitor? Browser language first; for English, the time zone.
  var langs = (navigator.languages && navigator.languages.length ? navigator.languages : [navigator.language || ""]);
  var primary = String(langs[0] || "").toLowerCase();
  var tz = "";
  try { tz = Intl.DateTimeFormat().resolvedOptions().timeZone || ""; } catch (e) {}
  var p0 = primary.split("-")[0];
  var wanted = (p0 === "nn" || p0 === "no") ? "nb" : p0;
  if (!E[wanted] || wanted === "gb" || p0 === "en") {
    // English (or another language) browser: the time zone tells the country.
    var TZ = { "Europe/Stockholm": "sv", "Europe/Berlin": "de", "Europe/Vienna": "de", "Europe/Zurich": "de",
               "Europe/Oslo": "nb", "Europe/Copenhagen": "da", "Europe/Amsterdam": "nl", "Europe/Helsinki": "fi",
               "Europe/Warsaw": "pl", "Europe/Budapest": "hu", "Europe/London": "gb" };
    if (/^(America\/(New_York|Detroit|Chicago|Denver|Boise|Phoenix|Los_Angeles|Anchorage|Juneau|Sitka|Metlakatla|Yakutat|Nome|Adak|Menominee|Indiana\/.+|Kentucky\/.+|North_Dakota\/.+)|Pacific\/Honolulu|US\/.+)$/.test(tz)) wanted = "us";
    else wanted = TZ[tz] || null;   // elsewhere: the page they are on is fine
  }

  var chosen = get(CHOICE);
  if (chosen) wanted = chosen;                        // the visitor's own pick always wins
  if (!wanted || !E[wanted] || wanted === current) return;
  if (!chosen && get(DISMISS) === "1") return;
  // /us/ only has an English sibling; on other English pages "gb" is already current.
  var s = E[wanted];

  // Same page in that edition if it exists, otherwise that edition's front page.
  var href = s.home;
  var alt = document.querySelector('link[rel="alternate"][hreflang="' + s.hl + '"]');
  if (alt) { try { href = new URL(alt.href).pathname; } catch (e) {} }
  if (href === path) return;

  function render() {
    if (document.querySelector(".locale-banner")) return;
    var bar = document.createElement("div");
    bar.className = "locale-banner";
    bar.setAttribute("role", "region");
    bar.setAttribute("aria-label", s.text);
    bar.setAttribute("lang", s.hl);
    var wrap = document.createElement("div");
    wrap.className = "wrap locale-banner-inner";
    var msg = document.createElement("p");
    msg.className = "locale-banner-msg";
    msg.appendChild(document.createTextNode(s.text + " "));
    var link = document.createElement("a");
    link.href = href;
    link.setAttribute("data-edition", wanted);
    link.textContent = s.cta + " →";
    msg.appendChild(link);
    var btn = document.createElement("button");
    btn.type = "button";
    btn.className = "locale-banner-close";
    btn.setAttribute("aria-label", s.close);
    btn.textContent = "×";
    btn.addEventListener("click", function () {
      set(DISMISS, "1");
      if (chosen !== current) set(CHOICE, current);   // staying here is a choice too
      if (bar.parentNode) bar.parentNode.removeChild(bar);
    });
    wrap.appendChild(msg);
    wrap.appendChild(btn);
    bar.appendChild(wrap);
    var header = document.querySelector(".site-header");
    if (header && header.parentNode) header.parentNode.insertBefore(bar, header);
    else if (document.body) document.body.insertBefore(bar, document.body.firstChild);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", render);
  else render();
})();
