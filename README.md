<p align="center">
  <img src="assets/banner.png" alt="Rádio 9" width="640">
</p>

<h1 align="center">Fader Start</h1>

<p align="center">
Vytiahni fader + ON na pulte Sonifex S2 a deck v Traktore začne hrať.<br>
Stiahni fader alebo vypni ON a deck sa zastaví. Pre 4 decky, bez klávesov, cez MIDI.
</p>

---

## 1. Čo to robí

Štúdio Rádia9 (študentské rádio TUKE) má v Traktore 4 decky a každý ide do vlastného kanála na mixpulte Sonifex S2. Moduly S2-CDS/CDSE majú vzadu konektor **REMOTES**, ktorý pri zdvihnutí fadera (a zapnutom ON) sepne optočlen START a pri stiahnutí STOP. Numato USBGPIO8 tieto signály prečíta cez USB a táto appka z nich pošle MIDI príkaz Play/Pause do Traktora cez virtuálny MIDI port (loopMIDI). Funguje to aj vtedy, keď okno Traktora nie je aktívne.

```
 Sonifex S2 (4 moduly)        Numato USBGPIO8           PC (Windows)
 REMOTES D9  ──kábel──►  IO0…IO7 ──USB──►  FaderStart.exe ──MIDI──► loopMIDI ──► Traktor
 START / STOP                                (ikona v tray)                      Deck A–D
```

## 2. Čo treba kúpiť / mať

| Počet | Položka | Poznámka |
|---|---|---|
| 1 | **Numato Lab 8 Channel USB GPIO (USBGPIO8, SKU GP80001)** | starší model s PIC, v systéme sa tvári ako sériový port |
| 1 | USB kábel A–B | zástrčka B (štvorcová) ide do Numata |
| 4 | **D-sub 9 female (zásuvka), letovací** + krytky | do konektorov REMOTES (na moduloch sú kolíky) |
| 8 | odpor **10 kΩ** (pull-up) | po jednom na každý IO |
| – | kábel, 3 žily na kanál (štvorica tienených káblov alebo jeden viacžilový) | pre vzdialenosť pult – PC |
| – | spájka, zmršťovacie bužírky, malá prototypová doštička | na odpory a spoločnú zem |
| 1 | PC s Windows 10/11, **Traktor Pro**, zvuková karta s aspoň 4 stereo výstupmi | každý deck má vlastný výstup do vlastného kanála pultu |

> Aj keď sa Numato predáva aj ako verzia „s analógovými vstupmi“, appka používa iba digitálne čítanie IO0–IO7.

## 3. Zapojenie

### 3.0 Pred prvým zapojením: zmeraj napätie (nepreskakuj)

Numato má 5 V TTL vstupy. **Záporné napätie alebo viac ako 5 V na vstupe ho môže zničiť.** Údaje v tejto príručke vychádzajú z manuálu Sonifexu (pin 1 a 3 sú kolektory optočlenov, pin 2 spoločný emitor), no skutočný pult si over multimetrom skôr, než k nemu Numato pripojíš:

1. Nastav multimeter na jednosmerné napätie (DC V). Čierny hrot na **pin 2**, červený postupne na **pin 1** a **pin 3**.
2. Odmeraj v pokoji (fader dole) aj pri vytiahnutom fadere so zapnutým ON.
3. Zapíš si hodnoty (pokoj / fader hore + ON) pre pin 1 aj pin 3.
4. Podľa výsledku:
   - **Nameráš približne 0 V alebo nestabilné hodnoty bez jasného napätia:** je to otvorený kolektor optočlenu, ako udáva manuál. Zapoj podľa schémy nižšie s pull-upmi.
   - **Nameráš jasný logický signál 0 až 5 V:** pripojiť sa dá priamo. Ak je zopnutie **vyššia úroveň**, nastav v `config.json` `"active_level": "high"`.
   - **Nameráš záporné napätie (napr. −5 V) alebo viac ako 5 V:** **Numato nepripájaj.** Treba prevod úrovní (delič, optočlen alebo tranzistor) a zapojenie najprv rozmyslieť.

