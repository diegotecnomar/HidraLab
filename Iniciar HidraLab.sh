#!/bin/sh
# Abre HidraLab desde la carpeta donde se encuentra este archivo.
cd "$(dirname "$0")" || exit 1
exec python3 hidralab.py
