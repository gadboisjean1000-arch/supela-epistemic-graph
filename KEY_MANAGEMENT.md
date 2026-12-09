# Politique de gestion des clés

Ce texte est un objectif **en convergence vers** l'ISO/IEC 27001:2022 A.8.24 et ITSG-33 / NIST SP 800-53 SC-12. Il ne constitue pas une certification, une homologation FIPS, ni une déclaration de conformité. Le dépôt ne tient pas un magasin de clés.

## Exigences

- Le dépôt ne doit pas contenir de clé privée, de secret, de mot de passe, de jeton d'accès, ni de certificat non public.
- Un secret ne doit pas être écrit dans le code, un workflow, un journal d'exécution, une issue ou une pull request publique.
- Le dépôt ne doit pas servir de magasin de clés. Il ne doit pas recevoir la copie d'une clé créée ailleurs.
- Si une clé secrète devient nécessaire, le propriétaire doit la créer, la conserver et la détruire hors de ce dépôt. Ce fichier ne doit pas en décrire la valeur.
- L'horodatage RFC 3161 (`TIMESTAMP_RFC3161.tsq`, `TIMESTAMP_RFC3161.tsr`, `TIMESTAMP_RFC3161.json`) ne doit pas être réécrit pour le faire coïncider avec un manifeste postérieur.
- Cet horodatage ne doit pas être présenté comme une gestion de clés, un module cryptographique, une certification FIPS, ou une preuve de conformité.
- Le champ `cms_signature_verified` ne doit pas être lu comme une vérification rejouée par le CI. Le CI ne doit pas être cité comme ayant contrôlé la signature du jeton tant que ce contrôle n'existe pas dans un workflow.
- Le dépôt ne doit pas revendiquer une certification ISO/IEC 27001, ITSG-33, FIPS, ou toute autre conformité.

## État constaté

Aucune clé secrète n'est gérée dans le dépôt. Il n'y a pas d'inventaire de clés, pas de rotation, pas de HSM. Les empreintes SHA-256 et le jeton d'horodatage sont des traces d'intégrité, pas une custodie de clés. Le jeton atteste le bundle `1236b89a5deeb0daf5b9ba198a6f9f7282fd8ecb15c5cd4a14458d01891b3f2c` du 2026-12-06. Le manifeste courant a un autre `bundle_sha256`. Les fichiers `cacert.pem` et `tsa.crt` ne sont pas dans le dépôt : la commande `openssl ts -verify` du README ne peut pas être rejouée ici sans matériel que ce dépôt ne fournit pas.
