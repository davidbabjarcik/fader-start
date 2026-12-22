# Zmeny

Formát vychádza z [Keep a Changelog](https://keepachangelog.com/sk/1.1.0/).

## [0.1.3] – 2026-12-22

### Pridané
- „Skontrolovať aktualizácie“ v menu pri ikone: po potvrdení stiahne novšiu verziu z GitHub Releases, overí SHA-256, vymení súbory a reštartuje appku. `config.json` ostáva.
- `FaderStart-test.exe --check-update`.

## [0.1.2] – 2026-12-16

### Pridané
- V menu pri ikone prepínač „Fader start zapnutý“ (zaškrtávacie políčko nad „Koniec“): po vypnutí appka ďalej číta Numato, ale nič neposiela do Traktora. Ikona je vtedy sivá. Po reštarte appky je opäť zapnutý.

### Opravené
- `FaderStart-test.exe --version` a `--help` už nečakajú na Enter.

## [0.1.1] – 2026-12-15

### Pridané
- Voľba `active_level` (`"low"` / `"high"`) v `config.json` pre signály s aktívnou vysokou úrovňou.
- README: krok „zmeraj napätie pred zapojením“ (ochrana vstupov Numata pred záporným alebo príliš vysokým napätím).
- Podpis „Made by Lampa for Radio9 2026“ v README, menu pri ikone a testovacom režime.

## [0.1.0] – 2026-12-15

Prvé vydanie. Otestované na simulovanom Numate a v unit testoch, **na reálnom hardvéri (Numato, pult Sonifex S2, Traktor) ešte nie**.

### Pridané
- Čítanie 8 IO z Numato USBGPIO8: automatické nájdenie podľa VID 0x2A19, autodetekcia formátu indexu (`0` / `000`) aj podpory `gpio readall`, automatické opätovné pripojenie po odpojení kábla.
- 4 kanály (modul → deck A–D), každý so svojím START a STOP IO a MIDI CC (predvolene 20–23). Zostupná hrana 1→0 s debounce, funguje pri START impulze aj trvalom START.
- MIDI cez virtuálny port (loopMIDI): Play = CC 127, Pause = CC 0.
- Jeden `config.json` s kontrolou (duplicitné IO/CC/decky), kanál sa dá vypnúť.
- Testovací režim (`FaderStart-test.exe`) so živým výpisom IO0–IO7, bez posielania MIDI; `--simulate`, `--list-ports`, `--midi-test`.
- Ikona v tray (stav Numata, MIDI a 4 deckov), log s časom (`fader_start.log`), ochrana pred dvojitým spustením.
- Voliteľné spustenie Traktora až po objavení MIDI portu.
- `install.ps1` / `uninstall.ps1` (Plánovač úloh, pri prihlásení, oneskorenie 10 s), `build.ps1` (PyInstaller).
- README po slovensky so zapojením, inštaláciou a riešením problémov.

### Známe obmedzenia
- Súbor `.tsi` pre Traktor zatiaľ nie je, mapovanie sa robí ručne podľa README.
- Poradie bitov pri `gpio readall` sa pri všetkých IO v 1 nedá rozlíšiť; appka ho overí porovnaním s čítaním po jednom pri prvom nesymetrickom stave (prvý stlačený fader).
