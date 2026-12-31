<!--
  - SPDX-FileCopyrightText: 2026 street1983nk
  - SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Changelog

Toutes les modifications notables de cette app sont consignées ici. Le format
suit [Keep a Changelog](https://keepachangelog.com/fr/1.1.0/), et le projet
respecte [Semantic Versioning](https://semver.org/lang/fr/spec/v2.0.0.html).
Version française à partir de 0.7.2 ; les entrées plus anciennes se trouvent
dans [CHANGELOG.md](CHANGELOG.md).

## [Unreleased]

### Ajouté

- `files_move` déplace un fichier vers un autre dossier déjà existant, sous le même nom et
  uniquement avec l'ETag d'une lecture précédente. Un fichier modifié depuis, un nom déjà pris
  dans le dossier cible et un dossier absent sont refusés, et un fichier existant n'est jamais
  écrasé (issue 52).
- L'interrupteur « Allow moving existing files » (`NC_MCP_FILES_MOVE`) est désactivé par
  défaut et indépendant de `NC_MCP_FILES_UPDATE`. Un changement prend effet une fois
  l'application désactivée puis réactivée. Une fois activé, `files_download` et
  `files_read_as_markdown` renvoient aussi l'ETag du fichier avec la première partie, pour
  qu'un PDF ou un fichier Office puisse être déplacé lui aussi.

### Corrigé

- Un mot de passe d'application erroné ou révoqué est de nouveau nommé. Les outils demandent
  d'abord l'étiquette `kein-ki`, et une connexion refusée à cette étape passait pour « la
  vérification de l'étiquette n'a pas pu aboutir » : `files_search` et `files_list` renvoyaient
  une liste vide, et d'autres outils conseillaient de réessayer dans une minute. Chaque outil
  qui fait cette vérification répond maintenant que Nextcloud a refusé le mot de passe
  d'application et indique comment en créer un nouveau.

- `files_read_as_markdown` lit un classeur dont une cellule numérique ne contient pas de nombre,
  par exemple `NaN` ou `#N/A`. La cellule montre le texte qu'elle contient. Jusqu'ici, une seule
  cellule de ce type rendait tout le classeur illisible.

## [0.10.2] - 2026-12-31

### Sécurité

- L'étiquette `kein-ki` couvre désormais un fichier, un dossier ou une note étiquetés même quand
  leur chemin ou l'identifiant de la note arrive sous une autre graphie. Auparavant, un assistant
  pouvait ainsi lire un contenu étiqueté et créer de nouveaux fichiers et notes dans un dossier
  étiqueté, ou modifier un fichier étiqueté là où l'administrateur autorise la modification des
  fichiers, toujours dans la limite des droits de l'utilisateur connecté. Les versions 0.4.0 à
  0.10.1 sont concernées. Si vous utilisez l'étiquette, mettez à jour.
- Sur un stockage externe comme SMB ou NTFS, cela comprend la casse et les noms courts que
  Windows et Samba donnent aux noms longs. Mesuré sur 0.10.1.
- Les résultats de la recherche unifiée, de la recherche de notes, de Talk, de Tables et de Forms
  ne portent qu'un identifiant de fichier. Leurs chemins sont désormais vérifiés aussi, dès qu'un
  fichier étiqueté se trouve sur un stockage externe, dans un partage ou dans un dossier de
  groupe, ou qu'un dossier est étiqueté.
- `notes_create` vérifie désormais l'étiquette et `NC_MCP_FILES_ROOT` par rapport au dossier où
  Notes range réellement la note. Jusqu'ici, la catégorie comptait telle que l'assistant l'avait
  écrite.

### Modifié

- L'étiquette bloque désormais aussi un dossier sans étiquette dont le nom ne diffère d'un dossier
  étiqueté que par la casse, sur tout stockage.
- Elle bloque aussi les noms de la forme courte, par exemple `photo~2.jpg`, dans tout dossier qui
  contient un élément étiqueté ou y mène, dossier personnel compris. Voir « Stockage externe et
  noms écrits autrement » dans `docs/exclusion.fr.md`, qui nomme aussi les limites restantes.
- La vérification des chemins de ces résultats coûte une requête de plus à Nextcloud par tranche
  de 50 identifiants de fichier.

### Supprimé

- Les liens de don dans l'App Store et dans les trois README.

## [0.10.1] - 2026-12-17

### Ajouté

- `files_update` peut remplacer un fichier existant d'un type connu (docx, xlsx, pptx,
  OpenDocument, PDF, PNG, JPEG, GIF, WebP, texte UTF-8) par une pièce jointe ChatGPT (`file`),
  avec la même condition d'ETag que pour le texte (`content`). L'ETag et l'étiquette
  d'exclusion sont vérifiés avant le téléchargement de la pièce jointe, puis de nouveau juste
  avant l'écriture.
- Le commutateur « Allow replacing existing files with an attachment »
  (`NC_MCP_FILES_UPDATE_ATTACHMENT`) est désactivé par défaut et n'agit qu'avec
  `NC_MCP_FILES_UPDATE`, si bien qu'un administrateur peut autoriser les modifications de
  texte sans autoriser les remplacements binaires. Il figure dans Paramètres d'administration,
  Sécurité, MCP Connector et est déclaré comme variable d'environnement. Une modification
  prend effet une fois l'application désactivée puis réactivée. Commutateur désactivé, `files_update` dans la
  liste des outils est celui de la 0.9.0.
- La pièce jointe est vérifiée par rapport au type du fichier existant, et non au type qu'elle
  déclare. Un fichier docx, xlsx, pptx ou OpenDocument est ouvert et sa structure vérifiée. Le
  fichier ZIP ne doit pas avoir plus de 10 000 entrées ni un répertoire central de plus de 16
  Mio, comptés sur le répertoire lui-même avant l'ouverture, et pas d'enregistrements ZIP64.
  Deux entrées ne peuvent pas porter le même nom, y compris à la casse près. Un fichier Office
  doit avoir un `[Content_Types].xml` qui déclare sa partie principale (`word/document.xml`,
  `xl/workbook.xml`, `ppt/presentation.xml`) comme document, classeur ou présentation (un
  modèle ou un type avec macros est un autre type), par un Override ou, à défaut, par le
  Default de son extension, sans seconde entrée pour l'un ou l'autre, et le premier élément
  de cette partie
  principale, cherché dans ses 64 premiers Kio, doit être l'élément racine de ce type ; la
  partie n'est pas analysée en entier. Un fichier OpenDocument doit avoir `mimetype`
  physiquement en premier, stocké, sans champ extra et avec exactement ce type, un
  `META-INF/manifest.xml` dont l'élément racine est `manifest` et dont l'entrée racine nomme
  le même type, et un `content.xml` ou `styles.xml`. La partie principale, et `content.xml`
  d'un fichier OpenDocument, est entièrement décompressée à partir de ses propres octets,
  quelle que soit la taille déclarée par le fichier ZIP : elle doit être stockée ou compressée en
  deflate, ne pas dépasser 64 Mio décompressée, ne pas être plus longue compressée que la
  borne de zlib pour cette taille et avoir la taille et la somme de contrôle que le fichier
  ZIP déclare. Elle est décompressée par blocs de 1 Mio. Le fichier ZIP, de son premier à son
  dernier octet, doit être ce que décrit son répertoire central (entrées contiguës dès
  l'octet 0, le répertoire et l'enregistrement de fin fermant le fichier) ; chaque en-tête
  local doit correspondre à son entrée (nom, méthode, indicateurs, CRC, tailles et
  descripteur de données) ; et les noms de membres ne doivent se lire que d'une façon (aucun
  octet NUL, aucun champ Unicode Path). `[Content_Types].xml` et `manifest.xml` sont lus
  jusqu'à 4 Mio. Le XML
  est lu avec un analyseur qui refuse toute DTD et toute déclaration d'entité. Un PDF ou une
  image n'est comparé que sur ses premiers octets (`%PDF-`, PNG, JPEG, GIF, WebP) et n'est pas
  analysé en entier : un fichier tronqué passe donc. Un fichier texte doit être en UTF-8 sans
  octet NUL et ne pas commencer comme un format binaire. Les anciens fichiers doc, xls et ppt
  partagent une signature et ne se distinguent pas par leurs premiers octets : ils ne sont pas
  remplaçables. Un fichier existant d'un type sans signature connue est refusé avant le
  téléchargement, avec la liste des types remplaçables.
