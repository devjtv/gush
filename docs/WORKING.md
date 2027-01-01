# Working on Gush

Gush is one native window for running coding agents (Claude Code, Codex, OpenCode, Oh My Pi, Pi) across projects and
computers, on Windows, Mac and Linux. All of it is Blood. No other apps are needed or built on.

## Parts

| Folder | Package | Holds | May touch |
|---|---|---|---|
| `core/` | `gush.core` | threads, projects, sites, and the shared words in `event.blood` | nothing outside itself |
| `harness/` | `gush.harness` | each agent's messages turned into ours | nothing outside itself |
| `toolbox/` | `gush.toolbox` | what agents may ask Gush to do, and the rules for it | nothing outside itself |
| `engine/` | `gush.engine` | history, connections, and what agents may do | files, processes, network |
| `holder/` | `gush.holder` | `gush-agents`: the agents and terminals that run, so they outlive an engine | files, processes, network |
| `keys/` | `gush.keys` | `gush-keys`: passwords, in one locked file | files, network, the system's own keys |
| `mackeys/` | `gush.mackeys` | `gush-keys` as a program for Macs, and the finished one | the same |
| `link/` | `gush.link` | the messages between window and engine | network |
| `terminal/` | `gush.terminal` | every command of `gush`, and its guide | what the engine may |
| `cli/` | `gush.cli` | `gush`: the engine and the commands in one program | what the engine may |
| `standin/` | `gush.standin` | a pretend agent and the checks that run the real engine with it | what the engine may |
| `app/` | `gush` | the window | files, window |

### `gush.harness`, as the engine uses it

    pub struct Launch { program: str, args: Vec<str>, env: Vec<EnvVar> }   // a bare program name; the engine finds it
    pub struct EnvVar { name: str, value: str }                 // set these too, or OpenCode won't ask before it acts
    pub fn works_with(agent: gush.core.Agent) -> bool           // true for all of them, for now
    pub struct Heard { happenings: Vec<gush.core.Happening>, replies: Vec<str> }
    pub fn command_for(setup: gush.core.Setup) -> Launch
    pub fn terminal_for(setup: gush.core.Setup) -> Option<Launch>   // the same conversation in its own terminal
    pub fn Talk.new(setup: gush.core.Setup) -> Talk
    pub fn Talk.hello(mut t: Talk) -> Vec<str>                  // lines to write right after start
    pub fn Talk.take(mut t: Talk, line: str) -> Heard           // one line from the agent; write replies back at once
    pub fn Talk.say(mut t: Talk, id: str, text: str) -> Vec<str>
    pub fn Talk.answer(mut t: Talk, ask: str, reply: gush.core.Reply) -> Vec<str>
    pub fn Talk.stop(mut t: Talk) -> Vec<str>
    pub fn Talk.gone(mut t: Talk, why: str) -> Vec<gush.core.Happening>   // the program ended; ends an open turn

A message sent before the agent is ready, or while it works, is held by `Talk` and sent when it can be. `Talk` never
reports `Sent`, or an `Answered` by a person: the engine records those when it calls `say` and `answer`.

## Building

Always through PowerShell: `.\build.ps1 check|lint|test|build|shots`. It finds Clang and the Windows SDK; plain
`blood test` fails without them. `blood check` and `blood lint` alone work from any shell. Don't write `2>&1` after a
native command in PowerShell. Never add `--no-verify` or skip a test.

`.\build.ps1 checks [NAME]` runs the real engine with a pretend agent. `test` does that too.

Look things up instead of guessing: `blood guide`, `blood guide TOPIC`, `blood map --sig NAMESPACE`,
`blood show --sig SYMBOL`, `blood show --docs SYMBOL`. Blood is pre-alpha and unlike other languages.

Things that cost time already:
- A closure that captures can't be kept in a `let`. Write a `priv fn`.
- Pattern bindings can't be `mut`. Clone out, change, put back.
- `[...]` is an array unless the slot says `Vec<T>`. No `.join` on `Vec<str>`, no `.to_str()` on `str` (`.clone()`, `[a..b]`).
- `try expr`, or `catch { Full.ErrorName { .. } => ... }`. A bare `_` in `catch` is refused by lint.
- Structs inside a derived struct need `@derive(Eq, std.Show)` too.
- A package's reach is set by `caps` in its `package.blood`; new packages go in `workspace.blood`.
- Window only: a text field's caret is as tall as the field; set `color` on every field; a window holds 256 pictures.

