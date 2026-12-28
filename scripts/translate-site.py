#!/usr/bin/env python3
"""
Übersetzt die Quell-HTML-Seiten (auf Deutsch) via DeepL API in alle
Zielsprachen und schreibt die Ergebnisse in Unterordner /<lang>/.

Caching: Pro Quelldatei wird ein SHA-256-Hash gespeichert. Ändert sich
der Hash nicht, wird die Datei übersprungen (keine API-Calls, keine
Kosten, alte Übersetzungen bleiben stehen).

Translates source HTML pages (German) via DeepL API into all target
languages and writes output to /<lang>/ subfolders. File-hash cache
skips unchanged files to save API calls.

Läuft von .github/workflows/translate-site.yml
Requires env var DEEPL_API_KEY (Pro subscription).
"""

import hashlib
from html import escape as html_escape, unescape as html_unescape
import json
import os
import pathlib
import re
import sys
import time
import urllib.parse
import urllib.request

# ---------- Konfiguration / Configuration ----------

# DeepL Pro verwendet api.deepl.com; Free verwendet api-free.deepl.com
DEEPL_API_URL = "https://api.deepl.com/v2/translate"
DEEPL_USAGE_URL = "https://api.deepl.com/v2/usage"

SOURCE_LANG = "DE"
SOURCE_FILES = [
    "index.html",
    "hilfe.html",
    "datenschutz.html",
    "eula.html",
    "impressum.html",
    "was-ist-neu.html",
    "newsletter.html",
    "methode.html",
    "aussprache.html",
]

# Alle 33 DeepL-Zielsprachen
# (DeepL-Code, HTML-lang-Attribut, Slug für URL, Anzeigename, Flagge)
LANGUAGES = [
    ("EN-US",  "en",    "en",    "English",       "🇺🇸"),
    ("EN-GB",  "en-GB", "en-gb", "English (UK)",  "🇬🇧"),
    ("FR",     "fr",    "fr",    "Français",      "🇫🇷"),
    ("IT",     "it",    "it",    "Italiano",      "🇮🇹"),
    ("ES",     "es",    "es",    "Español",       "🇪🇸"),
    ("PT-BR",  "pt-BR", "pt-br", "Português (BR)", "🇧🇷"),
    ("PT-PT",  "pt-PT", "pt-pt", "Português (PT)", "🇵🇹"),
    ("NL",     "nl",    "nl",    "Nederlands",    "🇳🇱"),
    ("SV",     "sv",    "sv",    "Svenska",       "🇸🇪"),
    ("DA",     "da",    "da",    "Dansk",         "🇩🇰"),
    ("NB",     "nb",    "nb",    "Norsk",         "🇳🇴"),
    ("FI",     "fi",    "fi",    "Suomi",         "🇫🇮"),
    ("PL",     "pl",    "pl",    "Polski",        "🇵🇱"),
    ("CS",     "cs",    "cs",    "Čeština",       "🇨🇿"),
    ("SK",     "sk",    "sk",    "Slovenčina",    "🇸🇰"),
    ("HU",     "hu",    "hu",    "Magyar",        "🇭🇺"),
    ("SL",     "sl",    "sl",    "Slovenščina",   "🇸🇮"),
    ("RO",     "ro",    "ro",    "Română",        "🇷🇴"),
    ("BG",     "bg",    "bg",    "Български",     "🇧🇬"),
    ("EL",     "el",    "el",    "Ελληνικά",      "🇬🇷"),
    ("ET",     "et",    "et",    "Eesti",         "🇪🇪"),
    ("LV",     "lv",    "lv",    "Latviešu",      "🇱🇻"),
    ("LT",     "lt",    "lt",    "Lietuvių",      "🇱🇹"),
    ("UK",     "uk",    "uk",    "Українська",    "🇺🇦"),
    ("JA",     "ja",    "ja",    "日本語",         "🇯🇵"),
    ("KO",     "ko",    "ko",    "한국어",         "🇰🇷"),
    ("ZH",     "zh",    "zh",    "简体中文",       "🇨🇳"),
    ("ZH-HANT","zh-Hant","zh-hant","繁體中文",     "🇹🇼"),
    ("VI",     "vi",    "vi",    "Tiếng Việt",    "🇻🇳"),
    ("ID",     "id",    "id",    "Bahasa",        "🇮🇩"),
    ("TH",     "th",    "th",    "ไทย",           "🇹🇭"),
    ("TR",     "tr",    "tr",    "Türkçe",        "🇹🇷"),
    ("AR",     "ar",    "ar",    "العربية",       "🇸🇦"),
]

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
CACHE_FILE = REPO_ROOT / "scripts" / ".translation-cache.json"

# Ratgeber-Seiten werden per Dateimuster automatisch erkannt — neue Artikel
# brauchen keine Skript-Änderung. / Guide pages are auto-discovered by
# filename pattern — new articles need no script change.
SOURCE_FILES += sorted(p.name for p in REPO_ROOT.glob("ratgeber*.html"))

# Funktionsseiten (funktionen.html + funktion-*.html) ebenfalls per Muster —
# sie werden nur DE+EN übersetzt (siehe DE_EN_ONLY_FILES unten).
# / Feature pages are also auto-discovered; they are translated DE+EN only.
FEATURE_PAGES = sorted(p.name for p in REPO_ROOT.glob("funktion*.html"))
SOURCE_FILES += FEATURE_PAGES

BASE_URL = "https://linguaflow.app"

# Seiten in eigenen Verzeichnissen ("Cluster-Seiten"). Quelldateien werden hier
# nicht über den blossen Dateinamen angesprochen, sondern über den Pfad relativ
# zur Repo-Wurzel — deshalb url_path() weiter unten. / Pages living in their own
# directories: addressed by repo-relative path instead of bare filename.
CLUSTER_PAGES = [
    "zurueck-in-deinen-beruf/index.html",
    "zurueck-in-deinen-beruf/pflege/index.html",
    "zurueck-in-deinen-beruf/akademiker/index.html",
]
SOURCE_FILES += CLUSTER_PAGES

# Verzeichnis-Präfixe der Cluster-Seiten — gebraucht, um interne Links auf die
# passende Sprachversion umzubiegen. / Directory prefixes of the cluster pages.
CLUSTER_PREFIXES = sorted({rel.split("/")[0] + "/" for rel in CLUSTER_PAGES})


def rel_key(source_path: pathlib.Path) -> str:
    """Kennung einer Quelldatei: ihr Pfad relativ zur Repo-Wurzel, mit
    Schrägstrichen. Auch für relativ übergebene Pfade korrekt — deshalb
    resolve() vor relative_to(). / Repo-relative key of a source file;
    resolve() first so relative inputs work too."""
    return source_path.resolve().relative_to(REPO_ROOT).as_posix()


