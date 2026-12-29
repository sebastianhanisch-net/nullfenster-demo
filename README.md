# Nullfenster: warum oft die Frage „besser als das Beste bisher?“ reicht – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-nullfenster-demo.streamlit.app/)**

Teil der Reihe **Schachengine** („Konzepte“) für die Website „Sebastian Hanisch – Operations Research und Machine Learning“. Die Reihe baut
eine kleine Engine Stück für Stück auf. Hier geht es um die Frage, **wie genau** die Suche einen Zug überhaupt wissen muss.

## Warum dieses Problem

Eine Schachsuche braucht am Ende nur den **besten** Zug. Für alle anderen genügt der Beweis, dass sie nicht besser sind. **Kernfrage:** Warum reicht
oft die Ja-Nein-Frage „besser als das Beste bisher?“, und was bringt das?

## Modell

**Alpha-Beta** sucht mit einem **Fenster** aus zwei Grenzen (Alpha: was die Seite am Zug schon sicher hat; Beta: was der Gegner ihr höchstens lässt).
Die **Nullfenster-Suche** (PVS, *Principal Variation Search*) sucht nur den ersten Zug mit weitem Fenster und jeden weiteren mit einem Fenster ohne
Platz zwischen den Grenzen. Nur wenn die Antwort Ja ist, folgt eine **Nachsuche**. Das **Aspirationsfenster** beginnt ab Tiefe 4 mit dem Wert der
vorigen Tiefe ±0,4 Bauern und sucht neu, wenn der Wert außerhalb liegt. Einzelheiten im Expander „📐 Mathematische Formulierung“.

## Methodik

- **Rechenkern** `schachkern` in Rust, derselbe wie in den anderen Demos der Reihe. Die App rechnet mit Ruhesuche, Zugsortierung und Bewertung
  von Hand, **ohne** Stellungstabelle und ohne Beschneiden: So ändern die Fenster am Wert nichts, nur an der Knotenzahl (bei Gleichstand kann ein
  anderer, gleich guter Zug herauskommen).
- **Zweiter Rechenweg** in Python (`tests/schach_ref.py`, dazu eine Alpha-Beta-Suche im Orakeltest), nur für die Tests.

## Befunde (gemessen, keine Behauptungen)

**Von Hand** (Preset „Erster Zug schlecht“, Stellung „Bauer mit Gabel dahinter“, Tiefe 2): Der erste Zug Db2×c3 ist −3,58 wert. Kg1–f1 wird nur
gefragt „besser als −3,58?“ und die Antwort ist nein (höchstens −6,51): fertig. Db2–a1 antwortet ja (mindestens +2,79) und wird nachgesucht: genau
+2,79. Von 22 späteren Zügen werden hier sechs nachgesucht, die Suche braucht 322 statt 218 Knoten.

**Wie viele Knoten spart das Nullfenster?** 200 Stellungen nach je sechs zufälligen, ungefähr ausgeglichenen Eröffnungszügen; Knoten mit allen
flacheren Tiefen davor, ohne Stellungstabelle. „Faktor“: Median von Alpha-Beta-Knoten durch Nullfenster-Knoten je Stellung; „teurer“: Stellungen, in
denen das Nullfenster mehr Knoten braucht. Der Wert war in allen 200 Stellungen und allen Tiefen gleich.

