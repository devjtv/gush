# Ideas from looking at T3 Code (2026-12-30, commit b5cff56b)

What it does that Gush doesn't, best first. Features only: no code or branding is taken over. Read in its code, not tried.

## Next
1. Not wanted (2026-12-31): undoing a turn.
2. Done 2026-12-31: @ for files and threads, # for threads, / for commands and skills.
3. Done 2026-12-31: pasting pictures, files and long text.
4. Done 2026-12-31: tables, links, coloured code with a copy button. Not yet: paths that open the file at its line.
6. Done 2026-12-31: how full the context is, at the end of a chat from 40 %.
7. Done 2026-12-31: button to the newest message.
8. Done 2026-12-31: find in a chat, with Ctrl+F.
9. Done 2026-12-31: Up arrow for earlier messages.
10. Done 2026-12-31: rename a thread, by clicking its name.
11. Done 2026-12-31: notifications and a sound from the system, while Gush is behind another window. Not tried by hand on Mac and Linux.

12. Tabs and splits for each project (`core/board.blood` has the rules, `app/tabs.blood` the row). Done 2026-12-31: tabs, and chats
    beside and below each other. Done 2027-01-01: a terminal and changes as parts (`app/beside.blood`); closing one leaves what runs
    in it alone. Next: files.

13. Done 2026-12-31: a sidebar that can be resized and collapses to a strip with the projects' logos (`app/rail.blood`). Scenes are
    drawn 452 points wide with 80 points of sky above, in a picture of their own; what shows is a part of that, never stretched.
    `tools/scene_contrast.py` measures every width. In a hidden window hovering only works while a button is held (`--side`).
14. Done 2026-12-31: computers can be renamed. Their own engine keeps the name (`ComputerLook.name`); the one they were added with
    stays what threads, projects and filters go by.

## Later
Pin and snooze; own copy of the project per thread with a setup script; asking about selected text; dev server found by its port; checks for agent versions that don't work.

## Traps it warns about
- Claude: Stop drops messages that weren't read yet. A message waits behind a tool that runs in front.
- Pi refuses every message while it sums up. OpenCode 1.x: "always" counts for every chat in the project.
- Antigravity: start its program again after Stop, or a stuck message spoils the next ones.
- Following the end of a chat: only a person's own scrolling may stop it, never a change of size.

## Left from the review of the whole code

Checked against the code or likely, and not done yet:

- Slowness with hundreds of models: model lists are
  copied often, and a long history is read on the engine's main loop.
- A git job on another computer stays "Committing" when the link drops halfway.
- `gush computer add --install` can wait for ever when ssh there says a lot before it takes the program.
- Lowering a thread's permission only counts for what its helpers may start and ask for, not for helpers that already run.
- On Linux, opening a second web page leaves a finished process behind.
- Less movement, when the system asks for it, doesn't count for menus and scrolling yet.
