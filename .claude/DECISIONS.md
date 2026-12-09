# Entscheidungen — linguaflow.app Website

## 2026-11-14 — DMARC steht auf `p=quarantine`

Entschieden von Christian („Ja, ändern", danach „Mach es hier").

- **`_dmarc.linguaflow.app` = `v=DMARC1; p=quarantine; rua=mailto:hello@linguaflow.app`** — nur `p` geändert, bewusst ohne `pct`, `adkim`/`aspf=s` und `ruf` (die strengen Werte aus dem Entwurf vom Juni bringen nichts und `ruf` wird kaum unterstützt). **Begründung:** Gefälschte Mails im Namen der Domain sollen im Spam landen; beide Versender bestehen DMARC (Google über SPF, DKIM laut Admin-Konsole aktiv; MailerLite laut Bericht vom 08.11. per DKIM `d=linguaflow.app`). Restrisiko: weitergeleitete Google-Mails, falls die DKIM-Signatur doch noch nicht mit der eigenen Domain erfolgt — Nachkontrolle über den nächsten DMARC-Bericht, Rückweg ist ein Eintrag.
- **DNS-Schreibzugriffe macht nur die Session, der Christian es ausdrücklich sagt.** Wird ein Schreibzugriff in einer Session abgelehnt, legt die Steuerungs-Session das Christian vor, statt es an ihrer Stelle zu tun.

## 2026-11-14 — DMARC geht auf `p=quarantine` (freigegeben, Umstellung steht noch aus)

Entschieden von Christian („Ja, ändern", 2026-11-14) nach der am 2026-10-26
gewählten Reihenfolge „erst Google prüfen".

- **Neuer Eintrag: `v=DMARC1; p=quarantine; rua=mailto:hello@linguaflow.app`** —
  nur `p` ändert sich. **Begründung:** Gefälschte Mails im Namen der Domain
  sollen im Spam landen; beide echten Versender bestehen DMARC (Google Workspace
  über SPF und laut Admin-Konsole über DKIM, MailerLite über DKIM laut
  Seznam-Bericht vom 08.11.; die Trial-Erinnerungen laufen über Google).
- **Verworfen:** der strengere Vorschlag vom Juni 2026 (`adkim=s`, `aspf=s`,
  `ruf`, eigene `dmarc@`-Adresse) — bringt keinen Schutzgewinn, MailerLite
  würde an `aspf=s` nichts ändern, hängt aber allein an DKIM; und `p=reject`
  (zu hart, solange kein Google-Bericht mit Domain-Signatur vorliegt).
- **Stand:** Am 2026-11-14 noch nicht im DNS (Schreibzugriff der Session
  abgelehnt). Umsetzung und Rückweg: `.claude/features/dmarc-erweitern.md`.

## 2026-10-26 — Anerkennung-Links ohne eigene Sprachfassung zeigen auf Englisch

Entschieden von Christian in der Session „Footer/RTL/Navi/DMARC" (ersetzt die
Entscheidung vom 2026-08, nach der diese Links auf die deutsche Seite zeigten).

- **Links auf `/zurueck-in-deinen-beruf/…` zeigen in den 29 Sprachen ohne
  eigene Cluster-Fassung (alles außer DE/EN/TR/UK/AR) auf
  `/en/zurueck-in-deinen-beruf/…`** — `adjust_html()` Schritt 2c, `else`-Zweig.
  **Begründung:** Einheitlich mit den Footer-Links auf Newsletter, Versionshistorie
  und Funktionen (seit 2026-10-25 auf `/en/`); Englisch ist laut Strategiebriefing
  die Verkehrssprache, und die englische Hub-Seite verlinkt TR/UK/AR.
  Verworfen: Option A (deutsche Seite lassen) — die Zielgruppe lernt zwar Deutsch,
  aber eine englische Seite ist für polnische, ungarische oder japanische Leser
  die zugänglichere Zwischenstation.
- Umsetzung ohne DeepL: Quellen unverändert, Bestand per `sed`
  (261 Dateien, 290 Links), Link-Checker 0 fehlende Ziele.

## 2026-10-26 — Arabisch: `dir="rtl"` am `<html>`, Methode-Seite setzt Richtung ausdrücklich

Umgesetzt in der Session „Footer/RTL/Navi/DMARC" (Auftrag von Christian).