| Sortierung | Tiefe | Alpha-Beta | Nullfenster | Faktor | teurer |
|---|---|---|---|---|---|
| ja | 1 | 9.307 | 10.015 | 0,91 | 176 |
| ja | 2 | 58.638 | 58.935 | 0,99 | 107 |
| ja | 3 | 370.125 | 356.313 | 1,01 | 92 |
| ja | 4 | 1.938.593 | 1.678.851 | 1,11 | 50 |
| ja | 5 | 11.418.177 | 8.989.626 | 1,20 | 29 |
| nein | 1 | 10.438 | 11.516 | 0,91 | 189 |
| nein | 2 | 105.132 | 81.535 | 1,19 | 40 |
| nein | 3 | 1.137.725 | 850.912 | 1,30 | 15 |
| nein | 4 | 14.660.793 | 7.217.163 | 1,78 | 1 |
| ja, ohne Ruhesuche | 1 | 5.345 | 5.615 | 0,96 | 120 |
| ja, ohne Ruhesuche | 2 | 27.299 | 33.830 | 0,92 | 185 |
| ja, ohne Ruhesuche | 3 | 259.176 | 270.030 | 0,93 | 140 |
| ja, ohne Ruhesuche | 4 | 1.302.232 | 1.464.885 | 0,90 | 161 |

- **Ohne Sortierung** ist die Ersparnis hier ab Tiefe 2 **größer**, nicht kleiner (Tiefe 4: Faktor 1,78 statt 1,11). Nachgesucht wird dabei rund
  viermal so oft (22.563 statt 5.553 Nachsuchen), die Knotenzahl ist aber auch rund viermal so groß. Erwartet war das Gegenteil.
- **Ohne Ruhesuche** kostet das Nullfenster in diesen Tiefen im Median mehr, als es spart.
- **Woher die Ersparnis kommt** (mit Sortierung, Tiefe 5): In der Ruhesuche 8.041.096 statt 10.444.735 Knoten (−23 %), in der Hauptsuche 948.530
  statt 973.442 (−3 %).
- Mit Stellungstabelle (wie in der Demo „Stellungen merken“) ist die Ersparnis bei Tiefe 5 kleiner (Faktor im Median 1,08); der Wert war auch dort in allen 200 Stellungen gleich.

**Aspirationsfenster** (dieselben Stellungen, mit Sortierung, ohne Tabelle):

| Tiefe | volles Fenster | Aspiration | beide | neu gesucht |
|---|---|---|---|---|
| 4 | 1.938.593 | 1.611.337 | 1.641.663 | 1 |
| 5 | 11.418.177 | 8.464.292 | 8.736.975 | 2 |

**Was bringt es im Spiel?** Je 200 Eröffnungen mit getauschten Farben (400 Partien), feste Knotenzahl je Zug für beide Seiten. Elo-Unterschied aus
Sicht der Engine mit der Technik gegen dieselbe Engine ohne sie, mit 95-%-Bereich. „Stand“: Ruhesuche, Zugsortierung, Stellungstabelle, Bewertung.
„Voll“: die Suchtechniken der Reihe mit der Bewertung von Hand, ohne gelernte Gewichte und ohne Netz (dazu Nullfenster, Aspiration, Null-Zug,
Beschneiden, Kürzen später Züge, Schachverlängerung, Abtauschwert).

| Vergleich (mit gegen ohne) | Knoten je Zug | Siege / Remis / Niederlagen | Elo (95-%-Bereich) |
|---|---|---|---|
| Stand, Nullfenster | 8.000 | 166 / 64 / 170 | −3 (−31 bis +24) |
| Stand, Aspiration | 8.000 | 166 / 74 / 160 | +5 (−17 bis +27) |
| Voll, Nullfenster | 8.000 | 139 / 99 / 162 | −20 (−49 bis +9) |
| Voll, Aspiration | 8.000 | 187 / 89 / 124 | +55 (+27 bis +85) |
| Voll, Nullfenster | 50.000 | 106 / 152 / 142 | −31 (−57 bis −6) |

Das Nullfenster war in keinem dieser Vergleiche nachweisbar stärker, in der vollen Engine bei 50.000 Knoten je Zug war es schwächer.
Das Aspirationsfenster brachte in der vollen Engine bei 8.000 Knoten je Zug einen nachweisbaren Gewinn, im Stand der Reihe nicht.

**Woran liegt es in der vollen Engine?** Vermutung: Das Nullfenster setzt überall enge Grenzen, deshalb greifen das Abschneiden „schon weit über der
oberen Grenze“ und der Null-Zug (einmal nicht ziehen) öfter, und die Suche übersieht mehr. Gemessen über dieselben 200 Stellungen, ohne / mit
Nullfenster („je 1.000“: Häufigkeit je 1.000 Knoten):

