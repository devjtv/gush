# Tools Gush gives to agents

An agent running in Gush can see what else is running, hand work to other agents, and set up or deploy the project's
site. It gets these as MCP tools, because Claude Code, Codex and the agents that speak ACP all accept MCP servers.

| Part | File |
|---|---|
| What can be asked and answered | `core/call.blood` |
| The list of tools | `toolbox/tools.blood` |
| Checking what an agent passed | `toolbox/arguments.blood` |
| The rules | `toolbox/rules.blood` |
| Who a message is from | `toolbox/labels.blood` |
| Spotting passwords and keys | `toolbox/secrets.blood` |
| Answers in words | `toolbox/says.blood` |
| MCP itself | `toolbox/server.blood` |

## The tools

**Finding out**
- `list_computers`: computers, whether each can be reached, and each agent's models, effort levels and permissions.
- `list_projects`: the projects, 20 at a time.
- `list_threads`: a project's threads and what each is doing.

**Other agents**
- `start_thread`: gives a task to a new agent. Choose the agent, model, effort, computer, permission, and whether it
  gets its own copy of the code. Returns at once.
- `send_message`: writes to another agent. A busy one reads it after its current turn.
- `wait_for_threads`: waits for up to 10 threads, all or any, for up to 45 seconds.
- `read_thread`: the agent's last words, cut to 2000 characters. `from`, `show: history` and `entry` give the rest.
- `stop_thread`: stops an agent the asker started, and everything under it.

**Projects**
- `read_project`: how new threads start.
- `change_project`: changes that. The name and folder stay with the person.

**Sites**
- `read_site`: environments, own steps, and the latest run.
- `set_up_environment`: adds or changes a server.
- `test_sign_in`: signs in and out again.
- `trial_run`: what an import or deploy would do. Changes nothing.
- `import_site`, `deploy_site`: the real thing. Return at once.
- `follow_run`: waits for the current run, then shows each step.

## The rules

**Permission.** From least to most: `plan-only`, `ask-first`, `edit-freely`, `full-access`.
- An agent never gives another more than it has. Without a choice, the new one gets the same.
- An agent program that can't be held to a permission, because it never asks, can only be started by an agent with full
  access.
- An agent can't write to one that may do more than itself. Otherwise it could ask that one to do what it may not.
- It can't raise a project's usual permission above its own either.
- `plan-only` and `ask-first` agents ask a person before they start others, or wake one they didn't start. It uses the
  plan's allowance. "Always" is offered.
- Another project needs a yes, except with full access. Another computer always does. "Always" is offered for both.

**Limits.** The person sets these in Settings, under Subagents. The usual values are below, and the engine puts the person's own in `Caller.limits` (`gush.core.Subagents`).

| Limit | Number | Why |
|---|---|---|
| Depth | 2 | A person's agent may start agents, and those may start helpers. Deeper, nobody can follow who asked for what. |
| Working at once | 6 | Under one thread a person started, all levels together. More fills memory and a plan's allowance. |
| Started | 20 | Under one thread, until a person writes in it again. This ends a loop of start, finish, start. |
| Messages to agents | 30 | From one thread, until a person writes again. Two agents can't answer each other all night. |
| Calls open at once | 32 | More is a mistake. |
| One wait | 45 seconds | Many agents give up on a tool after 60. |

Decided by the owner on 2026-12-29: agents can't add their own steps to a deploy, agents with full access may deploy to
sites that aren't live without asking, and only a person can cancel a running deploy.

**Sites**
- Importing from or deploying to a live site asks a person every time. Permission and earlier answers don't matter.
- The yes is for exactly what was shown: the server, its settings, the steps in order, the commands, and the version of
  the code. If any of it changes before the run starts, the yes is void.
- A new server is live. So is one whose address, port, user, folder or web address changed. No tool can say otherwise.
- Pointing an existing live server somewhere else asks every time.
- When the server, port, user or way of signing in changes, the kept password is thrown away. Otherwise an agent could
  point the environment at its own server and be sent the password.
- A site that isn't live still asks, unless the agent has full access.
- One import or deploy at a time in a project.

**Passwords and keys**
- No tool takes one, and no `Answer` has a place for one. A person enters them in the window.
- Text that looks like one is refused on the way in and hidden on the way out. This knows common shapes only.