## House rules

- Plain words everywhere, in the window, the code and the comments. Names must be clear at once.
- The window stays minimal. Extra options appear on demand. Colour only means status.
- Nothing snaps. Use `app/moves.blood` for anything that opens, closes, joins a list or replaces something. Check it with
  `python tools/live_check.py out\gush-window.exe out\live --motion`, and look at the film strips it saves: text must never slide
  across other text.
- NEVER use an image generation model.
- Someone may be using this computer: no windows on their screen, no fake mouse or keyboard input. Use
  `build.ps1 shots` and `tools/live_check.py` (hidden desktop).
- Stop only processes you started, by id. A `gush.exe` may be open: someone works in it, leave it.
- Temporary files go in a folder of your own. Never delete by wildcard in a shared folder.
- Real agent sessions: a throwaway folder, a minimal environment (never the whole one: keys leak that way),
  the cheapest model, and as few as possible.
- Never read or store agents' logins.
- No personal details, client names or real site names in code, tests, samples or requests to outside services.
- Don't install anything, change system settings, or make anything start at login.
- Commit on your own branch in your own working copy.
- Say what was proven, how, and what wasn't. Don't call something tested when it wasn't.

## Real threads and made-up ones

- `gush-window.exe` runs real threads through `gush.exe`, which has to lie beside it. `gush-window.exe --sample` opens the made-up
  projects; pictures and the look checks use those.
- The rules for real threads are in `app/live.blood` and `core/feed.blood`, and need no engine to test. `app/line.blood` is
  the only part that touches the computer. It runs as a second task, which may not use `std.sys.Env`: hand such things in.
- `python tools/live_check.py out/gush-window.exe out/chat --chat` holds a whole conversation with the pretend agent. Add
  `--real Claude` or `--real Codex` for a real one, which uses a little of that plan: keep those few and small.
- Nothing in the window may move by Blood's `drift`: it draws the whole window at every refresh of the screen. Use
  `State.clock`.
- `ui.desktop` can't be linked on Windows with 0.0.26 (inline assembly). The folder window is our own `app/win/folder_win.c`.

## Project folders

- `app/sources.blood` has every rule and never touches the disk. `watch_folders` in `app/line.blood` looks, on a task of its
  own, and sends what it saw.
- Threads point at projects by their place in the list. Only `State.drop_project` may take one out.
- `python tools/live_check.py out/gush-window.exe out/folders --chat --folders` goes through all of it with a made-up home folder.

## Changes and commits

- `core/repo.blood` reads git's words, `engine/repo.blood` runs git on tasks of their own (one at a time per thread), and
  `app/repo.blood` holds the window's rules. Nothing of it goes into a thread's history.
- A commit takes only the files that are picked, and leaves whatever someone staged themselves alone. A push is never forced.
- `gush.link.LEVEL` says what an engine can do. Raise it when the engine learns something the window needs: a newer window then
  replaces an older engine once no agent is working, and until then says that it's waiting.
- `python tools/live_check.py out\gush-window.exe out\changes --chat --changes` looks, commits and pushes in a made-up project. With
  `--old ENGINE` it starts with an older engine running. Its pictures of the list are compared, so a list that's stale fails.
- Projects are awake once opened, until their last thread is closed or they're put to sleep.

## The Git screen

- `core/git.blood` has the words, `core/git_read.blood` reads git's own, `engine/git.blood` looks, `engine/git_do.blood` does things and
  `engine/git_undo.blood` keeps how things were. Asked by thread and only by people: a connection with a thread's key gets no answer.
- Looking never starts a program a project names, and needs no lock. A look is three short runs of git when nothing changed. Of what changes
  files there's one at a time in a folder, and the same for what talks to a server.
- Blocks go by their mark, which is made from git's own bytes. Staging uses `git apply` with exact places. Throwing blocks away changes the file
  itself, because git would write all its line breaks again.