| Lauf | Knoten | erreichte Tiefe | weit drüber je 1.000 | Null-Zug je 1.000 |
|---|---|---|---|---|
| Tiefe 7 | 2.842.547 / 2.793.166 | 7,00 / 7,00 | 44,2 / 45,7 | 9,2 / 11,0 |
| Tiefe 9 | 13.579.429 / 12.993.470 | 9,00 / 9,00 | 72,5 / 74,3 | 14,9 / 17,4 |
| 8.000 Knoten | 1.600.267 / 1.600.335 | 5,96 / 6,00 | 41,4 / 41,6 | 8,2 / 9,5 |
| 50.000 Knoten | 10.000.310 / 10.000.363 | 8,29 / 8,30 | 69,6 / 72,0 | 15,1 / 17,5 |

Je Knoten wird der Null-Zug mit Nullfenster 1,16- bis 1,19-mal so oft versucht, „weit drüber“ greift fast gleich oft (1,01- bis 1,04-mal). In der vollen
Engine spart das Nullfenster zudem kaum Knoten (bei Tiefe 9 4 % weniger), bei fester Knotenzahl kommt die Suche praktisch gleich tief.

Gegenprobe bei fester Tiefe 5: Eine Suche ohne Null-Zug, Beschneiden und Kürzen (Abtauschwert und Schachverlängerung bleiben) bewertet den von der
vollen Engine gewählten Zug in 88 (mit Nullfenster) bzw. 93 (ohne) der 200 Stellungen schlechter als ihren eigenen besten, über alle 200
Stellungen gemittelt um 0,05 bzw. 0,06 Bauern, in keiner Stellung um einen halben Bauern oder mehr. Nach diesem Maß wird die volle Engine bei
Tiefe 5 durch das Nullfenster hier nicht ungenauer.

**Partien ohne diese Abkürzungen** (Nullfenster gegen volles Fenster, sonst wie oben):

| Vergleich (mit gegen ohne) | Knoten je Zug | Siege / Remis / Niederlagen | Elo (95-%-Bereich) |
|---|---|---|---|
| Voll ohne Null-Zug und Beschneiden, Nullfenster | 8.000 | 136 / 116 / 148 | −10 (−37 bis +16) |
| Voll ohne Null-Zug, Beschneiden und Kürzen, Nullfenster | 8.000 | 165 / 68 / 167 | −2 (−23 bis +20) |
| Voll ohne Null-Zug und Beschneiden, Nullfenster | 50.000 | 137 / 123 / 140 | −3 (−29 bis +24) |

Ohne Null-Zug und Beschneiden misst das Nullfenster bei 50.000 Knoten −3 Elo (−29 bis +24, nicht nachweisbar), in der vollen Engine −31 Elo (−57 bis −6, schwächer). Die Fehlerbereiche überschneiden sich: Dass der Verlust in der vollen Engine von diesen Abkürzungen kommt, ist damit **nicht belegt**. Es bleibt eine Vermutung.

Alle Messreihen erzeugt `python tools/messen.py`; `tests/test_claims.py` prüft die Zahlen.

## Ehrliche Grenzen

- Die Zahlen gelten für diese Engine, diese Bewertung, diese 200 Eröffnungen und die genannten Tiefen und Knotenzahlen.
- Der 95-%-Bereich ist bei 400 Partien hier rund ±20 bis ±30 Elo breit; kleinere Unterschiede lassen sich damit meist nicht nachweisen. Wo
  „nicht nachweisbar“ steht, ist weder Nutzen noch Schaden belegt.
