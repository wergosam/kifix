"""Testi della guida (it): elenco di (ancora, titolo, HTML). Le ancore sono identiche in tutte le lingue."""

ABSCHNITTE = [
    ("ueberblick", "Panoramica e avvio rapido", """
<p><b>kifix</b> esegue un comando di shell, mostra l’output in tempo reale e, se fallisce, lascia che un’IA spieghi la
causa e proponga comandi corretti. L’IA può anche controllare l’output di comandi riusciti e, nella chat IA, risponde
a domande sui comandi da riga di comando.</p>

<h3>La finestra</h3>
<ul>
<li><b>In alto</b> ci sono quattro schede: <i>Esegui comando</i>, <i>Incolla testo di errore</i>, <i>Cronologia</i> e
<i>Chat IA</i>. Accanto alla riga di comando, all’estrema destra, trovi «⚙ Impostazioni» e il pulsante della guida
«?» (tasto F1).</li>
<li><b>In basso a sinistra</b>, «Analisi IA»: la causa in una frase e sotto i comandi proposti come schede.</li>
<li><b>In basso a destra</b>, «Dettagli IA (in tempo reale)»: mostra cosa viene inviato all’IA e cosa risponde.</li>
<li><b>Barra di stato</b>: messaggi, un indicatore di attività («L’IA sta analizzando … 7 s») e la barra di
avanzamento.</li>
</ul>

<h3>Avvio rapido</h3>
<ol>
<li>Al primo avvio kifix configura l’IA locale (vedi <a href="#ki-installation">Installare l’IA locale</a>).
In alternativa scegli nelle impostazioni un’IA online e inserisci una chiave API
(vedi <a href="#online-ki">Configurare un’IA online</a>).</li>
<li>Nella scheda «Esegui comando» digita un comando, ad es. <code>sudo pacman -Syu</code>, e premi Invio.</li>
<li>Se il comando termina con un errore, l’IA lo analizza automaticamente. Tra le proposte avvia quella giusta con
<i>Esegui</i> – oppure riprendila con <i>Usa come input</i> e modificala.</li>
</ol>
<p>Suggerimento: questo testo di guida si può cercare con il campo di ricerca in alto; l’elenco a sinistra porta alle
sezioni.</p>
"""),

    ("ausfuehren", "Eseguire comandi", """
<h3>Input e cartella</h3>
<p>Digita il comando nella riga di comando come in un terminale. Mentre scrivi, kifix propone comandi precedenti (basta
una parte del comando). <b>Invio</b> o <i>Esegui</i> lo avvia, <i>Annulla</i> interrompe il comando in esecuzione. Sotto
«Cartella» imposti la directory di lavoro (<i>Scegli …</i> apre una finestra di selezione file).</p>

<h3>Modalità terminale (PTY)</h3>
<p>Quando «Modalità terminale (PTY)» è <b>attiva</b> (predefinito), il comando viene eseguito in uno
pseudo-terminale:</p>
<ul>
<li>Colori, domande («Continuare? [S/n]») e richieste di password funzionano.</li>
<li>Scrivi le risposte nel campo sotto l’output (Invio le invia). Per una richiesta di password il campo mostra solo
puntini.</li>
<li><i>Ctrl+C</i> e <i>Ctrl+D</i> inviano interruzione o fine input come in un terminale.</li>
<li>Output standard e output di errore sono mescolati, come li vedresti in un terminale.</li>
</ul>
<p>Quando è <b>disattivata</b>, l’output di errore (stderr) è mostrato in rosso e passato separatamente all’IA; non è
allora possibile inviare input al programma.</p>

<h3>sudo</h3>
<p>Senza modalità terminale, kifix sostituisce <code>sudo</code> con <code>sudo -A</code> e chiede la password in una
finestra grafica. Serve un programma askpass (ad es. <code>ksshaskpass</code>). In modalità terminale inserisci la
password nel campo di input sotto l’output.</p>

<h3>I pulsanti sotto l’output</h3>
<ul>
<li><i>Cancella output</i> (Ctrl+L) – svuota il campo di output. Conserva al massimo le ultime 5000 righe.</li>
<li><i>Analisi IA</i> – analizza l’ultimo comando (vedi <a href="#analyse">Analisi IA</a>).</li>
<li><i>Controlla output</i> – fa spiegare all’IA anche un output riuscito e cercare cose insolite.</li>
<li><i>Apri nel terminale</i> – per programmi a schermo intero come <code>vim</code> o <code>htop</code>, che in kifix
non funzionano bene: il comando parte in Konsole, xterm ecc.</li>
</ul>
"""),

    ("analyse", "Analisi IA e controllo dell’output", """
<h3>Analisi degli errori</h3>
<p>Se un comando fallisce (codice di uscita diverso da 0), l’IA lo analizza automaticamente – si può disattivare nelle
impostazioni («Analizza automaticamente in caso di errore»). Per avviare l’analisi a mano usa <i>Analisi IA</i>. Con
codice di uscita 0 questo pulsante passa automaticamente alla modalità «Controlla output».</p>
<p>Il risultato appare nell’area «Analisi IA»: in alto la causa in una frase, sotto schede con comandi proposti e una
breve descrizione. Ogni scheda ha tre pulsanti:</p>
<ul>
<li><i>Copia</i> – mette il comando negli appunti.</li>
<li><i>Usa come input</i> – lo inserisce nella riga di comando, così puoi modificarlo.</li>
<li><i>Esegui</i> – lo avvia subito.</li>
</ul>
<p><b>Leggi ogni proposta prima di eseguirla.</b> Le risposte di un’IA possono essere sbagliate. Per i comandi che
possono modificare dati o sistema (come <code>rm -rf</code>, <code>dd</code>, <code>mkfs</code>,
<code>chmod -R</code>, <code>pacman -R</code>), kifix chiede ancora una conferma prima dell’esecuzione.</p>

<h3>Altre funzioni</h3>
<ul>
<li><b>Collaudata:</b> se, secondo il tuo database locale, una proposta è già terminata una volta con codice 0, viene
contrassegnata come tale.</li>
<li><b>Catene:</b> se una proposta fallisce a sua volta, l’IA analizza di nuovo e conosce i tentativi già falliti,
quindi non li ripete.</li>
<li><b>Gestore di pacchetti sbagliato:</b> se digiti ad es. <code>apt</code> su Arch, kifix se ne accorge da solo e
indica il comando giusto, senza alcuna richiesta all’IA.</li>
<li><b>Controlla output:</b> spiega l’output di un comando riuscito e segnala avvisi o valori insoliti. Nel campo
sotto puoi fare una domanda («Perché ci mette così tanto?»); senza domanda l’output viene spiegato in generale.</li>
<li><b>Dettagli IA (in tempo reale):</b> mostra backend, modello, il messaggio inviato, il prompt di sistema e il testo
grezzo della risposta con la durata – utile per vedere cosa riceve davvero l’IA.</li>
</ul>
<p>L’IA risponde nella lingua scelta in «Impostazioni → Lingua».</p>
"""),

    ("fehlertext", "Incollare testo di errore e cronologia", """
<h3>Incolla testo di errore</h3>
<p>Per messaggi di errore di un altro terminale o di un log: inserisci facoltativamente il comando che lo ha causato,
incolla il messaggio (<i>Incolla dagli appunti</i> o Ctrl+V) e fai clic su <i>Analizza</i>. <i>Controlla output</i>
tratta invece il testo come output normale; una domanda nel campo in basso vale solo per questo.</p>

<h3>Cronologia</h3>
<p>kifix ricorda i comandi eseguiti in un database locale (SQLite). Nella scheda «Cronologia» puoi cercarvi (comandi,
messaggi di errore e spiegazioni), riutilizzare una voce con doppio clic o con <i>Usa come input</i>, e fare pulizia
con <i>Elimina voce</i> o <i>Elimina tutto …</i>.</p>
<p>La colonna «Risolto con» mostra il comando che alla fine ha risolto un problema. L’IA attinge a questa esperienza
quando si ripresenta un errore simile (opzione «Fornisci all’IA la cronologia dei comandi … come contesto»). Viene
salvato solo un estratto ripulito dell’output di errore, e solo se «Salva l’output di errore nel database» è
attivo.</p>
"""),

    ("chat", "Chat IA", """
<p>Nella scheda «Chat IA» fai domande sui comandi da riga di comando, ad es. «Come trovo tutti i file sopra 1 GB nella
mia directory home?» o «Quale processo occupa la porta 8080?». Invio manda la domanda; la risposta appare in tempo
reale. Chat e analisi degli errori usano la stessa IA (la riga sotto l’input indica quale).</p>
<ul>
<li>I comandi nelle risposte appaiono sotto come schede per <i>Copia</i>, <i>Usa come input</i> o <i>Esegui</i> – come
nell’analisi degli errori.</li>
<li>La chat ricorda la conversazione finora, quindi l’IA capisce le domande successive. <i>Nuova chat</i> riparte da
zero.</li>
<li><i>Cronologia …</i> apre le chat salvate (riaprire, esportare, eliminare). Le chat vengono salvate solo se «Salva
le chat IA» è attivo nelle impostazioni.</li>
<li><i>Esporta …</i> salva la chat corrente come file Markdown.</li>
<li>Con l’IA locale il modello viene precaricato all’apertura della scheda, così la prima risposta arriva più
velocemente.</li>
</ul>
"""),

    ("ki-wahl", "Quale IA? I tre backend", """
<p>kifix può lavorare con tre tipi di IA. La scelta si fa in «Impostazioni → Backend IA».</p>
<table border="1" cellspacing="0" cellpadding="5">
<tr><th>Backend</th><th>Vantaggi</th><th>Svantaggi</th></tr>
<tr><td><b>Ollama (locale)</b> – predefinito</td>
<td>Gira sul tuo computer, anche offline. Nessun dato lascia la macchina. Gratuito, nessun account necessario.</td>
<td>Download una tantum di diversi GB. Richiede RAM e tempo di calcolo; i modelli piccoli sono meno affidabili.</td></tr>
<tr><td><b>Anthropic (cloud)</b></td>
<td>Risposte molto buone, veloce, nessuna memoria necessaria.</td>
<td>Servono Internet e chiave API; l’uso è a pagamento. I dati (ripuliti) vanno al servizio.</td></tr>
<tr><td><b>IA online, compatibile OpenAI</b> (Groq, Mistral, provider personalizzato)</td>
<td>Veloce, spesso con una quota gratuita; molti provider utilizzabili.</td>
<td>Servono Internet e chiave API; limiti del servizio; i dati (ripuliti) vanno al servizio.</td></tr>
</table>
<p>Regola pratica: per ambienti sensibili e uso offline <b>Ollama</b>, per le risposte migliori un <b>servizio
cloud</b>. Se kifix non trova una chiave API per un backend online, passa automaticamente all’IA locale (se
configurata). Dettagli: <a href="#ki-installation">Installare l’IA locale</a>,
<a href="#online-ki">Configurare un’IA online</a>, <a href="#datenschutz">Privacy</a>.</p>
"""),

    ("ki-installation", "Installare l’IA locale (Ollama)", """
<p>L’IA locale è composta da due parti: <b>Ollama</b> (il programma che esegue i modelli) e un <b>modello
linguistico</b> (predefinito: <code>qwen2.5-coder:7b</code>). kifix può configurare entrambi da solo – senza
privilegi di amministratore.</p>

<h3>Requisiti</h3>
<ul>
<li>Una connessione a Internet <b>solo per la configurazione</b>; poi kifix funziona anche offline.</li>
<li>Spazio su disco: il modello occupa diversi GB, Ollama stesso alcune centinaia di MB.</li>
<li>Memoria: come regola generale, per un modello 7B hanno senso circa 8 GB di RAM. Su computer meno potenti usa un
modello più piccolo (vedi sotto).</li>
<li>I programmi <code>tar</code> e <code>zstd</code> (Arch: <code>sudo pacman -S zstd</code>) per la decompressione.
L’architettura deve essere x86_64 o arm64.</li>
</ul>

<h3>Configurazione automatica</h3>
<p>Se «Controlla l’IA locale all’avvio e installa automaticamente le parti mancanti» è attivo (predefinito) ed è
selezionato «Ollama (locale)», kifix controlla all’avvio se tutto è pronto. In caso contrario si apre la finestra
«Configura IA locale» con barra di avanzamento e registro. Esegue nell’ordine:</p>
<ol>
<li><b>Cercare Ollama.</b> Se <code>ollama</code> è già installato, viene usato.</li>
<li><b>Scaricare Ollama</b> se manca – in <code>~/.local/share/kifix/ollama</code>, senza diritti di root.</li>
<li><b>Avviare il server</b> (<code>ollama serve</code> in background). Un server in esecuzione troppo vecchio viene
riavviato.</li>
<li><b>Caricare il modello</b>: download una tantum di diversi GB, con indicatore di avanzamento. A seconda della
connessione può richiedere un po’; puoi annullare in qualsiasi momento e continuare più tardi.</li>
<li><b>Preriscaldare il modello</b>, cioè caricarlo in memoria in modo che la prima risposta arrivi più
velocemente.</li>
</ol>
<p>Alla fine compare «IA locale pronta». La finestra si chiude poi da sola.</p>

<h3>Avviarla manualmente</h3>
<p><b>Impostazioni → «Controlla / installa IA locale ora …»</b> avvia lo stesso processo in qualsiasi momento, anche se
il controllo automatico è disattivato – e recepisce le modifiche che hai appena fatto nella finestra (ad es. un altro
modello) ancora prima di salvare.</p>

<h3>Scegliere un altro modello</h3>
<p>Inserisci il nome nelle impostazioni sotto «Modello Ollama» e avvia «Controlla / installa IA locale ora …» perché
venga caricato. In alternativa, in un terminale:</p>
<pre>ollama pull qwen2.5-coder:3b</pre>
<p>I modelli più piccoli (ad es. <code>qwen2.5-coder:3b</code>) girano più velocemente su computer meno potenti, quelli
più grandi di solito rispondono in modo più affidabile. Elencare i modelli: <code>ollama list</code>, rimuoverne uno:
<code>ollama rm &lt;modello&gt;</code>.</p>

<h3>Installare Ollama a livello di sistema (facoltativo)</h3>
<p>Se preferisci gestire Ollama come servizio di sistema, usa lo script ufficiale (richiede <code>curl</code> e
privilegi di amministratore):</p>
<pre>curl -fsSL https://ollama.com/install.sh | sh</pre>
<p>kifix riconosce questa installazione e la usa. kifix non aggiorna da solo un’installazione di sistema: se è troppo
vecchia per i modelli attuali, la finestra di configurazione offre il pulsante «Aggiorna Ollama ora (privilegi di
amministratore) …» (dopo conferma; serve <code>pkexec</code>).</p>

<h3>Aggiornare</h3>
<p>«Controlla aggiornamento Ollama …» nelle impostazioni chiede l’ultima versione. Non viene <b>mai scaricato nulla
automaticamente</b> – solo dopo la tua conferma. Con «All’avvio controlla se è disponibile una nuova versione di
Ollama» kifix chiede a ogni avvio – anch’esso solo come richiesta. I modelli attuali richiedono una versione di Ollama
più recente (attualmente almeno 0.40); se la tua è più vecchia, nel registro compare un avviso.</p>

<h3>Server Ollama remoto</h3>
<p>Se Ollama gira su un altro computer, inserisci il suo indirizzo sotto «URL di Ollama» (predefinito
<code>http://localhost:11434</code>). kifix non avvia né aggiorna server remoti – spetta a te.</p>

<h3>Funziona?</h3>
<pre>ollama list
curl http://localhost:11434/api/version</pre>
<p>La prima riga mostra i modelli installati, la seconda la versione del server in esecuzione. In caso di problemi vedi
<a href="#probleme">Risoluzione dei problemi</a>.</p>
"""),

    ("online-ki", "Configurare un’IA online (Anthropic, Groq, Mistral …)", """
<h3>Ottenere una chiave API</h3>
<p>Per ogni servizio online ti serve un account presso il provider e lì una <b>chiave API</b> (una lunga sequenza di
caratteri). È il tuo accesso – non condividerla e non pubblicarla.</p>

<h3>Anthropic (cloud)</h3>
<ol>
<li>Impostazioni → Backend IA: <b>Anthropic (cloud)</b>.</li>
<li><b>Modello Anthropic</b>: il predefinito è <code>claude-sonnet-5-5</code>; qui inserisci un altro modello.</li>
<li>Inserisci la chiave nel campo <b>Chiave API (facoltativa)</b> <i>oppure</i> mettila nella variabile d’ambiente il
cui nome è indicato sotto «Variabile per la chiave API» (predefinita <code>ANTHROPIC_API_KEY</code>).</li>
</ol>

<h3>IA online, compatibile OpenAI</h3>
<ol>
<li>Impostazioni → Backend IA: <b>IA online, compatibile OpenAI</b>.</li>
<li><b>Provider online</b>: <i>Groq</i> o <i>Mistral</i> precompilano URL, modello e nome della variabile. Per altri
servizi scegli «Provider personalizzato» e inserisci tu l’URL dell’interfaccia compatibile OpenAI
(ad es. <code>https://api.groq.com/openai/v1</code>).</li>
<li>Inserisci la chiave in «Chiave API (online, facoltativa)» oppure fornisci tramite variabile d’ambiente
(<code>GROQ_API_KEY</code>, <code>MISTRAL_API_KEY</code> o il nome sotto «Variabile della chiave (online)»).</li>
<li><b>Recupera modelli …</b> chiede al servizio quali modelli sono disponibili e te ne fa scegliere uno (serve la
chiave). Puoi anche scrivere il nome del modello a mano.</li>
</ol>

<h3>Dove viene salvata la chiave?</h3>
<ul>
<li>Se il pacchetto Python <code>keyring</code> è installato (Arch: <code>sudo pacman -S python-keyring</code>, poi
riavviare kifix), la chiave finisce nel <b>portachiavi</b> (ad es. KDE Wallet).</li>
<li>Altrimenti è in chiaro in <code>~/.config/kifix/config.json</code> (leggibile solo da te, modo 600). kifix te lo
segnala al salvataggio.</li>
<li>Con le variabili d’ambiente devi assicurarti che kifix le erediti – i programmi avviati dal menu delle
applicazioni spesso non vedono le variabili di <code>~/.bashrc</code>. In tal caso il campo nella finestra è la via
più semplice.</li>
<li>Il pulsante per eliminare le chiavi API salvate dal portachiavi le rimuove di nuovo.</li>
</ul>

<h3>Note</h3>
<ul>
<li>Se il servizio segnala che il suo limite è stato raggiunto, attendi un po’ o passa all’IA locale.</li>
<li>Con i servizi online comandi e output (ripuliti) lasciano il tuo computer – vedi
<a href="#datenschutz">Privacy</a>.</li>
</ul>
"""),

    ("einstellungen", "Le impostazioni in dettaglio", """
<p>Apertura: pulsante «⚙ Impostazioni» o <b>Ctrl+,</b>. <i>Salva</i> applica le modifiche e le memorizza in
<code>~/.config/kifix/config.json</code>. Solo la lingua ha effetto subito come anteprima; <i>Annulla</i> ripristina
quella precedente.</p>

<h3>Generale</h3>
<ul>
<li><b>Lingua</b> – Deutsch, English, Français, Italiano, Español o «Automatica» (lingua di sistema). Anche l’IA
risponde in questa lingua.</li>
<li><b>Backend IA</b> – vedi <a href="#ki-wahl">Quale IA?</a>. I campi dei backend non selezionati sono
disattivati.</li>
</ul>

<h3>Ollama (locale)</h3>
<ul>
<li><b>URL di Ollama</b> e <b>Modello Ollama</b> – indirizzo del server e nome del modello.</li>
<li><b>Mantieni il modello in memoria</b> – per quanto tempo il modello resta in memoria dopo l’ultima richiesta (da 5
minuti a «Sempre»). Più a lungo significa risposte successive più veloci, ma RAM occupata in permanenza.</li>
<li><b>Controlla l’IA locale all’avvio …</b>, <b>All’avvio controlla se è disponibile una nuova versione di
Ollama</b>, e i pulsanti <b>Controlla / installa IA locale ora …</b> e <b>Controlla aggiornamento Ollama …</b> – vedi
<a href="#ki-installation">Installare l’IA locale</a>.</li>
</ul>

<h3>Richieste all’IA</h3>
<ul>
<li><b>Testo di errore max. per l’IA</b> – quanti caratteri dell’output vengono inviati al massimo (predefinito 4000).
Più testo dà più contesto, ma costa di più con i servizi online e richiede più tempo.</li>
<li><b>Limite di tempo richiesta IA</b> – dopo questo tempo (predefinito 90 s) kifix rinuncia. I modelli locali lenti a
volte ne hanno bisogno di più.</li>
<li><b>Analizza automaticamente in caso di errore</b> – avvia l’analisi senza clic.</li>
<li><b>Fornisci all’IA la cronologia dei comandi come contesto</b> – gli ultimi comandi e l’esperienza di errori
simili vanno (ripuliti) all’IA.</li>
<li><b>Fornisci all’IA una panoramica delle opzioni dalla pagina man come contesto</b> – un breve estratto delle
opzioni del programma interessato (su Arch anche pacchetto e versione). Riduce le opzioni inventate ma allunga un po’
la richiesta.</li>
</ul>

<h3>Esecuzione</h3>
<ul>
<li><b>Modalità terminale (PTY)</b> – vedi <a href="#ausfuehren">Eseguire comandi</a>.</li>
<li><b>sudo con richiesta password grafica</b> – solo senza modalità terminale; disattivato se non è stato trovato
alcun programma askpass.</li>
</ul>

<h3>Salvataggio e visualizzazione</h3>
<ul>
<li><b>Salva l’output di errore nel database</b> – senza, l’IA non può riconoscere errori simili.</li>
<li><b>Salva le chat IA</b> – conserva le chat per la cronologia delle chat.</li>
<li><b>Mostra l’icona nell’area di notifica</b> – chiudere la finestra lascia kifix in esecuzione nell’area di
notifica; clic destro sull’icona → «Apri kifix», «Apri chat IA» o «Esci» (anche Ctrl+Q).</li>
<li><b>Modalità scura</b> – porta l'interfaccia dai toni di blu chiaro a quelli di blu scuro. La modalità si cambia solo qui, nelle impostazioni; la modifica è immediata, »Annulla« la ripristina.</li>
</ul>
"""),

    ("shell", "Integrazione con la shell, riga di comando e scorciatoie", """
<h3>Integrazione con la shell (fx, fxr, fxa)</h3>
<p>L’integrazione con la shell porta i comandi dal tuo terminale abituale direttamente in kifix. Da inserire una
volta:</p>
<pre>eval "$(kifix --init bash)"       # in ~/.bashrc
eval "$(kifix --init zsh)"        # in ~/.zshrc
kifix --init fish | source        # in ~/.config/fish/config.fish</pre>
<p>Dopo, questi comandi sono disponibili (<code>fxa</code> solo in bash e zsh):</p>
<ul>
<li><code>fx</code> – apre in kifix l’ultimo comando digitato, con codice di uscita e directory.</li>
<li><code>fxr &lt;comando&gt;</code> – esegue il comando; se fallisce, l’output di errore va a kifix per l’analisi.</li>
<li><code>fxa &lt;comando&gt;</code> – esegue il comando e invia <b>sempre</b> l’output a kifix (modalità «Controlla
output»). Poiché l’output viene registrato a tal fine, i programmi si comportano come in una pipe: senza colori e
senza pager.</li>
</ul>

<h3>Riga di comando</h3>
<pre>kifix                                 # apri l’interfaccia
kifix "sudo pacman -Syu"              # con un comando precompilato
comando 2>&amp;1 | kifix -                # inserisci testo da stdin
kifix --pruefen --frage "…" --fehler-datei FILE -- comando
kifix --system                        # mostra cosa kifix ha rilevato del tuo sistema
kifix --chat                          # mostra la finestra e apri la chat IA
kifix --anzeigen                      # porta in primo piano la finestra in esecuzione
kifix --desktop-eintrag               # crea una voce di menu con icona
kifix --version</pre>
<p>Con l’avvio dalla cartella dei sorgenti la chiamata è <code>python3 kifix.py</code>. Gira sempre una sola finestra;
le chiamate successive passano i loro comandi a quella in esecuzione (<code>--neue-instanz</code> lo impedisce).
<code>kifix --chat</code> va bene come scorciatoia da tastiera del desktop per aprire la chat da ovunque.</p>

<h3>Scorciatoie da tastiera nella finestra</h3>
<table border="1" cellspacing="0" cellpadding="4">
<tr><td><b>Invio</b></td><td>Esegui comando / invia domanda</td></tr>
<tr><td><b>Ctrl+,</b></td><td>Impostazioni</td></tr>
<tr><td><b>F1</b></td><td>Questa guida</td></tr>
<tr><td><b>Ctrl+L</b></td><td>Cancella output</td></tr>
<tr><td><b>Ctrl+Q</b></td><td>Esci da kifix (anche se continua nell’area di notifica)</td></tr>
</table>
"""),

    ("datenschutz", "Privacy, sicurezza e file", """
<h3>Cosa va all’IA?</h3>
<p>A ogni richiesta kifix invia al backend scelto:</p>
<ul>
<li>il comando, il codice di uscita e l’output (al massimo «Testo di errore max. per l’IA» caratteri),</li>
<li>informazioni di sistema (distribuzione, gestore di pacchetti, desktop, strumenti mancanti – visibili con
<code>kifix --system</code>),</li>
<li>se attivato: comandi precedenti ed esperienza dal database, e un estratto della pagina man,</li>
<li>nella chat: le tue domande e la conversazione finora.</li>
</ul>
<p>Cosa viene inviato esattamente lo vedi in qualsiasi momento nell’area «Dettagli IA (in tempo reale)».</p>

<h3>Pulizia</h3>
<p>Prima dell’invio kifix rimuove password, token, formati di chiave noti e credenziali negli URL
(<code>https://utente:password@…</code>). Questa <b>non è una garanzia</b> – gli output possono comunque contenere
nomi, percorsi o nomi host. Per ambienti sensibili usa l’IA locale: allora nulla lascia il tuo computer.</p>

<h3>Sicurezza</h3>
<ul>
<li>kifix esegue comandi solo quando lo attivi tu. Le proposte dell’IA non vengono mai avviate automaticamente.</li>
<li>I comandi rischiosi (eliminazione, formattazione, chmod/chown ricorsivi …) richiedono una conferma aggiuntiva. Il
riconoscimento è un aiuto, non una protezione contro tutto – controlla tu stesso le proposte.</li>
<li>Il file di configurazione è leggibile solo da te perché può contenere una chiave API.</li>
</ul>

<h3>Dove sono i file?</h3>
<table border="1" cellspacing="0" cellpadding="4">
<tr><td><code>~/.config/kifix/config.json</code></td><td>Impostazioni (eventualmente chiave API in chiaro)</td></tr>
<tr><td><code>~/.local/share/kifix/kifix.db</code></td><td>Cronologia, esperienza e chat salvate</td></tr>
<tr><td><code>~/.local/share/kifix/ollama/</code></td><td>Ollama installato da kifix</td></tr>
<tr><td><code>~/.local/share/kifix/ollama.log</code></td><td>Registro del server Ollama avviato da kifix</td></tr>
<tr><td><code>~/.ollama/models</code></td><td>modelli scaricati (posizione predefinita di Ollama)</td></tr>
</table>
<p>Per reimpostare, chiudi kifix ed elimina il file o la cartella corrispondente.</p>
"""),

    ("probleme", "Risoluzione dei problemi", """
<h3>IA locale</h3>
<ul>
<li><b>«IA locale non configurata – vedi Impostazioni»:</b> Impostazioni → «Controlla / installa IA locale ora …» e
leggere il registro.</li>
<li><b>Il download fallisce / «nessuna connessione a Internet»:</b> controlla connessione e proxy. Un download del
modello interrotto si può semplicemente riavviare.</li>
<li><b>«Per decomprimere manca zstd» o «manca tar»:</b> installa il pacchetto (Arch:
<code>sudo pacman -S zstd</code>).</li>
<li><b>«Il server Ollama non si avvia»:</b> il file <code>~/.local/share/kifix/ollama.log</code> ne indica il motivo.
Spesso un altro processo occupa la porta 11434 o la memoria non basta.</li>
<li><b>«Serve una versione più recente» con Ollama di sistema:</b> scegli «Aggiorna Ollama ora (privilegi di
amministratore) …» nella finestra di configurazione, oppure in un terminale
<code>curl -fsSL https://ollama.com/install.sh | sh</code> e <code>sudo systemctl restart ollama</code>.</li>
<li><b>Le risposte sono lente:</b> la prima richiesta carica il modello in memoria e richiede più tempo. Utile: un
periodo più lungo in «Mantieni il modello in memoria», un modello più piccolo o un backend cloud. Se il limite di
tempo non basta, aumentalo nelle impostazioni.</li>
<li><b>L’IA inventa opzioni:</b> i modelli piccoli a volte lo fanno. Lascia attiva l’opzione della pagina man e
controlla le proposte con <code>comando --help</code>.</li>
</ul>

<h3>IA online</h3>
<ul>
<li><b>«Nessuna chiave API trovata»:</b> inserisci la chiave nella finestra o assicurati che la variabile d’ambiente
sia impostata all’avvio di kifix. Senza chiave kifix usa automaticamente l’IA locale.</li>
<li><b>«Limite raggiunto» o errore 401/429:</b> controlla chiave o credito, riprova più tardi o cambia backend.</li>
<li><b>Nome del modello sconosciuto:</b> <i>Recupera modelli …</i> mostra cosa offre attualmente il servizio.</li>
</ul>

<h3>Altro</h3>
<ul>
<li><b>«Could not register app ID»</b> con avvio dalla cartella dei sorgenti: innocuo;
<code>python3 kifix.py --desktop-eintrag</code> crea una voce di menu.</li>
<li><b>La finestra è sparita:</b> probabilmente kifix gira nell’area di notifica – fai clic sull’icona. Per uscire
Ctrl+Q.</li>
<li><b>sudo non chiede la password / si blocca:</b> attiva la modalità terminale e inserisci la password nel campo
sotto l’output, oppure installa un programma askpass (ad es. <code>ksshaskpass</code>).</li>
<li><b>Un programma non funziona bene in kifix</b> (schermo intero, pager): usa <i>Apri nel terminale</i>.</li>
<li><b>La cronologia è vuota:</b> controlla se il database è disponibile (il messaggio compare nella scheda
«Cronologia») e se le impostazioni consentono il salvataggio.</li>
</ul>
<p>Altro aiuto, codice sorgente e segnalazioni di bug si trovano nel repository del progetto (vedi README).</p>
"""),
]