- Lorsque le commutateur est activé, `files_download` renvoie l'ETag du fichier dans le
  premier tronçon, de sorte qu'un fichier binaire dispose d'une référence pour `files_update`.
  Les tronçons suivants ne le portent pas ; commutateur désactivé, la réponse de
  `files_download` est inchangée.
- Les administrateurs peuvent nommer d'autres hôtes exacts depuis lesquels les pièces jointes
  ChatGPT peuvent être téléchargées, dans le champ « Extra hosts for ChatGPT attachments »
  (Paramètres d'administration, Sécurité, MCP Connector ; clé de configuration
  `attachment_hosts`) ou dans la variable d'environnement `NC_MCP_ATTACHMENT_HOSTS` (issues
  88 et 89). Les deux sont vides par défaut. Les entrées sont séparées par des virgules, 20
  au plus ; chacune est un nom d'hôte ASCII d'au moins deux étiquettes, sans joker, schéma,
  port, chemin, utilisateur ni signe de pourcentage, et jamais une adresse IP, quelle qu'en
  soit l'écriture, pas non plus sous forme hexadécimale, octale ou abrégée comme `127.0x1`.
  Une entrée contenant un caractère hors ASCII est refusée avant la mise en minuscules, de
  sorte qu'un signe comme le signe kelvin ne peut pas devenir une lettre ASCII. La lecture
  s'arrête à la 21e entrée distincte, avant toute vérification des étiquettes, si bien qu'une
  valeur longue coûte un temps linéaire. Une seule entrée invalide fait ignorer toute la
  valeur, si bien qu'aucun hôte supplémentaire n'est approuvé ; le journal nomme la règle,
  jamais la valeur. Un changement dans le formulaire prend effet une fois l'application
  désactivée puis réactivée.

