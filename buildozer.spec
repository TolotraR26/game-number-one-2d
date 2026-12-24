[app]

# Nom affiche sur le telephone
title = Ranger Force
package.name = rangerforce
package.domain = com.rangerforce

# Code source : main.py + le paquet ranger_force/
source.dir = .
source.include_exts = py,png,jpg,json
source.exclude_dirs = tools,screenshots,.venv,bin,.buildozer,__pycache__,ranger_force/__pycache__

version = 1.0.0

# pygame-ce est compile pour Android par python-for-android (bootstrap sdl2)
requirements = python3,pygame-ce

# Jeu d'action horizontal : paysage uniquement
orientation = landscape
fullscreen = 1
presplash.color = #0a0a14

#android.permissions =
#icon.filename = %(source.dir)s/data/icon.png

[buildozer]
log_level = 2
warn_on_root = 1
