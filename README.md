# DC Flight Club 47 – Website

Öffentliche Vereinsseite unter https://flightclub47.de. Der Mitgliederbereich (App) liegt im Repo `fightclub-dart-tracker`.

## So funktioniert es
- `build.py` erzeugt die fertigen Seiten im Ordner `_site/`.
- Spielplan, Ergebnisse, Tabelle und Bestleistungen kommen beim Bauen live aus Supabase (3K-Daten). Ohne Verbindung wird `data/snapshot.json` genutzt.
- Mannschaft: `data/team.json` (nur aktive Mitglieder, Fotos in `assets/img/team/`).
- Vereinsangaben, Training, Impressum: `data/club.json`. Fehlende Angaben erscheinen gelb markiert und werden beim Bauen gemeldet.
- GitHub Actions baut die Seite bei jedem Push, jeden Morgen und an Spieltagswochenenden neu (`.github/workflows/deploy.yml`).

## Lokal ansehen
`python build.py` ausführen und dann `vorschau.bat` starten (http://localhost:8048).
