> [!NOTE]
> **Utilisation de l’IA:** Ce projet est développé avec l’aide de l’IA.

<p align="center">
  <img src="breath_of_fire_recomp_logo.png" alt="Breath of Fire Recomp" width="700">
</p>
<p align="center"><a href="README.md">English</a> · <strong>Français</strong> · <a href="README.de.md">Deutsch</a> · <a href="README.ja.md">日本語</a></p>
<p align="center">Une recompilation native de Breath of Fire sur Game Boy Advance pour Windows, Linux et macOS.</p>
<p align="center"><a href="https://github.com/Adeelshah001/bof1-Recomp/releases/latest"><strong>Télécharger la dernière version</strong></a></p>
<p align="center"><a href="https://adeelshah001.github.io/bof1-Recomp/dashboard/"><strong>Tableau de bord du développement</strong></a></p>
<p align="center"><a href="https://ko-fi.com/adeelshah"><img src="Ko-fi%20banner.png" alt="Soutenir le projet sur Ko-fi" width="300"></a></p>

## Fonctionnalités

- **Lanceur Omni :** utilisez une ROM GBA d’origine compatible (États-Unis, Europe ou Japon). Le lanceur prépare et compile le jeu à la première utilisation.
- **Menu Recomp :** ouvrez-le avec **F1** ou la gâchette gauche. Mettez le jeu en pause, réglez les options, recherchez des mises à jour ou quittez après confirmation.
- **Affichage :** écran large avec la version américaine, plein écran, taille de fenêtre automatique ou de 1× à 10×, et filtres optionnels (lignes de balayage ou filtrage bilinéaire). Les lignes de balayage nécessitent une échelle d’affichage d’au moins 2×.
- **Commandes :** personnalisez le clavier et la manette, attribuez jusqu’à deux touches ou boutons à chaque action et, si vous le souhaitez, utilisez un bouton pour plusieurs actions. Les libellés du menu Commandes suivent le périphérique actif.
- **Avance rapide :** passez de Désactivé à 2× puis à 4× sans couper le son du jeu.
- **Sauvegarde persistante :** sauvegardez là où le jeu d’origine le permet. Reprendre la partie n’efface plus cette sauvegarde.
- **Breath of Fire Improved 2.2 :** le correctif de ThegreatBen pour la version américaine est inclus. Les versions européenne et japonaise intègrent une partie vérifiée des modifications et restent des versions préliminaires.

## Langues du jeu

- **ROM américaine :** anglais.
- **ROM européenne :** anglais, français et allemand, avec une sauvegarde commune.
- **ROM japonaise :** japonais.

Sauvegardez avant de changer de langue : le jeu redémarre. Un changement de région nécessite la ROM correspondante et utilise une sauvegarde distincte.

## Prérequis et démarrage

1. Téléchargez le fichier ZIP pour Windows x64, Linux x86-64 ou macOS (Apple Silicon ou Intel).
2. Extrayez tout le contenu dans un dossier accessible en écriture. Placez votre ROM non modifiée dans `game/` ou sélectionnez-la au lancement.
3. Ouvrez `BOF1R.exe` sous Windows ou Linux, ou `BOF1R.command` sous macOS. Le jeu est compilé au premier lancement.

Consultez le [guide d’installation (en anglais)](docs/player-setup.txt) pour les dépendances et les mises à jour. Si une nouvelle installation sous Windows indique que Git est introuvable, installez Git for Windows et ajoutez-le à la variable PATH. Le paquet inclut un BIOS libre, mais aucun BIOS Nintendo ni aucune ROM de jeu.

## Code source et contributions

Ce projet utilise [GBARecomp](https://github.com/mstan/gbarecomp) et SDL2. Consultez le [script de compilation Windows](start_bof1r_recomp.ps1) ou [ouvrez un ticket](https://github.com/Adeelshah001/bof1-Recomp/issues) pour signaler un problème. Ne publiez ni fichiers de jeu ni sauvegardes dans le dépôt.

Ce projet de fans n’est pas officiel. Breath of Fire et les éléments du jeu d’origine appartiennent à leurs ayants droit respectifs.