- Es sind acht Vergleiche mit je einem 95-%-Bereich: Dass einer davon nur zufällig die Null ausschließt, ist möglich.
- Eine Verfeinerung, die Marsland beschreibt (nach Reinefeld: nur nachsuchen, wenn die Resttiefe über 2 liegt), hat der Kern nicht. Ob sie die
  Mehrkosten bei Tiefe 1 und 2 verringert, ist nicht gemessen.
- Die Nullfenster-Antworten sind Schranken: „höchstens −0,06“ heißt nicht, dass der Zug genau so viel wert ist.

## Verifikation

- **Orakel:** Die Werte mit Nullfenster und Aspirationsfenster stimmen an kleinen Stellungen mit einer unabhängigen Suche in Python überein
  (Materialzählung, Tiefe 1 bis 4); an ausgewählten Stellungen wird jede Frage an der Wurzel gegen den wahren Wert des Zugs geprüft
  (`tests/test_oracle_nullfenster.py`). Mit der Bewertung der App stimmt der Wert mit und ohne Fenster an allen Stellungen der App bei Tiefe
  1 bis 4 mit dem vollen Fenster überein.
- **Partien:** Die Elo-Werte werden aus den gespeicherten Ergebnissen je Eröffnung neu berechnet; ein Teil der Partien wird im Test neu gespielt
  und muss dieselben Ergebnisse liefern.
- **Oberfläche:** AppTest für jede Stellung, jedes Preset, jeden Knopf, Spielen bis zum Matt und den Permalink.

## Quellen

- T. A. Marsland, *A Review of Game-Tree Pruning*, ICCA Journal 9(1), 1986: Nullfenster-Suche und PVS; billiger zu zeigen, dass ein Teilbaum
  schlechter ist, als seinen Wert zu bestimmen; in seinem Vergleich mit schrittweisem Vertiefen war PVS dem Aspirationsfenster überlegen.
- [Stockfish, search.cpp](https://github.com/official-stockfish/Stockfish/blob/bdd7e18ed883af61cb429931b0ee4e4a908ec05c/src/search.cpp): volles
  Fenster nur für den ersten Zug eines Knotens der Hauptvariante und erneut, wenn das Nullfenster Ja sagt, sonst Nullfenster; das Aspirationsfenster wird bei
  Fehlversuchen breiter.
- Schachfiguren: Satz „cburnett“ von Colin M.L. Burnett, der Standard auf Lichess, genutzt unter BSD-Lizenz
  ([figuren/LICENSE.txt](figuren/LICENSE.txt)).

## Dateistruktur

| Datei | Zweck |
|---|---|
| `app.py` | Streamlit-App |
| `nuf_algorithm.py` | Anbindung an den Rechenkern |
| `nuf_constants.py` | Stellungen, Regler, Presets, Mess-Einstellungen |
| `nuf_evaluation.py` | Texte zu Fenstern, Verdikte, Elo-Rechnung, Messreihen lesen |
| `nuf_presets.py`, `nuf_layout.py`, `nuf_visualization.py` | Permalink und Presets, fester Kopf, Diagramm |
| `schach_brett.py`, `schach_pdf.py`, `schach_wert.py` | Brett, Zugschreibweise, PDF, Werte als Text |
| `tools/messen.py`, `messung/` | Messreihen und ihre Ergebnisse |
| `figuren/` | die zwölf Figuren als SVG, mit Lizenz |
| `modul_frisch.py` | lädt geänderte Hilfsmodule in der Cloud neu |
| `tests/` | Tests, darin `schach_ref.py` als zweiter Rechenweg |

## Bewusst nicht umgesetzt

Das stufenweise Öffnen des Aspirationsfensters (bei Fehlversuch wird sofort mit vollem Fenster gesucht), die Nachsuch-Verfeinerung nach Reinefeld
und eigene Stellungen als FEN.

## Lokal ausführen

Der Rechenkern kommt unter Linux als fertiges Wheel aus `requirements.txt`. Unter Windows und macOS vorher aus den Quellen des Kerns bauen
(Rust und maturin nötig).

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Gebaut mit Streamlit, Plotly und Rust.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