- **`git log -1 ID -- FILE` walks on to an older commit when that one didn't touch the file.** Always add `--no-walk`.
- **`git stash apply` changes things before it fails**, so the engine looks for what's in the way first. With `--index` it also unstages.
- Whatever can lose work answers `Sure` first and has done nothing. What's put back is refused when anything else happened since.
- Checks: `git files`, `git branches` and `git halfway`, with a folder as the server. `GUSH_BIG_REPO=FOLDER` with one of them only measures
  looking, in a repository that's there already.

## Files

- `engine/files.blood` lists a project's files (also for naming one in a message), and `engine/reading.blood` reads one: by thread, never by
  folder, after following links, and only what's really inside. Lists and files have a mark, so what's the same isn't sent again.
- `app/browse.blood` has the rules and asks only while Files is on screen: a file every 5 s and the list every 15, sooner after the agent did
  something. What's open belongs to the thread (`State.browses`), so two parts can show different files.
- Thousands of rows and lines are only drawn near the view (`see_files`, `State.near`). Long lines go on below themselves, so a place in
  a file is a line and a row of it. Names in the list aren't measured unless they may not fit: Blood only remembers so many widths.
- `python tools/live_check.py out\gush-window.exe out\files --chat --files` goes through all of it. A check inside another repository needs
  `GIT_CEILING_DIRECTORIES`, or git lists that one's files.

## Terminals

- `engine/terminal.blood` runs each one on a task of its own with Blood's `pty` and `vt`, and hands on only the rows that
  changed, at most 40 times a second. `core/term.blood` has the words, `app/terminal.blood` draws and takes the keys.
- A thread has at most two: the agent's own screen (`TermKind.Agent`, in the chat's place) and a shell (`.Shell`, on the right).
  Two programs mustn't write in one conversation, so the chat's agent ends before its screen opens, and messages wait.
- The connection remembers open terminals and asks for them again after a lost link. What's typed into a lost link is lost.
- `v.on_input` belongs to the element that was closed just before it, not the one it's written in.
- `python tools\live_check.py out\gush-window.exe out\term --chat --terminal` types in both. `--chat --real Claude --screen` opens a real
  agent's screen after a short talk.

## Antigravity

- Google's `agy` (its installer puts it in `%LOCALAPPDATA%\agy\bin`). It speaks ACP with `agy acp`, and shares its sign-in with the
  Antigravity app. Its rules are its own (`~/.gemini/antigravity-cli/settings.json`), not the app's.
- It only offers Allow and Deny, so there's no "Allow for this thread". Windows' Temp folder is always free to write in for it: do
  permission tests somewhere else.
- In a terminal it starts in a mode that runs what looks safe. `--settings {"agentMode":""}` is the only way to say "ask first".
- `agy models` has a line for each model at each effort. Gush makes one model of them. The first is the one it uses by itself.

## Models and effort

- Pi never asks by itself. `harness/pi.blood` holds a small extension that does, which the engine writes into Gush's private
  folder and starts Pi with. Pi gets no work until that extension has said it's loaded. A yes for good covers every edit in
  the project's folder, or one exact command. Edits outside the folder always ask, unless the thread has full access.
- `harness/models.blood` has each agent's command for listing its models and reads the answer. `engine/models.blood` runs it
  while a window is open: when the agent's settings, logins or program changed (looked at every 5 s, only whether they
  changed), when someone opens the menu, and every half hour. The lists are kept in `models.json` for the next start.
- `app/models.blood` is the one panel for model and effort, in the menu and in Settings. A thread keeps the agent's own word
  for its model; `Model.effort_for` turns the chosen effort into one the model has.
- `python tools/live_check.py out\gush-window.exe out\models --chat --models` picks from 450 made-up models. Real ones go with
  `--chat --real OpenCode --model openrouter/nvidia/nemotron-3.5-lightning:free`, and the same for `OhMyPi` and `Pi`.

- **What a new thread starts with:** the agent's default, else its first favourite, else the model the agent itself is set to, else
  the last one used (`State.start_model`). Favourites that are gone are passed over. All of it is per agent, in `AgentChoice`.

## Agents that start agents

