# Version navigateur (Godot Web) — 16/12

But : jouer à MAKILA depuis un lien (Vercel), sans rien installer, sur PC ou téléphone.

## Ce qui change dans le jeu (seulement quand il tourne dans un navigateur)
- Profil graphique **WEB** choisi tout seul (`PROFILES/quality_profiles.gd`) : aucune ombre, vue 240 m cachée par la brume,
  image 3D à 70 %, 6 habitants au plus, arbres isolés en niveau 2, plantes Poly Haven lourdes retirées, 10 civils.
- Patrick (3e personne et bras en 1re personne) et les M23 utilisent `soldat_web_v9.glb` : copie du modèle léger
  simplifiée (~12 000 triangles au lieu de ~19 000). Le modèle léger, le modèle normal et le héros 55k restent inchangés.
- Seule la carte Rutshuru / Kivunda est dans le téléchargement (comme la démo PC).
- Les touches s'affichent « Z/W », « Q/A » : le navigateur ne dit pas si le clavier est AZERTY ou QWERTY.

## Construire
```
TOOLS/web/construire_web.sh /tmp/makila_web_site
```
Le script copie le projet dans /tmp, y réduit les textures (512 px couleur, 256 px relief) et les animations des
personnages (15 images/s), puis exporte avec le préréglage « Web » (modèles `web_nothreads` : pas besoin des en-têtes
COOP/COEP, marche sur Vercel et sur iPhone). Le projet d'origine n'est jamais modifié.

## Tester en local
```
cd /tmp/makila_web_site && npx http-server -p 8080
```
puis ouvrir http://localhost:8080.

## Taille (16/12)
index.pck ≈ 52 Mo + index.wasm 39,5 Mo (≈ 10 Mo compressé par le serveur).
