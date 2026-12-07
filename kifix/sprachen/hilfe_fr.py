"""Texte d’aide (fr) : liste de (ancre, titre, HTML). Les ancres sont identiques dans toutes les langues."""

ABSCHNITTE = [
    ("ueberblick", "Vue d’ensemble et démarrage rapide", """
<p><b>kifix</b> exécute une commande shell, affiche la sortie en direct et, en cas d’échec, laisse une IA expliquer
la cause et proposer des commandes corrigées. L’IA peut aussi vérifier la sortie de commandes réussies, et dans le
chat IA elle répond aux questions sur les commandes en ligne de commande.</p>

<h3>La fenêtre</h3>
<ul>
<li><b>En haut</b>, quatre onglets : <i>Exécuter une commande</i>, <i>Coller un message d’erreur</i>,
<i>Historique</i> et <i>Chat IA</i>. À côté de la ligne de commande, tout à droite, se trouvent « ⚙ Paramètres » et
le bouton d’aide « ? » (touche F1).</li>
<li><b>En bas à gauche</b>, « Analyse IA » : la cause en une phrase, et dessous les commandes proposées sous forme de
cartes.</li>
<li><b>En bas à droite</b>, « Détails de l’IA (en direct) » : montre ce qui est envoyé à l’IA et ce qu’elle répond.</li>
<li><b>Barre d’état</b> : messages, indicateur d’activité (« L’IA analyse … 7 s ») et barre de progression.</li>
</ul>

<h3>Démarrage rapide</h3>
<ol>
<li>Au premier démarrage, kifix configure l’IA locale (voir <a href="#ki-installation">Installer l’IA locale</a>).
Vous pouvez aussi choisir une IA en ligne dans les paramètres et saisir une clé API
(voir <a href="#online-ki">Configurer une IA en ligne</a>).</li>
<li>Dans l’onglet « Exécuter une commande », saisissez une commande, p. ex. <code>sudo pacman -Syu</code>, puis
appuyez sur Entrée.</li>
<li>Si la commande échoue, l’IA l’analyse automatiquement. Parmi les propositions, lancez la bonne avec
<i>Exécuter</i> – ou reprenez-la avec <i>Reprendre dans la saisie</i> pour l’adapter.</li>
</ol>
<p>Astuce : ce texte d’aide est consultable avec le champ de recherche en haut ; la liste de gauche mène aux
sections.</p>
"""),

    ("ausfuehren", "Exécuter une commande", """
<h3>Saisie et dossier</h3>
<p>Saisissez la commande dans la ligne de commande comme dans un terminal. Pendant la frappe, kifix propose des
commandes précédentes (une partie de la commande suffit). <b>Entrée</b> ou <i>Exécuter</i> la lance, <i>Annuler</i>
arrête la commande en cours. Sous « Dossier », vous définissez le répertoire de travail (<i>Choisir …</i> ouvre une
boîte de dialogue de fichiers).</p>

<h3>Mode terminal (PTY)</h3>
<p>Lorsque « Mode terminal (PTY) » est <b>activé</b> (par défaut), la commande s’exécute dans un pseudo-terminal :</p>
<ul>
<li>Les couleurs, les questions (« Continuer ? [O/n] ») et la saisie de mots de passe fonctionnent.</li>
<li>Vous tapez les réponses dans le champ sous la sortie (Entrée envoie). Pour un mot de passe, le champ n’affiche
que des points.</li>
<li><i>Ctrl+C</i> et <i>Ctrl+D</i> envoient une interruption ou une fin de saisie, comme dans un terminal.</li>
<li>La sortie standard et la sortie d’erreur sont mélangées, comme dans un terminal.</li>
</ul>
<p>Lorsqu’il est <b>désactivé</b>, la sortie d’erreur (stderr) s’affiche en rouge et est transmise séparément à l’IA ;
il n’est alors pas possible d’envoyer des entrées au programme.</p>

<h3>sudo</h3>
<p>Sans mode terminal, kifix remplace <code>sudo</code> par <code>sudo -A</code> et demande le mot de passe dans une
fenêtre graphique. Cela nécessite un programme askpass (p. ex. <code>ksshaskpass</code>). En mode terminal, vous
saisissez le mot de passe dans le champ de saisie sous la sortie.</p>

<h3>Les boutons sous la sortie</h3>
<ul>
<li><i>Effacer la sortie</i> (Ctrl+L) – vide le champ de sortie. Il conserve au plus les 5000 dernières lignes.</li>
<li><i>Analyse IA</i> – analyse la dernière commande (voir <a href="#analyse">Analyse IA</a>).</li>
<li><i>Vérifier la sortie</i> – demande à l’IA d’expliquer aussi une sortie réussie et de repérer les anomalies.</li>
<li><i>Ouvrir dans un terminal</i> – pour les programmes plein écran comme <code>vim</code> ou <code>htop</code>, qui
ne fonctionnent pas bien dans kifix : la commande démarre dans Konsole, xterm, etc.</li>
</ul>
"""),

    ("analyse", "Analyse IA et vérification de la sortie", """
<h3>Analyse d’erreur</h3>
<p>Si une commande échoue (code de sortie différent de 0), l’IA l’analyse automatiquement – vous pouvez le
désactiver dans les paramètres (« Analyser automatiquement en cas d’erreur »). Pour lancer une analyse à la main,
utilisez <i>Analyse IA</i>. Avec le code de sortie 0, ce bouton passe automatiquement au mode « Vérifier la
sortie ».</p>
<p>Le résultat apparaît dans la zone « Analyse IA » : en haut la cause en une phrase, dessous des cartes avec des
commandes proposées et une courte description. Chaque carte a trois boutons :</p>
<ul>
<li><i>Copier</i> – place la commande dans le presse-papiers.</li>
<li><i>Reprendre dans la saisie</i> – la place dans la ligne de commande pour que vous puissiez l’adapter.</li>
<li><i>Exécuter</i> – la lance immédiatement.</li>
</ul>
<p><b>Lisez chaque proposition avant de l’exécuter.</b> Les réponses d’une IA peuvent être fausses. Pour les commandes
qui peuvent modifier des données ou le système (comme <code>rm -rf</code>, <code>dd</code>, <code>mkfs</code>,
<code>chmod -R</code>, <code>pacman -R</code>), kifix demande une confirmation supplémentaire.</p>

<h3>Autres fonctions</h3>
<ul>
<li><b>Éprouvée :</b> si, d’après votre base de données locale, une proposition s’est déjà terminée avec le code 0,
elle est marquée comme telle.</li>
<li><b>Chaînes :</b> si une proposition échoue à son tour, l’IA analyse de nouveau et connaît les essais déjà
infructueux ; elle ne les répète donc pas.</li>
<li><b>Mauvais gestionnaire de paquets :</b> si vous tapez p. ex. <code>apt</code> sous Arch, kifix le détecte lui-même
et indique la bonne commande, sans requête à l’IA.</li>
<li><b>Vérifier la sortie :</b> explique la sortie d’une commande réussie et signale avertissements ou valeurs
inhabituelles. Dans le champ en dessous, vous pouvez poser une question (« Pourquoi est-ce si lent ? ») ; sans
question, la sortie est expliquée de façon générale.</li>
<li><b>Détails de l’IA (en direct) :</b> montre le backend, le modèle, le message envoyé, le prompt système et le
texte brut de la réponse avec sa durée – utile pour voir ce que l’IA reçoit réellement.</li>
</ul>
<p>L’IA répond dans la langue choisie sous « Paramètres → Langue ».</p>
"""),

    ("fehlertext", "Coller un message d’erreur et historique", """
<h3>Coller un message d’erreur</h3>
<p>Pour les messages d’erreur d’un autre terminal ou d’un journal : saisissez éventuellement la commande à l’origine
de l’erreur, collez le message (<i>Coller depuis le presse-papiers</i> ou Ctrl+V) et cliquez sur <i>Analyser</i>.
<i>Vérifier la sortie</i> traite plutôt le texte comme une sortie normale ; une question dans le champ du bas ne
vaut que pour cela.</p>

<h3>Historique</h3>
<p>kifix mémorise les commandes exécutées dans une base de données locale (SQLite). Dans l’onglet « Historique », vous
pouvez la parcourir (commandes, messages d’erreur et explications), réutiliser une entrée par double-clic ou avec
<i>Reprendre dans la saisie</i>, et faire le ménage avec <i>Supprimer l’entrée</i> ou <i>Tout supprimer …</i>.</p>
<p>La colonne « Corrigé par » montre la commande qui a finalement résolu un problème. L’IA s’appuie sur cette
expérience lorsqu’une erreur similaire se reproduit (option « Fournir à l’IA l’historique des commandes … comme
contexte »). Seul un extrait nettoyé de la sortie d’erreur est enregistré, et uniquement si « Enregistrer la sortie
d’erreur dans la base de données » est activé.</p>
"""),

    ("chat", "Chat IA", """
<p>Dans l’onglet « Chat IA », vous posez des questions sur les commandes en ligne de commande, p. ex. « Comment
trouver tous les fichiers de plus de 1 Go dans mon répertoire personnel ? » ou « Quel processus occupe le port 8080 ? ».
Entrée envoie la question ; la réponse s’affiche en direct. Le chat et l’analyse d’erreur utilisent la même IA (la
ligne sous la saisie indique laquelle).</p>
<ul>
<li>Les commandes des réponses apparaissent en dessous sous forme de cartes pour <i>Copier</i>,
<i>Reprendre dans la saisie</i> ou <i>Exécuter</i> – comme pour l’analyse d’erreur.</li>
<li>Le chat se souvient de la conversation, l’IA comprend donc les questions de suivi. <i>Nouveau chat</i> repart de
zéro.</li>
<li><i>Historique …</i> ouvre les chats enregistrés (rouvrir, exporter, supprimer). Les chats ne sont enregistrés que si
« Enregistrer les chats IA » est activé dans les paramètres.</li>
<li><i>Exporter …</i> enregistre le chat actuel sous forme de fichier Markdown.</li>
<li>Avec l’IA locale, le modèle est préchargé à l’ouverture de l’onglet, pour que la première réponse arrive plus
vite.</li>
</ul>
"""),

    ("ki-wahl", "Quelle IA ? Les trois backends", """
<p>kifix peut fonctionner avec trois types d’IA. Le choix se fait sous « Paramètres → Backend IA ».</p>
<table border="1" cellspacing="0" cellpadding="5">
<tr><th>Backend</th><th>Avantages</th><th>Inconvénients</th></tr>
<tr><td><b>Ollama (local)</b> – par défaut</td>
<td>Fonctionne sur votre ordinateur, même hors ligne. Aucune donnée ne quitte la machine. Gratuit, aucun compte
nécessaire.</td>
<td>Téléchargement unique de plusieurs Go. Demande de la RAM et du temps de calcul ; les petits modèles sont moins
fiables.</td></tr>
<tr><td><b>Anthropic (cloud)</b></td>
<td>Très bonnes réponses, rapide, aucune mémoire nécessaire.</td>
<td>Internet et clé API requis ; l’utilisation est facturée. Les données (nettoyées) vont au service.</td></tr>
<tr><td><b>IA en ligne, compatible OpenAI</b> (Groq, Mistral, fournisseur personnalisé)</td>
<td>Rapide, souvent avec un quota gratuit ; de nombreux fournisseurs utilisables.</td>
<td>Internet et clé API requis ; limites du service ; les données (nettoyées) vont au service.</td></tr>
</table>
<p>Règle pratique : pour les environnements sensibles et le travail hors ligne, <b>Ollama</b> ; pour les meilleures
réponses, un <b>service cloud</b>. Si kifix ne trouve pas de clé API pour un backend en ligne, il bascule
automatiquement sur l’IA locale (si elle est configurée). Détails : <a href="#ki-installation">Installer l’IA
locale</a>, <a href="#online-ki">Configurer une IA en ligne</a>, <a href="#datenschutz">Confidentialité</a>.</p>
"""),

    ("ki-installation", "Installer l’IA locale (Ollama)", """
<p>L’IA locale se compose de deux parties : <b>Ollama</b> (le programme qui exécute les modèles) et un <b>modèle de
langage</b> (par défaut : <code>qwen2.5-coder:7b</code>). kifix peut installer les deux lui-même – sans droits
d’administrateur.</p>

<h3>Prérequis</h3>
<ul>
<li>Une connexion Internet <b>uniquement pour l’installation</b> ; ensuite kifix fonctionne aussi hors ligne.</li>
<li>Espace disque : le modèle occupe plusieurs Go, Ollama lui-même quelques centaines de Mo.</li>
<li>Mémoire : en règle générale, environ 8 Go de RAM sont raisonnables pour un modèle 7B. Sur des ordinateurs moins
puissants, prenez un modèle plus petit (voir ci-dessous).</li>
<li>Les programmes <code>tar</code> et <code>zstd</code> (Arch : <code>sudo pacman -S zstd</code>) pour la
décompression. L’architecture doit être x86_64 ou arm64.</li>
</ul>

<h3>Installation automatique</h3>
<p>Si « Vérifier l’IA locale au démarrage et installer automatiquement les éléments manquants » est activé (par défaut)
et que « Ollama (local) » est sélectionné, kifix vérifie au démarrage si tout est prêt. Sinon, la boîte de dialogue
« Configurer l’IA locale » s’ouvre avec une barre de progression et un journal. Elle effectue dans l’ordre :</p>
<ol>
<li><b>Chercher Ollama.</b> Si <code>ollama</code> est déjà installé, il est utilisé.</li>
<li><b>Télécharger Ollama</b> s’il manque – dans <code>~/.local/share/kifix/ollama</code>, sans droits root.</li>
<li><b>Démarrer le serveur</b> (<code>ollama serve</code> en arrière-plan). Un serveur en cours trop ancien est
redémarré.</li>
<li><b>Charger le modèle</b> : téléchargement unique de plusieurs Go, avec indicateur de progression. Selon votre
connexion, cela peut durer ; vous pouvez annuler à tout moment et continuer plus tard.</li>
<li><b>Préchauffer le modèle</b>, c’est-à-dire le charger en mémoire pour que la première réponse arrive plus vite.</li>
</ol>
<p>À la fin, « IA locale prête » s’affiche. La boîte de dialogue se ferme alors d’elle-même.</p>

<h3>Le lancer manuellement</h3>
<p><b>Paramètres → « Vérifier / installer l’IA locale maintenant … »</b> lance le même processus à tout moment, même si
la vérification automatique est désactivée – et prend en compte les modifications que vous venez de faire dans la
boîte de dialogue (p. ex. un autre modèle) avant même d’enregistrer.</p>

<h3>Choisir un autre modèle</h3>
<p>Saisissez le nom dans les paramètres sous « Modèle Ollama » et lancez « Vérifier / installer l’IA locale maintenant
… » pour qu’il soit chargé. Ou bien, dans un terminal :</p>
<pre>ollama pull qwen2.5-coder:3b</pre>
<p>Les petits modèles (p. ex. <code>qwen2.5-coder:3b</code>) sont plus rapides sur des ordinateurs moins puissants, les
plus grands répondent en général plus fiablement. Lister les modèles : <code>ollama list</code>, en supprimer un :
<code>ollama rm &lt;modèle&gt;</code>.</p>

<h3>Installer Ollama pour tout le système (facultatif)</h3>
<p>Si vous préférez exploiter Ollama comme service pour tout le système, utilisez le script officiel (nécessite
<code>curl</code> et les droits d’administrateur) :</p>
<pre>curl -fsSL https://ollama.com/install.sh | sh</pre>
<p>kifix reconnaît cette installation et l’utilise. kifix ne met pas à jour de lui-même une installation système : si
elle est trop ancienne pour les modèles actuels, la boîte de dialogue d’installation propose le bouton « Mettre à jour
Ollama maintenant (droits d’administrateur) … » (après confirmation ; <code>pkexec</code> est nécessaire).</p>

<h3>Mettre à jour</h3>
<p>« Rechercher une mise à jour d’Ollama … » dans les paramètres demande la dernière version. Rien n’est <b>jamais
téléchargé automatiquement</b> – seulement après votre confirmation. Avec « Vérifier au démarrage si une nouvelle
version d’Ollama est disponible », kifix demande à chaque démarrage – également sous forme de simple question. Les
modèles actuels nécessitent une version d’Ollama plus récente (actuellement au moins 0.40) ; si la vôtre est plus
ancienne, une remarque apparaît dans le journal.</p>

<h3>Serveur Ollama distant</h3>
<p>Si Ollama tourne sur un autre ordinateur, saisissez son adresse sous « URL d’Ollama » (par défaut
<code>http://localhost:11434</code>). kifix ne démarre ni ne met à jour les serveurs distants – c’est à vous de le
faire.</p>

<h3>Est-ce que ça fonctionne ?</h3>
<pre>ollama list
curl http://localhost:11434/api/version</pre>
<p>La première ligne affiche les modèles installés, la seconde la version du serveur en cours. En cas de problème, voir
<a href="#probleme">Dépannage</a>.</p>
"""),

    ("online-ki", "Configurer une IA en ligne (Anthropic, Groq, Mistral …)", """
<h3>Obtenir une clé API</h3>
<p>Pour chaque service en ligne, il vous faut un compte chez le fournisseur et, chez lui, une <b>clé API</b> (une
longue chaîne de caractères). C’est votre accès – ne la partagez pas et ne la publiez pas.</p>

<h3>Anthropic (cloud)</h3>
<ol>
<li>Paramètres → Backend IA : <b>Anthropic (cloud)</b>.</li>
<li><b>Modèle Anthropic</b> : par défaut <code>claude-sonnet-5-5</code> ; saisissez ici un autre modèle.</li>
<li>Saisissez la clé dans le champ <b>Clé API (facultative)</b> <i>ou</i> placez-la dans la variable d’environnement
dont le nom figure sous « Variable pour la clé API » (par défaut <code>ANTHROPIC_API_KEY</code>).</li>
</ol>

<h3>IA en ligne, compatible OpenAI</h3>
<ol>
<li>Paramètres → Backend IA : <b>IA en ligne, compatible OpenAI</b>.</li>
<li><b>Fournisseur en ligne</b> : <i>Groq</i> ou <i>Mistral</i> préremplissent l’URL, le modèle et le nom de la
variable. Pour d’autres services, choisissez « Fournisseur personnalisé » et saisissez vous-même l’URL de l’interface
compatible OpenAI (p. ex. <code>https://api.groq.com/openai/v1</code>).</li>
<li>Saisissez la clé dans « Clé API (en ligne, facultative) » ou fournissez-la par une variable d’environnement
(<code>GROQ_API_KEY</code>, <code>MISTRAL_API_KEY</code> ou le nom sous « Variable de clé (en ligne) »).</li>
<li><b>Récupérer les modèles …</b> demande au service quels modèles sont disponibles et vous laisse en choisir un
(nécessite la clé). Vous pouvez aussi saisir le nom du modèle à la main.</li>
</ol>

<h3>Où la clé est-elle enregistrée ?</h3>
<ul>
<li>Si le paquet Python <code>keyring</code> est installé (Arch : <code>sudo pacman -S python-keyring</code>, puis
redémarrer kifix), la clé va dans le <b>trousseau de mots de passe</b> (p. ex. KDE Wallet).</li>
<li>Sinon, elle est en clair dans <code>~/.config/kifix/config.json</code> (lisible par vous seul, mode 600). kifix
vous le signale lors de l’enregistrement.</li>
<li>Avec les variables d’environnement, vous devez vous assurer que kifix les hérite – les programmes lancés depuis le
menu des applications ne voient souvent pas les variables de <code>~/.bashrc</code>. Dans ce cas, le champ de la boîte
de dialogue est plus simple.</li>
<li>Le bouton de suppression des clés API enregistrées dans le trousseau les supprime à nouveau.</li>
</ul>

<h3>Remarques</h3>
<ul>
<li>Si le service signale que sa limite est atteinte, attendez un peu ou passez à l’IA locale.</li>
<li>Avec les services en ligne, les commandes et sorties (nettoyées) quittent votre ordinateur – voir
<a href="#datenschutz">Confidentialité</a>.</li>
</ul>
"""),

    ("einstellungen", "Les paramètres en détail", """
<p>Ouverture : bouton « ⚙ Paramètres » ou <b>Ctrl+,</b>. <i>Enregistrer</i> applique les modifications et les place
dans <code>~/.config/kifix/config.json</code>. Seule la langue prend effet immédiatement, en aperçu ;
<i>Annuler</i> rétablit la précédente.</p>

<h3>Général</h3>
<ul>
<li><b>Langue</b> – Deutsch, English, Français, Italiano, Español ou « Automatique » (langue du système). L’IA répond
aussi dans cette langue.</li>
<li><b>Backend IA</b> – voir <a href="#ki-wahl">Quelle IA ?</a>. Les champs des backends non sélectionnés sont
grisés.</li>
</ul>

<h3>Ollama (local)</h3>
<ul>
<li><b>URL d’Ollama</b> et <b>Modèle Ollama</b> – adresse du serveur et nom du modèle.</li>
<li><b>Garder le modèle en mémoire</b> – durée pendant laquelle le modèle reste en mémoire après la dernière requête
(de 5 minutes à « Toujours »). Plus long signifie des réponses suivantes plus rapides, mais de la RAM occupée en
permanence.</li>
<li><b>Vérifier l’IA locale au démarrage …</b>, <b>Vérifier au démarrage si une nouvelle version d’Ollama est
disponible</b>, et les boutons <b>Vérifier / installer l’IA locale maintenant …</b> et <b>Rechercher une mise à jour
d’Ollama …</b> – voir <a href="#ki-installation">Installer l’IA locale</a>.</li>
</ul>

<h3>Requêtes à l’IA</h3>
<ul>
<li><b>Texte d’erreur max. pour l’IA</b> – nombre maximal de caractères de la sortie envoyés (par défaut 4000). Plus de
texte donne plus de contexte, mais coûte plus cher avec les services en ligne et prend plus de temps.</li>
<li><b>Délai de la requête IA</b> – kifix abandonne après ce délai (par défaut 90 s). Les modèles locaux lents ont
parfois besoin de plus.</li>
<li><b>Analyser automatiquement en cas d’erreur</b> – lance l’analyse sans clic.</li>
<li><b>Fournir à l’IA l’historique des commandes comme contexte</b> – les dernières commandes et l’expérience
d’erreurs similaires vont (nettoyées) à l’IA.</li>
<li><b>Fournir à l’IA un aperçu des options de la page man comme contexte</b> – un court extrait des options du
programme concerné (sous Arch aussi le paquet et la version). Cela réduit les options inventées mais allonge un peu la
requête.</li>
</ul>

<h3>Exécution</h3>
<ul>
<li><b>Mode terminal (PTY)</b> – voir <a href="#ausfuehren">Exécuter une commande</a>.</li>
<li><b>sudo avec invite de mot de passe graphique</b> – uniquement sans mode terminal ; grisé si aucun programme
askpass n’a été trouvé.</li>
</ul>

<h3>Enregistrement et affichage</h3>
<ul>
<li><b>Enregistrer la sortie d’erreur dans la base de données</b> – sans cela, l’IA ne peut pas reconnaître les erreurs
similaires.</li>
<li><b>Enregistrer les chats IA</b> – conserve les chats pour l’historique des chats.</li>
<li><b>Afficher l’icône dans la zone de notification</b> – fermer la fenêtre laisse kifix tourner dans la zone de
notification ; clic droit sur l’icône → « Ouvrir kifix », « Ouvrir le chat IA » ou « Quitter » (aussi Ctrl+Q).</li>
<li><b>Mode sombre</b> – fait passer l'interface des tons de bleu clair aux tons de bleu foncé. Ce mode ne se change qu'ici, dans les paramètres ; le changement est immédiat, « Annuler » le rétablit.</li>
</ul>
"""),

    ("shell", "Intégration au shell, ligne de commande et raccourcis", """
<h3>Intégration au shell (fx, fxr, fxa)</h3>
<p>L’intégration au shell amène directement dans kifix les commandes de votre terminal habituel. À ajouter une fois :</p>
<pre>eval "$(kifix --init bash)"       # dans ~/.bashrc
eval "$(kifix --init zsh)"        # dans ~/.zshrc
kifix --init fish | source        # dans ~/.config/fish/config.fish</pre>
<p>Ensuite, ces commandes sont disponibles (<code>fxa</code> seulement dans bash et zsh) :</p>
<ul>
<li><code>fx</code> – ouvre dans kifix la dernière commande saisie, avec code de sortie et répertoire.</li>
<li><code>fxr &lt;commande&gt;</code> – exécute la commande ; si elle échoue, la sortie d’erreur va à kifix pour analyse.</li>
<li><code>fxa &lt;commande&gt;</code> – exécute la commande et envoie <b>toujours</b> la sortie à kifix (mode « Vérifier
la sortie »). Comme la sortie est enregistrée pour cela, les programmes se comportent comme dans un tube : sans
couleurs ni pager.</li>
</ul>

<h3>Ligne de commande</h3>
<pre>kifix                                 # ouvrir l’interface
kifix "sudo pacman -Syu"              # avec une commande préremplie
commande 2>&amp;1 | kifix -               # insérer du texte depuis stdin
kifix --pruefen --frage "…" --fehler-datei FICHIER -- commande
kifix --system                        # montre ce que kifix a détecté de votre système
kifix --chat                          # afficher la fenêtre et ouvrir le chat IA
kifix --anzeigen                      # amener la fenêtre en cours au premier plan
kifix --desktop-eintrag               # créer une entrée de menu avec icône
kifix --version</pre>
<p>Lors d’un démarrage depuis le dossier source, l’appel est <code>python3 kifix.py</code>. Une seule fenêtre
fonctionne à la fois ; les appels suivants transmettent leurs commandes à celle qui tourne
(<code>--neue-instanz</code> l’empêche). <code>kifix --chat</code> convient comme raccourci clavier du bureau pour
ouvrir le chat de n’importe où.</p>

<h3>Raccourcis clavier dans la fenêtre</h3>
<table border="1" cellspacing="0" cellpadding="4">
<tr><td><b>Entrée</b></td><td>Exécuter la commande / envoyer la question</td></tr>
<tr><td><b>Ctrl+,</b></td><td>Paramètres</td></tr>
<tr><td><b>F1</b></td><td>Cette aide</td></tr>
<tr><td><b>Ctrl+L</b></td><td>Effacer la sortie</td></tr>
<tr><td><b>Ctrl+Q</b></td><td>Quitter kifix (même s’il tourne dans la zone de notification)</td></tr>
</table>
"""),

    ("datenschutz", "Confidentialité, sécurité et fichiers", """
<h3>Qu’est-ce qui est envoyé à l’IA ?</h3>
<p>À chaque requête, kifix envoie au backend choisi :</p>
<ul>
<li>la commande, le code de sortie et la sortie (au plus « Texte d’erreur max. pour l’IA » caractères),</li>
<li>des informations système (distribution, gestionnaire de paquets, bureau, outils manquants – à consulter avec
<code>kifix --system</code>),</li>
<li>si activé : des commandes précédentes et l’expérience de la base de données, ainsi qu’un extrait de la page man,</li>
<li>dans le chat : vos questions et la conversation jusque-là.</li>
</ul>
<p>Vous voyez à tout moment ce qui est envoyé exactement dans la zone « Détails de l’IA (en direct) ».</p>

<h3>Nettoyage</h3>
<p>Avant l’envoi, kifix supprime les mots de passe, jetons, formats de clés connus et identifiants dans les URL
(<code>https://utilisateur:motdepasse@…</code>). Ce n’est <b>pas une garantie</b> – les sorties peuvent quand même
contenir des noms, chemins ou noms d’hôtes. Pour les environnements sensibles, utilisez l’IA locale : rien ne quitte
alors votre ordinateur.</p>

<h3>Sécurité</h3>
<ul>
<li>kifix n’exécute des commandes que lorsque vous le déclenchez. Les propositions de l’IA ne sont jamais lancées
automatiquement.</li>
<li>Les commandes risquées (suppression, formatage, chmod/chown récursifs …) exigent une confirmation
supplémentaire. La détection est une aide, pas une protection contre tout – vérifiez vous-même les propositions.</li>
<li>Le fichier de configuration n’est lisible que par vous, car il peut contenir une clé API.</li>
</ul>

<h3>Où sont les fichiers ?</h3>
<table border="1" cellspacing="0" cellpadding="4">
<tr><td><code>~/.config/kifix/config.json</code></td><td>Paramètres (éventuellement clé API en clair)</td></tr>
<tr><td><code>~/.local/share/kifix/kifix.db</code></td><td>Historique, expérience et chats enregistrés</td></tr>
<tr><td><code>~/.local/share/kifix/ollama/</code></td><td>Ollama installé par kifix</td></tr>
<tr><td><code>~/.local/share/kifix/ollama.log</code></td><td>Journal du serveur Ollama démarré par kifix</td></tr>
<tr><td><code>~/.ollama/models</code></td><td>modèles téléchargés (emplacement par défaut d’Ollama)</td></tr>
</table>
<p>Pour réinitialiser, quittez kifix et supprimez le fichier ou le dossier concerné.</p>
"""),

    ("probleme", "Dépannage", """
<h3>IA locale</h3>
<ul>
<li><b>« IA locale non configurée – voir les paramètres » :</b> Paramètres → « Vérifier / installer l’IA locale
maintenant … » et lire le journal.</li>
<li><b>Le téléchargement échoue / « pas de connexion Internet » :</b> vérifiez la connexion et le proxy. Un
téléchargement de modèle interrompu peut simplement être relancé.</li>
<li><b>« zstd manque pour la décompression » ou « tar manque » :</b> installez le paquet (Arch :
<code>sudo pacman -S zstd</code>).</li>
<li><b>« Le serveur Ollama ne démarre pas » :</b> le fichier <code>~/.local/share/kifix/ollama.log</code> donne la
raison. Souvent, un autre processus occupe le port 11434 ou la mémoire ne suffit pas.</li>
<li><b>« Version plus récente nécessaire » avec un Ollama système :</b> choisissez « Mettre à jour Ollama maintenant
(droits d’administrateur) … » dans la boîte de dialogue d’installation, ou dans un terminal
<code>curl -fsSL https://ollama.com/install.sh | sh</code> puis <code>sudo systemctl restart ollama</code>.</li>
<li><b>Les réponses sont lentes :</b> la première requête charge le modèle en mémoire et prend plus de temps. Utile :
une durée plus longue sous « Garder le modèle en mémoire », un modèle plus petit ou un backend cloud. Si le délai ne
suffit pas, augmentez-le dans les paramètres.</li>
<li><b>L’IA invente des options :</b> les petits modèles le font parfois. Laissez l’option de la page man activée et
vérifiez les propositions avec <code>commande --help</code>.</li>
</ul>

<h3>IA en ligne</h3>
<ul>
<li><b>« Aucune clé API trouvée » :</b> saisissez la clé dans la boîte de dialogue ou assurez-vous que la variable
d’environnement est définie au démarrage de kifix. Sans clé, kifix utilise automatiquement l’IA locale.</li>
<li><b>« Limite atteinte » ou erreur 401/429 :</b> vérifiez la clé ou le crédit, réessayez plus tard ou changez de
backend.</li>
<li><b>Nom de modèle inconnu :</b> <i>Récupérer les modèles …</i> montre ce que le service propose actuellement.</li>
</ul>

<h3>Divers</h3>
<ul>
<li><b>« Could not register app ID »</b> lors d’un démarrage depuis le dossier source : sans gravité ;
<code>python3 kifix.py --desktop-eintrag</code> crée une entrée de menu.</li>
<li><b>La fenêtre a disparu :</b> kifix tourne probablement dans la zone de notification – cliquez sur l’icône. Pour
quitter, Ctrl+Q.</li>
<li><b>sudo ne demande aucun mot de passe / se bloque :</b> activez le mode terminal et saisissez le mot de passe
dans le champ sous la sortie, ou installez un programme askpass (p. ex. <code>ksshaskpass</code>).</li>
<li><b>Un programme ne fonctionne pas correctement dans kifix</b> (plein écran, pager) : utilisez <i>Ouvrir dans un
terminal</i>.</li>
<li><b>L’historique est vide :</b> vérifiez que la base de données est disponible (le message s’affiche dans l’onglet
« Historique ») et que les paramètres autorisent l’enregistrement.</li>
</ul>
<p>Plus d’aide, le code source et les rapports de bogues se trouvent dans le dépôt du projet (voir README).</p>
"""),
]