### Modifié

- Changement incompatible : `files_read`, `files_read_as_markdown` et `notes_read` renvoient
  désormais le texte lu sous `text` au lieu de `content`, la clé qu'utilise déjà `fetch`
  (issue 59). Un client qui lit `content` dans ces trois réponses doit lire `text` à la
  place. `files_download` est inchangé, de même que l'entrée `content` de `files_update`,
  `files_upload` et `notes_create`.
- Les instructions du serveur disent juste après leur première phrase que l'assistant ne
  travaille sur ce Nextcloud qu'avec ces outils, dit à l'utilisateur ce qui manque et
  s'arrête lorsqu'une demande exige quelque chose que les outils n'offrent pas, et n'ouvre
  l'interface web de Nextcloud dans un navigateur que si l'utilisateur le demande
  explicitement, car ouvrir un fichier à cet endroit peut le modifier (issue 84). La phrase
  se termine dans les 512 premiers caractères quelle que soit la combinaison de commutateurs,
  et la liste des outils est inchangée.
- Les indications d'erreur et de suite ne demandent plus à l'assistant d'ouvrir Nextcloud,
  l'une de ses applications ou un navigateur. Elles s'adressent à la place à l'utilisateur,
  par exemple « Ask the user to check the file in Nextcloud », et gardent leur diagnostic mot
  pour mot ; un test de contrat le garantit.
