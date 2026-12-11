# Fly-in — Guide de compréhension du projet

Ce document est une documentation personnelle en français. Il explique comment le programme est organisé, comment une simulation avance et où chercher lorsqu'on souhaite comprendre ou modifier une fonctionnalité.

## 1. Objectif du programme

Fly-in simule le déplacement d'une flotte de drones dans un réseau de zones reliées entre elles.

Chaque drone doit partir de la zone de départ et rejoindre la zone d'arrivée. Le programme cherche à terminer la livraison de toute la flotte en un nombre de tours aussi faible que possible, tout en respectant les règles suivantes :

- une zone possède une capacité d'accueil ;
- une connexion limite le nombre de drones qui peuvent l'emprunter simultanément ;
- certaines zones demandent deux tours pour être traversées ;
- les déplacements d'un même tour sont planifiés ensemble ;
- une zone bloquée ne peut pas être traversée.

Le projet utilise une représentation de graphe construite dans le code, sans bibliothèque externe de logique de graphe.

## 2. Organisation des fichiers

| Fichier | Rôle |
|---|---|
| `main.py` | Point d'entrée : lit les arguments, crée la simulation et choisit le mode terminal ou graphique. |
| `models.py` | Définit les objets métier : `Zone`, `Connection`, `Drone` et `ZoneType`. |
| `graph.py` | Stocke les zones, les connexions et les voisins de chaque zone. |
| `map_parser.py` | Lit le fichier de carte, vérifie sa syntaxe et construit le graphe. |
| `pathfinder.py` | Recherche plusieurs itinéraires possibles entre le départ et l'arrivée. |
| `simulation.py` | Crée la flotte, répartit les itinéraires et pilote l'avancement de la simulation. |
| `scheduler.py` | Décide quels drones peuvent se déplacer pendant un tour, en respectant les capacités. |
| `exceptions.py` | Contient les erreurs propres à la lecture des cartes et à la simulation. |
| `visualizer.py` | Met en forme les déplacements dans le terminal, avec ou sans couleurs ANSI. |
| `pygame_visualizer.py` | Affiche le réseau et anime les drones dans une fenêtre Pygame. |
| `tests/` | Regroupe les tests unitaires et les tests d'intégration de la ligne de commande. |
| `maps/` | Contient les cartes de niveaux easy, medium, hard et challenger. |
| `Makefile` | Regroupe les commandes d'installation, d'exécution, de vérification et de nettoyage. |

## 3. Déroulement général d'une exécution

1. `main.py` reçoit le chemin d'une carte et les options de lancement.
2. `MapParser` lit le fichier et vérifie les déclarations.
3. `ZoneGraph` reçoit les zones et les connexions validées.
4. `PathFinder` recherche jusqu'à douze itinéraires candidats (ou moins si la flotte compte moins de drones).
5. `DroneSimulation` attribue un itinéraire à chaque drone, puis améliore cette attribution en évaluant les résultats avec une copie du véritable ordonnanceur.
6. `TurnScheduler` calcule les déplacements possibles pour le tour suivant.
7. La simulation répète cette opération jusqu'à ce que tous les drones soient arrivés.
8. Le résultat est affiché dans le terminal ou dans la fenêtre Pygame.

Le moteur de simulation ne dépend pas de Pygame. L'interface graphique observe et présente l'état du moteur ; elle ne définit pas les règles de déplacement.

## 4. Les objets principaux

### Zone — `models.py`

Une zone possède notamment :

- un nom et des coordonnées `x`, `y` ;
- un type (`normal`, `blocked`, `restricted` ou `priority`) ;
- une capacité maximale `max_drones` ;
- la liste des identifiants des drones qui l'occupent ;
- des indicateurs qui précisent si elle est le départ ou l'arrivée.

Le coût d'entrée est d'un tour pour les zones ordinaires et prioritaires, et de deux tours pour les zones restreintes.

### Connexion — `models.py`

Une connexion relie deux zones dans les deux sens. Sa capacité `max_link_capacity` limite le nombre de drones qui peuvent l'utiliser simultanément.

### Drone — `models.py`

Un drone possède un identifiant stable, sa zone actuelle et son état de livraison. Lorsqu'il traverse une connexion vers une zone restreinte, ses attributs de transit mémorisent la connexion, la destination et le temps restant.

### Graphe — `graph.py`