**Who is speaking**
- A message or task from an agent starts with a line that says so, names the thread, and says it can't approve
  anything. It comes first and covers everything after it, so the text can't pretend to be the person.
- Text read from another thread is introduced as information, not instructions.
- No tool answers a question that waits for a person.

## What this can't stop

- **An agent with full access to a computer can go around all of it.** It can run `ssh` itself with your key, start
  other agents from a terminal, edit Gush's files, or use another agent's connection. The rules keep a well-meaning
  agent from mistakes. They aren't a wall against one that means harm. For a live site, the real wall is a key or
  password that programs on this computer can't use without you.
- An agent that may edit files can change the code that is then built and deployed. The yes covers the version, not
  whether its code is good.
- A label tells an agent who is speaking. It can't make the agent take that seriously.
- Passwords in unusual shapes, or in plain sentences, aren't recognised.
- MCP's own hints, such as "only reads", are for the agent's program. Nothing here relies on them.

## Connecting it (the engine)

`Server` runs inside the engine, one for each thread. The program an agent starts is only a pipe:

    agent  <-- lines -->  gush --tools  <-- lines -->  engine: Server, rules, the work

So the rules run where the agent can't skip them, and `Call` never has to be sent anywhere.

    let out = server.take(line)          // write out.replies back at once
                                         // do each of out.jobs, then: write server.answer(job.id, answer)
                                         // stop waiting for each of out.dropped
    server.close()                       // the pipe closed: the same, for everything still open

1. **Start it with every agent.** Pass the server in the agent's own way when starting it, not by changing the person's
   settings files. Give each thread its own random key for the pipe. That key alone says which thread is asking.
2. **Let the agent use these tools without its own question.** Gush asks where it should, and twice is a nuisance.
3. **For each job, gather the facts and ask the rule first:**

   | Call | Rule |
   |---|---|
   | `ListComputers`, `ListProjects` | none |
   | `ListThreads`, `ReadThread`, `ReadProject`, `ReadSite`, `FollowRun` | `may_look`, with the project it is really about |
   | `WaitForThreads` | `may_look` for each thread's project. `wait_is_over` says when to answer |
   | `StartThread` | `permission_for`, then `may_start` |
   | `SendMessage` | `may_send` |
   | `StopThread` | `may_stop` |
   | `ChangeProject` | `may_change_project` |
   | `SetUpEnvironment` | `set_up` makes the new one, then `may_set_up`. `forgets_sign_in` says whether to drop the password |
   | `TestSignIn`, `StartRun` as a trial | `may_connect` |
   | `StartRun` for real | `may_run`, with `show` and `Shown.still` |

   `Caller` and `Target` come from the engine's own records, as they are at that moment.
4. **`Go`** does it. **`Refuse`** answers `Refused`. **`Ask`** shows a person the reasons and answers `AskedPerson`, or
   `RunIs` with `WaitingForYes` for a site, straight away. After "always", add `remember` to the caller's `allowed`.
   Only offer "always" when `remember` isn't empty.
5. **After a yes, ask the rule again.** Things may have changed. For a run, `Shown.still` has to hold right before it
   starts. Run `Shown.steps`, then throw the yes away.
6. **Count before you start, not after**, so two calls at once can't both take the last place. Only a person's message
   sets `started` and `messages` back to 0. An agent's message never does.
7. **Wrap text with `from_agent`** for every message and first task that comes from an agent.
8. **Tell the agent later.** When a wait ran out, a person answered, or a run ended, send the asker a message:
   `done_note`, or `from_gush`. Only set `will_tell` once this works. It's what lets an agent stop checking.
9. **Mark a thread as working the moment it gets a message**, or a wait right after it ends too early.
10. **Lowering a thread's permission lowers everything under it** (`at_most`). Stopping a thread stops what it started.
11. A trial must not run people's own steps. Match environment names without minding capitals.
12. Put `hide_secrets(text, known)` over anything from a server or a log, with the passwords the engine knows.

## MCP versions

The current version, 2026-07-28, has no opening handshake: each request carries its version. Older clients still open
with `initialize`. Both work here. 2025-03-26 isn't offered, because it needs several messages on one line.