### 3.1 Tabuľka 4 kanálov

| Kanál pultu | Deck v Traktore | D9 pin START | D9 pin STOP | D9 pin spoločný | Numato: START | Numato: STOP | MIDI CC |
|---|---|---|---|---|---|---|---|
| modul 1 | **A** | 1 | 3 | 2 | **IO0** | **IO1** | 20 |
| modul 2 | **B** | 1 | 3 | 2 | **IO2** | **IO3** | 21 |
| modul 3 | **C** | 1 | 3 | 2 | **IO4** | **IO5** | 22 |
| modul 4 | **D** | 1 | 3 | 2 | **IO6** | **IO7** | 23 |

- **Pin 2 zo všetkých 4 konektorov** sa spojí a ide na **GND** Numata.
- **Pin 7 (0V logic) a piny 8, 9 (GPIO) sa nepoužívajú.**
- **Ak niektorý deck ide do vstupu INPUT 2 modulu**, použi namiesto 1/2/3 piny **4 (START), 5 (spoločný), 6 (STOP)**. Do Numata ide všetko rovnako.

### 3.2 Schéma jedného kanála

Výstupy REMOTES sú kolektory NPN optočlenov (galvanicky oddelené). Keď optočlen zopne, stiahne IO na GND.

```
                              Numato USBGPIO8
                                 VDD (5 V) ──────┬───────────┐
                                                 │           │
                                              10 kΩ        10 kΩ
                                                 │           │
 Sonifex S2, modul, REMOTES (D9)                 │           │
 ┌────────────────────────────┐                  │           │
 │ pin 1  Line 1 START  (C) ──┼──────────────────┴── IO0     │
 │ pin 3  Line 1 STOP   (C) ──┼──────────────────────────────┴── IO1
 │ pin 2  spoločný emitor (E) ┼───────────────────── GND
 └────────────────────────────┘
 pokoj: IO = 1 (pull-up 10 kΩ)     optočlen zopnutý: IO = 0 (cez emitor na GND)
```

Tie isté 3 vodiče opakuj pre ďalšie moduly, len na ďalšie dvojice IO (IO2/IO3, IO4/IO5, IO6/IO7). GND zo všetkých štyroch pinov 2 spoj do jedného bodu a ten pripoj na GND Numata.

### 3.3 Kde je na Numate GND a VDD

- **IO0 až IO7:** zelená svorkovnica, popisy na doske idú IO0, IO1 … IO7 a úplne na konci je **GND**.
- **GND a VDD:** 6-pinová lišta pri USB konektore, popisy na doske: `RB5 RB6 RB4 GND VDD RB7`. Pre pull-upy použi **VDD** (5 V) a **GND**.
- Logika je 5 V TTL (0 = pod 0,8 V, 1 = nad 2 V).
- **Pred zapojením odpory over multimetrom:** po pripojení USB musí byť medzi VDD a GND približne 5 V.

### 3.4 Pohľad na D9 zo strany letovania

Konektor **D-sub 9 female**, pohľad na zadnú stranu (tam, kde spájkuješ), širší rad hore:

```
      ┌───────────────────────────┐
      │   1     2     3     4     5   │   horný (dlhší) rad
      │      6     7     8     9      │   spodný (kratší) rad
      └───────────────────────────┘
```

| Pin | Význam |
|---|---|
| 1 | Line 1 **START** |
| 2 | Line 1 spoločný emitor |
| 3 | Line 1 **STOP** |
| 4 / 5 / 6 | to isté pre Line 2 (START / spoločný / STOP) |
| 7 | 0V logic, nepoužité |
| 8 / 9 | GPIO, nepoužité |

Čísla pinov sú vytlačené aj priamo na konektore. Pred spájkovaním ich skontroluj lupou alebo fotkou.

### 3.5 Kontrola zapojenia (testovací režim)

