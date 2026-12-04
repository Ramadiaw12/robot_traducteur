# 🤖 Robot traducteur multilingue

Un robot qui **comprend une demande dite ou écrite en français**, la **traduit en anglais ou en darija** (l'arabe marocain), **la lit à voix haute** et **garde une trace de chaque échange** pour repérer ses erreurs.

Tout fonctionne **en local** : aucun service en ligne, aucun coût d'utilisation, aucune donnée qui quitte l'ordinateur (une connexion n'est nécessaire qu'au premier lancement, pour télécharger les modèles).

> Projet capstone S9, HESTIM, cycle ingénieur 5ᵉ année, filière IIIA, 2026/2027.
> Réalisé par **Ramatoulaye Diawane** et **Awa Aimée Benzekry**, encadrés par **Dr. Sridath Tula**.

<!-- Ajouter ici une capture du tableau de bord : ![Tableau de bord](docs/tableau_de_bord.png) -->

## Sommaire

1. [Exemple](#exemple)
2. [Comment ça marche](#comment-ça-marche)
3. [Installation](#installation)
4. [Utilisation](#utilisation)
5. [Utiliser la chaîne dans son propre code](#utiliser-la-chaîne-dans-son-propre-code)
6. [Configuration](#configuration)
7. [Structure du dépôt](#structure-du-dépôt)
8. [Historique des échanges](#historique-des-échanges)
9. [Intégration ROS 2](#intégration-ros-2)
10. [État du projet et limites](#état-du-projet-et-limites)
11. [Dépannage](#dépannage)
12. [Pistes d'amélioration](#pistes-damélioration)

---

## Exemple

| | |
|---|---|
| **On dit au robot** | « Comment on dit merci beaucoup en darija ? » |
| **Ce que le LLM comprend** | texte à traduire : `merci beaucoup` · langue : `darija` |
| **Traduction** | `شكرا بزاف` |
| **Sortie** | la traduction s'affiche et est lue à voix haute |

Sans le LLM, le modèle de traduction recevrait toute la phrase, « Comment on dit » compris, et la traduirait telle quelle. Le LLM sert à isoler **ce qu'il faut traduire** et **dans quelle langue**.

## Comment ça marche

Le système est une **chaîne de quatre modèles pré-entraînés**. Nous n'en entraînons aucun : nous les assemblons.

```mermaid
flowchart LR
    E["Entrée<br/>voix ou texte<br/>(français)"] --> W["Whisper<br/>voix → texte"]
    W --> L["LLM Qwen 2.5<br/>comprend la demande"]
    L --> N["NLLB-200<br/>traduit"]
    N --> V["MMS-TTS<br/>lit à voix haute"]
    V --> S[("SQLite<br/>historique")]
    S --> D["Tableau de bord<br/>Streamlit"]
    R["ROS 2<br/>nœuds"] <--> L
```

| Étape | Modèle | Rôle | Pourquoi ce choix |
|---|---|---|---|
| Voix → texte | **Whisper** `small` (via faster-whisper) | transcrire le français | libre, très bon en français, hors ligne |
| Comprendre | **Qwen 2.5** 1,5 Md (via Ollama) | extraire la phrase et la langue | léger, local, réponse en JSON |
| Traduire | **NLLB-200** distillé 600 M | français → anglais / darija | l'un des rares modèles libres qui couvrent le darija (`ary_Arab`) |
| Texte → voix | **MMS-TTS** (`mms-tts-eng`, `mms-tts-ara`) | lire la traduction | un modèle par langue, intégré à `transformers` |

**Principe de conception : chaque modèle fait ce qu'il fait le mieux.** Le LLM comprend, NLLB-200 traduit.

### Un seul point d'entrée

Toute la chaîne est regroupée dans **une fonction**, `traiter()`, du module `ia/pipeline.py`. Le tableau de bord, le script de test et le nœud ROS 2 l'appellent tous de la même façon : une amélioration de la chaîne profite donc à toutes les interfaces.

### Mode dégradé

Les modèles sont lourds et leur installation peut échouer. Chaque module vérifie donc son modèle avant de s'en servir, et **le projet reste démontrable même s'il en manque un** :

- sans Ollama, un **analyseur à règles** (expressions régulières) repère « anglais » ou « darija » et retire les formules comme « traduis » ;
- sans NLLB-200, Whisper ou la voix, le module concerné passe en **mode démonstration** (réponses simulées) ;
- le tableau de bord affiche l'état de chaque composant par une pastille verte (réel) ou jaune (démo), et chaque échange enregistre la méthode utilisée.

## Installation

### Prérequis

- **Python 3.10 à 3.12** (développé en 3.11, testé aussi en 3.12)
- **Git**, **ffmpeg** (lecture des fichiers audio) et **[Ollama](https://ollama.com)**
- **Mémoire vive : 8 Go recommandés.** Whisper, NLLB-200 et le LLM sont chargés ensemble ; avec moins de mémoire, prendre des modèles plus légers (voir [Configuration](#configuration))
- Pas de carte graphique nécessaire, mais les temps de réponse sont alors de plusieurs secondes par étape

Au premier lancement, les modèles se téléchargent : environ 1 Go pour le LLM, 2,5 Go pour NLLB-200 et 500 Mo pour Whisper `small`. Les voix MMS-TTS se téléchargent à la première utilisation.

### Pas à pas

```bash
# 1. Récupérer le projet
git clone https://github.com/Ramadiaw12/robot_traducteur.git
cd robot_traducteur

# 2. Créer et activer l'environnement Python du projet
python3 -m venv .venv
source .venv/bin/activate          # Windows : .venv\Scripts\activate

# 3. Installer les dépendances (5 à 15 minutes, torch est gros)
pip install -r requirements.txt

# 4. Installer ffmpeg
sudo apt install ffmpeg            # Ubuntu / Debian (macOS : brew install ffmpeg)

# 5. Télécharger le LLM local
ollama pull qwen2.5:1.5b

streamlit run ~/Téléchargements/robot-traducteur/tableau_de_bord.py
source .venv/bin/activate
```

> ⚠️ **Toujours activer le `.venv` avant de lancer le projet** (le prompt doit afficher `(.venv)`). Si tu utilises Anaconda, désactive-le d'abord avec `conda deactivate` : sinon Python n'a pas accès à `torch` et tous les modèles passent en mode démo.

### Vérifier l'installation

```bash
python tester_pipeline.py
```

Les lignes doivent afficher `[LLM / NLLB-200]`. Si tu vois `règles` ou `démo`, un composant n'est pas disponible : voir le [dépannage](#dépannage).

## Utilisation

### Tableau de bord

```bash
streamlit run tableau_de_bord.py
```

Le navigateur s'ouvre sur `http://localhost:8501`. Trois onglets :

- **Commander** : écrire ou dicter une phrase, choisir la langue (automatique, anglais ou darija), lire et écouter la traduction, voir le temps passé à chaque étape.
- **Historique** : tous les échanges, filtrables par langue, canal et mot-clé, exportables en CSV. On peut **corriger une traduction** : la correction est enregistrée.
- **Statistiques** : nombre de traductions, temps moyen, part du darija, graphiques, et liste des phrases corrigées (les plus souvent mal traduites).

La **barre latérale** indique l'état de chaque composant (pastille verte ou jaune).

### Ligne de commande

```bash
python tester_pipeline.py                                      # 3 phrases d'exemple
python tester_pipeline.py --fichier donnees/phrases_test.csv   # tout le jeu de test
python tester_pipeline.py --audio audio_tests/phrase1.wav      # une phrase dite
```

Pour chaque phrase, le script affiche les méthodes utilisées, la phrase extraite, la traduction et les temps par étape.

### Évaluation

```bash
python evaluer.py                          # traduction, compréhension, temps
python evaluer.py --audio enregistrements/ # ajoute le taux d'erreur de mots (01.wav, 02.wav...)
```

Le script traduit le jeu de test, compare le LLM et l'analyseur à règles sur dix demandes libres, mesure les temps par étape et, si on lui donne des enregistrements, le taux d'erreur de mots de Whisper. Il signale quand une partie des traductions vient du mode démo : les scores ne sont alors pas valables.

> **Pour des mesures de temps fiables**, ignorer la première demande : elle inclut le chargement des modèles.

## Utiliser la chaîne dans son propre code

```python
from ia.pipeline import traiter

resultat = traiter(texte="Comment on dit merci beaucoup en darija ?")
# ou : traiter(audio="phrase.wav", canal="voix")
# option : langue_forcee="anglais" ou "darija" (prioritaire sur le choix du LLM)

print(resultat["traduction"])      # شكرا بزاف
```

Le dictionnaire renvoyé contient :

| Clé | Contenu |
|---|---|
| `phrase_brute` | ce qui a été dit ou écrit |
| `phrase_fr` | la phrase à traduire, extraite par le LLM |
| `langue` | `anglais` ou `darija` |
| `traduction` | la traduction produite |
| `audio_sortie` | chemin du fichier WAV (ou `None` si la voix a échoué) |
| `confiance` | confiance de Whisper entre 0 et 1 (entrée vocale uniquement) |
| `methode_comprehension` | `LLM` ou `règles` |
| `methode_traduction` | `NLLB-200` ou `démo` |
| `temps` | temps par étape : `transcription_ms`, `comprehension_ms`, `traduction_ms`, `voix_ms` |
| `temps_total_ms` | temps total en millisecondes |

**Contrat à respecter** : tant que le nom de `traiter()` et les clés ci-dessus ne changent pas, le tableau de bord et ROS 2 continuent de fonctionner, quel que soit ce qu'on modifie à l'intérieur.

## Configuration

Tous les réglages sont dans **`config.py`** : pour changer de modèle, il suffit de modifier une ligne.

| Réglage | Rôle | Exemple |
|---|---|---|
| `LLM_MODELE` | modèle Ollama | `"qwen2.5:1.5b"` (léger), `"qwen2.5:3b"`, `"llama3.1:8b"` (si carte graphique) |
| `MODE` | `"auto"` : vrais modèles, démo pour ceux qui manquent. `True` : tout en démo | `"auto"` |
| `CODES_NLLB` | codes de langue de NLLB-200 | `fra_Latn`, `eng_Latn`, `ary_Arab` |
| taille de Whisper | précision contre vitesse | `tiny` (rapide), `base`, `small` (défaut), `medium` (précis) |

**Si le PC manque de mémoire** : prendre `qwen2.5:1.5b` et Whisper `base` ou `tiny`.

## Structure du dépôt

```
robot_traducteur/
├── config.py                  réglages : modèles, langues, mode
├── ia/
│   ├── transcription.py       Whisper : voix → texte
│   ├── comprendre.py          LLM (Ollama) + règles de secours
│   ├── traduction.py          NLLB-200 : français → anglais / darija
│   ├── voix.py                MMS-TTS : texte → voix
│   └── pipeline.py            traiter() : la chaîne complète
├── donnees/
│   ├── db.py                  base SQLite de l'historique
│   └── phrases_test.csv       jeu de test (20 phrases)
├── tableau_de_bord.py         interface Streamlit
├── tester_pipeline.py         test en ligne de commande
├── evaluer.py                 évaluation (traduction, compréhension, temps, WER)
└── ros2/robot_traducteur/     paquet ROS 2 : nœuds traducteur et voix
```

## Historique des échanges

Chaque échange est enregistré dans une table SQLite `echanges`, créée automatiquement. **Seul le texte est conservé, jamais l'enregistrement audio.**

| Colonne | Contenu |
|---|---|
| `id`, `date` | identifiant et horodatage |
| `canal` | `voix`, `texte` ou `ros2` |
| `phrase_brute`, `phrase_fr` | ce qui a été dit, puis ce qui a été extrait par le LLM |
| `langue`, `traduction` | langue cible et traduction produite |
| `confiance`, `temps_ms` | confiance de Whisper et temps total |
| `methode_comprehension`, `methode_traduction` | vrais modèles ou solutions de secours |
| `correction` | traduction corrigée par un utilisateur (facultatif) |

Garder la phrase brute **et** la phrase extraite permet d'évaluer séparément la compréhension et la traduction. Les colonnes de méthode évitent de mélanger vrais résultats et mode démo dans les statistiques.

## Intégration ROS 2

Deux nœuds communiquent par deux *topics*, avec le type standard `std_msgs/String` (le résultat est encodé en JSON dans le message) :

```
Phrase ──► /texte_entree ──► nœud traducteur (PC) ──► /traduction ──► nœud voix (haut-parleur)
                                      │
                                      └─ appelle traiter()
```

```bash
cp -r ros2/robot_traducteur ~/ros2_ws/src/
cd ~/ros2_ws && colcon build && source install/setup.bash
export ROBOT_TRADUCTEUR_DIR=/chemin/vers/robot_traducteur   # pour que le nœud trouve traiter()
ros2 launch robot_traducteur robot_traducteur.launch.py

# dans un autre terminal : envoyer une phrase
ros2 topic pub --once /texte_entree std_msgs/msg/String "{data: 'Comment on dit merci en darija ?'}"
ros2 topic echo /traduction
```

Distribution recommandée : **Jazzy** (Ubuntu 24.04) ou **Humble** (Ubuntu 22.04). L'interpréteur Python utilisé par ROS 2 doit avoir accès aux bibliothèques du projet (`torch`, `transformers`, `faster-whisper`), sinon la chaîne retombe en mode démo.

## État du projet et limites

| Composant | État |
|---|---|
| Chaîne IA (Whisper, LLM, NLLB-200, voix) | ✅ fonctionne de bout en bout, en local |
| Tableau de bord et historique | ✅ |
| Script d'évaluation | ✅ |
| Intégration ROS 2 | ⚠️ partielle : nœuds écrits, validation de bout en bout et tests sur le robot à faire |

**Limites connues**

- **Latence** : sans carte graphique et avec peu de mémoire, plusieurs secondes par étape ; la première demande est très lente (chargement des modèles).
- **Whisper peut inventer une phrase** quand l'enregistrement est vide ou mal capté (par exemple « Sous-titres réalisés par la communauté d'Amara.org »).
- **Mots isolés** : NLLB-200 peut ajouter une suite que personne n'a dite (« Bonjour » → « - How are you? »).
- **Darija** : traductions compréhensibles mais avec des fautes, et sortie en caractères arabes uniquement. La voix `mms-tts-ara` est un modèle d'arabe standard : la prononciation du darija est approximative.
- Une seule direction de traduction (français → anglais ou darija).
- L'entrée vocale ne passe pas encore par ROS 2 (le nœud reçoit du texte).
- Le jeu de test est petit (20 phrases) ; les références en darija sont en cours de collecte auprès de locuteurs natifs.

## Dépannage

| Symptôme | Cause probable | Solution |
|---|---|---|
| `No module named 'torch'` ou pastilles jaunes | le `.venv` n'est pas activé (ou Anaconda actif) | `conda deactivate`, puis `source .venv/bin/activate` |
| `[règles / …]` au lieu de `[LLM / …]` | Ollama ne répond pas | `ollama list` ; lancer `ollama serve` ; vérifier que le modèle de `config.py` est téléchargé |
| `model requires more system memory` | le LLM est trop gros pour la mémoire libre | `ollama pull qwen2.5:1.5b` et changer `LLM_MODELE` |
| `open() got an unexpected keyword argument 'metadata_errors'` | `av` trop récent pour faster-whisper | `pip install "av<16"` |
| Whisper répond « Sous-titres… » ou « …regardé la vidéo » | enregistrement vide ou mal capté | vérifier le niveau : `ffmpeg -i fichier.wav -af volumedetect -f null -` (viser un `max_volume` entre -12 et -3 dB), réenregistrer |
| Erreur `torchvision` au lancement de Streamlit | la surveillance des fichiers de Streamlit parcourt `transformers` ; sans effet sur le robot | créer `.streamlit/config.toml` avec `[server]` puis `fileWatcherType = "none"` |
| Avertissement `use_container_width` | option dépréciée de Streamlit | remplacer par `width="stretch"` |
| Première traduction très lente | chargement des modèles en mémoire | normal ; exclure la première demande des mesures |
| Pas assez de mémoire | trop d'applications ouvertes | fermer le navigateur et les autres applications, prendre `qwen2.5:1.5b` et Whisper `base` |

## Pistes d'amélioration

- **Filtrer les transcriptions douteuses** : activer `vad_filter` de faster-whisper et refuser les transcriptions dont la confiance est trop basse.
- **Réduire la latence** : précharger les modèles au démarrage, garder le LLM en mémoire (`keep_alive` d'Ollama), limiter la longueur de sortie de NLLB-200, utiliser une carte graphique.
- **Mémoire de traduction** : réutiliser les corrections enregistrées dans l'historique avant d'appeler NLLB-200.
- **Darija** : sortie en caractères latins, voix entraînée sur du darija, adaptation du modèle (*fine-tuning*) avec les corrections recueillies.
- **Traduction dans les deux sens** pour tenir une vraie conversation.
- **Entrée vocale par ROS 2** : un nœud qui capte le micro du robot et transmet l'audio.

## Références

- Whisper : Radford et al., *Robust Speech Recognition via Large-Scale Weak Supervision*, ICML 2023 · [faster-whisper](https://github.com/SYSTRAN/faster-whisper)
- NLLB-200 : NLLB Team, *No Language Left Behind*, arXiv:2207.04672 · modèle `facebook/nllb-200-distilled-600M`
- Qwen 2.5 : Qwen Team, arXiv:2412.15115 · [Ollama](https://ollama.com)
- MMS-TTS : Pratap et al., *Scaling Speech Technology to 1,000+ Languages*, JMLR 2024 · modèles `facebook/mms-tts-eng` et `facebook/mms-tts-ara`
- ROS 2 : Macenski et al., *Robot Operating System 2*, Science Robotics 2022



