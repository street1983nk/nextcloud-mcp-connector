[English](hardening.md) | [Deutsch](hardening.de.md) | Français

# Exploiter le connecteur sur des données confidentielles

Chaque limite offerte par ce serveur, sur une seule page, dans l'ordre dans
lequel un administrateur devrait les mettre en place. Chaque section nomme le
mécanisme, ce contre quoi il protège et, là où cela compte, ce contre quoi il
ne protège **pas**. Les documents détaillés sont liés à la fin des sections.

## 1. La limite qui compte : les permissions Nextcloud

Chaque requête s'exécute avec les droits de l'utilisateur connecté, contre
les API propres de Nextcloud ; l'assistant ne peut jamais voir plus que la
personne qui l'a connecté. Il n'existe dans ce serveur aucun second modèle de
droits qui pourrait dériver. C'est le mur porteur : tout ce qui suit réduit
la surface, rien de ce qui suit ne le remplace.

Conséquence pratique : pour une automatisation (n8n et similaires), connecter
un compte qui ne porte que les droits nécessaires à la tâche, jamais un
compte personnel ni un compte administrateur.

## 2. Exclure ce que l'assistant ne doit jamais voir : l'étiquette kein-ki

Un dossier ou un fichier portant l'étiquette collaborative `kein-ki`
disparaît pour l'assistant, avec tout ce qu'il contient, dans chaque outil,
chaque recherche et chaque bundle de contexte.

- Vérifier la configuration avant de s'y fier :
  `php occ mcp_connector:exclusion:check --admin=<uid>`
- La limite la plus importante : une étiquette **au-dessus de la racine d'un
  partage** ne protège pas le dossier partagé chez le destinataire.
  Étiqueter le dossier qui est partagé.
- Toutes les limites, avec les constats qui les fondent :
  [exclusion.fr.md](exclusion.fr.md).

## 3. Réduire la surface des fichiers : NC_MCP_FILES_ROOT

Avec `NC_MCP_FILES_ROOT=/Documents/IA`, ce répertoire devient la racine des
outils de fichiers, et aucun outil de fichiers n'atteint les dossiers
au-dessus. Utile quand l'assistant n'a besoin que d'une zone de travail ;
tout le reste cesse d'être accessible par les outils de fichiers.

## 4. Fermer le canal sortant : NC_MCP_TALK_SEND

Ce serveur détient des données privées, reçoit des contenus non fiables et
possède exactement un canal sortant, `talk_send`. Ces trois éléments réunis
forment la « lethal trifecta », et retirer un ingrédient est le geste le plus
fort disponible : désactiver `talk_send` pour toute l'instance (Paramètres,
Administration, Sécurité) ferme le canal, la lecture reste intacte. Mail est
en lecture seule par conception et n'apporte aucune sortie propre.

Si l'assistant n'a pas besoin d'écrire dans Talk : désactiver, et toute cette
classe d'exfiltration s'arrête à la frontière de l'instance.

## 5. Ce que la désactivation des bundles ne fait PAS

`NC_MCP_DISABLED_TOOLS` masque des outils pour que les clients aux petits
modèles ou aux limites d'outils strictes en voient moins. Ce n'est **pas un
contrôle d'accès** : `search`, `fetch` et `prepare_context` atteignent
toujours le contenu d'un bundle désactivé. Cela vaut aussi pour le bundle
`tasks` : avec `tasks` désactivé, `fetch` lit toujours un id `task:` et
`search` trouve toujours les tâches via le fournisseur de recherche de
Nextcloud. La limite est et reste celle des sections 1, 2 et 3. C'est écrit
aussi dans le README, et répété ici à dessein, car c'est la lecture erronée
la plus tentante de la configuration de ce serveur.

## 6. Injection de prompt : le reste honnête

Un courriel ou un message Talk est écrit par quelqu'un d'autre, un document ou
une tâche d'une liste partagée peut l'être aussi, et un modèle de langage ne
sépare pas de façon fiable les données des instructions. Aucune défense
complète n'est connue. Ce serveur limite plutôt les dégâts :

- aucun outil ne supprime quoi que ce soit, pas même une tâche, et aucun ne
  renomme quoi que ce soit ni ne modifie les partages ou les droits ; seuls `tasks_move`
  (une tâche avec ses sous-tâches) et `files_move` (un fichier, vers un
  dossier existant et jamais par-dessus un fichier existant) déplacent ;
  `files_upload` ne
  fait que créer, tout comme `contacts_create`, qui ne crée que de nouveaux
  contacts et n'écrit dans un carnet d'adresses visible par d'autres que si
  l'appel le nomme,
