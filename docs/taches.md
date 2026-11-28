# Hi!ckathon #7 — Ce qu'on doit faire

> **Thème : IA & Démocratie** — *From parliamentary speeches to democratic insights*
>
> Analyser des discours parlementaires : Sénat et Assemblée nationale français, Congrès US, Chambre des communes UK, plus l'Italie et l'Allemagne pour comparer. Chaque discours est accompagné de plus de 300 variables.
>
> Sources : présentation d'ouverture et guide étudiant (`Opening_Hi!ckathon7.pdf`), règlement officiel (`Reglement_Hickathon2026.pdf`). En cas de contradiction, on applique **la règle la plus stricte**.

---

## 🚨 Règles éliminatoires (à lire en premier)

Chacun de ces points entraîne la **disqualification de toute l'équipe** :

- ❌ **Modèle pré-entraîné interdit** (règlement, art. 7) : pas de BERT, CamemBERT, sentence-transformers, embeddings téléchargés, etc. Tout modèle doit être entraîné par nous sur les données fournies.
- ❌ **AutoML interdit** (art. 7 ter) : AutoGluon, H2O AutoML, auto-sklearn, FLAML, TPOT. La liste peut s'allonger au démarrage.
- ❌ **Outils payants interdits** (art. 7 ter) : IA générative, assistants de code et API sont autorisés **uniquement en version ou offre gratuite**. Aucun abonnement, crédit personnel, service payant ou **GPU personnel**. Seuls les outils fournis par l'organisation (HFactory) sont autorisés en plus. Le « vibe coding » est autorisé.
- ❌ **Scraping interdit** (art. 7 ter).
- ❌ **Python uniquement**, en `.py` ou `.ipynb` (art. 7).
- ❌ **Livrable manquant ou hors format**, ou dépassement des limites de pages ou de durée.
- ❌ **Absence au code assessment** ou impossibilité de faire tourner le code en direct.
- ❌ **Plagiat.**
- ❌ **Mauvaise utilisation des données** (art. 7 bis) :
  - ne pas chercher à ré-identifier des personnes ni à croiser le jeu avec d'autres données personnelles ;
  - **ne pas reconstituer les données de test ou les cibles**, y compris à partir des sources publiques ;
  - ne jamais attribuer nominativement à un·e élu·e des intentions ou opinions sur la seule base d'un modèle (attention aux visualisations et au pitch) ;
  - ne pas diffuser le jeu de données et ne pas le conserver après le concours. `data/` est déjà dans le `.gitignore`, il ne doit **jamais** être poussé sur GitHub.

---

## ⏰ Calendrier

| Quand | Quoi |
|---|---|
| Ven. 27 nov., 20h | Lancement du sujet |
| Sam. 28 nov., 9h | Début du coaching technique |
| **Dim. 29 nov., 16h** | **Rendu de tous les livrables sur HFactory** ⚠️ |
| Dim. 16h–17h | **Code assessment** : exécution du code en direct (présence obligatoire) |
| Dim. ~20h | Sélection des 12 équipes finalistes |
| Lun. 30 nov., 18h–18h30 | Cérémonie de clôture, pitch des finalistes |
| Lun. ~20h | Annonce des lauréats |

> ⚠️ Le règlement dit « avant dimanche 18h », mais la présentation et le guide disent **16h** : on vise **16h**.

---

## Tâche 1 : modèle prédictif (leaderboard)

**Objectif** : prédire l'émotionnalité des discours, mesurée par la **Valence** (et l'**Arousal**).
- ⚠️ Le slide des livrables ne mentionne que la Valence : **à vérifier** auprès des organisateurs. La métrique du leaderboard est aussi annoncée au démarrage.

**Contraintes** :
- 10 soumissions maximum, en `.csv` selon le template (probablement `y_test_zero.csv`). Il faut les économiser et valider en local avant de soumettre.
- Aucun modèle pré-entraîné. Les approches autorisées sont par exemple : features tabulaires fournies, TF-IDF ou n-grammes entraînés par nous, gradient boosting (LightGBM, XGBoost, CatBoost), modèles linéaires, réseaux entraînés from scratch.
- Le volet données (traitement et modèle) doit représenter **au moins la moitié** du travail.

