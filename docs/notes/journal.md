# Journal de suivi

Une entrée par séance, la plus récente en haut.

## État actuel (2026-12-03)

| Porte | État |
|---|---|
| G0 | Partie technique franchie ; validation du sujet par le prof en attente |
| G1 | Franchie : baseline SciFact mesurée et inscrite dans le README |
| G2 | Critères tenus : top-10 identique sur 300 requêtes, écart nDCG@10 nul, 10 000 documents en 1,22 s au plus |
| G3 à G5 | Non commencées |

Restent dans les phases 1 et 2 : ingestion Postgres (`scripts/ingest.py`, test de
`storage/postgres.py`), mesure séparée des temps client et serveur et des tailles, pré-encodage
des blocs, essai de la chaîne [60, 40, 60], fiche de décision sur les paramètres, notes CKKS.

**Prochaine action :** fiche de décision sur les paramètres CKKS (N, modules, échelle, essai
de la chaîne [60, 40, 60]).

**Points ouverts :** date de rendu, taille du groupe, format attendu, validation du sujet.

## 2026-12-05 : dimension de référence

384 dimensions sans PCA, décidé par Leandre ([ADR 0004](../decisions/0004-reference-dimension-384.md)).
128 et 64 restent des points de comparaison. Aucun changement de code hors commentaire.

Incident : `ModuleNotFoundError: privrag` alors que le paquet était installé. macOS avait
marqué `.venv` comme caché et Python 3.12 ignore les `.pth` cachés. Correctif :
`chflags -R nohidden .venv`. Ensuite : 16 tests réussis, lint réussi, `make check` GO.

## 2026-12-03 : baseline SciFact et scoring chiffré

Branche `p1-baseline`.

- `.gitignore` : `data/` remplacé par `/data/` ; `src/privrag/data/` est de nouveau suivi.
- `make install-all` : torch 2.15.0, sentence-transformers 6.3.0, scikit-learn 1.9.1,
  beir 2.2.0.
- SciFact : 5 183 documents, 300 requêtes, 339 jugements binaires.
- Nouveaux : `scripts/evaluate.py`, `eval/retrieval.py`, `tests/test_retrieval.py`.
- Métriques en clair identiques à `pytrec_eval` à 4 décimales.

**Bogue trouvé et corrigé.** Premier passage en 384 dimensions : 49,3 % de top-10 identiques,
nDCG@10 chiffré 0,6297 contre 0,6451. Cause : `matmul` de TenSEAL renvoie des valeurs fausses,
sans erreur, au-delà de la position `4096 - dim` quand `dim` ne divise pas 4 096. Borne
vérifiée sur six dimensions. Correctif : `max_block_size` dans `scoring.py`.

| Dim | nDCG@10 | Recall@10 | Top-10 identique | s/requête |
|---:|---:|---:|---:|---:|
| 384 | 0,6451 | 0,7833 | 100 % | 1,02 |
| 128 | 0,6107 | 0,7577 | 100 % | 0,29 |
| 64 | 0,5404 | 0,6909 | 100 % | 0,15 |

Valeurs identiques en clair et en chiffré. La PCA coûte 0,034 de nDCG@10 en 128 dimensions et
0,105 en 64 ; 384 dimensions reste sous 3 s.

- `make test` : 16 réussis. `make lint` : réussi.
- Non testé : Postgres, `make serve` par le réseau, `make demo`, e5 multilingue, autres jeux.

## 2026-12-03 : reprise et mesures sur le Mac

Environnement : macOS 27.2.1 arm64, Python 3.12.14, TenSEAL 0.3.18, NumPy 2.5.5.

- `make install` : réussi.
- `make check` : **GO**. Dimension 64, vecteurs aléatoires.

| Documents | Blocs | Scoring (s) | Erreur max. |
|---:|---:|---:|---:|
| 1 000 | 1 | 0,058 | 5,8e-08 |
| 4 096 | 1 | 0,058 | 6,5e-08 |
| 10 000 | 3 | 0,192 | 6,4e-08 |

- Clés : 0,12 s. Contexte public : 35,3 Mo. Requête chiffrée : 331 Ko.
- `make test` : 12 réussis, 1 avertissement (`StarletteDeprecationWarning`, `httpx`).
- `make lint` : réussi.

Non testé : dimension 128, `embeddings.py`, `data/beir.py`, `storage/postgres.py`, Docker et
`db-up`, `make serve`, `make demo`, `make install-all`.

Anomalies relevées, non corrigées :

- (corrigé depuis) `.gitignore` : la règle `data/` exclut aussi `src/privrag/data/`. Le paquet est absent du
  commit et de GitHub. La CI reste verte car aucun test ne l'importe. Correctif : `/data/`.
- `README.md` : `OWNER` à remplacer par le compte GitHub.
- `client/app.py` cite `scripts/check_install.py`, qui n'existe pas.
- Le dépôt est déjà sur GitHub (privé, `main` au commit initial).