1. Zapoj Numato do USB a spusti **`FaderStart-test.exe`** (stiahnutie nájdeš v kroku 4).
2. **Čo máš vidieť:** okno s tabuľkou IO0–IO7 a riadok `IO0 [ ]  IO1 [ ] … IO7 [ ]`. Všetky zátvorky sú prázdne.
3. Na module 1 vytiahni fader a stlač ON.
4. **Čo máš vidieť:** rozsvieti sa **práve IO0** (`IO0 [#]`) a pod tým riadok `Kanál 1 (Deck A): START → PLAY [TEST – MIDI sa neposiela …]`. Pri stiahnutí fadera (alebo vypnutí ON) sa objaví IO1 a `STOP → PAUSE`.
5. Zopakuj pre moduly 2, 3, 4 (očakávané IO2/IO3, IO4/IO5, IO6/IO7).
6. Ak sa rozsvieti iný IO, oprav zapojenie alebo čísla v `config.json`. Ak sa nerozsvieti nič, pozri [riešenie problémov](#7-riešenie-problémov).

Ukážka výstupu (zo simulácie `--simulate`, ktorá nepotrebuje hardvér):

```
 Fader Start – TESTOVACÍ REŽIM (MIDI sa neposiela, Traktor sa nespúšťa)
   IO0: Kanál 1 START (Deck A)      IO1: Kanál 1 STOP  (Deck A)
   IO2: Kanál 2 START (Deck B)      IO3: Kanál 2 STOP  (Deck B)
   ...
16:18:08  IO0: 1 -> 0   Kanál 1 START (Deck A)
16:18:08  >>> Kanál 1 (Deck A): START → PLAY   [TEST – MIDI sa neposiela, bolo by CC 20 = 127]
16:18:13  IO1: 1 -> 0   Kanál 1 STOP  (Deck A)
16:18:13  >>> Kanál 1 (Deck A): STOP → PAUSE   [TEST – MIDI sa neposiela, bolo by CC 20 = 0]
```

START môže byť na module nastavený ako **impulz 500 ms** (predvolene) alebo ako **trvalý** (jumper J1/J2). Appka reaguje na zostupnú hranu, takže funguje pri oboch.

## 4. Inštalácia

### 4.1 Ovládač Numato (COM port)

1. Zapoj Numato USB káblom.
2. Otvor **Správcu zariadení** (pravý klik na Štart → Správca zariadení) a rozbaľ **Porty (COM a LPT)**.
3. **Čo máš vidieť:** nový port, napr. `USB Serial Device (COM5)`. Číslo COM si zapamätaj.
4. Ak je Numato v zozname *Iné zariadenia* s výkričníkom, Windows nenašiel ovládač. Stiahni **Numato CDC driver** zo stránky výrobcu (numato.com, sekcia podpory k USBGPIO8) a nainštaluj ho. Windows 10/11 ho zvyčajne nájde sám.

Appka hľadá Numato sama podľa USB identifikátora (VID `0x2A19`), takže číslo COM netreba nikam písať. Ak by sa nenašlo, môžeš ho dať ručne do `config.json` (`"port": "COM5"`).

### 4.2 loopMIDI (virtuálny MIDI port)

1. Stiahni **loopMIDI** od Tobiasa Erichsena (www.tobias-erichsen.de/software/loopmidi.html) a nainštaluj.
2. V okne loopMIDI do poľa *New port-name* napíš presne **`FaderStart`** a klikni **+**.
3. **Čo máš vidieť:** v zozname port `FaderStart`. Windows ho môže ukazovať ako `FaderStart 1`, to je v poriadku, appka ho nájde.
4. V menu loopMIDI (ikona pri hodinách → *Settings* alebo v okne dolu) zaškrtni **Autostart loopMIDI** a **Minimize loopMIDI on startup**.

### 4.3 Appka

1. Na stránke **Releases** (https://github.com/davidbabjarcik/fader-start/releases) stiahni `FaderStart-<verzia>.zip`.
2. Rozbaľ ho do **`C:\FaderStart\`** (priečinok vytvor sám).
3. **Čo máš vidieť:** v priečinku sú `FaderStart.exe`, `FaderStart-test.exe`, `config.json`, `install.bat`, `uninstall.bat` a ďalšie súbory.
4. Otvor `config.json` v Poznámkovom bloku a skontroluj, že sedí s tvojím zapojením:

| Kľúč | Význam |
|---|---|
| `numato.port` | `"auto"` = nájde sám podľa VID, alebo napr. `"COM5"` |
| `midi.port_name` | musí zodpovedať názvu v loopMIDI (`FaderStart`) |
| `midi.channel` | MIDI kanál 1–16 |
| `active_level` | `"low"` (predvolene): zopnutie = 0 V (optočlen so stiahnutím na GND). `"high"`: zopnutie = vyššia úroveň (ak to ukáže meranie v 3.0) |
| `polling_ms` | ako často sa čítajú IO (predvolene 30 ms, najmenej 5 ms). Ak by bol impulz STOP kratší ako ~30 ms, zníž ho |
| `debounce_ms` | ignoruje odskoky kratšie ako táto doba (predvolene 80 ms) |
| `traktor.exe` | cesta k `Traktor.exe` (viď krok 6), `""` = Traktor nespúšťať |
| `channels[]` | pre každý kanál: `name`, `enabled`, `deck`, `start_io`, `stop_io`, `midi_cc` |

Kanál vypneš nastavením `"enabled": false`. Appka pri štarte skontroluje config a hlási duplicitné IO, CC alebo decky.

5. Spusti `FaderStart.exe`.
6. **Čo máš vidieť:** pri hodinách ikona s logom Rádia9 a farebným bodom: **zelený** = Numato aj MIDI pripojené, **oranžový** = Numato je, MIDI port chýba (spusti loopMIDI), **červený** = Numato odpojené. Pravý klik na ikonu ukáže stav Numata, MIDI a 4 deckov a ponúka *Otvoriť log*, *Upraviť config.json*, *Znovu načítať config* a *Koniec*.

Pomocné príkazy (v PowerShelli v `C:\FaderStart`):

```powershell
.\FaderStart-test.exe --list-ports      # vypíše COM a MIDI porty
.\FaderStart-test.exe --simulate        # test bez hardvéru
.\FaderStart-test.exe --midi-test A     # posiela Play/Pause pre deck A (na učenie v Traktore)
```

### 4.4 Aktualizácia

Pravý klik na ikonu pri hodinách → **Skontrolovať aktualizácie**. Ak je na GitHube novšia verzia, appka sa opýta, či ju má nainštalovať, stiahne ju, overí SHA-256, vymení `.exe` a reštartuje sa.

- **Čo máš vidieť:** hlášku „Máš najnovšiu verziu“ alebo otázku „Je dostupná verzia …“.
- `config.json` a log sa neprepisujú.
- Počas reštartu fader start pár sekúnd nefunguje, preto to nerob počas vysielania.
- Potrebný je internet. Appka sama od seba nič nekontroluje ani nesťahuje.
- Z verzie 0.1.2 a staršej treba prejsť na 0.1.3 raz ručne (krok 4.3), tlačidlo v nich ešte nie je.

## 5. Traktor

Názvy položiek sa môžu v rôznych verziách Traktora mierne líšiť.

### 5.1 Výstupy zvukovky: každý deck do svojho kanála pultu

1. **Preferences → Output Routing**.
2. Nastav **Mixing Mode: External**.
3. Pre **Deck A, B, C, D** vyber v zozname výstupov vždy iný výstup zvukovky (napr. A = 1/2, B = 3/4, C = 5/6, D = 7/8).
4. Prepoj tieto výstupy zvukovky do vstupov príslušných modulov pultu. Deck A musí ísť do modulu 1 (ten, ktorý je zapojený na IO0/IO1), B do 2 atď.
5. **Čo máš vidieť:** keď v Traktore spustíš deck A ručne, zdvihne sa len kanál modulu 1 na pulte, ostatné nie.

### 5.2 Controller Manager: mapovanie Play/Pause pre decky A–D

Pre každý deck sa vytvorí jedno mapovanie.

1. **Preferences → Controller Manager → Device Setup → Add… → Generic MIDI**.
2. V *Device Setup* nastav **In-Port** na **`FaderStart`** (loopMIDI port). Out-Port nechaj na *None*.
3. **Add In… → Deck Common → Play/Pause**.
4. V paneli *Assignment* nastav **Deck A**, *Type of Controller* **Button**, *Interaction Mode* **Direct**.
5. Klikni na **Learn**. Potom v PowerShelli (v `C:\FaderStart`) spusti:

```powershell
.\FaderStart-test.exe --midi-test A
```

   Každé 2 s sa pošle Play (CC 20 = 127) a Pause (CC 20 = 0). Traktor sa naučí CC 20.
6. **Čo máš vidieť:** v Traktore pri mapovaní `Ch01.CC.020`, a keď je v decku A nahratá skladba, deck striedavo hrá a stojí. Test ukonči Ctrl+C.
7. Zopakuj pre **B (CC 21), C (CC 22), D (CC 23)**: vždy iný *Assignment* (Deck B, C, D) a `--midi-test B` atď.

Pre Deck A–D musí byť v decku nahratá skladba, inak Play nič neurobí. Hodnoty CC sú v `config.json` (`midi_cc`) a musia sedieť s tým, čo sa naučí Traktor.

> **Poznámka:** súbor `.tsi` s hotovým mapovaním tu zatiaľ nie je. Po prvom nastavení v štúdiu pribudne do priečinka `traktor/`, aby sa dal importovať cez *Controller Manager → Import*. Do tej doby je postup vyššie ručný.

## 6. Spustenie pri zapnutí PC

### 6.1 Automatické spustenie appky

1. V `C:\FaderStart` dvojklik na **`install.bat`** (alebo spusti `install.ps1`).
2. Potvrď okno **UAC** (skript potrebuje práva správcu na vytvorenie úlohy).
3. **Čo máš vidieť:** zelený text `Hotovo. Úloha 'FaderStart' sa spustí 10 s po prihlásení…` a otázku *Spustiť Fader Start hneď teraz?*.
4. V **Plánovači úloh** (Štart → „Plánovač úloh“ → Knižnica plánovača úloh) je úloha **FaderStart** s spúšťačom *Pri prihlásení* a oneskorením 10 s.

Odinštalovanie: `uninstall.bat` úlohu zmaže.

### 6.2 Poradie štartu: loopMIDI → Fader Start → Traktor

Traktor sa musí spustiť až keď MIDI port existuje, inak mapovanie nefunguje. Preto:

- **loopMIDI** má zapnutý *Autostart* (krok 4.2).
- **Fader Start** čaká na MIDI port a skúša ho každé 2 s.
- **Traktor nedávaj do Autoštartu Windows.** Spustí ho Fader Start sám, keď nájde MIDI port. Do `config.json` daj cestu, napr.:

```json
"traktor": {
  "exe": "C:\\Program Files\\Native Instruments\\Traktor Pro 4\\Traktor.exe",
  "start_delay_s": 3
}
```

Backslashe sa v JSON zdvojujú. Ak Traktor už beží, appka ho znova nespustí. Ak cesta neexistuje, zapíše sa to do logu.

### 6.3 Voliteľne: automatické prihlásenie Windows

Aby sa štúdio rozbehlo samo po zapnutí PC:

1. Stlač **Win + R**, napíš `netplwiz`, Enter.
2. Označ používateľa, **odškrtni** *Používatelia musia zadať meno a heslo* a zadaj heslo.
3. Pozor: každý, kto fyzicky zapne PC, bude prihlásený.

### 6.4 Kontrola po reštarte

1. Reštartuj PC a **nedotýkaj sa myši**.
2. **Čo máš vidieť:** po prihlásení sa spustí loopMIDI, pri hodinách sa objaví ikona Fader Start so **zeleným bodom**, a o chvíľu sa spustí Traktor.
3. Vytiahni fader a stlač ON na module 1. **Deck A začne hrať.** Stiahni fader. **Deck A sa zastaví.**

## 7. Riešenie problémov

| Problém | Čo skontrolovať |
|---|---|
| **Numato sa nenájde** (červený bod, v logu „Numato … som nenašiel“) | USB kábel zapojený? V Správcovi zariadení je port v *Porty (COM a LPT)*? Ak nie, nainštaluj ovládač (4.1). Skús `FaderStart-test.exe --list-ports`, Numato má mať značku `<-- Numato`. Prípadne daj COM port ručne do configu. |
| **Traktor nereaguje** (oranžový bod alebo zelený, ale deck nehrá) | Oranžový bod = MIDI port neexistuje: spusti loopMIDI a skontroluj názov `FaderStart`. Zelený bod: je mapovanie v Controller Manageri s In-Portom `FaderStart`? Nezhodujú sa CC s `config.json`? Je v decku nahratá skladba? Skús `--midi-test A`: deck má striedavo hrať a stáť. |
| **Deck hrá/stojí naopak** | START a STOP sú v zapojení vymenené (pin 1 ↔ pin 3). Prehoď dva vodiče, alebo vymeň `start_io` a `stop_io` pre daný kanál v `config.json`. |
| **Hrá nesprávny deck** | Priradenie modul → deck → IO v `config.json` nesedí s fyzickým zapojením, alebo v Controller Manageri je mapovanie CC na iný deck. Zapoj podľa tabuľky v kroku 3.1. |
| **Appka beží 2×** | Druhá kópia sa sama ukončí s hláškou. Ak sa ikona nedá nájsť, ukonči `FaderStart.exe` v Správcovi úloh. Na tom istom COM porte nemôže naraz bežať appka aj testovací režim, najprv daj v tray *Koniec*. |
| **Po odpojení a pripojení kábla nič** | Appka sa pripája sama každé 2 s. Ak nie, pozri log. |
| **Nereaguje na ON/fader** | Remotes sa spustia, len keď je fader hore a ON svieti nazeleno. Skontroluj to v testovacom režime: má sa meniť príslušný IO. |
| **Kde je log** | Pravý klik na ikonu → *Otvoriť log*. Je to `fader_start.log` vedľa `FaderStart.exe` (záloha: `%LOCALAPPDATA%\FaderStart`). Každý riadok má čas. |
| **Chyba v configu** | Pri štarte sa zobrazí okno s riadkom/kľúčom. Oprav `config.json` a spusti znova (alebo v tray *Znovu načítať config*). |

## 8. Screenshoty a ďalšie

- Fotky a screenshoty ikony v tray, testovacieho režimu, *Output Routing* a *Controller Manager* sa doplnia po prvom nasadení v štúdiu (priečinok `docs/img/`).
- História zmien: [CHANGELOG.md](CHANGELOG.md).

## Pre vývojárov

```powershell
pip install -r requirements.txt pytest pyinstaller
python -m pytest                          # testy (bez hardvéru)
python run_tray.py --simulate             # appka so simulovaným Numatom
python run_test.py --simulate             # testovací režim bez hardvéru
powershell -ExecutionPolicy Bypass -File .\build.ps1   # .exe + zip v dist\
```

Štruktúra: `fader_start/numato.py` (sériový protokol s autodetekciou formátu), `engine.py` (hrany + debounce), `core.py` (hlavná slučka), `midi_out.py`, `tray.py`, `testmode.py`.

## Licencia

MIT, pozri [LICENSE](LICENSE). Logo Rádia9 patrí Rádiu9 a nespadá pod túto licenciu.

---

<p align="center"><sub>Made by <b>Lampa</b> for <b>Radio9</b> 2026</sub></p>
