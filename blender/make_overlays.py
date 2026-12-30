#!/usr/bin/env python3
"""
Generates blender/overlays.ass for the Blender 3D remake: burned-in captions
from deliverables/subtitles.srt plus the film's titles, plaques, accuracy
tags and the NEIGH! burst.
"""

import os
import re

ROOT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(ROOT)
SRT = os.path.join(REPO, "deliverables", "subtitles.srt")
OUT = os.path.join(ROOT, "overlays.ass")

GOLD = "&H0055B9E9&"      # #e9b955 in ASS BGR
CREAM = "&H00DBF3FF&"     # #fff3db
CRIMSON = "&H00281EB2&"   # #b21e28
INK = "&H000A0709&"


def ts(seconds):
    seconds = max(0.0, float(seconds))
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = seconds % 60
    return "%d:%02d:%05.2f" % (h, m, s)


def parse_srt(path):
    blocks = []
    if not os.path.exists(path):
        return blocks
    text = open(path, encoding="utf-8").read().replace("\r\n", "\n")
    for raw in re.split(r"\n\s*\n", text.strip()):
        lines = [ln for ln in raw.split("\n") if ln.strip()]
        if len(lines) < 3:
            continue
        m = re.match(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)", lines[1])
        if not m:
            continue
        g = list(map(int, m.groups()))
        start = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000.0
        end = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000.0
        blocks.append((start, end, "\n".join(lines[2:])))
    return blocks


def esc(text):
    return text.replace("\n", "\\N").replace("{", "(").replace("}", ")")


def main():
    events = []

    def ev(start, end, style, text, extra=""):
        events.append("Dialogue: 0,%s,%s,%s,,0,0,0,,%s%s" % (ts(start), ts(end), style, extra, text))

    # ---- captions from the SRT (bottom, above safe area)
    for start, end, text in parse_srt(SRT):
        ev(start - 0.04, end + 0.08, "Caption", esc(text), "{\\fad(90,120)}")

    # ---- chrome
    ev(0.0, 49.5, "Chrome", "ANCIENT CIVILIZATIONS · EP. 04", "{\\an7\\pos(54,44)}")
    ev(0.0, 30.15, "Pill", "RECONSTRUCTION", "{\\an8\\pos(540,40)\\fad(200,150)}")
    ev(30.15, 36.65, "PillRed", "IMAGINED SCENE", "{\\an8\\pos(540,40)}")
    ev(36.65, 44.70, "Pill", "ANCIENT ACCOUNT · SUETONIUS", "{\\an8\\pos(540,40)}")
    ev(44.70, 49.5, "PillRed", "IMAGINED PORTRAIT", "{\\an8\\pos(540,40)}")

    # ---- scene 0
    ev(3.95, 5.38, "Red", "A HORSE?!", "{\\an5\\pos(540,820)\\frz-7\\fad(60,80)}")

    # ---- scene 1
    ev(7.85, 13.5, "Title", "INCITATUS", "{\\an8\\pos(540,116)\\fad(160,160)}")
    ev(8.25, 13.5, "SubSmall", "EMPEROR CALIGULA'S FAVORITE HORSE", "{\\an8\\pos(540,270)}")

    # ---- scene 2
    ev(14.25, 19.5, "TitleMid", "{\\fs68}A PALACE FOR A HORSE", "{\\an8\\pos(540,112)\\fad(160,160)}")

    # ---- scene 3 plaques
    ev(20.02, 21.15, "Plaque", "BARLEY & GOLD\\N{\\fs25}{\\c&H00D8F2FF&}CASSIUS DIO · ROMAN HISTORY 59.14", "{\\an7\\pos(52,168)\\fad(80,80)}")
    ev(21.42, 23.2, "Plaque", "JEWELED COLLAR\\N{\\fs25}{\\c&H00D8F2FF&}SUETONIUS · LIFE OF CALIGULA 55", "{\\an7\\pos(52,168)\\fad(80,80)}")
    ev(23.55, 24.55, "Plaque", "PURPLE BLANKETS\\N{\\fs25}{\\c&H00D8F2FF&}SUETONIUS · LIFE OF CALIGULA 55", "{\\an7\\pos(52,168)\\fad(80,120)}")
    ev(24.72, 26.5, "Red", "VERY SPOILED.", "{\\an5\\pos(540,520)\\frz-3\\fad(80,120)}")

    # ---- scene 4 mock approval card
    ev(28.72, 30.1, "PlaqueCard", "SENATE APPROVAL\\N{\\fs170\\c&H00281EB2&}0%\\N{\\fs22}BASED ON FACIAL EXPRESSIONS", "{\\an5\\pos(790,430)\\fad(100,100)}")

    # ---- scene 5
    ev(30.6, 36.4, "Plaque", "CONSUL?", "{\\an5\\pos(540,1230)\\fad(100,100)}")
    ev(34.25, 35.75, "Huge", "NEIGH!", "{\\an5\\pos(540,470)\\frz-4\\fad(40,160)}")

    # ---- scene 6A: historical account card
    ev(37.2, 44.55, "CardHead", "ANCIENT ACCOUNT · SUETONIUS", "{\\an5\\pos(540,300)\\fad(120,150)}")
    ev(37.7, 44.55, "Quote", "“He is said to have planned\\Nto make Incitatus consul.”", "{\\an5\\pos(540,660)\\fad(120,150)}")
    ev(39.7, 44.55, "CardNote", "The horse never actually became consul —\\Nancient writers say Caligula only planned it.", "{\\an5\\pos(540,990)}")
    ev(40.2, 44.55, "CardHead", "HISTORIANS STILL DEBATE", "{\\an5\\pos(540,1060)}")
    ev(41.7, 44.55, "QuoteSmall", "real plan?   ·   a joke?   ·   exaggeration?", "{\\an5\\pos(540,1150)}")

    # ---- scene 6B: finale
    ev(45.05, 49.4, "Title", "{\\fs94}THE HORSE\\NWHO WOULD BE\\NCONSUL.", "{\\an8\\pos(540,104)\\fad(120,160)}")
    ev(46.55, 49.4, "Tag", "ROMAN POLITICS WAS ABSOLUTELY WILD.", "{\\an5\\pos(540,1270)\\fad(100,160)}")

    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Caption,DejaVu Sans,62,&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,6,3,2,64,64,290,1
