#!/usr/bin/env python3
"""Carte de la mission 19 (27/12, demande de dev : « on met celui de la prairie ») : plan et hauteurs, d'après outils/prairie_bataille/carte_bataille.py.
   python3 outils/plan_prairie.py ; MAKILA_ZONE=prairie python3 outils/construire_monde.py  -> data/prairie.mkw (objets, collisions, hauteurs)
   PYTHONPATH=outils/prairie_bataille PRAIRIE_CARTE=carte_bataille python3 prairie/outils/placer.py DOSSIER ATLAS SOL  -> prairie_herbe.bin, prairie_sol.bin (herbe.bin et terrain.bin renommés)"""
import json, os, sys, numpy as np
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(R, 'outils', 'prairie_bataille'))
import carte_bataille as B
C, N, PAS = 160.0, 81, 4.0; X, Z = np.meshgrid(np.arange(N) * PAS - C, np.arange(N) * PAS - C); H = B.altitude(X, -Z)
json.dump({'nom': 'La prairie de Kibati (mission 19, première du jeu)', 'taille_m': [320, 320], 'relief': {}, 'route': {'points': [[C + a, C + b] for a, b in B.ROUTE], 'largeur_m': 4.0}, 'rues': [], 'riviere': {'points': [], 'largeur_m': 0, 'profondeur_m': 0},
           'objets': [{'type': 'depart', 'x': C, 'z': C + 83, 'yaw': 180.0}], 'clairieres_foret': [{'x': C, 'z': C, 'r': 400}], 'spawns': {'m23': [], 'civils': []}, 'volcans': True}, open(os.path.join(R, 'monde', 'plan_prairie.json'), 'w'), ensure_ascii=False)
json.dump({'n': N, 'pas': PAS, 'x0': 0.0, 'z0': 0.0, 'taille': 320.0, 'hauteurs': H.round(3).ravel().tolist(), 'sols': [[0.0, 0.0, 1.0, 0.0, 0.0]] * (N * N), 'arbres': []}, open(os.path.join(R, 'monde', 'prairie_terrain.json'), 'w'))