def url_path(rel: str) -> str:
    """URL-Pfad einer Quelldatei relativ zur Wurzel, ohne führenden Schrägstrich.
    Ersetzt die frühere Annahme, jede Quelldatei liege flach im Wurzelverzeichnis.
    / Repo-relative URL path of a source file, without the leading slash.

    "index.html"                          -> ""
    "hilfe.html"                          -> "hilfe.html"
    "zurueck-in-deinen-beruf/index.html"  -> "zurueck-in-deinen-beruf/"
    """
    if rel == "index.html":
        return ""
    if rel.endswith("/index.html"):
        return rel[: -len("index.html")]
    return rel

# Rechtstexte nur Deutsch + Englisch — spart DeepL-Kosten. Die übrigen
# Sprachversionen sind Redirect-Stubs auf /en/ (nicht von diesem Skript
# verwaltet). / Legal pages German + English only — saves DeepL costs.
# The other language versions are redirect stubs to /en/ (not managed
# by this script).
LEGAL_FILES = {"datenschutz.html", "eula.html", "impressum.html"}

# Changelog-Seite ebenfalls nur DE + EN — wird bei jedem App-Release
# aktualisiert, 33 Sprachen wären zu teuer. / Changelog page also
# German + English only — it changes with every app release, so
# translating into 33 languages would be too expensive.
# Newsletter-Seite ebenfalls nur DE + EN — der Newsletter selbst erscheint
# nur auf Deutsch und Englisch. / Newsletter page also German + English
# only — the newsletter itself is only published in German and English.
# Funktionsseiten vorerst nur DE + EN — nach 4–8 Wochen Search-Console-
# Auswertung werden einzelne Seiten ggf. auf 33 Sprachen hochgezogen
# (Entscheidung 2026-08-05, siehe DECISIONS.md). / Feature pages DE+EN
# only for now — individual pages may get all 33 languages later based
# on Search Console data.
DE_EN_ONLY_FILES = LEGAL_FILES | {"was-ist-neu.html", "newsletter.html"} | set(FEATURE_PAGES)


# Cluster-Seiten vorerst nur in den vier Sprachen, die das Strategiebriefing
# nennt: Englisch als Verkehrssprache, dazu Türkisch, Ukrainisch und Arabisch —
# die Herkunftssprachen der Zielgruppe (Türkei, Ukraine und Syrien gehören zu
# den häufigsten Herkunftsländern bei Anerkennungsverfahren). Japanisch oder
# Finnisch wären für dieses Thema verschenktes Geld. Erweitern: einfach Codes
# ergänzen. / Cluster pages in four languages only, per the strategy briefing.
CLUSTER_LANG_CODES = {"EN-US", "TR", "UK", "AR"}


def languages_for(filename: str) -> list:
    """Zielsprachen für eine Quelldatei. / Target languages for a source file."""
    if filename in CLUSTER_PAGES:
        return [l for l in LANGUAGES if l[0] in CLUSTER_LANG_CODES]
    if filename in DE_EN_ONLY_FILES:
        return [l for l in LANGUAGES if l[0] == "EN-US"]
    return LANGUAGES


# Slugs, für die es Cluster-Übersetzungen gibt — Links dorthin werden nur für
# diese Sprachen umgebogen. / Slugs that actually have cluster translations.
CLUSTER_SLUGS = {l[2] for l in LANGUAGES if l[0] in CLUSTER_LANG_CODES}

# Erhöhen, wenn sich die Übersetzungs-Logik grundlegend ändert.
# Bei Mismatch wird der Cache invalidiert → alles neu übersetzt.
# v4: Fix für hreflang in Sub-Pages (DE/x-default zeigten auf Root) und
#     Sitemap-Konsistenz (deutsche Sub-Pages jetzt mit .html).
SCRIPT_VERSION = "4"


# ---------- Helper ----------

def load_cache() -> dict:
    if CACHE_FILE.exists():
        try:
            data = json.loads(CACHE_FILE.read_text(encoding="utf-8"))
            if data.get("__version") != SCRIPT_VERSION:
                print(f"Cache-Version veraltet ({data.get('__version')} vs {SCRIPT_VERSION}) → invalidiere.")
                return {"__version": SCRIPT_VERSION}
            return data
        except json.JSONDecodeError:
            return {"__version": SCRIPT_VERSION}
    return {"__version": SCRIPT_VERSION}


def save_cache(cache: dict) -> None:
    cache["__version"] = SCRIPT_VERSION
    CACHE_FILE.write_text(json.dumps(cache, indent=2, ensure_ascii=False), encoding="utf-8")