**Code assessment (dim. 16h–17h)** :
- Faire tourner en direct **le prétraitement et l'inférence sur 10 000 lignes**.
- Il faut donc prévoir un script ou notebook `predict` autonome, rapide, qui recharge le modèle sauvegardé. À **tester avant** dimanche.

**Qualité du code notée** :
- code structuré en fonctions et classes ;
- docstrings, commentaires, cellules markdown ;
- en-tête obligatoire dans le projet (règlement, art. 10) :
  > *The present code is developed during a contest called « HI!CKATHON » organized at the request of HEC Paris and Institut Polytechnique de Paris, in the context of the Hi ! PARIS Center*
- code publié sous licence open source, **LGPL v3** de préférence (ajouter un fichier `LICENSE`).
- Si le projet va sur un GitHub perso, citer le repo GitHub du Hi!ckathon #7 dans le `README.md`.

---

## Tâche 2 : innovation (question sociétale)

Répondre à une question sociétale avec une approche d'ingénieur. Il y a 5 pistes indicatives, qu'il n'est pas nécessaire de déclarer, et on peut aussi proposer sa propre question.

1. **Où l'émotionnalité augmente-t-elle ?** Sur quels thèmes augmente-t-elle, au-delà de ce que le thème explique à lui seul ? (10 thèmes + le dataset Vox Populi fournis)
2. **Comparer les parlements** : différences d'émotionnalité, facteurs contextuels et lexicaux, à partir des variables d'accompagnement.
3. **Émotionnalité robuste et explicable** : comprendre ce qui fait réellement évoluer le discours public.
4. **Émotion et théâtralité** : les discours les plus chargés provoquent-ils plus d'interruptions et d'exclamations ?
5. **Législatures et IA générative** : quel impact a eu l'IA générative ? Comment détecter un discours écrit par une IA ?

Le résultat de cette tâche alimente la maquette cliquable, le White Book et la vidéo.

---

## Livrables (tous obligatoires, sur HFactory)

> Mettre le **numéro de groupe dans chaque nom de fichier** (ex. `paper_groupXX.pdf`). Un seul exemplaire par groupe.
> Les prédictions vont dans la section **Leaderboard**, tout le reste dans la section **Submissions**.

### 1. Code et prédictions
- [ ] Projet Python (`.py` / `.ipynb`) : entraînement et inférence, structuré et documenté
- [ ] En-tête Hi!ckathon et fichier `LICENSE` (LGPL v3)
- [ ] Prédictions `.csv` soumises au leaderboard
- [ ] Script d'inférence testé sur 10 000 lignes

### 2. Article scientifique (2 pages max) et White Book (1 page max)
Le guide impose 2 fichiers séparés, alors que le règlement parle d'un seul dossier (`.pdf`, `.pptx` ou `.docx`). On suit le guide et on rend des **PDF**. **Dépasser les limites de pages entraîne la disqualification.**