- **Alle arabischen Seiten tragen `<html lang="ar" dir="rtl">`** — gesetzt von
  `adjust_html()` (Schritt 1b) für künftige Läufe, die bestehenden `ar/`-Seiten
  per `sed` nachgezogen. Nur Arabisch: Hebräisch ist keine Website-Sprache.
  **Begründung:** Ohne Schreibrichtung standen arabischer Fließtext und Layout
  linksbündig/spiegelverkehrt. Browser-Check in Desktop- und Handybreite:
  Navbar, Menü, Galerie, Lightbox, Preise, FAQ, Footer bleiben benutzbar —
  deshalb am `<html>` und nicht nur auf `<main>`.
- **Die Methode-Seite setzt die Richtung ihrer dynamischen Blöcke jetzt immer
  ausdrücklich** (`rtl ? 'rtl' : 'ltr'` statt nur `if (rtl) … = 'rtl'`),
  damit eine LTR-Ziel- oder Muttersprache auf der arabischen Seite nicht die
  Richtung vom `<html>` erbt. Gleiche drei Zeilen in Quelle und 33 Kopien,
  Cache-Hash nachgezogen (0 € DeepL). Alternative verworfen: CSS-Regel in
  `styles.css` nur für `[dir="rtl"]` — die Richtung gehört dorthin, wo die
  Sprache bekannt ist (ins Skript der Seite).

## 2026-10-25 — Sprachwahl-Blöcke gehen nicht mehr an DeepL

Entschieden von Christian in der Session „Search-Console-Umsetzung".

- **`deepl_translate()` ersetzt die Blöcke `i18n-hreflang`, `i18n-navswitcher`
  und `i18n-switcher` vor dem DeepL-Aufruf durch Platzhalter und setzt sie
  danach unverändert wieder ein** (wie schon bei `<script>`-Blöcken).
  **Begründung:** Sie enthalten nur Adressen, Flaggen und Sprachnamen,
  `adjust_html()` baut die Menüs ohnehin neu — trotzdem kosteten sie rund
  8.000 Zeichen pro Seite und Sprache. Die neue Aussprache-Seite hätte sonst
  geschätzt ~12,70 € statt ~7,95 € gekostet (freigegeben waren 8–10 €; tatsächlich verbraucht: 3,94 €); alle künftigen
  Läufe werden ~23 % billiger. Geprüft mit gemocktem DeepL: Ausgabe für
  index/hilfe/ratgeber/methode/Cluster/datenschutz byte-identisch zu vorher.
  `SCRIPT_VERSION` unverändert. Alternativen verworfen: 12,70 € freigeben
  (über Budget), Seite auf ein Fünftel kürzen (zu dünn zum Ranken).
- **Attribute (Meta-Description, og:/twitter:, alt) werden im Übersetzungslauf
  mitübersetzt** — nur Werte, die wörtlich in der deutschen Quelle stehen.
- **Schritt 7 ohne Font-Fallback und ohne kleineres Hero-Bild:** CLS ist heute
  0,02 (nicht mehr 0,12); nur `fetchpriority="high"` umgesetzt.
- **Auch `.pricing-cancellation` und `.pricing-note` dunkler (`#6b6b80`)** —
  gleiche Preis-Hinweistexte, gleiche Kontrastlücke wie die Untertitel.

## 2026-10-25 — Search-Console-Plan: Entscheidungen zur Umsetzung

Entschieden von Christian in der Session „Search Console Improvements" (Plan
`.claude/plan-search-console.md`, GSC-Zahlen vom 24.10.2026).

- **Meta-Description, og:/twitter:description und alt-Texte werden in allen
  33 Sprachen nachübersetzt** (~5–6 € DeepL) und künftig im Übersetzungslauf
  automatisch mitübersetzt. **Begründung:** DeepL im HTML-Modus lässt Attribute
  unangetastet, daher stand unter jedem fremdsprachigen Treffer deutscher Text;
  messbar an `/en/ratgeber-anerkennung…` (1.563 Impressionen, 0,9 % CTR).
  Umsetzung als eigenes Retrofit-Skript nach dem Muster von
  `retrofit-jsonld.py`, `SCRIPT_VERSION` bleibt.
- **Funktionen-Seite behält ihre acht Kacheln, aber ohne Link und ohne
  „Mehr erfahren".** Die Detailseiten `funktion-*.html` werden nicht gebaut.
  **Begründung:** Seit Wochen 404 im Live-Betrieb; die Seite hängt nur am Footer
  der Methode-Seite, Detailseiten rechtfertigen den Aufwand nicht.
