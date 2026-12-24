# Ranger Force

Jeu d'action 2D de style **Contra** (run and gun), ecrit en Python avec **pygame-ce**.
Un seul code source : il tourne sur PC (Windows, Linux, macOS) et sur Android.

![Titre](screenshots/01_title.png)
![Niveau 1](screenshots/04_stage1.png)
![Boss du niveau 2](screenshots/07_stage2_boss.png)
![Niveau 3](screenshots/08_stage3.png)
![Commandes tactiles](screenshots/15_touch.png)

## Contenu du jeu

- **3 niveaux** a defilement horizontal : Jungle Perdue, Forteresse d'Acier, Noyau Omega.
- **3 boss** avec deux phases : Char de Fer, Faucon de Fer, Noyau Omega.
- **4 armes** : carabine, mitrailleuse, dispersion (5 balles en eventail), laser percutant.
  Les armes arrivent par capsule ou par pod volant (a abattre).
- **5 types d'ennemis** : soldat, assaillant, mitrailleur, tourelle, drone, plus les pods.
- **Visee dans 8 directions** (sol et air), position a plat ventre, plateformes traversables.
- **3 vies**, reapparition au dernier point sur, bref moment d'invulnerabilite.
- **Jouabilite mobile** : joystick virtuel + boutons TIR / SAUT + bouton pause.
- **Manette** : croix, A = saut, X = tir, Start = pause.
- **Graphismes 100 % proceduraux** (aucune image externe), **17 sons et 5 musiques chiptune**
  synthetises au demarrage. Meilleur score sauvegarde.

## Installation (PC)

Python 3.9 ou plus recent.

```bash
python -m venv .venv
.venv/bin/pip install -r requirements.txt      # Windows : .venv\Scripts\pip install -r requirements.txt
.venv/bin/python main.py
```

Options : `python main.py --touch` (affiche les commandes tactiles), `--no-audio`, `--fullscreen`.
`F11` bascule le plein ecran. La fenetre est redimensionnable.

## Commandes

| Action | Clavier | Manette | Mobile |
|---|---|---|---|
| Se deplacer / viser | Fleches ou ZQSD / WASD | Croix | Joystick virtuel |
| Saut | Espace, K, C | A | Bouton SAUT |
| Tir (maintenir) | X, J, Ctrl | X ou B | Bouton TIR |
| A plat ventre / viser en bas | Bas | Bas | Joystick vers le bas |
| Descendre d'une plateforme | Bas + Saut | Bas + A | Joystick bas + SAUT |
| Pause | Entree ou P | Start | Bouton pause (haut droite) |
| Retour / menu | Echap | Select | Bouton Retour Android |

## Version Android

Le jeu utilise le meme code. Sur telephone, `Android` est detecte automatiquement et les
commandes tactiles s'affichent. L'empaquetage passe par **Buildozer** (python-for-android,
bootstrap SDL2, recette `pygame-ce`) avec le fichier `buildozer.spec` fourni.

Sur une machine Linux avec Buildozer installe (voir la documentation Buildozer) :

```bash
buildozer -v android debug      # construit bin/rangerforce-1.0.0-....apk
```

Pour tester les commandes tactiles sur PC : `python main.py --touch` (la souris simule le doigt).

## Structure

```
main.py                    point d'entree (PC et Android)
buildozer.spec             configuration de l'APK Android
requirements.txt           pygame-ce
ranger_force/
  settings.py              constantes (resolution 512x288, physique, armes)
  game.py                  fenetre, mise a l'echelle entiere, boucle, scenes, score
  scenes.py                titre, commandes, intro, jeu, pause, game over, victoire
  entities.py              joueur, 6 ennemis, 3 boss, balles, bonus
  levels.py                3 niveaux construits par code (sol, fosses, plateformes, ennemis)
  tilemap.py               carte de tuiles, collisions, plateformes traversables
  art.py                   pixel art procedural, fonds parallaxe, tuiles, boss
  pixelfont.py             police pixel 5x7 dessinee par code
  audio.py                 effets sonores et musiques chiptune synthetises
  input.py                 clavier, manette, commandes tactiles
tools/smoke.py             test automatique complet (sans affichage)
```

## Test automatique

```bash
.venv/bin/python tools/smoke.py
```

Le script pilote le vrai jeu sans affichage : il traverse les 3 niveaux avec un bot, bat les
3 boss, verifie la victoire, la chute dans une fosse, la pause, le game over, les commandes
tactiles et l'audio, puis ecrit des captures dans `screenshots/`.

## Choix techniques

- **pygame-ce** : meme API que pygame, developpement actif, et surtout il existe une recette
  Android officielle dans python-for-android (`requirements = python3,pygame-ce`). Un seul code
  sert donc le PC et le mobile.
- **Kivy** est excellent pour les interfaces tactiles, mais l'utiliser ici aurait oblige a
  reecrire le moteur de jeu. Les commandes tactiles sont dessinees par le jeu lui-meme.
- **Arcade** et **gamekit2d** sont agreables sur PC, mais n'ont pas de chaine Android simple.
- La resolution interne est de 512x288 et l'image est agrandie par un facteur entier quand
  c'est possible : le pixel art reste net sur telephone.
