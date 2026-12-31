![Gush: all your coding agents in one window. Built in Blood.](docs/pictures/head.png)

<p align="center">
  <img src="docs/pictures/logo.png" width="88" alt="Gush's logo, a red moon">
</p>

<p align="center">
  <b>Run Claude Code, Codex, OpenCode, Oh My Pi, Pi and Antigravity side by side,<br>across your projects and computers. On Windows, Mac and Linux.</b>
</p>

<p align="center">
  <a href="#get-it">Get it</a> &nbsp;&nbsp; <a href="#what-it-does">What it does</a> &nbsp;&nbsp; <a href="#built-in-blood">Built in Blood</a> &nbsp;&nbsp; <a href="#build-it">Build it</a> &nbsp;&nbsp; <a href="docs/WORKING.md">How it works</a>
</p>

![A conversation in Gush, in the Blood theme](docs/pictures/blood.png)

## Get it

Download it from the [releases page](https://github.com/devjtv/gush/releases/latest), and unpack it.

| | File | Then |
|---|---|---|
| **Windows** | `gush-windows-x64.zip` | `powershell -ExecutionPolicy Bypass -File install.ps1` |
| **Mac** with Apple silicon | `gush-mac-arm64.tar.gz` | `sh install.sh` |
| **Linux** | `gush-linux-x64.tar.gz` | `sh install.sh`, or `sh install.sh --only-command` on a server |

It installs for you alone, without an administrator. After that Gush keeps itself up to date, while your agents go on working. You
can turn that off in Settings. You also need at least one of the agents it runs.

Gush isn't signed through Apple or Microsoft, so either system may warn you the first time.

## What it does

- **Agents go on when you close the window.** Open it again and everything is where you left it.
- **See at once who needs you.** Working, done, waiting for an answer or failed: each has its own sign.
- **More than one computer.** Add any that you reach with `ssh`, and its threads appear beside your own.
- **Chat or terminal.** Read a conversation as a chat, or switch to the agent's own screen where it has one.
- **Agents can start agents**, with any model, within limits that you set.
- **Your sign-ins stay yours.** Gush uses the agents you've already installed, and never reads or stores their logins.
- **Everything works from the command line too.** `gush guide` explains it, to people and to agents.

![The same in light, with the Mountains theme](docs/pictures/light.png)

## Built in Blood

Gush is written in [Blood](https://blood-lang.org): the window, the engine that keeps agents running, the terminals and the
command line. It's a native program with no browser inside, and draws its window on the graphics card.

Only the few places where Blood can't reach the system yet are in C or Objective-C, such as the folder window and the Dock icon.
The moon above is drawn with code too, in the style of Blood's own site.

## Build it

You need [Blood](https://github.com/anomalyco/blood) 0.0.26.

```
.\build.ps1            Windows: check, lint, test and build
./build.sh             the same on Mac and Linux
```

`pack` after either one makes a folder that you can install. Gush is young, and its window on Linux has had the least testing.

Want to change something? Start with [docs/WORKING.md](docs/WORKING.md).

## Licence

[MIT](LICENSE). Fonts and icons have their own licences, which lie beside them: Onest, JetBrains Mono and Space Grotesk (OFL), Nerd Fonts symbols
(MIT), Lucide, LobeHub, Simple Icons and oh-my-pi. The agents' names and logos belong to their makers. Gush isn't made or
endorsed by any of them, or by the makers of Blood.
