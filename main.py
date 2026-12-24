#!/usr/bin/env python3
"""Ranger Force - point d'entree (PC et Android).

Usage PC :
    python main.py
    python main.py --touch        # affiche les commandes tactiles (mobile)
    python main.py --no-audio
    python main.py --fullscreen
"""

import argparse
import os
import sys


def main(argv=None):
    os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
    parser = argparse.ArgumentParser(description="Ranger Force - jeu d'action 2D")
    parser.add_argument("--touch", action="store_true", help="force les commandes tactiles")
    parser.add_argument("--no-audio", action="store_true", help="coupe le son")
    parser.add_argument("--fullscreen", action="store_true", help="demarre en plein ecran")
    args, _ = parser.parse_known_args(argv)

    if args.touch:
        os.environ["RANGER_TOUCH"] = "1"
    if args.no_audio:
        os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

    from ranger_force.game import Game
    game = Game(audio=not args.no_audio, fullscreen=args.fullscreen)
    game.run()


if __name__ == "__main__":
    main(sys.argv[1:])
