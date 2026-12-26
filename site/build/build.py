#!/usr/bin/env python3
"""Publie le site d'Exemplia avec moteur-publication. Réglages : content/site.yml.

Usage : python3 site/build/build.py
"""

from pathlib import Path

from moteur_publication import publier

publier(Path(__file__).resolve().parent.parent)