def file_hash(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def deepl_translate_raw(text: str, target_lang: str, api_key: str) -> str:
    """Schickt Text an DeepL. tag_handling=html bewahrt HTML-Struktur."""
    data = urllib.parse.urlencode({
        "text": text,
        "source_lang": SOURCE_LANG,
        "target_lang": target_lang,
        "tag_handling": "html",
        "ignore_tags": "script,style,code,pre",
        "preserve_formatting": "1",
    }).encode("utf-8")

    req = urllib.request.Request(
        DEEPL_API_URL,
        data=data,
        headers={
            "Authorization": f"DeepL-Auth-Key {api_key}",
            "Content-Type": "application/x-www-form-urlencoded",
            "User-Agent": "LinguaFlow-TranslateBot/1.0",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as response:
        body = json.load(response)
    return body["translations"][0]["text"]


# Felder im JSON-LD, deren Inhalt uebersetzt werden soll. Alles andere
# (@type, url, image, Datumsangaben, position …) bleibt unangetastet.
# / JSON-LD fields whose values get translated; everything else stays as is.
JSONLD_TEXT_KEYS = {"name", "text", "description", "headline"}


def _collect_jsonld_texts(node, acc, in_org=False):
    """Sammelt (Container, Schluessel)-Paare der uebersetzbaren Textfelder.
    Organization-Knoten werden ausgelassen — dort steht der Firmenname.
    / Collects translatable (container, key) pairs; skips Organization nodes."""
    if isinstance(node, dict):
        org = in_org or node.get("@type") == "Organization"
        for k, v in node.items():
            if k in JSONLD_TEXT_KEYS and isinstance(v, str) and not org:
                acc.append((node, k))
            else:
                _collect_jsonld_texts(v, acc, org)
    elif isinstance(node, list):
        for v in node:
            _collect_jsonld_texts(v, acc, in_org)


def translate_jsonld_block(block: str, target_lang: str, lang_attr: str,
                           api_key: str) -> str:
    """Uebersetzt die Textfelder eines <script type="application/ld+json">-Blocks
    und laesst die Struktur unveraendert. Faellt bei JEDEM Problem auf den
    unveraenderten Originalblock zurueck — ein deutsches Schema ist unschoen,
    ein kaputtes waere ein Fehler in der Google Search Console.
    / Translates the text fields of a JSON-LD block, leaving structure intact.
    Falls back to the untouched original on any problem."""
    m = re.match(r'(<script type="application/ld\+json">)(.*)(</script>)',
                 block, re.DOTALL)
    if not m:
        return block
    open_tag, payload, close_tag = m.groups()

    try:
        data = json.loads(payload)
    except Exception as e:
        print(f"(JSON-LD nicht lesbar, bleibt deutsch: {e}) ", end="")
        return block

    slots = []
    _collect_jsonld_texts(data, slots)
    if not slots:
        return block

    originals = [container[key] for container, key in slots]
    try:
        translated = deepl_translate_texts(originals, target_lang, api_key)
    except Exception as e:
        print(f"(JSON-LD-Uebersetzung fehlgeschlagen, bleibt deutsch: {e}) ", end="")
        return block

    if len(translated) != len(originals):
        print("(JSON-LD: Antwortlaenge weicht ab, bleibt deutsch) ", end="")
        return block

    for (container, key), value in zip(slots, translated):
        container[key] = value

    # Sprachkennzeichnung mitziehen, wo sie gesetzt ist
    def _set_lang(node):
        if isinstance(node, dict):
            if "inLanguage" in node:
                node["inLanguage"] = lang_attr
            for v in node.values():
                _set_lang(v)
        elif isinstance(node, list):
            for v in node:
                _set_lang(v)
    _set_lang(data)

    try:
        out = json.dumps(data, ensure_ascii=False, indent=2)
        json.loads(out)          # Gegenprobe: muss wieder lesbar sein
    except Exception as e:
        print(f"(JSON-LD nach Uebersetzung ungueltig, bleibt deutsch: {e}) ", end="")
        return block

    return f"{open_tag}\n{out}\n  {close_tag}"


def deepl_translate_texts(texts: list, target_lang: str, api_key: str) -> list:
    """Uebersetzt eine Liste einzelner Texte. DeepL nimmt bis zu 50 text-Parameter
    pro Request, deshalb in Bloecken — 43 FAQ-/HowTo-Texte kosten so einen
    einzigen Aufruf statt 43. / Translates a list of plain strings, batched."""
    if not texts:
        return []
    out = []
    for start in range(0, len(texts), 50):
        chunk = texts[start:start + 50]
        params = [
            ("source_lang", SOURCE_LANG),
            ("target_lang", target_lang),
            ("preserve_formatting", "1"),
        ] + [("text", t) for t in chunk]
        data = urllib.parse.urlencode(params).encode("utf-8")
        req = urllib.request.Request(
            DEEPL_API_URL,
            data=data,
            headers={
                "Authorization": f"DeepL-Auth-Key {api_key}",
                "Content-Type": "application/x-www-form-urlencoded",
                "User-Agent": "LinguaFlow-TranslateBot/1.0",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=60) as response:
            body = json.load(response)
        out.extend(t["text"] for t in body["translations"])
    return out


# Attribute, die DeepL im HTML-Modus unübersetzt lässt: Suchtreffer-Text
# (description), Vorschau beim Teilen (og:/twitter:) und Bildbeschreibungen.
# Ohne das stand unter jedem fremdsprachigen Google-Treffer deutscher Text
# (Search Console 2026-10-24). / Attributes DeepL leaves untranslated in HTML
# mode: search snippet, social previews and image alt texts.
ATTR_PATTERNS = [
    re.compile(r'(<meta (?:name|property)="(?:description|og:title|og:description'
               r'|og:image:alt|twitter:title|twitter:description)" content=")([^"]*)(")'),
    re.compile(r'(\balt=")([^"]*)(")'),
]


def attribute_values(html: str) -> set:
    """Alle nicht leeren Werte aus ATTR_PATTERNS außerhalb von <script>.
    / All non-empty ATTR_PATTERNS values outside <script> blocks."""
    body = re.sub(r'<script\b[^>]*>.*?</script>', '', html, flags=re.DOTALL)
    return {v for p in ATTR_PATTERNS for _, v, _ in p.findall(body) if v.strip()}


def translate_attributes(html: str, target_lang: str, api_key: str,
                         only: set = None) -> str:
    """Übersetzt die Werte aus ATTR_PATTERNS als reinen Text. Mit `only`
    werden nur Werte angefasst, die noch wörtlich so in der deutschen Quelle
    stehen — so wird beim Nachrüsten nichts doppelt übersetzt. <script>-Blöcke
    bleiben unberührt. Fällt bei JEDEM Fehler auf das unveränderte HTML zurück.
    / Translates the ATTR_PATTERNS values as plain text. With `only`, touches
    just values still identical to the German source (no double translation).
    Falls back to the unchanged HTML on any error."""
    parts = re.split(r'(<script\b[^>]*>.*?</script>)', html, flags=re.DOTALL)
    values = []
    for i in range(0, len(parts), 2):          # gerade Indizes = kein Script
        for pattern in ATTR_PATTERNS:
            for _, value, _ in pattern.findall(parts[i]):
                if value.strip() and value not in values and (only is None or value in only):
                    values.append(value)
    if not values:
        return html

    try:
        translated = deepl_translate_texts([html_unescape(v) for v in values],
                                           target_lang, api_key)
    except Exception as e:
        print(f"(Attribut-Übersetzung fehlgeschlagen, bleibt deutsch: {e}) ", end="")
        return html
    if len(translated) != len(values):
        print("(Attribute: Antwortlänge weicht ab, bleiben deutsch) ", end="")
        return html

    # Anführungszeichen escapen, damit das Attribut nicht vorzeitig endet
    # / Escape quotes so the attribute cannot end early
    mapping = {v: html_escape(t, quote=False).replace('"', "&quot;")
               for v, t in zip(values, translated)}

    def _swap(m):
        return m.group(1) + mapping.get(m.group(2), m.group(2)) + m.group(3)

    for i in range(0, len(parts), 2):
        for pattern in ATTR_PATTERNS:
            parts[i] = pattern.sub(_swap, parts[i])
    return "".join(parts)


BADGE_TEXT = re.compile(r'(<small>)([^<]*)(</small>)([^<]*)(</span>)')


def translate_badges(blocks: list, target_lang: str, api_key: str) -> list:
    """Übersetzt Ober- und Hauptzeile jedes Web-Knopfs einzeln als reinen Text
    (Muster `<small>Oberzeile</small>Hauptzeile</span>`). Fällt bei jedem
    Fehler auf die deutschen Knöpfe zurück. / Translates each web badge's top
    and main line separately as plain text; falls back to German on error."""
    texts = []
    for block in blocks:
        for _, top, _, main, _ in BADGE_TEXT.findall(block):
            for t in (top, main):
                if t.strip() and t not in texts:
                    texts.append(t)
    if not texts:
        return blocks
    try:
        translated = deepl_translate_texts([html_unescape(t) for t in texts],
                                           target_lang, api_key)
    except Exception as e:
        print(f"(Knopf-Übersetzung fehlgeschlagen, bleibt deutsch: {e}) ", end="")
        return blocks
    if len(translated) != len(texts):
        print("(Knöpfe: Antwortlänge weicht ab, bleiben deutsch) ", end="")
        return blocks
    mapping = {t: html_escape(tr, quote=False) for t, tr in zip(texts, translated)}

    def _swap(m):
        return (m.group(1) + mapping.get(m.group(2), m.group(2)) + m.group(3)
                + mapping.get(m.group(4), m.group(4)) + m.group(5))

    return [BADGE_TEXT.sub(_swap, block) for block in blocks]


def deepl_translate(html: str, target_lang: str, lang_attr: str,
                    api_key: str) -> str:
    """Übersetzt HTML und schützt ALLE <script>-Blöcke vor DeepL's HTML-Escaping.

    DeepL escaped trotz ignore_tags=script die Inhalte von <script>-Tags:
    Anführungszeichen werden zu &quot;/&#x27;, ">" zu &gt;. Bei JSON-LD
    erzeugt das ungültiges JSON (GSC-Fehler), bei Inline-JavaScript einen
    SyntaxError — Mobile-Menü, Lightbox und Newsletter-Formular waren
    dadurch in allen Sprachversionen funktionsunfähig (entdeckt 2026-08-05).

    Lösung: Alle <script>-Blöcke (JSON-LD UND Inline-JS) vor der
    Übersetzung durch Platzhalter-Kommentare ersetzen, übersetzen, dann
    Platzhalter durch die unveränderten Original-Blöcke ersetzen.
    Nebeneffekt: weniger Zeichen pro API-Call → geringere Kosten.
    / Protect ALL <script> blocks (JSON-LD and inline JS) with placeholder
    comments — DeepL HTML-escapes script contents despite ignore_tags,
    which broke inline JS in every translated page."""
    script_pattern = re.compile(
        r'<script\b[^>]*>.*?</script>',
        re.DOTALL,
    )

    blocks = []

    def save_block(match):
        blocks.append(match.group(0))
        return f"<!--SCRIPT_{len(blocks) - 1}-->"

    html_safe = script_pattern.sub(save_block, html)

    # hreflang-Liste und Sprachwahl-Menüs enthalten nur Adressen, Flaggen und
    # Sprachnamen — nichts zu übersetzen, adjust_html() baut die Menüs danach
    # ohnehin neu. Nicht an DeepL schicken: spart rund 8.000 Zeichen pro Seite
    # und Sprache (Entscheidung Christian 2026-10-25).
    # / The hreflang list and language menus hold only URLs, flags and language
    # names; adjust_html() rebuilds the menus anyway. Keep them away from DeepL.
    i18n_blocks = []

    def save_i18n(match):
        i18n_blocks.append(match.group(0))
        return f"<!--I18N_{len(i18n_blocks) - 1}-->"

    html_safe = re.sub(r'<!-- (i18n-[a-z]+):start -->.*?<!-- \1:end -->',
                       save_i18n, html_safe, flags=re.DOTALL)

    # Web-Knöpfe („Pro kaufen“, „Web-Version öffnen“) stehen mit den Store-
    # Knöpfen in einer Zeile. DeepL las die ganze Reihe als EINEN Satz und
    # verschob Wörter zwischen den Links → doppelte, leere und halbe Knöpfe in
    # allen Sprachen (2026-12-03). Deshalb jeden Knopf als Ganzes schützen und
    # nur seine Textzeilen einzeln als reinen Text übersetzen.
    # / Web badges sit in one row with the store badges; DeepL treated the row
    # as one sentence and moved words between links. Protect each badge whole
    # and translate only its text lines one by one as plain text.
    badge_blocks = []

    def save_badge(match):
        badge_blocks.append(match.group(0))
        return f"<!--BADGE_{len(badge_blocks) - 1}-->"

    html_safe = re.sub(r'<a [^>]*class="web-badge[^"]*"[^>]*>.*?</a>',
                       save_badge, html_safe, flags=re.DOTALL)

    translated = deepl_translate_raw(html_safe, target_lang, api_key)
    for idx, block in enumerate(i18n_blocks):
        translated = translated.replace(f"<!--I18N_{idx}-->", block)
    badge_blocks = translate_badges(badge_blocks, target_lang, api_key)
    for idx, block in enumerate(badge_blocks):
        translated = translated.replace(f"<!--BADGE_{idx}-->", block)

    # Original-Blöcke zurückeinsetzen. JSON-LD wird dabei inhaltlich übersetzt
    # (Textfelder), Inline-JavaScript bleibt unangetastet — dort wuerde jede
    # Aenderung einen SyntaxError riskieren.
    # / Restore blocks; JSON-LD gets its text fields translated on the way,
    # inline JavaScript stays untouched.
    for idx, block in enumerate(blocks):
        if 'type="application/ld+json"' in block:
            block = translate_jsonld_block(block, target_lang, lang_attr, api_key)
        translated = translated.replace(f"<!--SCRIPT_{idx}-->", block)

    # Nur Werte, die so in der deutschen Quelle stehen — falls DeepL doch
    # einmal ein Attribut selbst übersetzt, wird es nicht nochmal geschickt.
    # / Only values present in the German source, never already-translated ones.
    return translate_attributes(translated, target_lang, api_key,
                                only=attribute_values(html))


# ---------- HTML-Post-Processing ----------

# Begriffe, die DeepL sprachlich richtig, aber fuer die Suche schaedlich
# uebersetzt. Sie werden nach der Uebersetzung pro Sprache zurueckgesetzt.
# Ohne das ging die polnische H2 bei jedem index.html-Lauf verloren: DeepL macht
# aus "Birkenbihl-App" ein "aplikacja Birkenbihla" — in Polen gesucht wird aber
# nach "metoda Birkenbihla". Der Regex greift die H2 ueber das Wort "Birkenbihl",
# ist also unabhaengig davon, wie DeepL den Rest des Satzes formuliert.
# / Terms DeepL renders correctly but in a way that hurts search visibility;
# restored per language after translation.
# Rezensionen, die im Original in der Zielsprache geschrieben wurden, zeigen
# dort den Originaltext statt einer Rückübersetzung aus dem Deutschen. Die
# Karte wird über den Hinweis data-orig="…" in ihrer Bildunterschrift gefunden.
# / Reviews originally written in the target language show the original text
# there instead of a back-translation from German.
def _original_review(orig: str, text: str) -> tuple:
    return (
        r'(?s)(<blockquote>)(?:(?!<blockquote>).)*?(</blockquote>'
        r'(?:(?!<blockquote>).)*?data-orig="' + orig + '")',
        "\\1" + text + "\\2",
    )


_REVIEW_BEN_EN = _original_review(
    "en",
    "A great language learning tool 🔥 My favourite part is that you can now "
    "find free ebooks to decode and read in your target language! After my "
    "first review the creator got in contact and listened to my feedback, they "
    "have now fixed the bugs and added more features that make the whole "
    "experience so much more pleasant. The new playback options allow me to "
    "single out words or phrases and playback as many times as I like at "
    "whatever speed I like. Thank you for listening.",
)

POST_TRANSLATION_FIXES = {
    "en": [_REVIEW_BEN_EN],
    "en-gb": [_REVIEW_BEN_EN],
    "pl": [
        _original_review(
            "pl",
            "Bardzo polecam te aplikację, pomaga zaoszczędzić dużo czasu i "
            "znacznie przyspiesza naukę języka💯💥, twórcy dbają o poprawne "
            "działanie i bardzo szybko rozwiazują wszystkie problemy.",
        ),
        (
            r'(<h2 class="section-title">)[^<]*Birkenbihl[^<]*(</h2>)',
            "\\1Koniec ze starym systemem szkolnym – aplikacja do nauki języków "
            "metodą Birkenbihla\\2",
        ),
    ],
}


# Sprachversionen ohne eigene App-Bilder (die App hat diese Oberflächensprache
# nicht) zeigen die Bilder einer verwandten Sprache — Entscheidung 2026-10-05.
# / Language versions without their own app screenshots fall back to a related
# language's folder in img/screens/.
SCREENSHOT_LANG = {
    "en-gb": "en", "pt-br": "pt", "pt-pt": "pt",
    "zh-hant": "zh", "th": "en", "vi": "en",
}


def adjust_html(html: str, lang_attr: str, slug: str, filename: str) -> str:
    """Nach der Übersetzung müssen einige HTML-Attribute angepasst werden,
    damit CSS/Bilder weiter geladen werden und SEO-Tags (canonical, hreflang,
    og:url) auf die richtige Sprachversion zeigen."""

    # 1. <html lang="de"> -> <html lang="xx">
    html = re.sub(r'(<html[^>]*\blang=")de("[^>]*>)', rf'\1{lang_attr}\2', html, count=1)
    # 1b. Arabisch wird von rechts nach links geschrieben — ohne dir="rtl"
    #     stünden Text und Layout spiegelverkehrt. Nur hier nötig: Hebräisch
    #     gibt es nicht als Website-Sprache. / Arabic is right-to-left;
    #     without dir="rtl" text and layout would be mirrored. Only needed
    #     here — Hebrew is not a website language.
    if lang_attr == "ar":
        html = html.replace('<html lang="ar">', '<html lang="ar" dir="rtl">', 1)

    # 2. Relative Asset-Pfade absolut machen (damit sie aus /<slug>/ auch funktionieren)
    # Wichtig: auch srcset muss erfasst werden (<picture><source srcset="..."></picture>)
    html = re.sub(r'(href|src|srcset)="(?!https?://|/|#|mailto:|tel:)(styles\.css|img/[^"]+|[^"]+\.ico|[^"]+\.png|[^"]+\.svg|[^"]+\.jpg|[^"]+\.jpeg|[^"]+\.webp)"', r'\1="/\2"', html)

    # 2b. Bildpfade in JS-String-Literalen absolut machen (z. B. das
    # Lightbox-slides-Array in index.html: { src: 'img/…' }). Der Regex
    # oben greift nur auf HTML-Attribute, nicht auf Strings im <script>.
    # / Absolutize image paths inside JS string literals (lightbox slides)
    # — the attribute regex above does not reach into <script> blocks.
    def _absolutize_js_img(match):
        return match.group(0).replace("'img/", "'/img/").replace('"img/', '"/img/')
    html = re.sub(r'<script\b[^>]*>.*?</script>', _absolutize_js_img, html, flags=re.DOTALL)

    # 2d. App-Bilder der Galerie in der Sprache der Sprachversion zeigen
    # (img/screens/<sprache>/, gebaut von build-screenshots.py).
    # / Gallery app screenshots in the language of this language version.
    shots = SCREENSHOT_LANG.get(slug, slug)
    html = html.replace("/img/screens/de/", f"/img/screens/{shots}/")

    # 2c. Links in den Cluster-Bereich auf die Sprachversion umbiegen, aber NUR
    # für Sprachen, die es dort auch gibt (CLUSTER_SLUGS). Sonst bliebe ein
    # türkischer Leser beim Klick auf der deutschen Seite hängen — und für
    # Sprachen ohne Übersetzung würde der Link ins Leere zeigen.
    # / Rewrite links into the cluster to the matching language version, but
    # only for languages that actually have one.
    if slug in CLUSTER_SLUGS:
        for prefix in CLUSTER_PREFIXES:
            html = html.replace(f'href="/{prefix}', f'href="/{slug}/{prefix}')
    else:
        # Sprachen ohne eigene Cluster-Fassung zeigen auf die englische
        # (Verkehrssprache) statt auf die deutsche — wie die Footer-Links in
        # Schritt 2e (Entscheidung 2026-10-26, DECISIONS.md).
        # / Languages without a cluster version link to the English one
        # (lingua franca) instead of the German one — same as step 2e.
        for prefix in CLUSTER_PREFIXES:
            html = html.replace(f'href="/{prefix}', f'href="/en/{prefix}')

    # 2e. Relative Links auf Seiten, die es nur auf Deutsch + Englisch gibt
    # (Newsletter, Versionshistorie, Funktionen), auf die englische Fassung
    # zeigen lassen — im Sprachordner gibt es sie nicht, die Search Console
    # meldete dafür 404 (2026-10-24). Rechtstexte haben eigene Stubs.
    # / Point relative links to DE+EN-only pages at the English version —
    # they don't exist in the other language folders (404s in Search Console).
    if slug != "en":
        for page in sorted(DE_EN_ONLY_FILES - LEGAL_FILES):
            html = html.replace(f'href="{page}"', f'href="/en/{page}"')

    # 3. Canonical-URL anpassen: https://linguaflow.app -> https://linguaflow.app/<slug>/
    page_path = url_path(filename)
    # Für index.html ist page_path leer -> /<slug>/ ; für Cluster-Seiten endet
    # page_path bereits auf "/" -> /<slug>/zurueck-in-deinen-beruf/
    canonical_url = f"{BASE_URL}/{slug}/{page_path}"
    # bestehende canonical-URLs umschreiben
    html = re.sub(
        r'<link rel="canonical" href="https://linguaflow\.app[^"]*"',
        f'<link rel="canonical" href="{canonical_url}"',
        html,
    )

    # 4. og:url anpassen
    html = re.sub(
        r'<meta property="og:url" content="https://linguaflow\.app[^"]*"',
        f'<meta property="og:url" content="{canonical_url}"',
        html,
    )

    # 5. og:locale anpassen
    html = re.sub(
        r'<meta property="og:locale" content="de_DE"',
        f'<meta property="og:locale" content="{lang_attr.replace("-", "_")}"',
        html,
    )

    # 6. Logo-Link anpassen: href="/" -> href="/<slug>/" (damit man in Sprache bleibt)
    html = html.replace('<a href="/" class="logo">', f'<a href="/{slug}/" class="logo">')

    # 7. hreflang-Tags einfügen
    # WICHTIG: hreflang="de" und x-default müssen auf die korrespondierende
    # deutsche Sub-Page zeigen (z.B. /hilfe.html), nicht aufs Root.
    de_url = f"{BASE_URL}/{url_path(filename)}"
    hreflang_links = [f'<link rel="alternate" hreflang="x-default" href="{de_url}">']
    hreflang_links.append(f'<link rel="alternate" hreflang="de" href="{de_url}">')
    for _, lattr, lslug, _, _ in languages_for(filename):
        # URL dieser Seite in dieser Sprache
        lang_url = f"{BASE_URL}/{lslug}/{url_path(filename)}"
        hreflang_links.append(f'<link rel="alternate" hreflang="{lattr}" href="{lang_url}">')

    hreflang_block = "\n  " + "\n  ".join(hreflang_links)
    # Vor </head> einfügen (nur falls noch nicht drin)
    if "hreflang" not in html:
        html = html.replace("</head>", f"{hreflang_block}\n</head>", 1)

    # 8. Alte Switcher entfernen (stammen aus der deutschen Quelle,
    #    wurden durch DeepL unverändert mitkopiert mit DE als "selected")
    html = re.sub(
        r'<!-- i18n-switcher:start -->.*?<!-- i18n-switcher:end -->\s*',
        '',
        html,
        flags=re.DOTALL,
    )
    html = re.sub(
        r'<!-- i18n-navswitcher:start -->.*?<!-- i18n-navswitcher:end -->\s*',
        '',
        html,
        flags=re.DOTALL,
    )

    # 9. Neue Switcher mit der aktuellen Sprache als selected einfügen
    footer_switcher = build_footer_switcher(slug, filename)
    html = html.replace("</footer>", f"{footer_switcher}\n</footer>", 1)

    nav_switcher = build_navbar_switcher(slug, filename)
    html = re.sub(
        r'(<button class="hamburger")',
        nav_switcher + "\n    " + r"\1",
        html,
        count=1,
    )

    # 8. Sprachspezifische Keyword-Korrekturen (siehe POST_TRANSLATION_FIXES)
    for pattern, replacement in POST_TRANSLATION_FIXES.get(slug, []):
        html = re.sub(pattern, replacement, html, count=1)

    return html


def build_footer_switcher(current_slug: str, filename: str) -> str:
    """Full-Name Dropdown für den Footer (mit Markern für idempotentes Ersetzen)."""
    sub = url_path(filename)

    opts = []
    sel = " selected" if current_slug == "de" else ""
    opts.append(f'<option value="/{sub}"{sel}>🇩🇪 Deutsch</option>')
    for _, _, slug, name, flag in languages_for(filename):
        sel = " selected" if slug == current_slug else ""
        opts.append(f'<option value="/{slug}/{sub}"{sel}>{flag} {name}</option>')

    options_html = "\n    ".join(opts)
    return (
        "<!-- i18n-switcher:start -->\n"
        '<div class="language-switcher" style="text-align:center;padding:20px 0 8px;">\n'
        '  <select onchange="if(this.value)location.href=this.value" aria-label="Sprache / Language" style="padding:8px 14px;border-radius:8px;border:1px solid rgba(255,255,255,0.2);background:rgba(255,255,255,0.05);color:inherit;font-size:14px;cursor:pointer;font-family:inherit;">\n'
        f"    {options_html}\n"
        "  </select>\n"
        "</div>\n"
        "<!-- i18n-switcher:end -->"
    )


def build_navbar_switcher(current_slug: str, filename: str) -> str:
    """Kompakter Switcher für die Navbar oben rechts: nur Flagge + Kurzcode."""
    sub = url_path(filename)

    opts = []
    sel = " selected" if current_slug == "de" else ""
    opts.append(f'<option value="/{sub}"{sel}>🇩🇪 DE</option>')
    for _, _, slug, _, flag in languages_for(filename):
        sel = " selected" if slug == current_slug else ""
        opts.append(f'<option value="/{slug}/{sub}"{sel}>{flag} {slug.upper()}</option>')

    options_html = "\n      ".join(opts)
    return (
        "<!-- i18n-navswitcher:start -->\n"
        '    <select class="nav-lang-switcher" onchange="if(this.value)location.href=this.value" aria-label="Sprache / Language">\n'
        f"      {options_html}\n"
        "    </select>\n"
        "    <!-- i18n-navswitcher:end -->"
    )


def enrich_source_file(source_path: pathlib.Path) -> bool:
    """Fügt hreflang-Tags, Footer- und Navbar-Language-Switcher in die
    deutsche Quelldatei ein. Idempotent: Mehrfache Aufrufe erzeugen
    dasselbe Ergebnis. Returns True wenn die Datei geändert wurde."""
    filename = rel_key(source_path)
    original = source_path.read_text(encoding="utf-8")
    html = original

    # Alte Marker entfernen (falls vorhanden) für sauberes Wiedereinfügen.
    # WICHTIG: [ \t]* entfernt auch die Einrückung VOR dem Start-Marker —
    # sonst wächst sie bei jedem Lauf um 2 Leerzeichen, der Datei-Hash
    # ändert sich und ALLE Seiten werden kostenpflichtig neu übersetzt.
    # / [ \t]* also strips the indentation BEFORE the start marker —
    # otherwise it grows every run, changing the file hash and forcing a
    # paid full re-translation of every page.
    for marker in ("i18n-hreflang", "i18n-switcher", "i18n-navswitcher"):
        html = re.sub(
            rf'[ \t]*<!-- {marker}:start -->.*?<!-- {marker}:end -->\s*',
            '',
            html,
            flags=re.DOTALL,
        )

    # hreflang-Block bauen
    hreflang_links = [
        f'<link rel="alternate" hreflang="de" href="{BASE_URL}/{url_path(filename)}">',
        f'<link rel="alternate" hreflang="x-default" href="{BASE_URL}/{url_path(filename)}">',
    ]
    for _, lattr, lslug, _, _ in languages_for(filename):
        url = f"{BASE_URL}/{lslug}/{url_path(filename)}"
        hreflang_links.append(f'<link rel="alternate" hreflang="{lattr}" href="{url}">')

    hreflang_block = "<!-- i18n-hreflang:start -->\n  " + "\n  ".join(hreflang_links) + "\n  <!-- i18n-hreflang:end -->"

    footer_switcher = build_footer_switcher("de", filename)
    nav_switcher = build_navbar_switcher("de", filename)

    # hreflang vor </head> einfügen
    html = html.replace("</head>", f"  {hreflang_block}\n</head>", 1)
    # Footer-Switcher vor </footer> einfügen
    html = html.replace("</footer>", f"{footer_switcher}\n</footer>", 1)
    # Navbar-Switcher vor dem Hamburger-Button einfügen.
    # [ \t]* schluckt die Einrückung vor dem Button: Bei einer neuen, von Hand
    # geschriebenen Seite stand sie sonst beim ersten Lauf vor dem Start-Marker
    # und erst der zweite Lauf entfernte sie — anderer Hash, zweite bezahlte
    # Übersetzung (aussprache.html, 2026-10-25).
    # / [ \t]* swallows the indentation before the button: on a new hand-written
    # page the first run kept it before the start marker and only the second run
    # removed it — different hash, a second paid translation.
    html = re.sub(
        r'[ \t]*(<button class="hamburger")',
        nav_switcher + "\n    " + r"\1",
        html,
        count=1,
    )

    if html != original:
        source_path.write_text(html, encoding="utf-8")
        return True
    return False



# Editorial SEO overrides for generated homepages. Keep these separate from
# source translations so cached and freshly translated pages use the same copy.
# Changing these fields never invalidates the DeepL translation cache.
HOMEPAGE_SEO = {
  "en": {
    "title": "LinguaFlow – Language Learning with Your Own Texts",
    "description": "Learn languages with your own texts, word-by-word decoding, listening and speaking practice. Explore 30+ languages with LinguaFlow.",
    "h1": "Learn languages",
    "highlight": "with your own texts.",
    "intro": "LinguaFlow helps you understand real texts word by word, listen at your own pace and practice speaking. Inspired by the Birkenbihl Method.",
    "method": "Explore the Birkenbihl Method: four steps and interactive demo",
    "store": "en",
    "apple": "us",
    "locale": "en_US"
  },
  "en-gb": {
    "title": "LinguaFlow – Language Learning with Your Own Texts",
    "description": "Learn languages with your own texts, word-by-word decoding, listening and speaking practice. Explore 30+ languages with LinguaFlow.",
    "h1": "Learn languages",
    "highlight": "with your own texts.",
    "intro": "LinguaFlow helps you understand real texts word by word, listen at your own pace and practise speaking. Inspired by the Birkenbihl method.",
    "method": "Explore the Birkenbihl method: four steps and interactive demo",
    "store": "en_GB",
    "apple": "gb",
    "locale": "en_GB"
  },
  "pl": {
    "title": "LinguaFlow – nauka języków metodą Birkenbihla",
    "description": "Ucz się metodą Birkenbihla: tłumaczenie słowo po słowie, własne teksty, słuchanie i mówienie. Ponad 30 języków, zacznij bezpłatnie.",
    "h1": "Ucz się języków",
    "highlight": "metodą Birkenbihla.",
    "intro": "LinguaFlow pomaga zrozumieć własne teksty słowo po słowie, słuchać w swoim tempie i ćwiczyć mówienie. Wypróbuj ponad 30 języków.",
    "method": "Metoda Birkenbihla: 4 kroki i interaktywna demonstracja",
    "store": "pl",
    "apple": "pl",
    "locale": "pl_PL"
  }
}


def apply_homepage_seo(html: str, slug: str) -> str:
    fields = HOMEPAGE_SEO.get(slug)
    if not fields:
        return html

    def replace_one(pattern, replacement):
        nonlocal html
        html, count = re.subn(pattern, replacement, html, flags=re.DOTALL)
        if count != 1:
            raise ValueError(f"{slug}/index.html: SEO selector matched {count} times: {pattern}")

    title = html_escape(fields["title"], quote=True)
    description = html_escape(fields["description"], quote=True)
    replace_one(r'<title>[^<]*</title>', lambda _: f'<title>{title}</title>')
    for key, value in (
        ('name="description"', description),
        ('property="og:title"', title),
        ('property="og:description"', description),
        ('name="twitter:title"', title),
        ('name="twitter:description"', description),
        ('property="og:locale"', fields["locale"]),
    ):
        replace_one(r'(<meta ' + re.escape(key) + r' content=")[^"]*(")',
                    lambda m, v=value: m.group(1) + v + m.group(2))
    replace_one(
        r'(<div class="hero-content">.*?)<h1>.*?</h1>\s*<p>.*?</p>',
        lambda m: m.group(1) + '<h1>LinguaFlow: ' + html_escape(fields["h1"])
        + ' <span class="highlight">' + html_escape(fields["highlight"])
        + '</span></h1>\n      <p>' + html_escape(fields["intro"]) + '</p>',
    )
    replace_one(r'(<a href="methode\.html" class="btn btn-primary">)[^<]*(</a>)',
                lambda m: m.group(1) + html_escape(fields["method"]) + m.group(2))

    # Link the two manually maintained English guides from English homepages.
    # This block is regenerated after every translation, including cache hits.
    if slug in {"en", "en-gb"}:
        html = re.sub(r'\n?[ \t]*<!-- seo-guides:start -->.*?<!-- seo-guides:end -->',
                      '', html, flags=re.DOTALL)
        replace_one(
            r'(<a href="methode\.html" class="btn btn-primary">[^<]*</a>)',
            lambda m: m.group(1) + '\n      <!-- seo-guides:start -->\n'
            '      <p style="margin-top:16px;"><a href="/en/learn-with-your-own-texts.html">Learn with your own texts</a> · '
            '<a href="/en/passive-listening.html">Active and passive listening</a></p>\n'
            '      <!-- seo-guides:end -->',
        )

    # Localise visible store links only; retain stable organization/app IDs
    # and canonical identity links in JSON-LD.
    html = re.sub(r'(href="https://play\.google\.com/store/apps/details\?id=com\.linguaflow(?:&amp;|&)hl=)[A-Za-z_-]+(")',
                  lambda m: m.group(1) + fields["store"] + m.group(2), html)
    html = re.sub(r'(href="https://apps\.apple\.com/)[a-z]{2}(/app/linguaflow-decoder/id6744939323")',
                  lambda m: m.group(1) + fields["apple"] + m.group(2), html)
    return html


def refresh_homepage_seo() -> int:
    """Apply editorial overrides even on cache hits, without calling DeepL."""
    changed = 0
    for slug in HOMEPAGE_SEO:
        path = REPO_ROOT / slug / "index.html"
        if not path.is_file():
            raise FileNotFoundError(path)
        original = path.read_text(encoding="utf-8")
        updated = apply_homepage_seo(original, slug)
        if updated != original:
            path.write_text(updated, encoding="utf-8")
            changed += 1
            print(f"  SEO: {slug}/index.html aktualisiert")
    return changed


# ---------- Main ----------

def check_usage(api_key: str) -> None:
    """Zeigt die aktuelle DeepL-Nutzung an."""
    req = urllib.request.Request(
        DEEPL_USAGE_URL,
        headers={"Authorization": f"DeepL-Auth-Key {api_key}"},
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            data = json.load(r)
        count = data.get("character_count", 0)
        limit = data.get("character_limit", 0)
        if limit:
            pct = count / limit * 100
            print(f"DeepL-Nutzung: {count:,} / {limit:,} Zeichen ({pct:.1f} %)")
        else:
            print(f"DeepL-Nutzung: {count:,} Zeichen (kein Limit / Pro)")
    except Exception as e:
        print(f"Konnte DeepL-Nutzung nicht abfragen: {e}", file=sys.stderr)


def process_source_file(
    source_path: pathlib.Path,
    api_key: str,
    cache: dict,
    force: bool = False,
) -> int:
    """Übersetzt eine Quelldatei in alle Zielsprachen. Gibt die Anzahl
    der tatsächlich per API übersetzten Sprachen zurück (0 wenn gecacht)."""
    filename = rel_key(source_path)
    new_hash = file_hash(source_path)
    cached_hash = cache.get(filename)

    if not force and cached_hash == new_hash:
        print(f"  ✓ {filename}: unverändert, skip (Cache-Hit)")
        return 0

    target_languages = languages_for(filename)
    print(f"  → {filename}: geändert oder erstmalig — übersetze in {len(target_languages)} Sprachen …")
    source_html = source_path.read_text(encoding="utf-8")

    translated_count = 0
    for idx, (deepl_code, lang_attr, slug, name, _flag) in enumerate(target_languages, 1):
        print(f"     [{idx:2}/{len(target_languages)}] {slug} ({name}) … ", end="", flush=True)
        try:
            translated = deepl_translate(source_html, deepl_code, lang_attr, api_key)
        except Exception as e:
            print(f"FEHLER: {e}")
            continue
        adjusted = adjust_html(translated, lang_attr, slug, filename)
        # filename kann ein Unterpfad sein (Cluster-Seiten) — Verzeichnisse
        # deshalb mit parents=True anlegen.
        out_file = REPO_ROOT / slug / filename
        out_file.parent.mkdir(parents=True, exist_ok=True)
        out_file.write_text(adjusted, encoding="utf-8")
        translated_count += 1
        print("OK")
        # Rate-Limit-Schutz
        time.sleep(0.1)

    cache[filename] = new_hash
    return translated_count


# Nur deutsche Seiten, die keine Übersetzungsquelle sind, aber in die Sitemap gehören
# / German-only pages that are not translation sources but belong in the sitemap
EXTRA_SITEMAP_PATHS = [
    "youtube/",
    "agb.html",
    "widerruf.html",
    # Englische Fassungen von Hand gepflegt, nicht übersetzt (2026-11-07)
    # / English versions maintained by hand, not translated (2026-11-07)
    "en/agb.html",
    "en/widerruf.html",
    "en/learn-with-your-own-texts.html",
    "en/passive-listening.html",
    "datenschutz-extension.html",
    "privacy-extension.html",
]


def build_sitemap():
    """Erweitert die bestehende sitemap.xml um alle Sprachversionen."""
    import datetime
    import subprocess

    def lastmod_for(path):
        """Datum des letzten Git-Commits der Datei, sonst Änderungsdatum.
        Uncommittete Änderungen (z. B. gerade im Workflow übersetzt) zählen als
        neu — sonst hinkte lastmod immer einen Lauf hinterher.
        / Date of the file's last git commit, else its modification date.
        Uncommitted changes (e.g. just translated in this run) count as new."""
        rel = path.relative_to(REPO_ROOT).as_posix()
        try:
            dirty = subprocess.run(
                ["git", "status", "--porcelain", "--", rel],
                cwd=REPO_ROOT, capture_output=True, text=True, check=True,
            ).stdout.strip()
            out = "" if dirty else subprocess.run(
                ["git", "log", "-1", "--format=%cs", "--", rel],
                cwd=REPO_ROOT, capture_output=True, text=True, check=True,
            ).stdout.strip()
            if out:
                return out
        except (OSError, subprocess.CalledProcessError):
            pass
        return datetime.date.fromtimestamp(path.stat().st_mtime).isoformat()

    urls = []
    # Deutsche Versionen
    # WICHTIG: Sub-Pages MIT .html, damit Sitemap konsistent zu canonical-Tags
    # und internen Links ist (sonst sieht Google /hilfe und /hilfe.html als Duplikate)
    for filename in SOURCE_FILES:
        urls.append(f"{BASE_URL}/{url_path(filename)}")

    # Alle Sprachen (Rechtstexte nur dort, wo sie wirklich übersetzt werden)
    for lang in LANGUAGES:
        _, _, slug, _, _ = lang
        for filename in SOURCE_FILES:
            if lang not in languages_for(filename):
                continue
            urls.append(f"{BASE_URL}/{slug}/{url_path(filename)}")

    # Zusätzliche deutsche Seiten ohne Sprachvarianten
    # / Extra German pages without language variants
    for path in EXTRA_SITEMAP_PATHS:
        urls.append(f"{BASE_URL}/{path}")

    # Nur URLs aufnehmen, deren Datei existiert (neue Quellseite evtl. noch ohne Übersetzung)
    # / Only list URLs whose file exists (a new source page may not be translated yet)
    entries = []
    for url in urls:
        rel = url[len(BASE_URL) + 1:]
        if rel == "" or rel.endswith("/"):
            rel += "index.html"
        file_path = REPO_ROOT / rel
        if file_path.exists():
            entries.append((url, lastmod_for(file_path)))
    urls = entries

    body = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    for url, lastmod in urls:
        if url == BASE_URL + "/":
            priority = "1.0"
        elif "zurueck-in-deinen-beruf" in url:
            priority = "0.8"
        elif "hilfe" in url or url.endswith("/ratgeber.html"):
            priority = "0.8"
        elif "ratgeber-" in url:
            priority = "0.6"
        else:
            priority = "0.3"
        body += f"  <url>\n    <loc>{url}</loc>\n    <lastmod>{lastmod}</lastmod>\n    <priority>{priority}</priority>\n  </url>\n"
    body += "</urlset>\n"

    (REPO_ROOT / "sitemap.xml").write_text(body, encoding="utf-8")
    print(f"\nsitemap.xml aktualisiert ({len(urls)} URLs)")


def main():
    # Apply editorial SEO without any translation API access.
    if "--seo-overrides-only" in sys.argv:
        refresh_homepage_seo()
        return

    # Nur Sitemap neu bauen, ohne DeepL / Only rebuild the sitemap, no DeepL
    if "--sitemap-only" in sys.argv:
        build_sitemap()
        return

    api_key = os.environ.get("DEEPL_API_KEY")
    if not api_key:
        print("FEHLER: Umgebungsvariable DEEPL_API_KEY nicht gesetzt.", file=sys.stderr)
        sys.exit(1)

    force = "--force" in sys.argv

    check_usage(api_key)
    print()

    cache = load_cache()
    total_translated = 0

    print(f"Verarbeite {len(SOURCE_FILES)} Quelldateien ({'FORCE-Modus' if force else 'mit Cache'}) …\n")
    for filename in SOURCE_FILES:
        source = REPO_ROOT / filename
        if not source.exists():
            print(f"  ! {filename}: nicht gefunden, skip")
            continue
        # Deutsche Quelldatei mit hreflang + Switcher anreichern (idempotent)
        if enrich_source_file(source):
            print(f"  ⚙ {filename}: hreflang + Switcher aktualisiert")
        total_translated += process_source_file(source, api_key, cache, force=force)

    refresh_homepage_seo()
    save_cache(cache)
    build_sitemap()

    print(f"\nFertig. Insgesamt {total_translated} Sprach-Übersetzungen durchgeführt.")
    check_usage(api_key)


if __name__ == "__main__":
    main()