- Les descriptions de `files_upload` et `files_update` précisent le mode pièce jointe :
  `files_upload` avec une pièce jointe ChatGPT ne prend que `path` et `file`, et le type
  vient de la pièce jointe ; `files_update` avec une pièce jointe (avec
  `NC_MCP_FILES_UPDATE_ATTACHMENT` activé) ne prend que `path`, `etag` et `file`.

### Corrigé

- `files_update` n'accepte plus un ETag périmé de la même seconde. Nextcloud conserve
  l'ETag d'un fichier lorsqu'une seconde écriture arrive dans la même seconde, même d'une
  autre taille ; la mise à jour refuse donc, par le texte comme par la pièce jointe, tant que
  la dernière modification du fichier tombe dans la seconde en cours du serveur, avec la
  phrase de conflit habituelle ; relire le fichier et réessayer une seconde plus tard. Une
  mise à jour qui arrive dans une seconde ultérieure avec un ETag lu dans la même seconde
  qu'une autre écriture passe toujours (docs/threat-model.md).
- Les pièces jointes ChatGPT de deux autres comptes Azure Blob d'OpenAI sont acceptées,
  `oaisdmntpreastus2.blob.core.windows.net` (issue 88) et
  `oaisdmntpreastus3.blob.core.windows.net` (issue 89) ; jusqu'ici, une pièce jointe venant
  de ces comptes était refusée. Ils sont nommés exactement, à côté de
  `oaisdmntprdenmarkeast.blob.core.windows.net` et de `*.oaiusercontent.com` ; il n'y a
  toujours aucune règle pour les autres comptes sous `blob.core.windows.net`, que n'importe
  qui peut enregistrer.
- Lorsque le téléchargement d'une pièce jointe ChatGPT échoue en chemin vers sa source (TLS,
  la connexion ou une source qui ne répond pas à temps), `files_upload` et `files_update`
  indiquent désormais que la pièce jointe n'a pas pu être téléchargée et invitent
  l'assistant à demander à l'utilisateur de joindre à nouveau le fichier, au lieu de
  signaler que Nextcloud est injoignable. Le message ne nomme ni l'hôte ni le lien de la
  pièce jointe.
- La description du champ « Public address of this connector » du formulaire d'administration
  ne déborde plus de la zone de contenu sous 480 px : elle donne l'adresse d'exemple en deux
  parties qui passent à la ligne, l'adresse du Nextcloud et le chemin de l'application
  `/exapps/mcp_connector`. Mesuré sur Nextcloud 34 à 320, 360 et 480 px.
- Avec un jeton bearer statique (`NC_MCP_STATIC_BEARER`), le serveur ne provoque plus
  d'`MCPDeprecationWarning` sur `validate_token_resource` au démarrage. Le réglage est
  désormais explicitement désactivé, ce qui correspond au comportement d'avant, si bien que
  le jeton statique continue de fonctionner quand le SDK MCP change la valeur par défaut en
  3.0.

## [0.10.0] - 2026-12-11

### Ajouté

- `contacts_create` (bundle `contacts`) : crée un nouveau contact avec nom complet, adresses
  e-mail, numéros de téléphone et organisation. Il écrit une nouvelle carte avec un nouvel
  UID et refuse de remplacer une carte existante. Sans `addressbook`, il écrit dans le
  carnet d'adresses `contacts` du compte, sinon dans le seul carnet d'adresses propre du
  compte si personne d'autre ne le voit ; dans un carnet partagé seulement s'il est nommé,
  jamais dans un carnet généré. 28 outils par défaut. Merci à Excauboi pour la demande
  dans #62.
- `forms_browse` et `forms_create` : deux outils facultatifs pour l'application Nextcloud
  Forms, désactivés par défaut derrière un commutateur. `forms_browse` liste les formulaires
  du compte connecté, lit un formulaire avec ses questions et ses options ou fait défiler les
  réponses d'un formulaire ; lire les réponses exige le droit de voir les résultats du
  formulaire. `forms_create` crée un formulaire avec 1 à 50 questions dans les huit types de
  questions de l'application et répond avec le lien de modification du formulaire. 28 outils
  par défaut, 30 avec le commutateur activé. Merci à Excauboi pour la demande dans #61
  et la pull request #65.
