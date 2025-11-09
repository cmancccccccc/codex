# Virtual CC Manager

Eine portable Tkinter-Anwendung zur Generierung, Validierung, Verschlüsselung und sicheren Ablage virtueller Kreditkarten-Datensätze.

## Funktionen

- Erstellung virtueller Karten per Knopfdruck (16-stellige Nummer mit optionaler Luhn-Prüfung, Ablaufdatum, CVC, eindeutige ID).
- Validierung eingegebener Daten (Format, Luhn-Prüfung, Ablaufdatum gegen das aktuelle Datum).
- 3DES-Verschlüsselung (MasterCard-konform) der Datensätze sowie sichere Speicherung im verschlüsselten JSON-Container.
- Optionale Erweiterung durch zusätzliche Skripte, die aus einem gebündelten RAR-Archiv geladen werden können.
- Zentrales Logging in `data/app.log`.

## Projektstruktur

```
resources/            # Bündelbare Zusatzressourcen (z. B. RAR-Archiv)
src/
  app.py              # Tkinter-Einstiegspunkt
  cc_generation.py    # Generator- und Validierungslogik
  encryption.py       # 3DES-Helfer
  rar_loader.py       # Dynamisches Nachladen aus RAR-Archiven
  storage.py          # Verschlüsselter Speicherlayer
data/
  cc_store.enc        # (wird zur Laufzeit erzeugt)
  app.log             # Laufzeitprotokoll (wird erzeugt)
requirements.txt      # Python-Abhängigkeiten
build.py              # PyInstaller-Build-Skript
```

## Voraussetzungen

- Python 3.10 oder neuer
- Abhängigkeiten aus `requirements.txt` installieren:

  ```bash
  python -m venv .venv
  source .venv/bin/activate  # unter Windows: .venv\\Scripts\\activate
  pip install -r requirements.txt
  ```

- Das Paket `rarfile` benötigt einen externen Entpacker (`unrar` oder `bsdtar`).
  - Unter Linux/macOS reicht in der Regel ein installiertes `unrar` oder `bsdtar` im `PATH`.
  - Unter Windows muss eine kompatible `unrar.exe` oder `bsdtar.exe` vorhanden sein. Der Pfad kann bei Bedarf in `src/rar_loader.ensure_rar_tool_available` ergänzt oder gemeinsam mit der Anwendung ausgeliefert werden (z. B. Ablage in `resources/`).

## Nutzung

1. Anwendung starten:

   ```bash
   python -m src.app
   ```

2. Karte erstellen oder Daten manuell eingeben.
3. Mit „Validieren“ auf Konsistenz prüfen.
4. Über „Verschlüsseln“ speichern. Es wird ein 16- oder 24-Zeichen langer Schlüssel abgefragt. Dieser wird **nicht** persistiert, daher muss er beim Entschlüsseln erneut eingegeben werden.
5. „Entschlüsseln“ lädt die gespeicherten Datensätze und zeigt den zuletzt gespeicherten Eintrag an. Felder werden nach erfolgreicher Speicherung geleert, um sensible Daten zu minimieren.

### RAR-Erweiterungen

- Zusätzliche Skripte können als `.py`-Dateien in `resources/extra_scripts.rar` gebündelt werden.
- Beim Start prüft die Anwendung, ob das Archiv verfügbar und nicht leer ist; erfolgreiche Importe werden geloggt.
- Fehler (z. B. beschädigtes Archiv oder Passwortschutz) werden im Statusbereich und im Log protokolliert, ohne die Anwendung zu beenden.

## Sicherheitshinweise

- Schlüssel niemals im Klartext hinterlegen. Bewahren Sie ihn getrennt auf und übermitteln Sie ihn nicht über unsichere Kanäle.
- Verschlüsselte Datensätze liegen in `data/cc_store.enc`. Dieses Verzeichnis benötigt Schreibrechte.
- Logdateien enthalten keine sensiblen Kartendaten, dokumentieren jedoch Fehlerzustände. Bei Bedarf regelmäßige Rotation einplanen.
- RAR-Archive werden nur temporär extrahiert (`tempfile.TemporaryDirectory`). Nach der Nutzung werden temporäre Daten gelöscht.

## Tests

- Unit-Tests liegen im Verzeichnis `tests/` und werden mit `pytest` ausgeführt.
- Statische Analysen können z. B. mit `ruff` und `mypy` durchgeführt werden (Konfiguration nicht enthalten).

```bash
pytest
```

## Paketierung mit PyInstaller

1. Abhängigkeiten installieren (siehe oben) und ggf. PyInstaller ergänzen (`pip install pyinstaller`).
2. Build-Skript ausführen:

   ```bash
   python build.py
   ```

3. Das erzeugte portable Artefakt befindet sich im Ordner `dist/VirtualCCManager`. Testen Sie die ausführbare Datei auf einem System ohne Python-Installation.
4. Beim Start aus dem Bundle werden Ressourcen über `sys._MEIPASS` aufgelöst; Pfade sind entsprechend vorbereitet.

## Haftungsausschluss

Die Anwendung dient ausschließlich Demonstrations- und Testzwecken. Der Einsatz mit realen Kreditkarten ist untersagt. Verantwortungsvoller Umgang mit generierten Daten liegt beim Anwender.
