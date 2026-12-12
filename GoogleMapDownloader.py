#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GoogleMapDownloader – lädt Kartenkacheln herunter und setzt sie zu einem großen Bild zusammen.

Basiert auf dem GoogleMapDownloader von Hayden Eskriett (http://eskriett.com),
vollständig überarbeitet.


ANLEITUNG
=========

Voraussetzungen
---------------
    Python 3.8 oder neuer, die Bildbibliothek Pillow und die HTTP-Bibliothek requests:

        pip install pillow requests

Bereich festlegen
-----------------
    Der Kartenausschnitt wird auf genau EINE der folgenden Arten angegeben.
    Die Zoomstufe (--zoom) ist immer Pflicht.

    1) Um eine Koordinate herum (Breitengrad, Längengrad, Größe in Kacheln).
       Die Koordinate liegt in der Mitte des Bildes:

        python GoogleMapDownloader.py --zoom 10 --zentrum 52.52 13.405 --groesse 5x5

    2) Über einen Kartenausschnitt in Grad (Nord, West, Süd, Ost):

        python GoogleMapDownloader.py --zoom 8 --bereich 55.1 5.8 47.2 15.1

    3) Direkt über Kachelnummern (linke obere Kachel x y, dazu die Größe):

        python GoogleMapDownloader.py --zoom 7 --start 4 11 --groesse 124x83

    4) Die ganze Welt:

        python GoogleMapDownloader.py --zoom 4 --welt

    Negative Koordinaten bedeuten Süden bzw. Westen, z. B. Neuseeland:

        python GoogleMapDownloader.py --zoom 7 --zentrum -42 173 --groesse 4x4