- Le commutateur « Allow reading and creating forms » (`NC_MCP_FORMS`) figure dans Paramètres
  d'administration, Sécurité, MCP Connector et est déclaré comme variable d'environnement,
  pour qu'une installation depuis l'App Store puisse activer les deux outils. Un changement
  prend effet une fois l'application désactivée puis réactivée.
- Les deux outils ne partagent, n'exportent ni ne publient de formulaire et ne modifient ni
  ne suppriment de formulaire, de question ou de réponse existante ; `forms_create` écrit
  via l'unique appel PATCH de la base de code, dans le formulaire et les questions qu'il
  vient de créer. Un
  formulaire créé commence non partagé ; son propriétaire le vérifie et le publie dans
  l'application Forms. Un délai dépassé sur `forms_create` ne veut pas dire que rien n'a été
  créé : `forms_browse` liste ce qui existe avant que l'appel soit répété.
- Les réponses sont des données personnelles des personnes qui ont rempli le formulaire. Qui
  peut les voir, c'est Forms qui le décide, avec les permissions du compte connecté. Le
  journal d'audit consigne les noms de paramètres `form_id`, `submissions`, `limit` et
  `offset` d'un appel `forms_browse`, et aucun paramètre d'un appel `forms_create` (#61).
- La CI installe Forms depuis l'App Store et prouve les deux outils via la couche d'outils
  dans le job `integration` : les huit types de questions dans leur
  ordre, une liste déroulante de 196 options en une seule requête, du texte arabe avec
  guillemets, une virgule et un saut de ligne inchangés en aller-retour, et une erreur de
  permission nette pour un compte sans le droit de voir les résultats.
- Si l'application Forms est absente, les deux outils le signalent et indiquent l'étape qui
  y remédie.
- Une erreur serveur sur la première requête de `forms_create` (507 compris) indique que le
  résultat est inconnu ; `forms_browse` montre si le formulaire existe avant que
  l'appel soit répété (#61).
- `forms_create` ne définit que le titre et la description du formulaire ainsi que
  `isRequired` et `name` de ses questions, et vérifie que le nouveau formulaire n'est ni
  ouvert à tous les utilisateurs ni affiché pour eux (#61).
- Les caractères de contrôle autres que le saut de ligne et la tabulation sont refusés ; le
  nom d'une question compte au plus 1024 caractères (#61).
- Les outils Forms exigent Forms avec l'API v3 ; une ligne de réponse sans sa question est
  signalée comme une erreur (#61).

### Modifié

- Les carnets d'adresses, agendas et listes de tâches qu'un autre compte a partagés avec
  celui-ci apparaissent sans leur propriétaire et sans son identifiant utilisateur : dans
  les réponses, les erreurs, les indications, les listes de candidats et `degraded` de
  `contacts_search`, `contacts_create`, `calendar_list_events`, `calendar_create_event`,
  `fetch`, `search`, `unified_search` et `prepare_context`. Nextcloud ajoute le nom
  d'affichage du propriétaire au nom d'une telle collection et, mesuré sur Nextcloud 34 et
  35, fournit aussi ce nom à part ; le nom n'est raccourci que s'il se termine exactement
  par « (<ce nom d'affichage>) ». Sinon, un carnet d'adresses s'appelle
  « a shared address book » et un agenda « a shared calendar ». Les listes de tâches
  apparaissent sans leur propriétaire depuis 0.8.0 et suivent désormais la même règle.
- L'id d'un événement d'un agenda partagé porte une clé neutre (`s` et 16 caractères
  hexadécimaux) au lieu de l'URI de l'agenda, qui contient l'identifiant utilisateur du
  propriétaire. `fetch` accepte aussi les id d'événement de l'ancienne forme. Le paramètre
  `calendar` de `calendar_list_events` et `calendar_create_event` accepte la clé, et
  lorsqu'il faut choisir un agenda, un agenda partagé figure dans la liste sous la forme
  « <nom> (key <clé>) ».
- Un résultat de recherche dont le lien désigne un agenda ou une liste de tâches partagés,
  en clair, encodé en pourcentage ou dans un segment base64, renvoie à la place vers la
  page d'accueil de l'application Agenda (une tâche, comme avant, vers celle de
  l'application Tâches), tout autre lien de ce type vers la page d'accueil de l'instance.
  Ces résultats perdent leur sous-titre, qui répétait le nom de l'agenda avec son
  propriétaire ; les résultats de tâches retrouvent le leur sans le propriétaire, comme
  avant.
- La description dans l'App Store en anglais, allemand et français a une ligne
  « Nouveau en 0.10.0 » sur la création de contacts et les deux outils Forms, et cite
  Forms comme facultatif parmi les domaines.

## [0.9.2] - 2026-12-06

### Corrigé

- La connexion OAuth ne reste plus bloquée sur « Sign in to continue ». Après que Nextcloud
  annonçait que la fenêtre pouvait être fermée, la connexion n'aboutissait que si
  l'utilisateur trouvait le bouton « Check now » ; la page de transfert ne portait aucun
  rafraîchissement et la page d'attente n'interrogeait que dans une seule branche. Le lien
  de connexion se trouve désormais sur la page d'attente, celle-ci interroge à chaque
  chargement, et le même piège a disparu des trois parcours : le consentement d'une
  application, la mise en route dans le navigateur et l'échange de jeton autonome. Un
  chargement de page reste exactement une requête vers Nextcloud, et une fenêtre laissée
  ouverte ralentit après la première minute (#66).

### Modifié

- Mises à jour des dépendances de l'ensemble verrouillé et des actions CI (#63, #64).

## [0.9.1] - 2026-11-26

### Corrigé

- Avec un compte LDAP/AD dont le nom de connexion diffère de son identifiant utilisateur
  Nextcloud, les fichiers, la recherche, les versions, les téléversements, les agendas, les
  tâches, les contacts et l'exclusion kein-ki fonctionnent de nouveau via OAuth ; auparavant,
  chaque requête répondait 404. Le connecteur se connecte avec le nom de connexion et désigne
  le compte par son identifiant utilisateur. Avec une connexion par adresse e-mail, la
  recherche de fichiers trouve de nouveau des fichiers (#60).

## [0.9.0] - 2026-11-20

### Ajouté

- `profile_fields_browse` : un outil facultatif en lecture seule pour l'application
  Nextcloud Profile Fields, désactivé par défaut. 27 outils par défaut, 28 avec le
  commutateur activé. Merci à Vitor Mattos (@vitormattos) pour #49.
- Le commutateur « Allow reading Profile Fields » (`NC_MCP_PROFILE_FIELDS_READ`) figure
  dans Paramètres d'administration, Sécurité, MCP Connector et est déclaré comme variable
  d'environnement, pour qu'une installation depuis l'App Store puisse activer l'outil. Un
  changement prend effet une fois l'application désactivée puis réactivée.
- Niveaux : `me` pour les champs visibles du compte lui-même ; `definitions`, `values` et `search`
  utilisent des routes que l'application réserve aux administrateurs. Uniquement des
  requêtes OCS GET avec les permissions du compte connecté ; rien n'est créé, modifié ni
  supprimé. L'UID `.` ou `..` est refusé avant l'envoi de toute requête.
- Le commutateur ne pilote que cet outil. La recherche (`unified_search`, `search`,
  `prepare_context`) atteint le fournisseur de recherche de l'application avec ou sans lui
  et suit les permissions de l'application : un administrateur trouve les valeurs privées,
  tout autre compte seulement les valeurs que l'application lui montre.
- La CI installe Profile Fields depuis l'App Store et prouve l'outil en conditions réelles
  par un vrai client MCP dans le job `integration` : 27 outils sans le commutateur, 28 avec,
  aucune valeur d'autrui pour un compte sans droits d'administrateur.
- Si l'application Profile Fields est absente ou désactivée, ou si elle n'est activée
  pour aucun des groupes du compte, l'outil le signale et indique comment y remédier.
- Mesuré sur Nextcloud 34 avec Profile Fields 4.0.0. Sur Nextcloud 35, Profile Fields
  n'est disponible qu'en version nightly ; l'outil y signale que l'application est
  absente.

### Modifié

- Les descriptions des outils et les indications d'erreur énoncent des conditions
  préalables et des erreurs au lieu d'assurances, afin qu'un contrôle d'approbation comme
  celui de ChatGPT Business ne les lise pas comme une tentative d'abaisser le niveau de
  risque (ticket #53, signalé par Excauboi). Le comportement est inchangé ; les garanties
  restent dans le README et la documentation.
- La description dans l'App Store est désormais courte et renvoie au README de sa langue
  pour les détails.

## [0.8.0] - 2026-11-14

### Ajouté

- `files_create_folder` dans le bundle `files` : crée un dossier, ou avec `parents=true`
  également les dossiers parents manquants, au plus 10 nouveaux dossiers par appel ; un
  dossier existant répond `created` false.
- La réponse contient le chemin, `created` et l'id du fichier (`file:<n>`), avec
  `parents=true` également la liste des dossiers réellement créés. Un arrêt en cours de
  route nomme ce qui a déjà été créé et le laisse en place.
- Toutes les limites de `files_upload` s'appliquent : l'exclusion `kein-ki` (refus comme
  pour un dossier parent manquant ; rien n'est écrit tant que la vérification reste sans
  réponse), le bac à sable `NC_MCP_FILES_ROOT` (la racine n'est jamais créée) et aucune
  vérification de droits propre (Nextcloud décide ; un droit manquant reçoit son propre
  message).
- Une panne réseau au milieu d'une chaîne de dossiers nomme les dossiers déjà créés et
  indique que l'état du dossier en cours d'écriture à ce moment est inconnu.
- Un nom de dossier qui commence ou se termine par un espace blanc est refusé avant toute
  écriture.
- Un nom comme `x.part` n'est pas signalé comme un fichier existant.
- Sur Nextcloud 35, un nom que Nextcloud n'accepte pas, dans une chaîne avec
  `parents=true`, reçoit le message d'un nom refusé au lieu d'une erreur du serveur.
- Mesuré sur Nextcloud 32 et 35 sous impersonation AppAPI, voir
  `docs/folder-evidence.md`.
- Trois outils dans le nouveau bundle `tasks`, la dixième famille d'applications,
  désactivable via `NC_MCP_DISABLED_TOOLS` : `tasks_search`, `tasks_read` et `tasks_create`.
- `tasks_search` cherche dans les listes de tâches propres et partagées, par défaut les
  tâches ouvertes ; `status` accepte open, completed ou all ; 25 résultats par page.
- Une liste partagée apparaît sans le nom ni l'identifiant de la personne qui l'a partagée.
- `tasks_read` renvoie une tâche avec ses sous-tâches directes.
- `tasks_create` ne fait que créer : sans `list` seulement s'il existe exactement une liste
  propre et que personne d'autre ne la voit, jamais dans une liste que d'autres voient sauf
  si elle est nommée (une liste partagée avec le compte, ou une liste propre partagée avec
  d'autres ou publiée par lien), et jamais dans un agenda Deck.
- Une échéance sans heure reste exactement sur ce jour.
- `fetch` lit les ids `task:`, et un résultat du fournisseur de recherche Nextcloud `tasks`
  mène au même id ; pour une tâche d'une liste partagée, `fetch` ne renvoie que vers la
  page d'accueil de l'app Tasks. Comme `tasks_read`, `fetch` signale une description
  tronquée et une heure sans fuseau horaire.
- Mesuré sur Nextcloud 32 et 35 sous impersonation AppAPI, voir
  `docs/tasks-evidence.md`.
- Trois outils qui modifient des tâches existantes, derrière le nouvel interrupteur
  d'administration `NC_MCP_TASKS_UPDATE` (« Allow changing existing tasks », autoriser
  la modification des tâches existantes), désactivé par défaut : `tasks_complete` coche une tâche ou la rouvre,
  `tasks_update` modifie ses champs, `tasks_move` la déplace avec ses sous-tâches dans une
  autre liste. Les trois font partie du bundle `tasks`.
- `tasks_read` renvoie l'ETag de la tâche, et chacun des trois outils ne fonctionne qu'avec
  lui ; un ETag périmé est refusé. Les tâches récurrentes sont refusées.

### Modifié

- L'instruction du serveur dit en plus « Tasks are never deleted. » (les tâches ne
  sont jamais supprimées).
- La documentation dit exactement ce qui modifie l'existant : `files_update` et les
  trois outils de tâches, chacun seulement derrière son interrupteur d'administration ;
  rien ne supprime, pas même une tâche, et rien ne déplace sauf `tasks_move`. Le guide
  d'administration (`docs/exapp-install.md`) explique les deux interrupteurs
  d'écriture et qu'un interrupteur se change, sur une installation en service, avec
  `occ app_api:app:config:set ... --update-only` ; sans cette option, occ refuse de
  modifier une valeur déjà définie.
- La description dans l'App Store en anglais, allemand et français nomme les dossiers,
  les tâches, la limite de suppression et l'interrupteur de modification des tâches.

### Corrigé

- `unified_search` et `search` n'affichent plus le nom de la personne qui a partagé une
  liste de tâches dans un résultat du fournisseur de recherche Nextcloud `tasks` issu de
  cette liste ; là où ce nom ne peut pas être retiré sans risque, la ligne est omise.

## [0.7.3] - 2026-11-13

### Sécurité

- opentelemetry-api passe de 1.45.1 à 1.45.2, ce qui corrige CVE-2026-126360
  (GHSA-mf5v-w3w3-f6cg, faible) : une expression régulière lente lors de la
  lecture de l'en-tête `traceparent` des requêtes entrantes, atteinte via le SDK
  MCP. pip-audit sur l'ensemble livré est de nouveau propre.

## [0.7.2] - 2026-11-06

### Corrigé

- Les dix variables `NC_MCP_EXCHANGE_*` sont déclarées dans `appinfo/info.xml`.
  Auparavant, le démon de déploiement les abandonnait sans un mot, si bien qu'une
  installation depuis l'App Store ne pouvait pas activer le chemin d'échange de
  jetons : `occ app_api:app:register --env` les acceptait et le conteneur ne les
  voyait jamais (#42). Un test maintient désormais les déclarations identiques à
  la liste dans laquelle le code les lit.

[Unreleased]: https://github.com/street1983nk/nextcloud-mcp-connector/compare/v0.10.2...HEAD
[0.10.2]: https://github.com/street1983nk/nextcloud-mcp-connector/compare/v0.10.1...v0.10.2
[0.10.1]: https://github.com/street1983nk/nextcloud-mcp-connector/compare/v0.10.0...v0.10.1
[0.10.0]: https://github.com/street1983nk/nextcloud-mcp-connector/compare/v0.9.2...v0.10.0
[0.9.2]: https://github.com/street1983nk/nextcloud-mcp-connector/compare/v0.9.1...v0.9.2
[0.9.1]: https://github.com/street1983nk/nextcloud-mcp-connector/compare/v0.9.0...v0.9.1
[0.9.0]: https://github.com/street1983nk/nextcloud-mcp-connector/compare/v0.8.0...v0.9.0
[0.8.0]: https://github.com/street1983nk/nextcloud-mcp-connector/compare/v0.7.3...v0.8.0
