#!/usr/bin/env python3
"""Make a stand-in for "Segoe UI" Black, which the community server's Word Highlight subtitle preset asks for:
Noto Sans Black (OFL) with its names changed. Not the Microsoft font. usage: compat_font.py SOURCE.ttf OUT.ttf
"""
import sys

from fontTools.ttLib import TTFont

NAMES = {1: "Segoe UI", 16: "Segoe UI", 2: "Black", 17: "Black", 4: "Segoe UI Black", 6: "SegoeUI-Black"}
font = TTFont(sys.argv[1])
for record in font["name"].names:
    if record.nameID in NAMES:
        record.string = NAMES[record.nameID]
font.save(sys.argv[2])