- **Every agent gets `gush tools`**, an MCP server that only passes lines to the engine (`terminal/connect.blood`). `harness/helpers.blood`
  has what each agent is given at its start: the tools, and a line that says it's inside Gush. The thread's key goes in the
  environment (`GUSH_THREAD`), never on a command line.
- **The rules are in one place**, `engine/tools.blood`, and count for the tools and for the `gush` command alike: 6 at once and 20 for
  each message of a person (Settings), never more permission than the asker, and ask-first agents ask first. A lasting yes also
  answers the same question where it's already being asked.
- **Helpers an agent starts by itself** (Claude's `Agent`, Codex's sub-agents, OpenCode's and Oh My Pi's `task`, Antigravity's
  `invoke_subagent`) become the same cards. `harness/helpers_tests.blood` has what each of them really sends. Pi has none.
- The pretend agent uses the tools too: `tool NAME {..}`, `swarm 3 {..}`. Checks: `helpers`, `helper limits`, `helper questions`, and
  `python tools/live_check.py out\\gush-window.exe out\\helpers --chat --helpers`.

## The chat and the message box

- **`Cmds.animate(.., .Scroll, ..)` does nothing for a `v.scroll`.** What's in view is moved in `app/window.blood`, between Blood's own
  steps. A chat follows its newest message only while you're at its end.

- `app/writing.blood` is our own growing text box, because Blood's field has one line. Its rules (`Writing.obey`, `lines_in`) never
  look at the screen. Drawing can't measure inside `v.on_input`, so every place the cursor can land is worked out before it.
- The text itself is the thread's draft. `State.write_in` says which box has the keyboard. `State.field_id` names the element that
  gets it: when boxes move in the drawing, change it too, or typing goes nowhere. The live checks type, and pictures don't show it.
- One menu (`run_menu` in `app/search.blood`) holds agent and model. Effort, permission and computer are one quiet line at its foot, and
  each opens a small list (`part_list`). Three full-width bars there were called clunky.
- Messages sent while the agent works wait in the engine (`Happening.Waits`, `Order.TakeBack`, level 8). New choices are for the next
  message, and restart the agent then. After an error what waits stays, until someone writes again.
- `python tools/live_check.py out\gush-window.exe out\writing --chat --writing` types, selects, drags, queues and takes back.

## Earlier chats

- `app/past.blood` lists closed threads and chats from outside Gush under the message box. `engine/past.blood` finds them and
  `harness/past.blood` reads them: Claude Code, Pi and Oh My Pi from their files, Codex and OpenCode by asking. Antigravity has no
  way to say. These files are only ever read, and some are over a gigabyte: only the start and the end are looked at.
- Opening one (`Order.BringBack`, level 9) puts what was said in the thread's history as `Happening.Earlier`: the last 120 pieces. The
  agent starts with the next message, on the same conversation.
- `python tools/live_check.py out\gush-window.exe out\past --chat --past` uses a made-up home. With `--real Claude --past FOLDER` it only looks.

## Accounts and how full a plan is

Only Claude Code and Codex. `core/account.blood` has the rules, `harness/account.blood` the questions, `engine/account.blood` does the work and `app/account.blood` shows it.

- **Asking uses nothing of a plan.** Claude Code answers `get_usage` and `initialize` as control requests, and Codex `account/read` and `account/rateLimits/read`. **Claude's isn't documented** (tried with 2.1.358). Without an answer the bars stay away, and an old answer shows its age after 15 minutes.
- **When:** the account in use every 5 minutes while a window is open, 30 s after the last time when a turn ends, and every account when someone opens the menu.
- **The account in use is the engine's, not the thread's** (`accounts.json`). An agent keeps the one it was started with. The next message starts it again when that's a different one (`Hub.hand_over`). So the window sends its `asks` before its `orders`: the other way round a message goes out on the old account.
- **An added account is a folder**, `private/accounts/claude-<id>`, given as `CLAUDE_CONFIG_DIR` or `CODEX_HOME`. Chats, skills and so on are links to the first account's folder (junctions on Windows, which need no administrator). Settings are copied at every start, without keys that would be used instead of the sign-in. Codex's list of chats stays shared through `CODEX_SQLITE_HOME`: without that it can't go on with an older chat.
- **Taking one out removes the links first, one by one.** `remove_folder` touches nothing else when a link is left. Never use `remove_tree` on such a folder directly.
- **Signing in** goes over the same pipes: the agent gives a page, the window opens it, and the agent says when it's done. Gush never sees what it gets.
- **What stopped a turn** comes with `Ended` as a `Cause`, from the agent's own error codes and never from its wording. `limit_box` and `unusable_box` show it, until the account is asked again and is fine.
- **Waiting for a limit** is `Order.Pause`. The engine holds the thread's messages until then, also when no window is open or the engine started again (`paused.json`).
- **Not shared:** servers added with `claude mcp add`. They're in `.claude.json`, together with who's signed in.
- **Not tried for real:** finishing a sign-in, a second account, a plan that ended, and Codex with a ChatGPT plan.