ÜBERSICHT: QUELLEN, KARTENARTEN, OPTIONEN UND ZOOMSTUFEN
=======================================================

    Mit --quelle wählst du den Anbieter, mit --kartentyp die Kartenart.
    Ohne --quelle wird google genommen, ohne --kartentyp die erste (Standard-)
    Kartenart der gewählten Quelle. Jede Quelle beginnt bei Zoomstufe 0.

    Quelle google  (Standard)
    -------------------------
        Anbieter       Google Maps
        Kachelgröße    512 × 512 Pixel (doppelte Auflösung)
        Beschriftung   ja, Sprache über --sprache wählbar (de, en, fr, ...)
        Nutzung        Massendownload laut Google-Bedingungen nicht erlaubt,
                       automatische Abrufe werden oft mit "HTTP 403" gesperrt

        --kartentyp    Inhalt                                          Zoom
        -------------  ----------------------------------------------  ------
        terrain        Geländekarte mit Beschriftung (Standard)        0 – 15
        roadmap        Straßenkarte mit Beschriftung                   0 – 21

    Quelle nasa
    -----------
        Anbieter       NASA GIBS (Global Imagery Browse Services)
        Kachelgröße    256 × 256 Pixel
        Beschriftung   keine (auch keine Straßen), --sprache wirkt nicht
        Nutzung        gemeinfrei, Download erlaubt;
                       Quellenangabe: "NASA GIBS / Blue Marble"

        --kartentyp    Inhalt                                          Zoom
        -------------  ----------------------------------------------  ------
        relief         Relief mit Meeresboden, farbig (Standard)       0 – 8
        satellit       Satellitenbild "Blue Marble"                    0 – 8
        nachtlichter   Erde bei Nacht (Stadtlichter 2012)              0 – 8
        relief-grau    Höhenrelief in Graustufen, detaillierter        0 – 12

    Quelle esri
    -----------
        Anbieter       Esri ArcGIS Online
        Kachelgröße    256 × 256 Pixel
        Beschriftung   je nach Kartenart; englisch bzw. Landessprache,
                       --sprache wirkt nicht
        Nutzung        Speichern zur Offline-Nutzung nur mit ArcGIS-Lizenz;
                       Quellenangabe Pflicht, z. B. für satellit: "Esri, Maxar,
                       Earthstar Geographics, and the GIS User Community"

        --kartentyp    Inhalt                                          Zoom
        -------------  ----------------------------------------------  ------
        satellit       Luft- und Satellitenbilder (Standard)           0 – 19
        topo           Topografische Karte mit Beschriftung            0 – 19
        roadmap        Straßenkarte mit Beschriftung                   0 – 19
        terrain        Gelände mit Vegetation, ohne Beschriftung       0 – 13

        Bei satellit gibt es in Städten oft Bilder bis Zoom 19 (teils mehr), in
        abgelegenen Gegenden deutlich weniger. Wo keine Bilder vorliegen, liefert
        Esri eine graue Kachel "Map data not yet available".

    Eigene Quelle (--url)
    ---------------------
        Beliebige Kachel-URL mit den Platzhaltern {x}, {y}, {z} und optional {lang}.
        Kachelgröße über --kachelgroesse (Standard 256). Zoombereich und
        Nutzungsbedingungen hängen vom Anbieter ab; --quelle und --kartentyp
        werden dann ignoriert.

    Die Zoom-Obergrenzen sind Richtwerte. Liegt --zoom darüber, gibt das Skript
    einen Hinweis aus und versucht es trotzdem.

    Welche Option wirkt bei welcher Quelle
    --------------------------------------
        Option                google   nasa   esri   --url
        --------------------  -------  -----  -----  ---------------------
        --kartentyp           ja       ja     ja     nein
        --sprache             ja       nein   nein   nur mit {lang} in URL
        --kachelgroesse       nein     nein   nein   ja
        alle übrigen Optionen ja       ja     ja     ja
        (Bereich, --zoom, --ausgabe, --cache, --pause, --timeout,
         --versuche, --nur-laden, --max-megapixel)

    Zoomstufen und Auflösung
    ------------------------
        Auf Zoomstufe z besteht die Welt aus 2^z × 2^z Kacheln. Bildgröße in
        Pixeln = Anzahl Kacheln × Kachelgröße. Die Auflösung gilt am Äquator,
        Richtung Pole wird sie feiner (bei 50° Breite etwa um den Faktor 0,64).

                 Kacheln     Welt in Pixeln (Breite)      Meter pro Pixel
        Zoom    pro Achse     256-px-K.     512-px-K.     256 px     512 px
        ----  -----------  ------------  ------------  ---------  ---------
           0            1           256           512     157 km      78 km
           1            2           512         1.024      78 km      39 km
           2            4         1.024         2.048      39 km      20 km
           3            8         2.048         4.096      20 km     9,8 km
           4           16         4.096         8.192     9,8 km     4,9 km
           5           32         8.192        16.384     4,9 km     2,4 km
           6           64        16.384        32.768     2,4 km     1,2 km
           7          128        32.768        65.536     1,2 km      611 m
           8          256        65.536       131.072      611 m      306 m
           9          512       131.072       262.144      306 m      153 m
          10        1.024       262.144       524.288      153 m       76 m
          11        2.048       524.288     1.048.576       76 m       38 m
          12        4.096     1.048.576     2.097.152       38 m       19 m
          13        8.192     2.097.152     4.194.304       19 m      9,6 m
          14       16.384     4.194.304     8.388.608      9,6 m      4,8 m
          15       32.768     8.388.608    16.777.216      4,8 m      2,4 m
          16       65.536    16.777.216    33.554.432      2,4 m      1,2 m
          17      131.072    33.554.432    67.108.864      1,2 m      60 cm
          18      262.144    67.108.864   134.217.728      60 cm      30 cm
          19      524.288   134.217.728   268.435.456      30 cm      15 cm
          20    1.048.576   268.435.456   536.870.912      15 cm       7 cm
          21    2.097.152   536.870.912 1.073.741.824       7 cm       4 cm

        512-px-Kacheln: google.  256-px-Kacheln: nasa, esri.
        Arbeitsspeicher für das Gesamtbild: etwa Breite × Höhe × 3 Byte
        (z. B. 10.000 × 10.000 Pixel = 100 Megapixel ≈ 300 MB). Eine ganze Weltkarte
        ist deshalb nur bis etwa Zoom 7 (google) bzw. Zoom 8 (nasa, esri) praktikabel.

    Beispiele
    ---------
        python GoogleMapDownloader.py --zoom 12 --zentrum 52.52 13.405 --groesse 4x4 --kartentyp roadmap
        python GoogleMapDownloader.py --quelle nasa --zoom 5 --welt
        python GoogleMapDownloader.py --quelle nasa --kartentyp satellit --zoom 6 --bereich 72 -25 34 45
        python GoogleMapDownloader.py --quelle esri --zoom 16 --zentrum 52.5163 13.3777 --groesse 4x4
        python GoogleMapDownloader.py --quelle esri --kartentyp topo --zoom 12 --zentrum 47.42 10.98 --groesse 4x4