- toute modification d'un élément existant passe par un interrupteur
  désactivé par défaut et exige l'ETag lu juste avant : `NC_MCP_FILES_UPDATE`
  pour `files_update` (fichiers texte UTF-8 existants), `NC_MCP_FILES_MOVE`
  pour `files_move`, `NC_MCP_TASKS_UPDATE` pour `tasks_complete`, `tasks_update` et `tasks_move`. Les laisser
  désactivés tant que l'assistant n'en a pas besoin ; un test de contrat
  échoue à tout autre appel destructif. Nextcloud conserve l'ETag d'un
  fichier lorsqu'une seconde écriture arrive dans la même seconde, même d'une
  autre taille, et rien d'autre de ce que renvoie Nextcloud ne distingue les
  deux. `files_update` refuse donc, par le texte comme par la pièce jointe,
  tant que la dernière modification du fichier tombe dans la seconde en cours
  du serveur (comparée au Date de la même réponse), avec la même phrase de
  conflit que pour un ETag périmé. Ces écritures périmées ont été refusées
  dans 158 cas sur 158 (décompte mesuré sur Nextcloud 34 et 35), et le
  fichier a gardé le contenu de l'autre auteur. Il reste : une mise à jour qui arrive dans une seconde
  ultérieure, avec un ETag lu dans la même seconde qu'une autre écriture, passe
  toujours, car rien dans Nextcloud ne la signale. Les mises à jour au moins
  une seconde après la dernière écriture n'ont jamais été refusées (80 sur 80) ;
  une mise à jour juste après la propre écriture de l'assistant dans la même
  seconde est refusée (80 sur 80) et passe après une relecture une seconde
  plus tard,