## Themes with a scene

- `tools/scenes.py` paints every scene with code: no photographs, and no picture made by a model. `python tools/scenes.py [name]`
  writes `assets/scenes`, and `--sheet FILE` puts them all on one picture. The black hole is worked out from how light bends.
- A scene is a picture and a `-moves.png` that says where things move. `app/scenes.blood` plays it, 20 times a second and only while
  the window is in use. Things that would drift or wind up for good are shown twice and take turns (`PASS_S`).
- After any change: `python tools/scene_contrast.py out/gush-window.exe FOLDER` (words can be read at every moment) and
  `python tools/live_check.py out\gush-window.exe FOLDER --themes` (no scene goes missing), and `--cost "Black hole"` for what it takes.
- **A window can hold 256 pictures. One more isn't shown, and nothing says so.** So icons share one sheet for each look (`app/art.blood`).
- Blood's theme follows blood-lang.org: a moon in printed dots, one for every point. The rain in `Air.Rain` knows where the moon is.
- The list starts below the scene's main thing (`SCENE_ROOM`), so a row never passes over the moon or the black hole.
- What lies over a scene is `Look.glass`, which lets half of it through. `Look.tint` is for plain surfaces.

## Rows that light up

- The same room on both sides, always. On settings pages every row and heading has `ROW_PAD`, so words line up. Where words have to stay in
  line with text around them, `wash` in `app/look.blood` paints the light a bit past them.
- To see one: `gush-window --shot SCREEN --point X Y --to FILE.png`.

## Folders of projects

- A source's projects never fill the list: `State.folded` gives each source one line at the bottom, open or shut (`s.peek`). An awake one is in the
  list itself. All of them are in the search.
- A chosen folder without git that holds several projects is asked about first (`s.holds`). Where nothing inside has git, `Source.every` takes all.

## Size and the app's picture

- `wear_size` scales everything with Blood's own `set_ui_scale`. On Windows that grows the window, so `gush_scale` puts it back. Blood keeps old
  word widths after it, so `run_window` names a font again. To check: `live_check.py ... --chat --size`.
- `tools/app_icon.py` draws every app picture. Small sizes are painted on their own, never made from the large one.

## Mac

