#!/usr/bin/env python3
"""Genera app/assets/mapa/fiord.json: el estilo Fiord de OpenFreeMap con las
etiquetas ajustadas para Vigía (#102). Volver a correrlo si OpenFreeMap
cambia el estilo:  python3 scripts/estilo_mapa_oscuro.py
- Sin mayúsculas: en mayúsculas los nombres ocupaban más y chocaban con los
  clústeres.
- Departamentos y países más tenues: son contexto; lo que resalta son los focos.
"""

import json
import pathlib
import urllib.request

URL = "https://tiles.openfreemap.org/styles/fiord"
DESTINO = pathlib.Path(__file__).resolve().parent.parent / "app/assets/mapa/fiord.json"
TENUE = "rgba(150, 165, 180, 0.65)"

peticion = urllib.request.Request(URL, headers={"User-Agent": "Vigia (estilo del mapa)"})
with urllib.request.urlopen(peticion, timeout=30) as r:
    estilo = json.load(r)

for capa in estilo["layers"]:
    if capa["type"] != "symbol":
        continue
    capa.get("layout", {}).pop("text-transform", None)
    if capa["id"] == "place_state" or capa["id"].startswith("place_country"):
        capa.setdefault("paint", {})["text-color"] = TENUE

DESTINO.parent.mkdir(parents=True, exist_ok=True)
DESTINO.write_text(json.dumps(estilo, ensure_ascii=False, separators=(",", ":")) + "\n")
print(f"{DESTINO} ({DESTINO.stat().st_size // 1024} KB)")