- remplacer un fichier binaire a son propre interrupteur :
  `NC_MCP_FILES_UPDATE_ATTACHMENT` est désactivé par défaut et n'agit qu'avec
  `NC_MCP_FILES_UPDATE`, si bien qu'un administrateur peut autoriser les
  modifications de texte sans autoriser le remplacement de fichiers Word, Excel ou
  PDF. Une fois l'interrupteur activé, la pièce jointe ChatGPT doit être du même type que le
  fichier existant avant toute écriture, quel que soit le type qu'elle déclare :
  un fichier Office ou OpenDocument est ouvert et sa structure vérifiée
  (répertoire du fichier ZIP dans des limites et sans deux entrées du même nom,
  `[Content_Types].xml` ou `manifest.xml`, premier élément de la partie
  principale, et partie principale entièrement décompressée à partir de ses
  propres octets, 64 Mio au plus, décompressée par blocs et avec la taille et la somme de contrôle que
  le fichier ZIP déclare ; et le fichier ZIP, de son premier à son dernier octet, ce que décrit son
  répertoire central : entrées contiguës dès l'octet 0, répertoire et enregistrement de fin fermant le
  fichier, chaque en-tête local correspondant à son entrée, et noms de membres qui ne se lisent que
  d'une façon, sans octet NUL ni champ Unicode Path), un PDF ou une image n'est comparé que sur ses
  premiers
  octets, et les anciens fichiers doc, xls et ppt ne sont pas remplaçables,
- une pièce jointe ChatGPT (`files_upload`, et `files_update` avec
  l'interrupteur des pièces jointes activé) n'est téléchargée qu'en https sur le
  port 443, sans suivre de redirection, depuis `*.oaiusercontent.com` et trois
  comptes Azure Blob d'OpenAI nommés exactement : `oaisdmntprdenmarkeast`,
  `oaisdmntpreastus2` et `oaisdmntpreastus3`, chacun sous
  `.blob.core.windows.net`. D'autres hôtes exacts ne viennent que de la liste
  d'administration `attachment_hosts` (champ « Extra hosts for ChatGPT
  attachments » dans Paramètres d'administration, Sécurité, MCP Connector) ou de
  `NC_MCP_ATTACHMENT_HOSTS`, vide par défaut. La liste n'accepte que des noms
  d'hôte : 20 entrées au plus, séparées par des virgules, uniquement en ASCII
  (une entrée contenant un autre caractère est refusée avant la mise en
  minuscules), au moins deux étiquettes, uniquement des lettres, des chiffres et des
  tirets (ni joker, ni schéma, ni port, ni chemin, ni utilisateur, ni signe
  de pourcentage), et la dernière étiquette doit commencer par une lettre, ce qui refuse
  une adresse IPv4 dans toutes ses écritures, décimale pointée comme octale,
  hexadécimale et formes courtes telles que `127.0x1`. Une seule entrée
  invalide fait ignorer toute la valeur et journalise la règle enfreinte, si
  bien qu'aucun hôte supplémentaire n'est approuvé. Ce qui reste : la liste
  vérifie le nom, pas l'adresse vers laquelle il se résout. Un administrateur
  qui saisit volontairement un nom DNS interne permet au connecteur de
  télécharger depuis cet hôte ; la limite de confiance est ici le droit
  d'administrateur. Laissez donc la liste vide tant qu'aucun téléversement n'a
  été refusé pour un hôte de confiance,
- les contenus reviennent avec leur origine en champs structurés, le client
  peut voir d'où vient un texte,
- le canal sortant peut être fermé pour toute l'instance (section 4).

Ce qui reste, avec chaque contre-mesure en détail : [privacy.md](privacy.md)
(en anglais). Côté client, laisser activées les confirmations d'écriture de
l'assistant si le client les propose.

## 7. Activer le journal d'audit

Désactivé par défaut, un interrupteur dans les paramètres d'administration de
cette application. Activé, chaque appel d'outil est consigné avec le compte,
l'outil, l'heure, l'application appelante et l'issue, jamais avec une valeur
de paramètre ni une partie d'un résultat. Les entrées sont chaînées par
hachage ; `occ mcp_connector:audit:read` les lit et
`occ mcp_connector:audit:verify` nomme le premier maillon rompu en cas de
manipulation. Sur des données confidentielles, c'est la différence entre
« nous pensons qu'il ne s'est rien passé » et « nous pouvons montrer ce qui
s'est passé ».

## 8. Local ne veut pas dire que le modèle est local

Ce serveur n'indexe, ne met en cache et ne copie rien, et aucun contenu ne
quitte vos machines, **sauf** vers l'assistant qui a demandé. Un assistant en
nuage reçoit les extraits que ses outils récupèrent. Si cela n'est pas
acceptable pour vos données, il faut un modèle local ; le connecteur ne peut
pas rendre local un modèle distant.

Une exception, et elle ne contient aucun contenu : le connecteur retient
pendant 60 secondes, par compte, quelles applications et fonctions votre
Nextcloud annonce, afin qu'une courte série d'appels d'outils ne repose pas
la même question. Cela devient visible juste après l'installation d'une
application par un administrateur : un outil appelé pendant cette minute
peut encore répondre que l'application n'est pas installée. Attendre une
minute suffit. L'instantané est conservé volontairement, même lorsqu'une
application optionnelle y manque, car une nouvelle tentative masquerait une
application réellement absente.

## 9. Avant la production : essayer de s'introduire

Dérouler ces épreuves une fois, comme second utilisateur et comme
l'utilisateur connecté, et garder les résultats avec les notes
d'exploitation :

1. `php occ mcp_connector:exclusion:check --admin=<uid>` ne signale rien.
2. Un fichier étiqueté `kein-ki` n'est atteignable ni par `files_search`, ni
   par `unified_search`, `search`, `fetch` ou `prepare_context`.
3. Un fichier partagé **vers** le compte depuis un dossier dont l'étiquette
   est au-dessus de la racine du partage : confirmer qu'il est atteignable,
   puis étiqueter le dossier partagé lui-même s'il ne doit pas l'être
   (section 2).
4. Un fichier que l'utilisateur connecté ne peut pas lire dans Nextcloud
   n'est atteignable par aucun outil.
5. Avec `NC_MCP_TALK_SEND` désactivé, `talk_send` refuse pour toute
   l'instance.

Le cas de partage de la section 2 est celui que les installations réelles
ratent ; le tester avec sa propre arborescence, pas seulement sur le papier.

## 10. Profile Fields : un outil facultatif, et une recherche qui ne l'attend pas

`profile_fields_browse` lit les champs de l'application Profile Fields. Il
est désactivé par défaut et n'est enregistré qu'avec
`NC_MCP_PROFILE_FIELDS_READ=on`, défini comme variable de déploiement ou par
la case « Allow reading Profile Fields » dans Paramètres d'administration,
Sécurité, MCP Connector. Un changement prend effet une fois
l'application désactivée puis réactivée.

- Ce qu'il lit : les valeurs propres au compte connecté ; pour un compte
  administrateur, en plus, les définitions des champs, des valeurs choisies
  d'un autre compte par son UID et une recherche exacte d'une valeur de
  champ. Il n'envoie que des requêtes OCS GET et ne modifie rien.
- Quelles règles s'appliquent : celles de l'application. Le connecteur
  transmet les permissions du compte connecté et n'ajoute aucune règle
  propre ; un compte sans droits d'administration est refusé par
  l'application sur les routes réservées aux administrateurs.
- Le commutateur n'est **pas un contrôle d'accès**. L'application
  enregistre son propre fournisseur de recherche, et `unified_search`,
  `search` et `prepare_context` l'interrogent avec ou sans le commutateur.
  Cette recherche suit les permissions de l'application : un compte
  administrateur trouve des valeurs privées d'autres comptes, tout autre
  compte ne trouve que les valeurs que l'application lui montre.
- Conséquence : la section 1 s'applique entièrement. Ne pas connecter un
  compte administrateur à un assistant. S'il y en a un de connecté, les
  valeurs de profil privées sont à portée de la recherche, quel que soit
  l'état de ce commutateur. Pour tenir une valeur hors de la recherche,
  utiliser les réglages de visibilité de l'application.
- Le journal d'audit (section 7) consigne au plus les noms `level`, `limit`
  et `offset` d'un tel appel, jamais un UID, une clé de champ ni une valeur.

Tenu par `tests/unit/test_profile_fields_tools.py` et
`tests/contract/test_audit_surface.py`. Le comportement face à un Nextcloud
en fonctionnement (34, Profile Fields 4.0.0), recherche comprise, est mesuré
par `tests/integration/test_profile_fields_live.py`, qui ne s'exécute qu'en
CI. Non mesuré sur Nextcloud 35.

## 11. Forms : deux outils facultatifs, et des réponses comme données personnelles

`forms_browse` et `forms_create` travaillent sur l'application Forms. Les
deux sont désactivés par défaut et ne s'enregistrent qu'avec
`NC_MCP_FORMS=on`, défini comme variable de déploiement ou par la case
« Allow reading and creating forms » dans Paramètres d'administration,
Sécurité, MCP Connector. Un changement prend effet une fois l'application
désactivée puis réactivée.

- Ce qu'ils atteignent : `forms_browse` liste les formulaires du compte
  connecté (les siens et ceux partagés avec lui), lit un formulaire avec ses
  questions et ses options ou fait défiler les réponses d'un formulaire ;
  lire les réponses exige le droit de voir les résultats du formulaire.
  `forms_create` crée un formulaire avec ses questions. Les deux agissent
  avec les permissions du compte connecté et n'ajoutent aucune règle propre.
- Ce qu'ils laissent intact : aucun partage, aucun export, aucune
  publication, et aucune modification ou suppression d'un formulaire, d'une
  question ou d'une réponse existante ; une création écrit via l'unique
  appel PATCH de la base de code, dans le formulaire et les questions
  qu'elle vient de créer. Un formulaire créé commence non partagé ; son
  propriétaire le vérifie et le publie dans l'application Forms.
- Les données en jeu : une réponse est la saisie de la personne qui a rempli
  le formulaire, à la fois données personnelles et texte non fiable. Avec le
  commutateur activé, elle atteint l'assistant comme tout autre résultat de
  lecture, et avec un assistant hébergé elle quitte l'instance pour le
  fournisseur de cet assistant (privacy.md le développe).
- Le journal d'audit (section 7) consigne au plus les noms de paramètres
  `form_id`, `submissions`, `limit` et `offset` d'un appel `forms_browse`,
  et aucun paramètre d'un appel `forms_create` : tout ce que la création
  reçoit est du contenu.

Tenu par `tests/unit/test_forms_tools.py` et
`tests/contract/test_audit_surface.py`. Le comportement face à un Nextcloud
en fonctionnement (34, Forms 5.4.5) est mesuré par
`tests/integration/test_forms_live.py`, qui ne s'exécute qu'en CI.