Weitere Optionen
----------------
    --quelle NAME         Kachelquelle: google (Standard), nasa oder esri (siehe Übersicht)
    --kartentyp TYP       Kartenart der gewählten Quelle (siehe Übersicht)
    --url VORLAGE         eigene Kachel-URL mit den Platzhaltern {x} {y} {z} und optional {lang}
    --kachelgroesse N     Kantenlänge einer Kachel in Pixeln (nur zusammen mit --url, Standard 256)
    --sprache CODE        Sprache der Beschriftung, nur bei google, z. B. de oder en (Standard: de)
    --ausgabe DATEI       Ergebnisdatei; die Endung bestimmt das Format: .jpg .png .tif
                          (Standard: karte.jpg)
    --cache ORDNER        Ordner für die zwischengespeicherten Kacheln (Standard: tile)
    --pause SEKUNDEN      Wartezeit nach jedem Download (Standard: 1)
    --timeout SEKUNDEN    Maximale Wartezeit auf eine Serverantwort (Standard: 30)
    --versuche N          Downloadversuche pro Kachel (Standard: 3)
    --nur-laden           Kacheln nur herunterladen, kein Gesamtbild erzeugen
    --max-megapixel N     Größtes Gesamtbild, das erzeugt wird (Standard: 1000)

    Alle Optionen mit Erklärung:  python GoogleMapDownloader.py --help

Gut zu wissen
-------------
    * Geladene Kacheln landen im Cache-Ordner, getrennt nach Quelle, Kartenart,
      Sprache und Zoomstufe. Ein abgebrochener Lauf (Strg+C) kann einfach neu gestartet werden,
      bereits vorhandene Kacheln werden nicht erneut geladen.
    * Kacheln, die auch nach mehreren Versuchen fehlen, werden am Ende aufgelistet
      und im Bild grau dargestellt. Ein erneuter Start versucht sie noch einmal.
    * JPEG erlaubt höchstens 65.535 Pixel Kantenlänge. Für größere Bilder .png verwenden.
    * Beachte die Nutzungsbedingungen der Kachelquelle (siehe Übersicht, Zeile "Nutzung").
