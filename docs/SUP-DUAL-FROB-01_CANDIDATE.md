# SUP-DUAL-FROB-01 — Dualité Dit / Non-Dit et obstruction de Frobenius

**Auteur et origine conceptuelle : Jean-François Gadbois.**  
**Raccordement mathématique et corrections : contribution collaborative IA, à examiner par l'auteur.**  
**Statut : CANDIDATE / NON RATIFIÉE / NON VALIDÉE PAR EXÉCUTION.**  
**Portée : modèle géométrique proposé, non équivalence démontrée avec les shtukas.**

## 1. Formulation source préservée (intention)

« Le non-dit est complément. » La dualité Dit / Non-Dit doit préserver l'information retenue sans la transformer automatiquement en preuve ni en autorité. L'obstruction détectée doit être conservée, et le sas ne doit pas promouvoir une transition non admissible. Cette section résume l'intention ; le texte brut de la conversation reste distinct et n'est pas remplacé par cette normalisation.

## 2. Modèle candidat et définition corrigée de l'orthogonalité

### 2.1 Définition mathématique stricte

Dans un espace préhilbertien `K` muni d'un produit scalaire `<.,.>`, deux vecteurs `u,v` sont orthogonaux si et seulement si `<u,v>=0`. Pour un sous-espace `D`, son orthogonal est `D^perp = {v in K : <v,d>=0 pour tout d in D}`. Si `K` est un espace de Hilbert et `D` est fermé (en particulier en dimension finie), alors `K = D ⊕ D^perp`, et chaque `psi` admet une décomposition unique `psi = P_D psi + (Id-P_D)psi`, avec `||psi||² = ||P_D psi||² + ||(Id-P_D)psi||²`. La projection orthogonale dépend du produit scalaire choisi. Sans produit scalaire spécifié, l'expression « orthogonal » n'est pas définie.

**Exemple vérifiable :** dans `R²` euclidien, `D = span((1,0))`, `D^perp = span((0,1))`. Pour `psi=(3,4)`, `P_D psi=(3,0)` et le complément `(0,4)` ; `25=9+16`. Cela ne prouve rien sur la véracité des informations représentées par ces vecteurs.

### 2.2 Complément géométrique ≠ orthogonalité automatique

Soit un fibré différentiable `pi: E -> B` et une connexion d'Ehresmann `TE = H ⊕ V`, `V = ker(d pi)`. Cette somme est **directe**, pas nécessairement orthogonale. L'égalité `H = V^perp` ne peut être posée qu'après le choix d'une métrique riemannienne `g` telle que `g(h,v)=0` pour tout `h in H` et `v in V`. Même avec cette métrique, `H` n'est pas automatiquement intégrable.

### 2.3 Complément informationnel : représentation, pas identité ontologique

On peut **choisir** de représenter le Dit par un sous-espace `D` d'un espace d'information hilbertien `K` et le Non-Dit représenté par `D^perp`. Cette convention de modélisation n'établit pas que tout non-dit réel appartient à `D^perp`, ni que les informations sont sémantiquement indépendantes. L'orthogonalité algébrique ne garantit ni absence de contamination épistémique, ni confidentialité, ni absence de causalité. L'identité de Pythagore n'est pas une loi de conservation de l'information sémantique ni une additivité générale des entropies de Shannon ou von Neumann.

**Non-identités obligatoires :** `D^perp` n'est pas automatiquement `V`; `non-dit` n'est pas automatiquement `INCONNU`; `Q(x)=INCONNU` ne signifie pas `x in D^perp`. Un fait réfuté peut être dit ; une information tue peut être établie mais non divulguable. Aucun complément géométrique ne crée un droit de divulgation. Les catégories `DIT`, `NON_DIT`, `INCONNU`, `CONFIDENTIEL` et `RÉFUTÉ` doivent être modélisées séparément, avec règles explicites de passage.

## 3. Obstruction et admission

Pour des champs horizontaux lisses `X,Y`, définir `O(X,Y)(p) = nu([X,Y](p))`, où `nu` projette verticalement selon la connexion. La nullité pour **tous** les champs horizontaux sur le domaine régulier implique l'involutivité, puis l'intégrabilité locale par Frobenius. Une mesure ponctuelle n'établit pas l'intégrabilité de toute la distribution.

Le sas `A` peut refuser une composition dont `O != 0`. **Ce rejet ne rend pas la distribution intégrable.** Un test numérique à tolérance `epsilon` donne seulement `|O| <= epsilon` dans les cas examinés ; il ne prouve pas `O = 0` mathématiquement.

Le Frobenius des shtukas est un morphisme arithmétique en caractéristique positive, distinct du théorème d'intégrabilité des distributions. Aucune correspondance shtuka n'est établie ici.

## 4. RESET* et frontière d'autorité

Une section canonique `s:B -> E` permet de définir une rétraction `R = s ∘ pi`, d'où `R² = R`. Le projecteur tangent `P_H: TE -> H` est un objet différent de `R:E -> E`. La restauration après rejet doit être définie et testée séparément ; une reconstitution de l'état courant n'est pas une preuve de durabilité de la mémoire.

Aucune détection, aucun verdict `Q`, aucune trace cryptographique ne confère automatiquement une autorité normative ou une promotion du canon.

## 5. Assertions testables SUP-FROB-01

- **T1 Détection :** pour les entrées dans le domaine annoncé, toute obstruction effectivement non nulle au-delà de la résolution déclarée doit être rejetée. Tester des mutants du sas qui admettent à tort. Ne pas appeler « preuve de nullité » un test avec tolérance.
- **T2 Contention :** sur rejet, l'état canonique avant/après est identique et aucune mutation persistante non autorisée n'a eu lieu. Vérifier aussi les effets de bord et pas seulement la valeur retournée par `RESET*`.
- **T3 Préservation :** chaque rejet crée une entrée durable contenant les entrées, le domaine, la mesure, la décision, la provenance et le lien cryptographique à l'entrée précédente. Vérifier la chaîne par **recalcul indépendant** et tester suppression, altération, réordonnancement et redémarrage. SHA-256 en mémoire ne garantit ni immutabilité ni horodatage certifié ; une chaîne de hachage n'est pas automatiquement un arbre de Merkle.

**Qualification Q :** une composition rejetée est `RÉFUTÉE` relativement au contrat d'admission testé, pas nécessairement une proposition mathématique fausse ; en cas de mesure indisponible, conserver `INCONNU`. Séparer le statut de la proposition, celui de l'exécution et celui de l'obstruction.

## 6. Cas adversarial de référence

Sur `E=R³`, `pi(x,y,z)=(x,y)`, avec `theta = dz - (x dy - y dx)/2`, les champs horizontaux `X=∂x - (y/2)∂z`, `Y=∂y + (x/2)∂z` satisfont `[X,Y]=∂z` et `theta([X,Y])=1`. La distribution n'est pas intégrable. Le sas peut contenir la composition, sans effacer cette propriété géométrique.

Les vecteurs fournis au banc doivent être interprétés comme **coefficients de champs horizontaux**, et non comme des vecteurs arbitraires de `TE` ; au point décentré, leurs composantes `z` doivent être calculées pour satisfaire `theta=0`.

## 7. Verdict et promotion

**État actuel :** spécification candidate documentée. Aucun test n'est déclaré exécuté ici. Les sorties de banc rapportées dans la conversation ne sont pas une reproduction indépendante. La vérification de `T1`, `T2`, `T3` exige des tests instrumentés, des mutations adversariales et un contrôle de provenance. Aucun `CANON`, aucune certification externe et aucune équivalence avec les shtukas ne sont déclarés.