**Article scientifique (2 p.)** :
- [ ] **I. Overview** : problème (quel enjeu, pourquoi c'est critique), solution, **présentation de l'équipe et de son organisation**
- [ ] **III. Approche scientifique** : prétraitement, modèle ; **sobriété environnementale, robustesse, équité**
- [ ] **IV. Résultats et perspectives** :
  - conclusions concrètes sur la question choisie ;
  - preuves chiffrées, comparaisons, **au moins une visualisation** ;
  - interprétation : les résultats tiennent-ils en contrôlant les facteurs de contexte et de méthode ?
  - **limites et biais** de l'approche (exigés par le règlement et clé pour le prix de la démarche scientifique), données ou analyses supplémentaires utiles

**White Book (1 p.)** :
- [ ] **II. Impact sociétal et cas d'usage** :
  - problème et enjeu ;
  - résultats clés, appuyés par des chiffres ;
  - valeur sociétale : ce qu'on apprend sur le discours parlementaire, l'émotionnalité politique et la démocratie ;
  - cas d'usage réel : qui l'utilise (chercheurs, médias, institutions, citoyens), pour quoi faire et comment ;
  - message principal : la conclusion ou recommandation la plus importante ;
  - **approche de valorisation** (demandée par le règlement)

### 3. Maquette cliquable / page web
- [ ] Présente **de manière interactive l'outil ou le service** imaginé à partir de nos résultats, par exemple une carte interactive des thèmes par année
- [ ] Format : lien en ligne (github.io, app web, Figma…) **accessible au moins jusqu'à la fin des délibérations du jury (lundi soir)**, ou fichier `.html`
- [ ] Ne pas y mettre le jeu de données brut ni de jugements nominatifs sur des élu·es
- [ ] Lien soumis avant dimanche 16h

### 4. Vidéo (projet de valorisation)
- [ ] Durée **entre 2 min 30 et 3 min**
- [ ] **Enregistrement en une seule prise, sans montage**, d'une présentation orale
- [ ] **Les orateurs doivent apparaître à l'écran quand ils parlent**
- [ ] Un support visuel (slides, démo de la maquette) est autorisé
- [ ] Contenu : se projeter dans un **usage réel** (citoyens, institutions, médias…). C'est ce critère que juge le prix du meilleur pitch.

### 5. Pitch live (finalistes uniquement)
- [ ] 3 min maximum lundi à la cérémonie de clôture, défense de la vidéo et de la maquette
- [ ] On peut montrer la plateforme pendant le pitch

---

## Prix

**Une équipe ne peut remporter qu'un seul prix.** Le règlement en liste 5, la présentation en ajoute un sixième (International).

| Prix | Critère | Sponsor |
|---|---|---|
| Excellence technique / Best score | Meilleur score au leaderboard (connu dim. 16h) | TotalEnergies |
| Démarche scientifique | Justification de la démarche, comparaison à l'état de l'art, **analyse des limites et des biais** | Capgemini |
| Innovation | Maquette cliquable proposant l'outil ou le service le plus innovant **et le plus abouti** | Vinci |
| Meilleur pitch | Projection dans un usage réel via une prise de parole **vidéo** impactante | L'Oréal |
| Coup de cœur du public | Vote du public à la cérémonie | Schneider Electric |
| International *(présentation uniquement)* | Meilleures comparaisons entre parlements | Hi! PARIS × IPAI |

Bonus : une équipe gagnante sera invitée à pitcher au sommet Adopt AI au Grand Palais le 2 décembre.

---

## Données (`data/`, non versionné, ne jamais partager)

- `x_train_final.csv` : features d'entraînement (~2 Go, à lire par morceaux ou en échantillon)
- `y_test_zero.csv` : template de soumission
- `Features_dictionary_EN_FR.xlsx` : dictionnaire des variables
- À la fin du concours : supprimer les données et les informations confidentielles (règlement, art. 13).

---

## Questions à poser aux organisateurs

- [ ] Cible exacte : Valence seule, ou Valence et Arousal ?
- [ ] Métrique du leaderboard ?
- [ ] Liste définitive des outils et bibliothèques interdits ?
- [ ] Deadline réelle : 16h ou 18h ?
- [ ] Article et White Book : 2 PDF séparés ou un seul fichier ?
- [ ] Le prix International est-il bien attribué (absent du règlement) ?

## Prochaines étapes

1. Explorer les données : colonnes, cible, format de soumission, répartition par parlement
2. Construire une baseline sans modèle pré-entraîné, avec une validation locale propre, puis une première soumission
3. Choisir la piste de la tâche 2 et se répartir les rôles (modèle / analyse / maquette / rédaction et vidéo)
4. Préparer tôt le script d'inférence sur 10 000 lignes et le squelette des livrables