- Everything builds there (Blood in `~/.blood`, Apple's command line tools) and the engine's checks pass. `sh tools/mac_app.sh /Applications` builds the app and puts it there in place of the old one. Never leave a second `Gush.app` anywhere: a Mac lists every copy.
- What Gush asks of the Mac itself (light or dark, less movement, choosing files, links, the Dock's picture) is in `app/mac/system_mac.m`.
- Mac `malloc` keeps large freed pieces without an end: see `MAC_CACHE` in `engine/running.blood`.
- Programs started in the background of a script ignore Ctrl+C, so run `tools/open_check.py` in the foreground.

## What a project's row knows

The window tells the engine which projects are awake (`ToEngine.Projects`, level 7), and `engine/project.blood` looks at them
while a window is open: the branch every 5 seconds from `.git/HEAD`, without starting git; changed files only for the project whose
page is open; pull requests every 5 minutes and after a push, through `gh`, whose login Gush never sees; a logo once, from the
project's own files (`core/project.blood` says which file wins). A new window in an old one's place hears everything again.

- **Its picture:** right-click a project. `ListedProject.picture` is empty for the logo found in its folder, `letters`, or a file. The
  window keeps a small copy of a chosen one in `pictures` in Gush's data folder. Folders with more than 40 pictures are icon sets
  and never searched for a logo: one project showed the star of a file-type icon called `favicon.svg`.
- **The pointer** (`cursor_for` in `app/window.blood`) goes by where text boxes are: Blood's `hovered` only knows what can be clicked.
- **Pictures:** a window holds at most 256, and icons use nearly all of them. So logos share one sheet and the agents' coloured
  logos another (`app/logos.blood`). Blood can't draw a part of a picture and ignores negative edges and gaps, but something too
  big that's set to the *end* sticks out at the start, and a clipped box then shows just that part.
- **Gaps:** icon buttons are `TOOL_GAP` apart and word buttons `BUTTON_GAP`, everywhere. In the list, everything at the right ends
  at the same place, with `END_W` for things that have air of their own.
- **Web pages** open through `open_page`, which refuses anything but plain https addresses.
- **Cost on the hidden desktop:** `--cost` and `--projects` show about 100% of a core for the whole program, whatever Gush does.
  That's the graphics driver on a screen nobody sees: a window you really have open stays under 2%. Compare the "own thread" numbers.
- `build.ps1 build` doesn't build the pretend agent, and `--chat` checks use it. After changing the engine, run `build.ps1 test` first.

## Lists that float, new words, and pictures

- Every container with `overlay: true` blocks input for what's behind it, the wheel too. Rows inside a floating `v.scroll` need `blocks_input: false`, or the list never scrolls. `every list that floats above the window…` checks that.
- `v.measure_text` guesses the first time it sees a word in an update (0.6 of its size for each letter). `run_window` draws again after every message, so a guess is never shown. Don't take that out.
- Children of a row that don't fit are squeezed, and words then wrap. Count every gap, also the one before `v.space()`.
- Blood's `PackedColor.raw()` marks an exact colour with 3 and one of the 256 with 2. `gush.core.TermRun` has 2 and 1.
- Pictures an agent reads are copied by the engine (`engine/pictures.blood`) and drawn beside the window (`app/pictures.blood`). `live_check.py --chat --drop` checks them, with a real drag from another program.

## Selecting chat text

- Blood only selects in its own fields. `app/picking.blood` keeps the marks: item, part, letter. `parts_of` is the one list
  that drawing, copying and finding what's under the pointer all use. A new kind of text in a chat needs its part there.
- Presses come through `on_input_masked`; where the pointer is after that is looked up in the window's loop, once a frame.
  Asking for `Move` instead would draw everything again for every move.
- `w.slab.v.measure_text` works in the loop and shares what's been measured already.
- `GUSH_COPY_TO=FILE` makes the window write copied text to a file. Checks use it, so they never touch a person's clipboard.
  `GUSH_OPEN_TO=FILE` does the same for a page that would open in the browser.
  `GUSH_PASTE_FROM=FILE` pastes what's in a file. When that's the path of a `.png`, it's pasted as a picture.

## Things the engine remembers

- A message that was taken back can never come back under the same id. To move one, use `First`.
- Whatever writes `list.json` or `desk.json` from outside is overwritten. Give agents a command or a tool instead.

## Linux window

- Building it needs the headers named in `build.sh` and wgpu-native v29. Blood fixes where it looks for that library, and
  packages can't pass a path to the linker, so `build.sh` rewrites that one place in the finished program to `$ORIGIN/lib`.
- When Blood says "clang failed without a verifiable depfile", compile its `linux/*.c` by hand to see the real error.
- GNOME gives a Wayland program no title bar, so there the window goes through X11 (`gush_linux_begin`).
- `python3 tools/linux_check.py out PICTURES` uses the real window on an invisible screen. It needs Xvfb and a Vulkan driver.
- Not tried: a real desktop, dragging files in (not built), choosing a file (needs zenity or kdialog).

## Installing

- `build.sh pack` and `build.ps1 pack` make a folder with checksums; `install.sh` and `install.ps1` install it for one person.
- `gush service on` is only ever tested with made-up system programs (Linux, Mac) or another registry key (Windows).

## Widths of words

- Blood remembers about 1,024 widths and guesses the others, for good. Everything on one screen shares them. Chats have their
  own (`Widths` in `app/prose.blood`). Anything else that can be long needs the same, or buttons elsewhere get the wrong size.
- `v.measure_text` between frames gives guesses as well. `exact_width` asks the system.

## Naming files and threads

- `core/mention.blood` has the rules, `app/naming.blood` the menu. What's named stays plain text and is found again each time, so
  drafts need nothing extra. Threads go along by number at the end of the message; `without_files` takes that off again.
- A press outside a box takes its keyboard away before the click arrives, and Blood then draws again to find out who gets the
  click. So a menu that shuts when its box loses the keyboard has to stay until `eph.press` is empty (`State.offer_leaves`).
- `on_input` on a row of a floating menu got no press, and `on_click` does. A test with `ui.Scene` shows such things in seconds.
- On Windows the top of the window drags it, except where `strip_buttons` says there's a button. A new button up there has to be
  added to it. Clicks in the live checks don't notice, because they skip that step: ask with `under`, as `--small` does.
- What a computer looks like is kept by its own engine (`engine/computer.blood`, `computer.json`), and every window shows it. A new icon
  goes in `ICONS` and in `SYSTEM_ICONS` or `COMPUTER_ICONS`. A window remembers what it last heard in `looks.json`.
- What shows that an agent works keeps moving while any of the window is in sight (`being_seen`), also when it isn't used.
  Scenes only move while it's used.
- `/` lists an agent's commands and skills (`harness/skills.blood`). Claude Code, Codex and Pi are asked without a conversation.
  Asking the others would leave an empty chat each time, so what they announce at the start of a real one is kept in `skills.json`.
- In a long chat only what's near is drawn (`app/far_off.blood`). A message that isn't drawn has no place on screen, so ask for its block
  first. Whatever changes how tall a message is has to count in `looks_of`. `tools/live_check.py EXE OUT --same` compares it with a chat
  that's drawn as a whole.
- While a list glides, `scroll_of` is where it's going and `scroll_at` where it is.
- A layer in a menu that shouldn't catch clicks needs `blocks_input: false`, also when it's only a picture or a knob.
- News from the engine is only picked up at the window's next beat, which is slow when nothing happens. Whatever someone waits
  for needs a say in how soon that is, as `git_wait` and `names_wait` have.
- `app/prose.blood` draws what agents write. Everything that's drawn is a `Piece`, also a cell of a table or a line of code,
  so all of it can be selected. Only `https` addresses become links. `live_check.py … --chat --reading` clicks through it.
- `python tools/live_check.py out\gush-window.exe out\names --chat --names` goes through all of it.

## The same project on another computer

- Two are the same project when `core/elsewhere.blood` says their git addresses are, or when they have the same name and nothing says
  otherwise. Two copies on one computer stay two projects.
- Opening the list of computers asks each one that doesn't have the project to look (`engine/seek.blood`): in the folders where people
  keep code, and next to projects it knows. A computer that doesn't have it can use a folder or clone into one.
- An address never has someone's sign-in in it, and cloning uses the git sign-in of the computer it happens on.

## Updating itself

- `core/version.blood` has the one version number, `core/release.blood` what a release says about itself, and `terminal/update.blood` does
  the work: `gush update`, `gush update now`, `gush update back`. Releases are on this repo's own page, with a checksum for each file.
- The download is the same package as anyone's, and its own `install.ps1` or `install.sh` puts it in place. A Gush without its
  installer beside it, such as one you built, never changes itself.
- **The window** (`app/takeover.blood`): the new one starts out of sight, gets what's on screen, appears in the same place, and the old
  one leaves. It waits until nobody types or clicks.
- **The engine** (`engine/takeover.blood`): the new one asks the old one to hand over. That writes `private/handover.json`, hangs up and
  leaves. Windows and `gush tools` connect again by themselves. It says no while someone signs in, for example, and then it goes on.
- **`gush-agents`** isn't touched. It's a copy of `gush` in the private folder, started with `hold-agents`, and holds every agent and
  terminal. It numbers each byte they say and keeps it until the engine has dealt with it, so nothing is lost or comes twice.
- Change what `handover.json` means, and `gush.engine.NOTES` goes up: older engines then wait until nothing runs. Change the words in
  `holder/words.blood`, and `HOLDER` goes up. A new field with a default needs neither.
- `checks "engine replaced"` replaces the engine 50 times while agents talk. `tools/live_check.py ... --chat --swap` does the window.
- `.\build.ps1 release "What's new"` makes a release, and `tools/release.py` explains it.
- `python tools/whole_update_check.py OLDER NEWER VERSION` does a whole update with two real packages on Windows, window and all.
- `python tools/update_check.py out/gush.exe` goes forwards and back with made-up releases, and tries every download that can go wrong.

## Passwords

Nothing uses this yet; sites will. `keys/` keeps passwords in `private/keys.locked`, and the system keeps only the key to it: in the
keychain on a Mac, locked for the account on Windows, and in a file only the user can read on Linux. `ssh` gets a password by starting
`gush-keys` as its `SSH_ASKPASS`, with `GUSH_KEYS_DATA` and `GUSH_KEYS_NAME`, so it never passes through a window, a chat or a log.

- **`mackeys/gush-keys` is never built anew.** A Mac ties a keychain entry to one exact build, so a new one means a password box for
  everyone. `tools/mac_app.sh` copies the kept file, and tests and releases stop when it isn't the same.
- So the words in `keys/words.blood` may gain something but never change their meaning: a Mac's side may be years old.
- On a Mac only the app may start it. macOS gives nothing to what was started over ssh.
- It isn't a wall: an agent with full access runs as the user, and could ask as well.
- `python tools/keys_check.py out/gush.exe` tries it all with made-up passwords.

## Groups of fields and scripts

- **The rules** are in `core`: `group.blood` (fields, values, environments), `script.blood` (scripts, what's wrong with one, and the file), `groups.blood`
  (what's asked and told, and who has the newest), `run.blood` and `suggest.blood`. A window keeps a `GroupsSeen` and gives it all the news.
- **Where things are:** `groups/<id>/group.json` with `scripts/` beside it, or a folder someone opened. Values, which projects use a group and its
  history are in `values.json`. A removed group lies in `removed-groups` for a while. Runs are in `runs/<project>/<run>`, 30 for each project.
- **Saving keeps what a newer Gush put in the file** (`write_group`). Between computers the file goes letter for letter, for the same reason.
- **Two computers** compare what a group was before (`GroupPast.been`), not clocks. `to_carry` says what goes where, and a window carries it.
- **A run** reads everything from disk once more, copies the scripts beside itself and runs the copies. The mark someone said yes to is made from those.
- **Each step** is `gush run-step FILE` in `gush-agents`, with the script under it (`holder/step.blood`). It makes one stream of what's said, writes
  down how it ended, and asks the script to stop: SIGTERM, or Ctrl+C on Windows. Bash from Git for Windows doesn't hear that, so its own `kill` does it.
- On Windows `sh` and `bash` are those of Git for Windows, never the one in System32. Only PowerShell goes through `cmd`, to set the letters to UTF-8.
- Checks: `groups`, `running scripts`, `a script goes on`, `groups on two computers`, `suggestions`.

## Messages in the corner

`State.toast(Toast { key, title, … })` in `app/toast.blood` is the one way to say something briefly. The same `key` replaces what was
there. With `stays_ms` it goes by itself, but its time only runs once someone has used the window since, so nothing is missed while
nobody is there. What must be answered has buttons and no `stays_ms`.

## Starting things on a Mac

macOS keeps an app's icon in the Dock, dimmed, for as long as anything the app started is still there. So the engine and the window
that takes over are started by launchd (`engine/apart.blood`), and belong to nobody. The job has to say `Interactive`: without it
macOS holds back what it starts, and answers come in many times slower. Over ssh nothing changes, since nothing there is part of an app.
The checks over ssh therefore don't use it. To try it there: `env -u SSH_CONNECTION -u SSH_CLIENT -u SSH_TTY out/gush-standin check …`.

## A press on something that goes away

Blood forgets which button is held when what was pressed isn't drawn any more. Dragging a project (`app/listing.blood`) takes its row
out of the list, so the window's loop looks for the button coming up itself.