- **Redirect-Stubs auch für `newsletter.html`, `was-ist-neu.html`, `agb.html`,
  `widerruf.html` in jedem Sprachordner** (→ `/en/…` bzw. `/…`), erzeugt per
  Skript `scripts/make-stubs.py`; zusätzlich Stubs für `/hilfe/`,
  `/unterstutzte-sprachen/`, `/en/linguaflow-video-bibliothek/`. Ergänzt die
  Entscheidung „Rechtstexte nur DE+EN" (2026-07-12): AGB und Widerruf gibt es
  weiterhin nur auf Deutsch. **Begründung:** Relative Footer-Links in 31
  Sprachversionen erzeugen sonst laufend neue 404-Einträge in der GSC.
- **„Enforce HTTPS" bei GitHub Pages wird per `gh api` gesetzt** (Freigabe
  Christian). **Begründung:** `http://` lieferte 200 statt 301; GSC listete
  `http://linguaflow.app/` als Alternativseite.
- **Neue Seite `aussprache.html` in allen 33 Sprachen** (~8–10 € DeepL), Text
  sprachneutral formuliert („deine Zielsprache"). **Begründung:** ~600
  Impressionen auf „aussprache verbessern app"-Suchen ohne passende Seite; der
  alte WordPress-Artikel leitet nur auf die Startseite um und wird künftig auf
  die neue Seite zeigen.
- **Markenfarbe Türkis bleibt**, trotz Kontrast 2,6:1 für Text; nur die grauen
  Preis-Untertitel werden dunkler. **Begründung:** Christians Design-Entscheidung.
- **www bleibt im WordPress.com-DNS** (Nameserver `ns1–3.wordpress.com`, kein
  Umzug zu Cloudflare); der `www`-CNAME wird von Christian auf `zuano.github.io`
  geändert, damit GitHub ein Zertifikat für `https://www` ausstellt. Fürs
  Tracking ist der DNS-Ort unerheblich (Cloudflare-Snippet zählt nach der
  Umleitung).
- **Agenten-Einsatz:** mechanische Schritte und Prüfungen an Subagenten mit
  Haiku/Sonnet, alles mit DeepL-Kosten, Inhalt oder Markenwording in der
  Hauptsession plus Review-Subagent (Opus) vor dem Push. Tabelle im Plan.

## 2026-10-05 — Galerie-Bilder pro Sprachversion

Entschieden von Christian im Grilling (Session „Website-Screenshots aktualisieren").

- **Jede Sprachversion zeigt die App in ihrer Oberflächensprache** (`img/screens/<sprache>/<ansicht>.webp`). Der Pfad im deutschen Original lautet `img/screens/de/`; `translate-site.py` (`adjust_html`, Schritt 2d) setzt beim Übersetzen den Ordner der Sprache ein. **Begründung:** Ein Franzose soll die App so sehen, wie er sie benutzen würde. Bilder tauschen geht künftig ohne DeepL-Kosten (gleiche Dateinamen, `scripts/build-screenshots.py` neu laufen lassen).
- **Plattform:** iOS, wo die iOS-App die Sprache hat; Android nur für et/nl/sl/sv. Deren fehlende Sprachwahl-Aufnahme → englisches iPhone-Bild.
- **Ersatzsprachen** (`SCREENSHOT_LANG`): en-gb→en, pt-br und pt-pt→pt (die App hat nur ein gemischtes Portugiesisch), zh-hant→zh (wie im App Store), th/vi→en (keine App-Oberfläche in diesen Sprachen).
- **Neueste Aufnahme je Ansicht und Sprache** (wie `build_all.py` der Store-Bilder). Bezahlseite ausgeschlossen (Dollar-Testpreise), leere Bibliothek vom 15.09. ersetzt durch Bibliothek/Buch lesen ab 22.09.
- **Nur WebP** für die Sprachbilder (ca. 20 MB statt ca. 300 MB mit PNG).
- **Beschreibungen sprachneutral**, weil die Bilder je Sprache ein anderes Sprachpaar zeigen (de lernt Französisch, alle anderen lernen Deutsch).

## 2026-08-28 — Interaktive Methoden-Erklärseite (`methode.html`): Grundsatzentscheidungen

Geplant in der Session „linguaflow-interactive-explanation" (Grilling-Runden 1+2,
alle Punkte von Christian entschieden). Details und Schritte: `.claude/plan-methode-seite.md`.

- **Audio wird vorab generiert, nicht zur Laufzeit.** Die Vorlese-Audios (Beispieltext
  je Zielsprache, Erklärtext je Muttersprache) entstehen einmalig per Skript über die
  Sprachsynthese-API (Muster: `functions/scripts/generateLearningPathAudio.mjs` im
  App-Backend, Endpunkt `with-timestamps` liefert Wort-Zeitstempel für die
  Karaoke-Hervorhebung). Die Website liefert nur statische MP3+JSON aus.
  **Begründung:** Ein API-Schlüssel im Browser wäre sofort stehlbar; ein Proxy-Server
  hätte laufende Kosten und widerspricht der statischen GitHub-Pages-Architektur.
  Nachteil (akzeptiert): Textänderungen erfordern Neu-Generierung per Skript.
  Der Anbieter der Sprachsynthese wird auf der Website weiterhin nicht genannt
  (Bestandsregel, nur „Muttersprachler-Qualität").
- **Volle Sprachpaar-Matrix: 33 × 32 = 1.056 Dekodierungen.** Muttersprache und
  Zielsprache kommen beide aus der kanonischen App-Sprachliste (die 33 Kacheln auf
  der Startseite, Quelle `AVAILABLE_LANGUAGES.md` im App-Repo; inkl. Hebräisch und
  Russisch, die keine Website-Ordner haben — die Muttersprache wird auf der Seite
  gewählt, nicht über den Sprachordner). Die 10 „nur-Quellsprache"-Sprachen der App
  (Google-Übersetzung, ohne Sprachausgabe) sind ausdrücklich NICHT dabei.
- **Dekodierungen entstehen über die App-eigene Dekodier-Pipeline** (Cloud Function
  `decodeText`, Claude-gestützt, inkl. Umschrift bei nicht-lateinischen Schriften),
  nicht über eine Website-eigene Nachbildung. **Begründung:** Die Website soll
  exakt zeigen, was die App liefert; Qualität und Format (w/t/r-Paare) sind dort
  bereits produktionserprobt. Einmalige KI-Kosten grob 10–20 €.
- **Ein erfundener Beispieltext statt Lernweg-Inhalt der App** (Christians Wunsch):
  4 kurze Sätze zum Thema „zurück in deinen Beruf dank Sprachkenntnissen" —
  universell, nicht berufsspezifisch. Deutscher Meistertext, per DeepL in die 33
  Zielsprachen übersetzt, dann je Paar dekodiert.
- **Alle Daten liegen im Website-Repo** (Dekodierungs-JSON, Audio, Zeitstempel;
  geschätzt 50–90 MB), nicht im Google-Cloud-Speicher der App. **Begründung:**
  Die Seite bleibt eigenständig lauffähig, unabhängig von Umbauten am App-Backend.
- **`methode.html` wird in alle 33 Website-Sprachen übersetzt** (reguläre
  Pipeline, einmalig 2–4 €), weil die Seite selbst 33 Muttersprachen bedient —
  eine nur-deutsche Hülle wäre unstimmig. Die interaktiven Inhalte liegen in
  eigenen JSON-Dateien und laufen NICHT durch DeepLs Seitenübersetzung
  (Inline-JS/Daten sind dort ohnehin geschützt).
- **Verlinkung von `index.html` per Cache-Trick** + Hand-Nachtrag in EN/EN-GB
  (Präzedenz: Galerie-Erweiterung 2026-08-16); restliche Sprachen beim nächsten
  ohnehin bezahlten index-Lauf. Spart ~27 € Sofortkosten.
- **Kein Erklär-Popup beim Wort-Antippen:** Tippen springt im Audio zu diesem Wort
  und spielt ab dort — exakt das App-Verhalten. Keine Level-Abfrage vor dem Start;
  Anfänger- und Fortgeschrittenen-Weg werden beide gezeigt. Eigenständige Seite,
  keine technische Vorleistung für das Free-Tool aus dem Marketing-Backlog.
- **Geprüft und verworfen:** `npx create-ai-eng-app` (Kurs-Kit für
  Next.js/Supabase-Apps; passt weder zur statischen Website noch zur
  Tutorial-Seite, würde CLAUDE.md/Settings des Repos umschreiben, UNLICENSED
  ohne einsehbares Repository).

## Rechtstexte nur Deutsch + Englisch (2026-07-12)

**Entscheidung:** Datenschutzerklärung, EULA und Impressum gibt es nur noch auf
Deutsch (verbindlich) und Englisch (Service). Die übrigen 32 Sprachversionen
sind Redirect-Stubs auf die englische Fassung. AGB und Widerruf waren schon
immer nur Deutsch.

**Begründung:**
- DeepL-Kosten: Jede Änderung an einem Rechtstext kostete vorher eine
  Neu-Übersetzung in 33 Sprachen; jetzt nur noch Englisch (Cent-Bereich).
- Rechtlich sauberer: Maschinell übersetzte Rechtstexte in 33 Sprachen sind
  eher Risiko als Nutzen. In den Quelldateien steht jetzt der Hinweis
  „rechtlich verbindlich ist die deutsche Fassung".
- SEO irrelevant: Google indexierte diese Seiten in den exotischen Sprachen
  ohnehin nicht (Search-Console-Befund vom 12.07.2026).

**Umsetzung:** `LEGAL_FILES` + `languages_for()` in `scripts/translate-site.py`
steuern das automatisch (Übersetzung, hreflang, Sprach-Switcher, Sitemap).

**Das bleibt so.** Nicht rückgängig machen, ohne Christian zu fragen. Neue
Rechtstexte, die nur DE+EN sein sollen, einfach in `LEGAL_FILES` eintragen.
Die Redirect-Stubs in den Sprachordnern (z. B. `/fr/eula.html`) NICHT löschen
(sonst 404s in Google) und NICHT von Hand „zurückübersetzen".

**Bekräftigt von Christian am 2026-11-03 (Web-Direktkauf):** Rechtstexte bleiben
NUR Deutsch + Englisch, nie mehr per DeepL in alle Sprachen. Gilt auch für die neuen
bzw. geänderten AGB, Widerruf und EULA sowie Kauf- (`pro/kaufen.html`) und Kündigungsseite
(`pro/kuendigen.html`). `en/agb.html` und `en/widerruf.html` werden von Hand an die
deutsche Fassung angepasst (nicht über `translate-site.py`).

**Umgesetzt am 2026-11-07:** `en/agb.html` und `en/widerruf.html` sind jetzt vollständige,
von Hand übersetzte englische Seiten (vorher Weiterleitungen auf die deutsche Fassung), mit
Hinweis „German version is legally binding“. Sie stehen NICHT in `SOURCE_FILES`/`LEGAL_FILES`
und nicht im Workflow-Trigger – kein Skript überschreibt sie; jede Änderung an `agb.html` bzw.
`widerruf.html` muss von Hand in die EN-Fassung nachgezogen werden. hreflang (de/en/x-default)
und Sprachwahl DE/EN stehen von Hand in allen vier Seiten; für die Sitemap wurden
`en/agb.html` und `en/widerruf.html` in `EXTRA_SITEMAP_PATHS` ergänzt. Die Stubs
`/<sprache>/agb.html` bzw. `/widerruf.html` der übrigen Sprachordner zeigen unverändert auf die
deutsche Fassung (so in `scripts/make-stubs.py` vorgesehen).

## „Was ist neu"-Seite (Changelog) nur Deutsch + Englisch (2026-08-04)

**Entscheidung:** Die neue Changelog-Seite `/was-ist-neu.html` gibt es nur auf
Deutsch (Quelle) und Englisch (`/en/was-ist-neu.html`). Gesteuert über
`DE_EN_ONLY_FILES` in `scripts/translate-site.py` (gleicher Mechanismus wie
`LEGAL_FILES`, aber eigenes Set, weil es kein Rechtstext ist).

**Begründung:**
- Die Seite wird bei jedem App-Release aktualisiert — 33 Sprachen wären bei
  jeder Änderung teuer, DE+EN kostet nur Cent-Beträge (Wunsch von Christian,
  Session 2026-08-04).
- Die Versionshistorie wurde aus dem Git-Verlauf des iOS-Projekts und den
  App-Store-Release-Notes rekonstruiert (`.claude/appstore/release-notes-v2.3*.md`
  und `release-status.md` im iOS-Projekt).

**Umsetzung:** Einträge beziehen sich auf iOS-Versionen (2.4, 2.3.1, 2.3, 2.0,
1.0), neueste zuerst. Bei jedem neuen Release oben einen Eintrag ergänzen.
Android-Einträge können später ergänzt werden (Android aktuell 1.4.2).

## 2026-09-08 — Eine Navigation für alle Seiten, Hamburger ab 1180 px, „Was ist neu" nur im Footer

**Entscheidung (Christian):** Alle Seiten zeigen dieselbe Navigation wie die Startseite
(Methode, Features, Sprachen, Anerkennung, Preise, Ratgeber, Hilfe, App herunterladen).
„Was ist neu" kommt nicht in die Nav (wäre der 8. Punkt und sprengt die Zeile), sondern
in den Footer jeder Seite. Weil 7 Punkte + Button + Sprachwahl erst ab ~1200 px in eine
Zeile passen, schaltet das Hamburger-Menü jetzt ab 1180 px statt 768 px (Tablets und
kleine Laptop-Fenster sehen das Hamburger-Menü).

**Begründung:** Vorher trug jede Seite eine eigene handkopierte Nav mit anderer Auswahl —
Menüpunkte „verschwanden" beim Seitenwechsel. Eine gemeinsame Kopfzeile per Include gibt
es in diesem statischen Setup nicht; die Regel „Nav-Block aus hilfe.html kopieren" plus
Prüfskript ersetzt sie. Die einmalige DeepL-Neuübersetzung der betroffenen Seiten
(ca. 80–120 €) wurde freigegeben, weil sie nebenbei den offenen JSON-LD-Nachrüstpunkt
für Startseite und Ratgeber erledigt.

**Außerdem:** `was-ist-neu.html` ist die plattformübergreifende Update-Historie (iOS +
Android je Eintrag) und wird ab jetzt von der Release-Session der Apps gepflegt
(Skill `app-release-api`, Schritt 7). In der App bleibt nur das aktuelle Release
(Lokalisierung in 31 Sprachen); ein Link „Alle Updates ansehen" führt hierher.

## 2026-08-21 — JSON-LD wird uebersetzt, Nachruestung statt Neuuebersetzung

**Entscheidung:** Die Schema-Textfelder (`name`, `text`, `description`,
`headline`) werden mitübersetzt; Struktur, URLs, Datumsangaben und
`Organization`-Knoten bleiben unangetastet. Inline-JavaScript wird weiterhin
komplett vor DeepL geschützt.
**Begründung:** Bei Seiten, die auf Zitierbarkeit durch Antwortmaschinen gebaut
sind, ist genau das Schema der Teil, der ausgelesen wird. Ein deutsches
FAQPage-Schema auf einer englischen Seite ist ein widersprüchliches Signal.

**Bei jedem Problem gilt die Rückfallebene:** unlesbares JSON, API-Fehler,
abweichende Antwortlänge oder ungültiges JSON nach dem Zusammenbauen führen zum
unveränderten deutschen Originalblock. Ein deutsches Schema ist unschön, ein
kaputtes wäre ein kritischer Fehler in der Search Console.

**Nachrüstung statt Neuübersetzung:** Für Seiten, die schon übersetzt sind,
tauscht `scripts/retrofit-jsonld.py` nur den Schema-Block aus. Eine
Neuübersetzung allein wegen des Schemas kostet den vollen Seitentext mit — bei
`hilfe.html` 25,95 € statt 7,35 €. Der zugehörige Workflow läuft nur manuell.

## 2026-08-21 — AEO-Cluster „Zurück in deinen Beruf" (Deutschland)

**Entscheidung:** Die drei Seiten aus `linguaflow-briefing.md` entstehen im
GitHub-Pages-Repo, nicht in WordPress. Das Briefing (Stand 19.08.2026) nimmt an,
linguaflow.app laufe auf WordPress.com Atomic (Blog-ID 242747314). Das trifft
nicht mehr zu: Die Domain zeigt per DNS auf GitHub Pages (185.199.108–111.153),
`server: GitHub.com`, `/wp-json/` und `/wp-admin/` antworten mit 404, und jeder
WordPress-Schreibzugriff scheitert, weil die REST-API über die Domain nicht mehr
erreichbar ist. WordPress wurde am 12.07.2026 abgelöst (siehe unten).
**Begründung:** Seiten in WordPress wären unter linguaflow.app nie sichtbar.

**Folgeentscheidungen:**
- **Verzeichnisstruktur statt flacher Dateien** (`zurueck-in-deinen-beruf/index.html`
  usw.), weil das Briefing die URLs mit Verzeichnispfad vorgibt und die
  Pillar-Cluster-Struktur davon lebt. Nebeneffekt: Die Seiten werden von
  `SOURCE_FILES` nicht erfasst und lösen keine DeepL-Kosten aus — dafür müssen
  ihre URLs über `EXTRA_SITEMAP_URLS` in der Sitemap gehalten werden.
- **llms.txt statt Yoast-Funktion.** Das Briefing verlangt, llms.txt über Yoast zu
  aktivieren. Ohne WordPress gibt es kein Yoast; die Datei liegt jetzt statisch im
  Repo und erfüllt denselben Zweck.
- **Meta-Tags statt Yoast-Feldern** für Title und Description, wie bei allen
  bestehenden Seiten.
- **FAQ offen sichtbar statt im Akkordeon.** Die Bestandsseiten verstecken
  FAQ-Antworten hinter `.faq-answer` (display:none). Da das Ziel Zitierbarkeit
  durch Antwortmaschinen ist, stehen die Antworten hier offen als H3 + Absatz.
- **Autor im Schema ist `Organization` (LinguaFlow e.U.), nicht `Person`.** Das
  Briefing empfiehlt ein Person-Schema mit `knowsAbout`. Es gibt aber keine reale
  Person mit einschlägiger Qualifikation, die genannt werden könnte — eine zu
  erfinden wäre eine Falschangabe. Umstellbar, sobald eine echte Fachautorin oder
  ein Fachautor benannt werden kann.
- **Sperrliste schlägt Faktenteil.** Briefing 5.4 nennt „ca. 2,5–4 Monate"
  Vorbereitungsdauer für die Kenntnisprüfung, Briefing 5.14 verbietet genau diese
  Angabe. Bei solchen Widersprüchen gilt die Sperrliste.
- **Nav-Label „Anerkennung"** statt „Zurück in deinen Beruf": Das lange Label
  brach die Navbar schon bei 1298 px um. Mit dem kurzen Label ist sie bis 800 px
  sauber (Hamburger greift erst bei ≤768 px). Im Footer steht weiterhin die
  ausgeschriebene Form.
- **Übersetzung: vier Sprachen statt 33.** Die Cluster-Seiten gehen nach EN, TR,
  UK und AR (`CLUSTER_LANG_CODES` in `translate-site.py`). Grund: Das Thema ist
  „Anerkennung in Deutschland"; relevant sind Englisch als Verkehrssprache und die
  Herkunftssprachen der Zielgruppe. 33 Sprachen hätten rund 87 € gekostet, vier
  kosten rund 10 €. Erweitern ist ein Einzeiler.
- **Pipeline auf Pfade statt Dateinamen umgestellt** statt die Seiten flach ins
  Wurzelverzeichnis zu legen. Die flache Variante wäre einfacher gewesen, hätte
  aber die vom Briefing vorgegebenen URLs zerstört. `rel_key()` liefert für
  Wurzeldateien denselben Schlüssel wie zuvor — der Übersetzungs-Cache bleibt
  dadurch vollständig gültig.
- **Landesbezug:** Diese Seiten behandeln **Deutschland** (BAMF, TVöD, Landes-
  ärztekammern, Bundesland-Matrix), der bestehende Ratgeber behandelt Österreich.
  Das ist auf beiden Seiten ausdrücklich gekennzeichnet, auch in der llms.txt.
  Österreichische Verfahren sind im Briefing nicht recherchiert und bräuchten
  eigene Seiten (Briefing Abschnitt 9, offene Entscheidung 5).

## 2026-12-09 — Frewert-Plan: zwei Punkte bewusst nicht umgesetzt, Ersatzschrift für CLS

- **Startseiten-Title bleibt** „LinguaFlow: App basierend auf der Birkenbihl-Methode“. Der Frewert-Plan schlug „Birkenbihl-App LinguaFlow …“ vor; das widerspricht der Entscheidung vom 2026-11-19 (keine Lizenz, Name nicht als Produktname). Änderung nur mit Christians ausdrücklichem OK.
- **Deutsche Quellen im Cluster bleiben** (BAMF, Ärzte Zeitung): Der Cluster „Zurück in deinen Beruf“ behandelt bewusst Deutschland (2026-08-21). Die Österreich-Ratgeber verlinken bereits AMS, ÖIF, oesterreich.gv.at.
- **Ersatzschrift „Inter Fallback“** (Arial mit Inters Maßen per `size-adjust`/`ascent-override`) in `styles.css` statt `font-display: optional`: Inter wird weiter sofort sichtbar, aber der Schriftwechsel verschiebt nichts mehr (Desktop-CLS 0,23 → 0).
- **Ratgeber-Datum ehrlich:** „Zuletzt aktualisiert: Juli 2026“ = letzter inhaltlicher Stand (spätere Commits nur Navigation/Schrift). Erst nach einer echten inhaltlichen Prüfung auf ein neueres Datum setzen.
- **Übersetzungen kleiner Textstücke selbst** (Methode-Title, Datumszeile in 33 Sprachen) per Cache-Trick statt DeepL-Neuübersetzung ganzer Seiten.

## 2026-11-19 — Birkenbihl nur noch erklärend, nicht im Produkt- oder Seitennamen

**Entscheidung:** Der Seitentitel der Startseite lautet „LinguaFlow: App basierend auf der Birkenbihl-Methode“. „Birkenbihl App“ und „Birkenbihl Decoder“ werden nicht mehr verwendet.
**Begründung:** Ashoka (Herr Ehrlich, Nachlassverwaltung) vergibt keine Lizenz (Telefonat 19.11.2026). Erlaubt ist die erklärende Nennung („basiert auf der Birkenbihl-Methode“), nicht der Name als Seiten- oder Produktname. Ob die Nennung im Seitentitel in Ordnung ist, blieb im Gespräch offen; Christian hat den Wortlaut festgelegt, Ehrlich liest die Seite gegen und meldet Einwände. Ersetzt die SEO-Abwägung vom 2026-07-10 (Titel „Birkenbihl App…“ bleibt).
**Nachteil:** voraussichtlich weniger Treffer bei der Suche nach „Birkenbihl App“.

## Frühere Entscheidungen (Kurzfassung, vor Einführung dieser Datei)

- Statische Website auf GitHub Pages, WordPress abgelöst; alte WordPress-URLs
  werden über Redirect-Stub-Ordner weitergeleitet (2026-07-12)
- Automatische Übersetzung in 33 Sprachen via DeepL API + GitHub Action mit
  Datei-Hash-Cache (`scripts/.translation-cache.json`); `SCRIPT_VERSION` nie
  ohne Grund erhöhen (~70 € Voll-Neuübersetzung)
- Markenwording: immer „inspiriert von der Birkenbihl-Methode"

## Schrift „Inter“ selbst gehostet statt Google Fonts (2026-11-03)

**Entscheidung:** Alle Seiten laden Inter aus `/fonts/fonts.css` (7 WOFF2-Dateien = die
Zeichensatz-Teile von Google: latin, latin-ext, cyrillic, cyrillic-ext, greek, greek-ext,
vietnamese; Lizenz SIL OFL, `fonts/OFL.txt`). Keine `<link>`-/preconnect-Zeilen zu
fonts.googleapis.com/fonts.gstatic.com mehr (Christians OK, Session „Rechtstexte Web-Direktkauf“).

**Begründung:** Beim Laden von Google-Servern bekommt Google die IP-Adresse der Besucher –
in Österreich 2022 Anlass einer Abmahnwelle (KI-Vorprüfung Nr. 40). Selbst gehostet fällt das weg.

**Regel:** Neue Seiten verwenden `<link rel="stylesheet" href="/fonts/fonts.css">`, nie wieder
Google Fonts. Prüfen: `grep -rlE "fonts\.(googleapis|gstatic)" --include='*.html' .` → 0 Treffer.

## Direktkauf: Paddle automatisch + Überweisung per Mail (2026-11-14)

**Entscheidung (Christian):** Der Web-Direktkauf startet mit Paddle als normalem, automatischem Weg.
Zusätzlich steht auf `pro/kaufen.html` eine Zeile für Überweisung per Mail (hello@linguaflow.app);
diese Käufe werden von Hand freigeschaltet. Kein eigenes Kontaktformular, nur ein Mail-Link.

**Begründung:** Paddle kostet ca. 5 % + 0,50 $ je Kauf (weniger als die 15 % der Stores) und braucht
keine Handarbeit; jede Wartezeit auf eine Antwort kostet Käufe. Die Mail-Zeile fängt die ab, die
nicht mit Karte/Apple Pay/Google Pay zahlen wollen. Formulierung „in der Regel innerhalb von 24 Stunden“
statt „24 Stunden, 7 Tage die Woche“ – kein festes Versprechen für Urlaub/Feiertage.