"""

import argparse
import hashlib
import math
import os
import sys
import time
import requests
from PIL import Image, UnidentifiedImageError


# Pillow bricht bei sehr großen Bildern sonst mit einer Warnung vor "Decompression Bombs" ab.
# Große Bilder sind hier gewollt, die Größe wird stattdessen über --max-megapixel begrenzt.
Image.MAX_IMAGE_PIXELS = None


# Vordefinierte Kachelquellen.
#   url           Vorlage der Kachel-Adresse; {x}, {y}, {z} und {lang} werden ersetzt,
#                 {typ} durch den Code der gewählten Kartenart.
#   kachelgroesse Kantenlänge einer Kachel in Pixeln.
#   max_zoom      Höchste Zoomstufe, für die die Quelle Kacheln liefert.
#   kartentypen   Optional: wählbare Kartenarten mit ihrem Code für {typ} und eigener
#                 höchster Zoomstufe. Quellen ohne diesen Eintrag haben nur eine Kartenart.
QUELLEN = {
    "google": {
        "url": "https://mt0.google.com/vt?lyrs={typ}&scale=2&x={x}&y={y}&z={z}&hl={lang}",
        "kachelgroesse": 512,
        "kartentypen": {
            # lyrs=p: Gelände mit Beschriftung, lyrs=m: normale Straßenkarte.
            "terrain": {"code": "p", "max_zoom": 15},
            "roadmap": {"code": "m", "max_zoom": 21},
        },
    },
    "nasa": {
        # NASA GIBS (Global Imagery Browse Services), frei nutzbar.
        # Bei GIBS steht y vor x in der Adresse; {typ} ist hier der Ebenenpfad.
        "url": "https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/{typ}/{z}/{y}/{x}.jpg",
        "kachelgroesse": 256,
        "kartentypen": {
            "relief": {
                "code": "BlueMarble_ShadedRelief_Bathymetry/default/GoogleMapsCompatible_Level8",
                "max_zoom": 8,
            },
            "satellit": {
                "code": "BlueMarble_NextGeneration/default/GoogleMapsCompatible_Level8",
                "max_zoom": 8,
            },
            "nachtlichter": {
                "code": "VIIRS_CityLights_2012/default/GoogleMapsCompatible_Level8",
                "max_zoom": 8,
            },
            "relief-grau": {
                "code": "ASTER_GDEM_Greyscale_Shaded_Relief/default/GoogleMapsCompatible_Level12",
                "max_zoom": 12,
            },
        },
    },
    "esri": {
        # Esri ArcGIS Online, ohne Schlüssel abrufbare Basiskarten (Satellit, Topo, Straße, Gelände).
        # Wie bei GIBS steht y vor x; {typ} ist der Name des Kartendienstes.
        "url": "https://server.arcgisonline.com/ArcGIS/rest/services/{typ}/MapServer/tile/{z}/{y}/{x}",
        "kachelgroesse": 256,
        "kartentypen": {
            # Der erste Eintrag ist der Standard, wenn --kartentyp fehlt.
            "satellit": {"code": "World_Imagery", "max_zoom": 19},
            "topo": {"code": "World_Topo_Map", "max_zoom": 19},
            "roadmap": {"code": "World_Street_Map", "max_zoom": 19},
            "terrain": {"code": "World_Terrain_Base", "max_zoom": 13},
        },
    },
}

# Web Mercator ist nur bis zu diesem Breitengrad definiert (darüber wird die Projektion unendlich).
MAX_BREITENGRAD = 85.0511287798

# Größte Kantenlänge, die das JPEG-Format speichern kann.
JPEG_MAX_KANTE = 65535

# Erlaubte Bildformate der Kacheln und die Dateiendung, unter der sie im Cache liegen.
ENDUNGEN = {"JPEG": ".jpg", "PNG": ".png", "WEBP": ".webp"}

# Füllfarbe für Kacheln, die nicht geladen werden konnten.
FARBE_FEHLT = (128, 128, 128)


# ---------------------------------------------------------------------------
# Umrechnung zwischen Koordinaten und Kachelnummern
# ---------------------------------------------------------------------------

def koordinate_zu_kachel(breite, laenge, zoom):
    """Gibt die Nummer (x, y) der Kachel zurück, in der die Koordinate auf dieser Zoomstufe liegt."""
    # Werte außerhalb des gültigen Bereichs auf den Rand setzen. Das verhindert die
    # Division durch null an den Polen (Fehler 5).
    breite = max(-MAX_BREITENGRAD, min(MAX_BREITENGRAD, breite))
    laenge = max(-180.0, min(180.0, laenge))

    # Anzahl der Kacheln pro Achse: 2 hoch Zoomstufe.
    anzahl = 1 << zoom

    # Längengrad linear auf 0 bis anzahl abbilden.
    x = (laenge + 180.0) / 360.0 * anzahl

    # Breitengrad mit der Mercator-Formel auf 0 (Norden) bis anzahl (Süden) abbilden.
    sin_b = math.sin(math.radians(breite))
    y = (0.5 - math.log((1 + sin_b) / (1 - sin_b)) / (4 * math.pi)) * anzahl

    # Der rechte und untere Rand (genau 180° bzw. -85,05°) gehört noch zur letzten Kachel.
    return min(int(x), anzahl - 1), min(int(y), anzahl - 1)


def pruefe_bereich(x0, y0, breite, hoehe, zoom):
    """Bricht mit einer verständlichen Meldung ab, wenn der Kachelbereich nicht existiert (Fehler 6)."""
    anzahl = 1 << zoom
    if breite < 1 or hoehe < 1:
        raise ValueError("Breite und Höhe müssen mindestens 1 Kachel betragen.")
    if x0 < 0 or y0 < 0 or x0 + breite > anzahl or y0 + hoehe > anzahl:
        raise ValueError(
            f"Der Bereich x={x0}..{x0 + breite - 1}, y={y0}..{y0 + hoehe - 1} liegt außerhalb der Karte. "
            f"Auf Zoomstufe {zoom} sind nur x und y von 0 bis {anzahl - 1} gültig."
        )


def bestimme_bereich(args):
    """Ermittelt aus den Aufrufparametern die linke obere Kachel sowie Breite und Höhe in Kacheln."""
    zoom = args.zoom
    anzahl = 1 << zoom

    if args.welt:
        # Die ganze Welt: alle Kacheln dieser Zoomstufe.
        x0, y0, breite, hoehe = 0, 0, anzahl, anzahl

    elif args.start is not None:
        # Kachelnummern wurden direkt angegeben.
        x0, y0 = args.start
        breite, hoehe = args.groesse

    elif args.zentrum is not None:
        # Kachel der Koordinate bestimmen und den Ausschnitt darum herum legen.
        breite, hoehe = args.groesse
        if breite > anzahl or hoehe > anzahl:
            raise ValueError(f"Auf Zoomstufe {zoom} ist die Welt nur {anzahl} × {anzahl} Kacheln groß.")
        mitte_x, mitte_y = koordinate_zu_kachel(args.zentrum[0], args.zentrum[1], zoom)
        x0 = mitte_x - breite // 2
        y0 = mitte_y - hoehe // 2
        # Liegt der Ort nahe am Kartenrand, den Ausschnitt in die Karte hineinschieben.
        x0 = max(0, min(x0, anzahl - breite))
        y0 = max(0, min(y0, anzahl - hoehe))

    else:
        # Ausschnitt über die vier Ränder in Grad.
        nord, west, sued, ost = args.bereich
        if nord <= sued:
            raise ValueError("Bei --bereich muss Nord größer als Süd sein.")
        if west >= ost:
            raise ValueError("Bei --bereich muss West kleiner als Ost sein "
                             "(Ausschnitte über die Datumsgrenze hinweg werden nicht unterstützt).")
        x0, y0 = koordinate_zu_kachel(nord, west, zoom)
        x1, y1 = koordinate_zu_kachel(sued, ost, zoom)
        breite, hoehe = x1 - x0 + 1, y1 - y0 + 1

    pruefe_bereich(x0, y0, breite, hoehe, zoom)
    return x0, y0, breite, hoehe


# ---------------------------------------------------------------------------
# Cache und Download
# ---------------------------------------------------------------------------

def cache_ordner(basis, quelle_name, url_vorlage, sprache, zoom):
    """Gibt den Cache-Ordner zurück, getrennt nach Quelle, Sprache und Zoomstufe (Fehler 1)."""
    if quelle_name:
        kennung = f"{quelle_name}_{sprache}"
    else:
        # Eigene URL: aus der Vorlage eine kurze, eindeutige Kennung bilden, damit
        # verschiedene eigene Quellen sich nicht gegenseitig überschreiben.
        pruefsumme = hashlib.sha1(f"{url_vorlage}|{sprache}".encode("utf-8")).hexdigest()[:10]
        kennung = f"eigen_{pruefsumme}"
    return os.path.join(basis, kennung, str(zoom))


def finde_kachel(ordner, x, y):
    """Sucht eine bereits gespeicherte Kachel und gibt ihren Pfad zurück, sonst None."""
    for endung in ENDUNGEN.values():
        pfad = os.path.join(ordner, str(x), f"{y}{endung}")
        if os.path.isfile(pfad):
            return pfad
    return None


def pruefe_bild(pfad):
    """Öffnet eine Bilddatei vollständig und gibt ihr Format zurück; löst bei defekten Dateien eine Ausnahme aus."""
    with Image.open(pfad) as bild:
        format_name = bild.format
        # load() dekodiert alle Pixel und erkennt so auch abgeschnittene Dateien.
        bild.load()
    if format_name not in ENDUNGEN:
        raise ValueError(f"unerwartetes Bildformat {format_name}")
    return format_name


def lade_kachel(sitzung, url, ordner, x, y, timeout, versuche):
    """
    Liefert den Pfad einer Kachel, aus dem Cache oder frisch heruntergeladen.

    sitzung ist eine requests.Session, die die Verbindung zum Server über alle
    Kacheln hinweg offen hält, statt für jede Kachel eine neue aufzubauen.

    Rückgabe: (pfad, status). status ist "cache" oder "geladen"; schlägt alles fehl,
    ist pfad None und status enthält die letzte Fehlermeldung.
    """
    # Zuerst im Cache nachsehen. Eine defekte Datei wird gelöscht und neu geladen.
    vorhanden = finde_kachel(ordner, x, y)
    if vorhanden:
        try:
            pruefe_bild(vorhanden)
            return vorhanden, "cache"
        except Exception:
            os.remove(vorhanden)

    # Jede Spalte bekommt einen eigenen Unterordner; fehlende Ordner werden angelegt (Fehler 9).
    spalte = os.path.join(ordner, str(x))
    os.makedirs(spalte, exist_ok=True)
    temp = os.path.join(spalte, f"{y}.tmp")

    letzter_fehler = "unbekannter Fehler"
    for versuch in range(1, versuche + 1):
        try:
            # Herunterladen mit Zeitlimit, damit eine hängende Verbindung den Lauf nicht blockiert (Fehler 7).
            antwort = sitzung.get(url, timeout=timeout)
            # Bei Fehlercodes des Servers (4xx, 5xx) eine HTTPError-Ausnahme auslösen.
            antwort.raise_for_status()
            daten = antwort.content

            # Erst in eine temporäre Datei schreiben und prüfen. Nur ein vollständiges,
            # gültiges Bild wird unter dem endgültigen Namen abgelegt (Fehler 2).
            with open(temp, "wb") as datei:
                datei.write(daten)
            format_name = pruefe_bild(temp)
            ziel = os.path.join(spalte, f"{y}{ENDUNGEN[format_name]}")
            os.replace(temp, ziel)
            return ziel, "geladen"

        except requests.HTTPError as fehler:
            code = fehler.response.status_code
            letzter_fehler = f"HTTP {code}"
            # 404 heißt: Diese Kachel gibt es nicht. Weitere Versuche wären zwecklos.
            if code == 404:
                break
        except requests.Timeout:
            letzter_fehler = f"keine Antwort innerhalb von {timeout:g} Sekunden"
        except requests.ConnectionError:
            letzter_fehler = "keine Verbindung zum Server"
        except UnidentifiedImageError:
            # Der Server hat etwas geschickt, das kein Bild ist (z. B. eine Fehlerseite).
            letzter_fehler = "Antwort des Servers ist kein gültiges Bild"
        except Exception as fehler:
            letzter_fehler = str(fehler) or type(fehler).__name__
        finally:
            # Reste eines fehlgeschlagenen Versuchs entfernen, auch bei Abbruch mit Strg+C.
            if os.path.exists(temp):
                os.remove(temp)

        # Vor dem nächsten Versuch mit wachsendem Abstand warten: 5 s, 10 s, 20 s, ...
        if versuch < versuche:
            time.sleep(5 * 2 ** (versuch - 1))

    return None, letzter_fehler


# ---------------------------------------------------------------------------
# Zusammensetzen und Speichern
# ---------------------------------------------------------------------------

def setze_zusammen(kacheln, breite, hoehe, kachelgroesse):
    """Fügt die Kacheln zu einem Gesamtbild zusammen; fehlende Kacheln bleiben grau."""
    gesamt = Image.new("RGB", (breite * kachelgroesse, hoehe * kachelgroesse), FARBE_FEHLT)
    for (spalte, zeile), pfad in kacheln.items():
        if pfad is None:
            continue
        with Image.open(pfad) as kachel:
            # Einheitlich in RGB umwandeln (manche Quellen liefern PNG mit Transparenz oder Palette).
            rgb = kachel.convert("RGB")
        # Falls eine Quelle abweichende Kachelgrößen liefert, auf die erwartete Größe bringen.
        if rgb.size != (kachelgroesse, kachelgroesse):
            rgb = rgb.resize((kachelgroesse, kachelgroesse), Image.LANCZOS)
        gesamt.paste(rgb, (spalte * kachelgroesse, zeile * kachelgroesse))
    return gesamt


def speichere(bild, pfad):
    """Speichert das Bild; das Format ergibt sich aus der Dateiendung."""
    endung = os.path.splitext(pfad)[1].lower()
    if endung in (".jpg", ".jpeg"):
        bild.save(pfad, quality=90, optimize=True)
    elif endung in (".tif", ".tiff"):
        bild.save(pfad, compression="tiff_adobe_deflate")
    else:
        bild.save(pfad)


# ---------------------------------------------------------------------------
# Kommandozeile
# ---------------------------------------------------------------------------

def groesse_wert(text):
    """Wandelt eine Angabe wie "5x5" in das Zahlenpaar (5, 5) um."""
    try:
        breite, hoehe = (int(teil) for teil in text.lower().split("x"))
    except ValueError:
        raise argparse.ArgumentTypeError(f"'{text}' ist keine gültige Größe, erwartet z. B. 5x5")
    return breite, hoehe


def lies_argumente():
    """Definiert und liest die Kommandozeilenparameter."""
    parser = argparse.ArgumentParser(
        description="Lädt Kartenkacheln und setzt sie zu einem großen Bild zusammen. "
                    "Eine ausführliche Anleitung steht am Anfang des Skripts.",
    )
    parser.add_argument("--zoom", type=int, required=True, help="Zoomstufe (0 bis max. 21, je nach Quelle)")

    # Genau eine Art der Bereichsangabe ist erlaubt.
    bereich = parser.add_mutually_exclusive_group(required=True)
    bereich.add_argument("--zentrum", type=float, nargs=2, metavar=("BREITE", "LAENGE"),
                         help="Mittelpunkt in Grad, zusammen mit --groesse")
    bereich.add_argument("--bereich", type=float, nargs=4, metavar=("NORD", "WEST", "SUED", "OST"),
                         help="Kartenausschnitt in Grad")
    bereich.add_argument("--start", type=int, nargs=2, metavar=("X", "Y"),
                         help="linke obere Kachelnummer, zusammen mit --groesse")
    bereich.add_argument("--welt", action="store_true", help="ganze Welt")

    parser.add_argument("--groesse", type=groesse_wert, metavar="BxH",
                        help="Größe in Kacheln, z. B. 5x5 (für --zentrum und --start)")
    parser.add_argument("--quelle", choices=sorted(QUELLEN), default="google",
                        help="vordefinierte Kachelquelle (Standard: google)")
    # Alle Kartenarten aller Quellen; ob sie zur gewählten Quelle passt, prüft main().
    alle_typen = sorted({typ for q in QUELLEN.values() for typ in q.get("kartentypen", {})})
    parser.add_argument("--kartentyp", choices=alle_typen,
                        help="Kartenart der Quelle: google = terrain, roadmap; "
                             "nasa = relief, satellit, nachtlichter, relief-grau; esri = satellit, topo, roadmap, terrain")
    parser.add_argument("--url", help="eigene URL-Vorlage mit {x} {y} {z} und optional {lang}")
    parser.add_argument("--kachelgroesse", type=int, default=256,
                        help="Kachelgröße in Pixeln bei --url (Standard: 256)")
    parser.add_argument("--sprache", default="de", help="Sprache der Beschriftung (Standard: de)")
    parser.add_argument("--ausgabe", default="karte.jpg", help="Ergebnisdatei (Standard: karte.jpg)")
    parser.add_argument("--cache", default="tile", help="Cache-Ordner (Standard: tile)")
    parser.add_argument("--pause", type=float, default=1.0, help="Sekunden Pause nach jedem Download (Standard: 1)")
    parser.add_argument("--timeout", type=float, default=30.0, help="Zeitlimit pro Anfrage in Sekunden (Standard: 30)")
    parser.add_argument("--versuche", type=int, default=3, help="Downloadversuche pro Kachel (Standard: 3)")
    parser.add_argument("--nur-laden", action="store_true", help="nur herunterladen, kein Gesamtbild erzeugen")
    parser.add_argument("--max-megapixel", type=float, default=1000,
                        help="größtes Gesamtbild in Megapixeln (Standard: 1000)")

    args = parser.parse_args()

    # Abhängigkeiten zwischen den Parametern prüfen, die argparse selbst nicht abbilden kann.
    if (args.zentrum is not None or args.start is not None) and args.groesse is None:
        parser.error("--zentrum und --start brauchen zusätzlich --groesse, z. B. --groesse 5x5")
    if args.zoom < 0:
        parser.error("--zoom darf nicht negativ sein")
    if args.versuche < 1:
        parser.error("--versuche muss mindestens 1 sein")
    return args


def main():
    args = lies_argumente()

    # Kachelquelle festlegen: eigene URL oder eine der vordefinierten Quellen.
    if args.url:
        quelle_name = None
        url_vorlage = args.url
        kachelgroesse = args.kachelgroesse
        max_zoom = None
        if args.kartentyp:
            print("Hinweis: --kartentyp wirkt nicht bei einer eigenen --url und wird ignoriert.")
    else:
        quelle = QUELLEN[args.quelle]
        quelle_name = args.quelle
        url_vorlage = quelle["url"]
        kachelgroesse = quelle["kachelgroesse"]
        if "kartentypen" in quelle:
            # Gewählte Kartenart, ohne Angabe die erste der Liste der Quelle.
            kartentyp = args.kartentyp or next(iter(quelle["kartentypen"]))
            if kartentyp not in quelle["kartentypen"]:
                sys.exit(f"Fehler: Die Quelle {args.quelle} kennt die Kartenart '{kartentyp}' nicht. "
                         f"Möglich sind: {', '.join(quelle['kartentypen'])}")
            typ = quelle["kartentypen"][kartentyp]
            url_vorlage = url_vorlage.replace("{typ}", typ["code"])
            max_zoom = typ["max_zoom"]
            # Die Kartenart gehört in den Namen des Cache-Ordners, sonst würden
            # Kacheln verschiedener Kartenarten vermischt.
            quelle_name = f"{quelle_name}_{kartentyp}"
        else:
            max_zoom = quelle["max_zoom"]
            if args.kartentyp:
                print(f"Hinweis: Die Quelle {args.quelle} hat nur eine Kartenart, --kartentyp wird ignoriert.")

    if max_zoom is not None and args.zoom > max_zoom:
        print(f"Hinweis: {quelle_name} liefert Kacheln meist nur bis Zoomstufe {max_zoom}.")

    # Es gibt nur noch eine einzige Zoomangabe; Umrechnung und Download nutzen
    # garantiert denselben Wert (Fehler 4).
    try:
        x0, y0, breite, hoehe = bestimme_bereich(args)
    except ValueError as fehler:
        sys.exit(f"Fehler: {fehler}")

    ordner = cache_ordner(args.cache, quelle_name, url_vorlage, args.sprache, args.zoom)
    gesamt_anzahl = breite * hoehe
    bild_breite, bild_hoehe = breite * kachelgroesse, hoehe * kachelgroesse

    print(f"Zoomstufe {args.zoom}: Kacheln x={x0}..{x0 + breite - 1}, y={y0}..{y0 + hoehe - 1}")
    print(f"{breite} × {hoehe} = {gesamt_anzahl} Kacheln, Gesamtbild {bild_breite} × {bild_hoehe} Pixel")
    print(f"Cache: {ordner}")

    # Alle Kacheln zeilenweise abarbeiten. Ein Fehler bei einer Kachel beendet
    # nicht den ganzen Lauf, die Kachel wird nur vermerkt (Fehler 8).
    # Die frühere Hilfsmatrix "outerM" entfällt vollständig (Fehler 3).
    kacheln = {}
    fehlend = []
    aus_cache = geladen = 0
    # Eine gemeinsame Verbindung für alle Downloads. Es wird kein eigener User-Agent
    # gesetzt, requests schickt seine Standardkennung (python-requests/<Version>).
    sitzung = requests.Session()
    try:
        for zeile in range(hoehe):
            for spalte in range(breite):
                x, y = x0 + spalte, y0 + zeile
                url = url_vorlage.format(x=x, y=y, z=args.zoom, lang=args.sprache)
                pfad, status = lade_kachel(sitzung, url, ordner, x, y, args.timeout, args.versuche)
                kacheln[(spalte, zeile)] = pfad

                if status == "cache":
                    aus_cache += 1
                elif status == "geladen":
                    geladen += 1
                    # Nur nach echten Downloads warten, Cache-Treffer brauchen keine Pause.
                    time.sleep(args.pause)
                else:
                    fehlend.append((x, y, status))
                    print(f"\nKachel x={x}, y={y} fehlt: {status}")

                # Fortschritt in einer Zeile laufend aktualisieren.
                fertig = len(kacheln)
                print(f"\r{fertig}/{gesamt_anzahl} Kacheln ({fertig * 100 // gesamt_anzahl} %) – "
                      f"geladen {geladen}, aus Cache {aus_cache}, fehlend {len(fehlend)}",
                      end="", flush=True)
    except KeyboardInterrupt:
        print("\nAbgebrochen. Bereits geladene Kacheln bleiben im Cache, ein neuer Start macht dort weiter.")
        sys.exit(130)
    finally:
        sitzung.close()
    print()

    # Zusammenfassung der fehlenden Kacheln.
    if fehlend:
        print(f"{len(fehlend)} Kachel(n) konnten nicht geladen werden:")
        for x, y, grund in fehlend[:20]:
            print(f"  x={x}, y={y}: {grund}")
        if len(fehlend) > 20:
            print(f"  ... und {len(fehlend) - 20} weitere")
        print("Ein erneuter Start versucht sie noch einmal.")

    if args.nur_laden:
        print("Fertig (--nur-laden, kein Gesamtbild erzeugt).")
        return

    # Vor dem Zusammensetzen prüfen, ob das Bild in den gesetzten Rahmen passt.
    megapixel = bild_breite * bild_hoehe / 1e6
    if megapixel > args.max_megapixel:
        sys.exit(
            f"Das Gesamtbild hätte {megapixel:.0f} Megapixel (ca. {megapixel * 3 / 1000:.1f} GB Arbeitsspeicher) "
            f"und liegt über --max-megapixel {args.max_megapixel:.0f}. Die Kacheln liegen im Cache. "
            f"Wähle einen kleineren Bereich oder erhöhe --max-megapixel, wenn genug Speicher frei ist."
        )

    endung = os.path.splitext(args.ausgabe)[1].lower()
    if endung in (".jpg", ".jpeg") and max(bild_breite, bild_hoehe) > JPEG_MAX_KANTE:
        sys.exit(f"JPEG erlaubt höchstens {JPEG_MAX_KANTE} Pixel Kantenlänge. "
                 f"Bitte eine Ausgabedatei mit der Endung .png angeben.")

    print(f"Setze {gesamt_anzahl} Kacheln zusammen ...")
    bild = setze_zusammen(kacheln, breite, hoehe, kachelgroesse)
    print(f"Speichere {args.ausgabe} ...")
    speichere(bild, args.ausgabe)
    print(f"Fertig: {args.ausgabe} ({bild_breite} × {bild_hoehe} Pixel)")


if __name__ == "__main__":
    main()
