> [!NOTE]
> **Hinweis zum Einsatz von KI:** Dieses Projekt wird mit KI-Unterstützung entwickelt.

<p align="center">
  <img src="breath_of_fire_recomp_logo.png" alt="Breath of Fire Recomp" width="700">
</p>
<p align="center"><a href="README.md">English</a> · <a href="README.fr.md">Français</a> · <strong>Deutsch</strong> · <a href="README.ja.md">日本語</a></p>
<p align="center">Eine native Rekompilierung von Breath of Fire für den Game Boy Advance unter Windows, Linux und macOS.</p>
<p align="center"><a href="https://github.com/Adeelshah001/bof1-Recomp/releases/latest"><strong>Aktuelle Version herunterladen</strong></a></p>
<p align="center"><a href="https://adeelshah001.github.io/bof1-Recomp/dashboard/"><strong>Entwicklungsübersicht</strong></a></p>
<p align="center"><a href="https://ko-fi.com/adeelshah"><img src="Ko-fi%20banner.png" alt="Projekt auf Ko-fi unterstützen" width="300"></a></p>

## Funktionen

- **Omni-Launcher:** Verwende eine unterstützte, unveränderte GBA-ROM aus Nordamerika, Europa oder Japan. Der Launcher bereitet das Spiel beim ersten Start vor und kompiliert es.
- **Recomp-Menü:** Öffne das Menü mit **F1** oder dem linken Trigger. Pausiere das Spiel, ändere Einstellungen, suche nach Updates oder beende das Spiel nach Bestätigung.
- **Anzeige:** Breitbild in der US-Version, Vollbild, automatische oder 1×–10× Fensterskalierung sowie optionale Scanlines oder bilineare Filterung. Scanlines benötigen mindestens 2× Ausgabeskalierung.
- **Steuerung:** Belege Tastatur und Controller neu, verwende bis zu zwei Eingaben pro Aktion und weise einer Taste auf Wunsch mehrere Aktionen zu. Die Tastenbezeichnungen im Steuerungsmenü passen sich dem jeweils verwendeten Eingabegerät an.
- **Schnellvorlauf:** Wechsle von Aus über 2× zu 4×, ohne den Spielton stummzuschalten.
- **Dauerhaftes Speichern im Spiel:** Speichere dort, wo es das Original erlaubt. Beim Fortsetzen bleibt der Spielstand erhalten.
- **Breath of Fire Improved 2.2:** Enthält den US-Patch von ThegreatBen. Die europäischen und japanischen Fassungen übernehmen geprüfte Teile des Patches und sind weiterhin Vorschauversionen.

## Spielsprachen

- **US-ROM:** Englisch.
- **Europäische ROM:** Englisch, Französisch und Deutsch mit gemeinsamem Spielstand.
- **Japanische ROM:** Japanisch.

Speichere vor einem Sprachwechsel, da das Spiel neu startet. Ein Regionswechsel erfordert die passende ROM und nutzt einen separaten Spielstand.

## Voraussetzungen und Schnellstart

1. Lade die ZIP-Datei für Windows x64, Linux x86-64 oder macOS (Apple Silicon oder Intel) herunter.
2. Entpacke den gesamten Inhalt in einen Ordner mit Schreibrechten. Lege deine unveränderte ROM in `game/` ab oder wähle sie beim Start aus.
3. Öffne `BOF1R.exe` unter Windows oder Linux beziehungsweise `BOF1R.command` unter macOS. Beim ersten Start wird das Spiel kompiliert.

Die [Setup-Anleitung (Englisch)](docs/player-setup.txt) nennt die Abhängigkeiten und erklärt Updates. Meldet eine Neuinstallation unter Windows, dass Git fehlt, installiere Git for Windows und stelle sicher, dass es über PATH erreichbar ist. Das Paket enthält ein quelloffenes BIOS, aber weder ein Nintendo-BIOS noch eine Spiel-ROM.

## Quellcode und Mitwirkung

Das Projekt verwendet [GBARecomp](https://github.com/mstan/gbarecomp) und SDL2. Sieh dir das [Windows-Buildskript](start_bof1r_recomp.ps1) an oder melde Probleme über [GitHub Issues](https://github.com/Adeelshah001/bof1-Recomp/issues). Lade keine Spieldateien oder Spielstände in das Repository hoch.

Dies ist ein inoffizielles Fanprojekt. Breath of Fire und die Originalinhalte gehören den jeweiligen Rechteinhabern.