Style: Title,DejaVu Serif,112,&H0055B9E9,&H00FFFFFF,&H00120805,&H90000000,-1,0,0,0,100,100,2,0,1,5,4,8,60,60,100,1
Style: TitleMid,DejaVu Serif,88,&H00DBF3FF,&H00FFFFFF,&H00120805,&H90000000,-1,0,0,0,100,100,1,0,1,5,4,8,60,60,110,1
Style: SubSmall,DejaVu Sans,26,&H00DBF3FF,&H00FFFFFF,&H00120805,&H80000000,-1,0,0,0,100,100,3,0,1,3,2,8,60,60,60,1
Style: Chrome,DejaVu Sans,25,&H00DBF3FF,&H00FFFFFF,&H00120805,&H80000000,-1,0,0,0,100,100,2.4,0,1,3,2,7,40,40,40,1
Style: Pill,DejaVu Sans,23,&H00DBF3FF,&H00FFFFFF,&H00120805,&H90000000,-1,0,0,0,100,100,2.4,0,1,4,2,8,40,40,30,1
Style: PillRed,DejaVu Sans,23,&H00DBF3FF,&H00FFFFFF,&H00502010,&H90000000,-1,0,0,0,100,100,2.4,0,1,4,2,8,40,40,30,1
Style: Plaque,DejaVu Sans,50,&H0055B9E9,&H00FFFFFF,&H00100805,&H90000000,-1,0,0,0,100,100,1.6,0,1,5,3,7,50,50,120,1
Style: PlaqueCard,DejaVu Sans,34,&H0055B9E9,&H00FFFFFF,&H00060508,&HB0000000,-1,0,0,0,100,100,1.2,0,3,14,4,5,50,50,160,1
Style: Red,DejaVu Sans,108,&H00D4F0FF,&H00FFFFFF,&H00281EB2,&HB0000000,-1,0,0,0,100,100,2,0,3,18,4,5,60,60,120,1
Style: Huge,DejaVu Sans,224,&H0055B9E9,&H00FFFFFF,&H000A0504,&H90000000,-1,0,0,0,100,100,3,0,1,16,6,5,60,60,120,1
Style: CardHead,DejaVu Sans,36,&H00281EB2,&H00FFFFFF,&H00100805,&H80000000,-1,0,0,0,100,100,3,0,1,3,2,5,60,60,120,1
Style: Quote,DejaVu Serif,62,&H00DBF3FF,&H00FFFFFF,&H00100805,&HA0000000,-1,1,0,0,100,100,1,0,1,4,3,5,60,60,120,1
Style: QuoteSmall,DejaVu Serif,38,&H00DBF3FF,&H00FFFFFF,&H00100805,&H80000000,-1,0,0,0,100,100,1,0,1,3,2,5,60,60,120,1
Style: CardNote,DejaVu Sans,30,&H00DBF3FF,&H00FFFFFF,&H00100805,&H80000000,-1,0,0,0,100,100,0.6,0,1,3,2,5,60,60,120,1
Style: Tag,DejaVu Sans,34,&H000A0709,&H00FFFFFF,&H0055B9E9,&H90000000,-1,0,0,0,100,100,2,0,3,18,4,5,60,60,120,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(header)
        f.write("\n".join(events) + "\n")
    print("Wrote", OUT, "with", len(events), "events")


if __name__ == "__main__":
    main()