`ZoneGraph` utilise :
- un dictionnaire pour retrouver une zone par son nom ;
- un dictionnaire pour retrouver une connexion ;
- une liste d'adjacence (ensemble de voisins) pour chaque zone.

Les connexions sont bidirectionnelles. Les doublons sont refusés, même si la seconde déclaration inverse les deux extrémités.

## 5. Types de zones et capacités

| Type | Comportement |
|---|---|
| `normal` | Entrée en un tour. |
| `priority` | Entrée en un tour ; le chercheur d'itinéraires la favorise lorsque les coûts sont égaux. |
| `restricted` | Traversée en deux tours. Le drone est d'abord en transit sur la connexion, puis arrive dans la zone au tour suivant. |
| `blocked` | Zone inaccessible ; elle est ignorée pendant la recherche des itinéraires. |

Règles de capacité :

- La capacité par défaut d'une zone ordinaire est de un drone.
- `max_drones` remplace cette capacité par défaut.
- La capacité par défaut d'une connexion est de un drone.
- `max_link_capacity` remplace cette capacité.
- Les zones de départ et d'arrivée ne limitent pas le nombre de drones présents.
- Lorsqu'un drone quitte une zone, la place libérée peut être réutilisée pendant le même tour.
- Un drone en transit vers une zone restreinte réserve déjà une place dans cette zone.

## 6. Lecture d'une carte

Le parseur reconnaît les déclarations de nombre de drones, de zones et de connexions. Les lignes vides et les commentaires commençant par `#` sont ignorés.

Exemple simplifié :

```text
nb_drones: 2
start_hub: start 0 0
hub: middle 1 0
end_hub: finish 2 0
connection: start-middle
connection: middle-finish
```

Les attributs de zone acceptés sont `color`, `zone` et `max_drones`. Les connexions acceptent `max_link_capacity`. Les capacités doivent être des entiers strictement positifs.

Le parseur vérifie notamment :
- la présence d'un nombre de drones positif ;
- la présence d'un seul départ et d'une seule arrivée ;
- l'unicité des noms de zones ;
- les types et attributs autorisés ;
- l'existence des deux zones reliées par chaque connexion ;
- l'absence de connexions dupliquées.

Les erreurs de lecture indiquent le numéro de ligne lorsque celui-ci est disponible.

## 7. Recherche et attribution des itinéraires

### Recherche — `pathfinder.py`

`PathFinder.find_routes` utilise une recherche à coût uniforme pour énumérer des chemins simples, c'est-à-dire des chemins qui ne repassent pas deux fois par la même zone.

Les itinéraires sont classés par coût de déplacement. En cas d'égalité, les zones prioritaires servent de critère secondaire. La recherche ignore les zones bloquées et possède une limite d'expansion pour éviter un calcul sans fin sur un graphe très dense.

### Répartition — `simulation.py`

La répartition commence par une heuristique qui estime la charge des zones intermédiaires et des connexions. Cette première attribution sert de point de départ.

Ensuite, `_optimize_routes` effectue une amélioration locale (descente par coordonnées) : il essaie de remplacer l'itinéraire d'un drone par chacun des itinéraires candidats. Chaque attribution candidate est évaluée en exécutant une simulation isolée avec une copie du graphe et de l'ordonnanceur réels.

Le score compare d'abord le tour auquel le dernier drone arrive (durée totale de la flotte), puis la somme des tours d'arrivée individuels. Une modification n'est conservée que si elle améliore strictement le score. Deux passages au maximum sont effectués.

Cette méthode améliore la répartition sur les cartes fournies, mais ne constitue pas une preuve d'optimalité globale. Le nombre d'itinéraires candidats et le nombre de passages sont volontairement bornés.

## 8. Déroulement d'un tour — `scheduler.py`

À chaque tour, l'ordonnanceur :

1. Termine les traversées restreintes qui doivent arriver à destination.
2. Repère les drones qui ne sont ni livrés ni en transit.
3. Détermine leur prochaine zone à partir de l'itinéraire attribué.
4. Calcule la pression sur les zones de destination et l'utilisation des connexions.
5. Accepte les déplacements qui respectent les capacités des connexions, des zones et les réservations de transit.
6. Applique les déplacements acceptés et marque comme livrés les drones arrivés à destination.

Les déplacements différés sont réexaminés tant que des déplacements acceptés libèrent des ressources. Cela permet à un drone d'entrer dans une zone pendant le même tour où un autre drone la quitte.

