# Ideas from looking at T3 Code (2026-12-30, commit b5cff56b)

What it does that Gush doesn't, best first. Features only: no code or branding is taken over. Read in its code, not tried.

## Next
1. **Undo a turn.** A snapshot before each turn with a temporary `GIT_INDEX_FILE`, `add -A`, `write-tree`, kept under its own
   refs, so branch and index stay as they are. Cap on new objects (256 MB) and on time (5 s). Files are only put back when
   no other thread works in the same folder; otherwise only the conversation goes back.
   Codex: `thread/revert {beforeTurnId}`. Claude: resume with `resumeSessionAt`, `forkSession` for a branch.
2. Done 2026-12-31: @ for files and threads, # for threads, / for commands and skills.
3. Done 2026-12-31: pasting pictures, files and long text.
4. Done 2026-12-31: tables, links, coloured code with a copy button. Not yet: paths that open the file at its line.
5. **Say something in the middle of a turn, without stopping it.** Claude: a user message with `priority: "next"` and an own
   uuid that comes back once it's read; unread ones have to be sent again. Codex: `turn/steer {expectedTurnId}`. Others can't.
6. Done 2026-12-31: how full the context is, at the end of a chat from 40 %.
7. Done 2026-12-31: button to the newest message.
8. Done 2026-12-31: find in a chat, with Ctrl+F.
9. Done 2026-12-31: Up arrow for earlier messages.
10. Done 2026-12-31: rename a thread, by clicking its name.

## Later
Notifications with separate sounds; pin and snooze; own copy of the project per thread with a setup script; Ctrl+Tab between
recent threads; asking about selected text; dev server found by its port; checks for agent versions that don't work.

## Traps it warns about
- Claude: Stop drops messages that weren't read yet. A message waits behind a tool that runs in front.
- Pi refuses every message while it sums up. OpenCode 1.x: "always" counts for every chat in the project.
- Antigravity: start its program again after Stop, or a stuck message spoils the next ones.
- Following the end of a chat: only a person's own scrolling may stop it, never a change of size.
