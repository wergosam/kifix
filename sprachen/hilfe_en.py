"""Help text (en): list of (anchor, title, HTML). Anchors are identical in all languages."""

ABSCHNITTE = [
    ("ueberblick", "Overview and quick start", """
<p><b>kifix</b> runs a shell command, shows the output live and, when it fails, lets an AI explain the cause and
suggest corrected commands. The AI can also check the output of successful commands, and in the AI chat it answers
questions about command-line commands.</p>

<h3>The window</h3>
<ul>
<li><b>At the top</b> there are four tabs: <i>Run command</i>, <i>Paste error text</i>, <i>History</i> and
<i>AI chat</i>. Next to the command line, at the far right, you will find "⚙ Settings" and the help button "?"
(key F1).</li>
<li><b>Bottom left</b>, "AI analysis": the cause in one sentence, and below it the suggested commands as cards.</li>
<li><b>Bottom right</b>, "AI details (live)": shows what is sent to the AI and what it answers.</li>
<li><b>Status bar</b>: messages, an activity indicator ("AI is analyzing … 7 s") and the progress bar.</li>
</ul>

<h3>Quick start</h3>
<ol>
<li>On first start kifix sets up the local AI (see <a href="#ki-installation">Installing the local AI</a>).
Alternatively, choose an online AI in the settings and enter an API key
(see <a href="#online-ki">Setting up an online AI</a>).</li>
<li>In the "Run command" tab, type a command, e.g. <code>sudo pacman -Syu</code>, and press Enter.</li>
<li>If the command ends with an error, the AI analyzes it automatically. From the suggestions, start the matching
command with <i>Run</i> – or take it over with <i>Use as input</i> and adjust it.</li>
</ol>
<p>Tip: you can search this help text with the search field at the top; the list on the left jumps to the sections.</p>
"""),

    ("ausfuehren", "Running commands", """
<h3>Input and folder</h3>
<p>Type the command into the command line as you would in a terminal. While you type, kifix suggests earlier
commands (any part of a command is enough). <b>Enter</b> or <i>Run</i> starts it, <i>Cancel</i> stops the running
command. Under "Folder" you set the working directory (<i>Choose …</i> opens a file dialog).</p>

<h3>Terminal mode (PTY)</h3>
<p>When "Terminal mode (PTY)" is <b>on</b> (default), the command runs in a pseudo-terminal:</p>
<ul>
<li>Colors, prompts ("Continue? [Y/n]") and password queries work.</li>
<li>You type answers into the field below the output (Enter sends). For a password query the field shows only
dots.</li>
<li><i>Ctrl+C</i> and <i>Ctrl+D</i> send an interrupt or end-of-input, just like in a terminal.</li>
<li>Standard output and error output are mixed, as you would see them in a terminal.</li>
</ul>
<p>When it is <b>off</b>, error output (stderr) is shown in red and passed to the AI separately; sending input to the
program is not possible then.</p>

<h3>sudo</h3>
<p>Without terminal mode, kifix replaces <code>sudo</code> with <code>sudo -A</code> and asks for the password in a
graphical window. This requires an askpass program (e.g. <code>ksshaskpass</code>). In terminal mode you enter the
password in the input field below the output.</p>

<h3>The buttons below the output</h3>
<ul>
<li><i>Clear output</i> (Ctrl+L) – empties the output field. It keeps at most the last 5000 lines.</li>
<li><i>AI analysis</i> – analyzes the last command (see <a href="#analyse">AI analysis</a>).</li>
<li><i>Check output</i> – lets the AI explain even a successful output and look for anything unusual.</li>
<li><i>Open in terminal</i> – for full-screen programs such as <code>vim</code> or <code>htop</code> that do not
work well inside kifix: the command is started in Konsole, xterm etc.</li>
</ul>
"""),

    ("analyse", "AI analysis and checking output", """
<h3>Error analysis</h3>
<p>If a command fails (exit code other than 0), the AI analyzes it automatically – you can turn this off in the
settings ("Analyze automatically on error"). To start an analysis by hand, use <i>AI analysis</i>. With exit code 0
this button automatically switches to the "Check output" mode.</p>
<p>The result appears in the "AI analysis" area: the cause in one sentence at the top, below it cards with suggested
commands and a short description. Each card has three buttons:</p>
<ul>
<li><i>Copy</i> – puts the command on the clipboard.</li>
<li><i>Use as input</i> – places it in the command line so you can adjust it.</li>
<li><i>Run</i> – starts it immediately.</li>
</ul>
<p><b>Read every suggestion before you run it.</b> AI answers can be wrong. For commands that can change data or the
system (such as <code>rm -rf</code>, <code>dd</code>, <code>mkfs</code>, <code>chmod -R</code>,
<code>pacman -R</code>), kifix asks once more before running.</p>

<h3>More features</h3>
<ul>
<li><b>Proven:</b> if, according to your local database, a suggestion has ended with exit code 0 before, it is marked
accordingly.</li>
<li><b>Chains:</b> if a suggestion fails itself, the AI analyzes again and knows the attempts that already failed, so it
does not repeat them.</li>
<li><b>Wrong package manager:</b> if you type e.g. <code>apt</code> on Arch, kifix notices by itself and gives the
right command, without any AI request.</li>
<li><b>Check output:</b> explains the output of a successful command and points out warnings or unusual values. In the
field below you can ask a question ("Why is this so slow?"); without a question the output is explained in
general.</li>
<li><b>AI details (live):</b> shows the backend, model, the message sent, the system prompt and the raw text of the
answer including its duration – useful to see what the AI really receives.</li>
</ul>
<p>The AI answers in the language you chose under "Settings → Language".</p>
"""),

    ("fehlertext", "Pasting error text and history", """
<h3>Paste error text</h3>
<p>For error messages from another terminal or a log: optionally enter the command that caused it, paste the message
(<i>Paste from clipboard</i> or Ctrl+V) and click <i>Analyze</i>. <i>Check output</i> treats the text as normal output
instead; a question in the bottom field applies only to that.</p>

<h3>History</h3>
<p>kifix remembers executed commands in a local database (SQLite). In the "History" tab you can search it (commands,
error messages and explanations), reuse an entry by double-clicking it or with <i>Use as input</i>, and tidy up with
<i>Delete entry</i> or <i>Delete all …</i>.</p>
<p>The "Fixed by" column shows the command that finally solved a problem. The AI draws on this experience when a
similar error occurs again (setting "Give the AI the command history … as context"). Only a cleaned-up excerpt of
the error output is stored, and only if "Save error output in the database" is on.</p>
"""),

    ("chat", "AI chat", """
<p>In the "AI chat" tab you ask questions about command-line commands, e.g. "How do I find all files over 1 GB in my
home directory?" or "Which process is using port 8080?". Enter sends the question; the answer appears live. Chat and
error analysis use the same AI (the line below the input shows which).</p>
<ul>
<li>Commands in the answers appear below as cards for <i>Copy</i>, <i>Use as input</i> or <i>Run</i> – just like in
the error analysis.</li>
<li>The chat remembers the conversation so far, so the AI understands follow-up questions. <i>New chat</i> starts over.</li>
<li><i>History …</i> opens saved chats (reopen, export, delete). Chats are saved only if "Save AI chats" is on in the
settings.</li>
<li><i>Export …</i> saves the current chat as a Markdown file.</li>
<li>With the local AI, the model is preloaded when you open the tab, so the first answer comes faster.</li>
</ul>
"""),

    ("ki-wahl", "Which AI? The three backends", """
<p>kifix can work with three kinds of AI. You choose under "Settings → AI backend".</p>
<table border="1" cellspacing="0" cellpadding="5">
<tr><th>Backend</th><th>Advantages</th><th>Disadvantages</th></tr>
<tr><td><b>Ollama (local)</b> – default</td>
<td>Runs on your computer, even offline. No data leaves the machine. Free, no account needed.</td>
<td>One-time download of several GB. Needs RAM and computing time; small models are less reliable.</td></tr>
<tr><td><b>Anthropic (cloud)</b></td>
<td>Very good answers, fast, no memory needed.</td>
<td>Internet and API key required; usage is billed. Data (cleaned up) goes to the service.</td></tr>
<tr><td><b>Online AI, OpenAI-compatible</b> (Groq, Mistral, custom provider)</td>
<td>Fast, often with a free tier; many providers can be used.</td>
<td>Internet and API key required; service limits; data (cleaned up) goes to the service.</td></tr>
</table>
<p>Rule of thumb: for sensitive environments and offline use, take <b>Ollama</b>; for the best answers, a
<b>cloud service</b>. If kifix finds no API key for an online backend, it automatically falls back to the local AI
(if set up). Details: <a href="#ki-installation">Installing the local AI</a>,
<a href="#online-ki">Setting up an online AI</a>, <a href="#datenschutz">Privacy</a>.</p>
"""),

    ("ki-installation", "Installing the local AI (Ollama)", """
<p>The local AI consists of two parts: <b>Ollama</b> (the program that runs models) and a <b>language model</b>
(default: <code>qwen2.5-coder:7b</code>). kifix can set up both by itself – without administrator rights.</p>

<h3>Requirements</h3>
<ul>
<li>An internet connection <b>only for the setup</b>; afterwards kifix also works offline.</li>
<li>Disk space: the model takes several GB, Ollama itself a few hundred MB.</li>
<li>Memory: as a rule of thumb, about 8 GB of RAM makes sense for a 7B model. On weaker computers use a smaller
model (see below).</li>
<li>The programs <code>tar</code> and <code>zstd</code> (Arch: <code>sudo pacman -S zstd</code>) for unpacking.
The architecture must be x86_64 or arm64.</li>
</ul>

<h3>Automatic setup</h3>
<p>If "Check the local AI at startup and install missing parts automatically" is on (default) and "Ollama (local)" is
selected, kifix checks at startup whether everything is ready. If not, the "Set up local AI" dialog opens with a
progress bar and a log. It does the following in order:</p>
<ol>
<li><b>Look for Ollama.</b> If <code>ollama</code> is already installed, it is used.</li>
<li><b>Download Ollama</b> if it is missing – to <code>~/.local/share/kifix/ollama</code>, without root rights.</li>
<li><b>Start the server</b> (<code>ollama serve</code> in the background). A running server that is too old is
restarted.</li>
<li><b>Load the model</b>: a one-time download of several GB, with a progress display. Depending on your connection
this can take a while; you can cancel at any time and continue later.</li>
<li><b>Warm up the model</b>, i.e. load it into memory so that the first answer comes faster.</li>
</ol>
<p>At the end it says "Local AI ready". The dialog then closes by itself.</p>

<h3>Starting it manually</h3>
<p><b>Settings → "Check / install local AI now …"</b> starts the same process at any time, even if the automatic check is
turned off – and it takes over changes you have just made in the dialog (e.g. a different model) before you save.</p>

<h3>Choosing a different model</h3>
<p>Enter the name in the settings under "Ollama model" and run "Check / install local AI now …" so that it is
loaded. Alternatively, in a terminal:</p>
<pre>ollama pull qwen2.5-coder:3b</pre>
<p>Smaller models (e.g. <code>qwen2.5-coder:3b</code>) run faster on weaker computers, larger ones usually answer
more reliably. List models: <code>ollama list</code>, remove one: <code>ollama rm &lt;model&gt;</code>.</p>

<h3>Installing Ollama system-wide (optional)</h3>
<p>If you prefer to run Ollama system-wide as a service, use the official script (needs <code>curl</code> and
administrator rights):</p>
<pre>curl -fsSL https://ollama.com/install.sh | sh</pre>
<p>kifix recognizes this installation and uses it. kifix does not update a system-wide installation by itself: if it is
too old for current models, the setup dialog offers the button "Update Ollama now (administrator rights) …" (after a
confirmation; <code>pkexec</code> is required).</p>

<h3>Updating</h3>
<p>"Check for Ollama update …" in the settings asks for the latest version. Nothing is <b>ever downloaded
automatically</b> – only after your confirmation. With "Check at startup whether a new Ollama version is available",
kifix asks at every start – also only as a prompt. Current models need a newer Ollama version (currently at least
0.40); if yours is older, a note appears in the log.</p>

<h3>Remote Ollama server</h3>
<p>If Ollama runs on another computer, enter its address under "Ollama URL" (default
<code>http://localhost:11434</code>). kifix does not start or update remote servers – that is up to you.</p>

<h3>Is it running?</h3>
<pre>ollama list
curl http://localhost:11434/api/version</pre>
<p>The first line shows the installed models, the second the version of the running server. For problems see
<a href="#probleme">Troubleshooting</a>.</p>
"""),

    ("online-ki", "Setting up an online AI (Anthropic, Groq, Mistral …)", """
<h3>Getting an API key</h3>
<p>For every online service you need an account with the provider and an <b>API key</b> (a long string of characters)
there. It is your access – do not share or publish it.</p>

<h3>Anthropic (cloud)</h3>
<ol>
<li>Settings → AI backend: <b>Anthropic (cloud)</b>.</li>
<li><b>Anthropic model</b>: the default is <code>claude-sonnet-5-5</code>; enter a different model here.</li>
<li>Either enter the key in the <b>API key (optional)</b> field <i>or</i> put it in the environment variable whose
name is shown under "Variable for API key" (default <code>ANTHROPIC_API_KEY</code>).</li>
</ol>

<h3>Online AI, OpenAI-compatible</h3>
<ol>
<li>Settings → AI backend: <b>Online AI, OpenAI-compatible</b>.</li>
<li><b>Online provider</b>: <i>Groq</i> or <i>Mistral</i> pre-fill URL, model and variable name.
For other services choose "Custom provider" and enter the URL of the OpenAI-compatible interface yourself
(e.g. <code>https://api.groq.com/openai/v1</code>).</li>
<li>Enter the key in "API key (online, optional)" or provide it via an environment variable
(<code>GROQ_API_KEY</code>, <code>MISTRAL_API_KEY</code> or the name under "Key variable (online)").</li>
<li><b>Fetch models …</b> asks the service which models are available and lets you pick one (needs the key). You can
also type the model name by hand.</li>
</ol>

<h3>Where is the key stored?</h3>
<ul>
<li>If the Python package <code>keyring</code> is installed (Arch: <code>sudo pacman -S python-keyring</code>, then
restart kifix), the key goes into the <b>password store</b> (e.g. KDE Wallet).</li>
<li>Otherwise it is stored in plain text in <code>~/.config/kifix/config.json</code> (readable only by you, mode 600).
kifix points this out when you save.</li>
<li>With environment variables you must make sure kifix inherits them – programs started from the application menu
often do not see variables from <code>~/.bashrc</code>. In that case the field in the dialog is the easier way.</li>
<li>The button for deleting saved API keys from the password store removes the stored keys again.</li>
</ul>

<h3>Notes</h3>
<ul>
<li>If the service reports that its limit has been reached, wait a while or switch to the local AI.</li>
<li>With online services, (cleaned-up) commands and outputs leave your computer – see
<a href="#datenschutz">Privacy</a>.</li>
</ul>
"""),

    ("einstellungen", "Settings in detail", """
<p>Open them with the "⚙ Settings" button or <b>Ctrl+,</b>. <i>Save</i> applies the changes and stores them in
<code>~/.config/kifix/config.json</code>. Only the language takes effect immediately as a preview; <i>Cancel</i>
restores the previous one.</p>

<h3>General</h3>
<ul>
<li><b>Language</b> – Deutsch, English, Français, Italiano, Español or "Automatic" (system language). The AI answers in
this language too.</li>
<li><b>AI backend</b> – see <a href="#ki-wahl">Which AI?</a>. The fields of the backends that are not selected are
greyed out.</li>
</ul>

<h3>Ollama (local)</h3>
<ul>
<li><b>Ollama URL</b> and <b>Ollama model</b> – address of the server and name of the model.</li>
<li><b>Keep model in memory</b> – how long the model stays in memory after the last request (5 minutes up to
"Always"). Longer means faster follow-up answers, but permanently occupied RAM.</li>
<li><b>Check the local AI at startup …</b>, <b>Check at startup whether a new Ollama version is available</b>, and the
buttons <b>Check / install local AI now …</b> and <b>Check for Ollama update …</b> – see
<a href="#ki-installation">Installing the local AI</a>.</li>
</ul>

<h3>Requests to the AI</h3>
<ul>
<li><b>Max. error text to AI</b> – the maximum number of characters of the output that are sent (default 4000). More
text gives more context, but costs more with online services and takes longer.</li>
<li><b>Time limit for AI request</b> – kifix gives up after this time (default 90 s). Slow local models sometimes need
more.</li>
<li><b>Analyze automatically on error</b> – starts the analysis without a click.</li>
<li><b>Give the AI the command history as context</b> – the latest commands and experience from similar errors go
(cleaned up) to the AI.</li>
<li><b>Give the AI an option overview from the man page as context</b> – a short excerpt of the options of the program
concerned (on Arch also package and version). This reduces invented options but makes the request a little longer.</li>
</ul>

<h3>Running</h3>
<ul>
<li><b>Terminal mode (PTY)</b> – see <a href="#ausfuehren">Running commands</a>.</li>
<li><b>sudo with graphical password prompt</b> – only without terminal mode; greyed out if no askpass program was
found.</li>
</ul>

<h3>Saving and display</h3>
<ul>
<li><b>Save error output in the database</b> – without it the AI cannot recognize similar errors.</li>
<li><b>Save AI chats</b> – keeps chats for the chat history.</li>
<li><b>Show icon in the system tray</b> – closing the window keeps kifix running in the tray; right-click the icon →
"Open kifix", "Open AI chat" or "Quit" (also Ctrl+Q).</li>
<li><b>Dark mode</b> – switches the interface from light to dark blue tones. The mode can only be changed here in Settings; the change is visible immediately, "Cancel" reverts it.</li>
</ul>
"""),

    ("shell", "Shell integration, command line and shortcuts", """
<h3>Shell integration (fx, fxr, fxa)</h3>
<p>The shell integration brings commands from your normal terminal straight into kifix. Add it once:</p>
<pre>eval "$(kifix --init bash)"       # in ~/.bashrc
eval "$(kifix --init zsh)"        # in ~/.zshrc
kifix --init fish | source        # in ~/.config/fish/config.fish</pre>
<p>After that these commands are available (<code>fxa</code> only in bash and zsh):</p>
<ul>
<li><code>fx</code> – opens the most recently entered command in kifix, with exit code and directory.</li>
<li><code>fxr &lt;command&gt;</code> – runs the command; if it fails, the error output goes to kifix for analysis.</li>
<li><code>fxa &lt;command&gt;</code> – runs the command and <b>always</b> sends the output to kifix ("Check output"
mode). Because the output is recorded for this, programs behave as under a pipe: no colors, no pager.</li>
</ul>

<h3>Command line</h3>
<pre>kifix                                 # open the interface
kifix "sudo pacman -Syu"              # with a pre-filled command
command 2>&amp;1 | kifix -                # paste text from stdin
kifix --pruefen --frage "…" --fehler-datei FILE -- command
kifix --system                        # shows what kifix detected about your system
kifix --chat                          # show the window and open the AI chat
kifix --anzeigen                      # bring the running window to the front
kifix --desktop-eintrag               # create a menu entry with icon
kifix --version</pre>
<p>When started from the source folder the call is <code>python3 kifix.py</code>. Only one window runs at a time;
further calls pass their commands on to the running one (<code>--neue-instanz</code> prevents that).
<code>kifix --chat</code> works well as a desktop keyboard shortcut to open the chat from anywhere.</p>

<h3>Keyboard shortcuts in the window</h3>
<table border="1" cellspacing="0" cellpadding="4">
<tr><td><b>Enter</b></td><td>Run command / send question</td></tr>
<tr><td><b>Ctrl+,</b></td><td>Settings</td></tr>
<tr><td><b>F1</b></td><td>This help</td></tr>
<tr><td><b>Ctrl+L</b></td><td>Clear output</td></tr>
<tr><td><b>Ctrl+Q</b></td><td>Quit kifix (also when it keeps running in the tray)</td></tr>
</table>
"""),

    ("datenschutz", "Privacy, security and files", """
<h3>What goes to the AI?</h3>
<p>With every request kifix sends the following to the chosen backend:</p>
<ul>
<li>the command, the exit code and the output (at most "Max. error text to AI" characters),</li>
<li>system information (distribution, package manager, desktop, missing tools – view it with
<code>kifix --system</code>),</li>
<li>if switched on: earlier commands and experience from the database, and an excerpt of the man page,</li>
<li>in the chat: your questions and the conversation so far.</li>
</ul>
<p>You can see exactly what is sent at any time in the "AI details (live)" area.</p>

<h3>Cleaning up</h3>
<p>Before sending, kifix removes passwords, tokens, well-known key formats and credentials in URLs
(<code>https://user:password@…</code>). This is <b>no guarantee</b> – outputs can still contain names, paths or
host names. For sensitive environments use the local AI: then nothing leaves your computer.</p>

<h3>Security</h3>
<ul>
<li>kifix only runs commands when you trigger it. AI suggestions are never started automatically.</li>
<li>Risky commands (deleting, formatting, recursive chmod/chown …) require an additional confirmation. The detection
is an aid, not protection against everything – check suggestions yourself.</li>
<li>The configuration file is readable only by you because it may contain an API key.</li>
</ul>

<h3>Where are the files?</h3>
<table border="1" cellspacing="0" cellpadding="4">
<tr><td><code>~/.config/kifix/config.json</code></td><td>Settings (possibly API key in plain text)</td></tr>
<tr><td><code>~/.local/share/kifix/kifix.db</code></td><td>History, experience and saved chats</td></tr>
<tr><td><code>~/.local/share/kifix/ollama/</code></td><td>Ollama installed by kifix</td></tr>
<tr><td><code>~/.local/share/kifix/ollama.log</code></td><td>Log of the Ollama server started by kifix</td></tr>
<tr><td><code>~/.ollama/models</code></td><td>downloaded models (Ollama's default location)</td></tr>
</table>
<p>To reset, quit kifix and delete the respective file or folder.</p>
"""),

    ("probleme", "Troubleshooting", """
<h3>Local AI</h3>
<ul>
<li><b>"Local AI not set up – see Settings":</b> Settings → "Check / install local AI now …" and read the log.</li>
<li><b>Download fails / "no internet connection":</b> check your connection and proxy. An interrupted model download
can simply be started again.</li>
<li><b>"zstd is missing for unpacking" or "tar is missing":</b> install the package (Arch:
<code>sudo pacman -S zstd</code>).</li>
<li><b>"Ollama server does not start":</b> the file <code>~/.local/share/kifix/ollama.log</code> gives the reason.
Often another process occupies port 11434 or there is not enough memory.</li>
<li><b>"Newer version needed" with a system-wide Ollama:</b> choose "Update Ollama now (administrator rights) …" in
the setup dialog, or in a terminal
<code>curl -fsSL https://ollama.com/install.sh | sh</code> and <code>sudo systemctl restart ollama</code>.</li>
<li><b>Answers are slow:</b> the first request loads the model into memory and takes longer. Helpful: a longer period
under "Keep model in memory", a smaller model or a cloud backend. If the time limit is not enough, raise it in the
settings.</li>
<li><b>The AI invents options:</b> small models sometimes do. Leave the man-page option on and check suggestions with
<code>command --help</code>.</li>
</ul>

<h3>Online AI</h3>
<ul>
<li><b>"No API key found":</b> enter the key in the dialog or make sure the environment variable is set when kifix
starts. Without a key kifix automatically uses the local AI.</li>
<li><b>"Limit reached" or error 401/429:</b> check the key or credit, try again later or switch the backend.</li>
<li><b>Unknown model name:</b> <i>Fetch models …</i> shows what the service currently offers.</li>
</ul>

<h3>Other</h3>
<ul>
<li><b>"Could not register app ID"</b> when started from the source folder: harmless; <code>python3 kifix.py
--desktop-eintrag</code> creates a menu entry.</li>
<li><b>The window has disappeared:</b> kifix is probably still running in the tray – click the icon. To quit, press
Ctrl+Q.</li>
<li><b>sudo asks for no password / hangs:</b> either turn terminal mode on and enter the password in the field below
the output, or install an askpass program (e.g. <code>ksshaskpass</code>).</li>
<li><b>A program does not run properly in kifix</b> (full screen, pager): use <i>Open in terminal</i>.</li>
<li><b>The history is empty:</b> check whether the database is available (the message is shown in the "History" tab)
and whether the settings allow saving.</li>
</ul>
<p>More help, source code and bug reports are in the project repository (see README).</p>
"""),
]