Si aucun déplacement n'est possible alors qu'il reste des drones à livrer, la simulation lève une `SimulationError` au lieu de rester bloquée indéfiniment.

## 9. Affichage dans le terminal

La sortie du terminal conserve une ligne par tour et les mêmes informations de déplacement que le moteur produit.

Lorsque la sortie standard est un vrai terminal, les couleurs ANSI sont activées automatiquement :
- identifiant du drone : cyan et gras ;
- destination ordinaire : vert ;
- traversée d'une connexion restreinte : jaune ;
- numéro du tour : cyan et gras.

Les couleurs sont désactivées automatiquement lorsque la sortie est redirigée (par exemple dans un fichier ou un script), afin de ne pas polluer les résultats des tests et des benchmarks. La variable d'environnement `NO_COLOR` permet également de les désactiver.

Aucune bibliothèque de couleurs supplémentaire n'est nécessaire.

## 10. Interface graphique Pygame

L'interface se lance avec l'option `--gui`. Elle affiche les zones, les connexions, les capacités et les drones. Les déplacements sont animés entre deux positions plutôt que représentés par un saut instantané.

Commandes clavier :

| Touche | Action |
|---|---|
| Espace | Démarrer ou mettre en pause. |
| N | Avancer d'un tour. |
| R | Réinitialiser la simulation. |
| F11 | Basculer en plein écran. |
| Échap | Quitter. |

L'installation de Pygame est séparée de celle du moteur, avec `make install-gui`.

## 11. Installation et commandes utiles

Le projet utilise un environnement virtuel Python local nommé `.venv/`. L'activation manuelle de cet environnement n'est pas obligatoire : le Makefile appelle directement ses exécutables.

```bash
# Créer l'environnement et installer les dépendances de développement
make install

# Installer les dépendances graphiques
make install-gui

# Lancer une carte dans le terminal
make run ARGS="maps/easy/01_linear_path.txt"

# Lancer une carte dans Pygame
make run ARGS="maps/easy/01_linear_path.txt --gui"

# Exécuter les tests
python -m unittest discover -s tests -v

# Vérifications de style et de typage
make lint
make lint-strict

# Nettoyer les fichiers temporaires et l'environnement virtuel
make clean
```

Pour mesurer le nombre de tours d'une carte sans afficher les mouvements :

```bash
output=$(make -s run ARGS="maps/challenger/01_the_impossible_dream.txt")
printf '%s\\n' "$output" | awk 'NF { turns++ } END { print turns + 0 }'
```

## 12. Résultats de référence des cartes fournies

Résultats mesurés localement après l'optimisation du routage :

| Niveau | Carte | Nombre de tours |
|---|---|---:|
| Easy | `01_linear_path` | 4 |
| Easy | `02_simple_fork` | 4 |
| Easy | `03_basic_capacity` | 4 |
| Medium | `01_dead_end_trap` | 8 |
| Medium | `02_circular_loop` | 15 |
| Medium | `03_priority_puzzle` | 7 |
| Hard | `01_maze_nightmare` | 13 |
| Hard | `02_capacity_hell` | 16 |
| Hard | `03_ultimate_challenge` | 26 |
| Challenger | `01_the_impossible_dream` | **43** |

Ces nombres sont des observations issues des benchmarks, et non des garanties pour toutes les cartes possibles. Le Challenger doit rester sous la limite de 45 tours sans dégrader les neuf autres résultats de référence.

## 13. Repères pour comprendre ou modifier le code

- Pour changer la syntaxe d'une carte : commencer par `map_parser.py` et ses tests.
- Pour changer la représentation des zones ou des drones : regarder `models.py`.
- Pour comprendre les voisins et les connexions : regarder `graph.py`.
- Pour modifier la recherche des chemins : regarder `pathfinder.py`.
- Pour modifier la répartition des drones : regarder `simulation.py`.
- Pour modifier les règles d'un tour ou les capacités : regarder `scheduler.py` et ses tests.
- Pour modifier les couleurs de la sortie texte : regarder `visualizer.py`.
- Pour modifier l'affichage animé : regarder `pygame_visualizer.py`.
- Pour modifier les options de lancement : regarder `main.py`.

Avant de valider une modification du moteur, exécuter les tests, les deux niveaux de lint et les benchmarks des dix cartes. Une amélioration du Challenger n'est acceptable que si les neuf autres cartes ne régressent pas.
