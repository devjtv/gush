# Gush

One window for all your coding agents, across your projects and computers.

![Gush in dark](docs/pictures/dark.png)

Gush runs Claude Code, Codex, OpenCode, Oh My Pi, Pi and Antigravity on Windows, Mac and Linux. It uses the agents you've
already installed, with your own sign-ins, which it never reads or stores.

- **Agents go on when you close the window.** Open it again and everything is where you left it.
- **More than one computer.** Add any that you reach with `ssh`, and its threads appear beside your own.
- **Chat or terminal.** Read a conversation as a chat, or switch to the agent's own screen where it has one.
- **Agents can start agents**, with any model, within limits that you set.
- **Everything works from the command line too.** `gush guide` explains it, to people and to agents.

![Gush in light, with the Mountains theme](docs/pictures/light.png)

Gush is young. The window on Linux has had the least testing.

## Building it

Gush is written in [Blood](https://github.com/anomalyco/blood), version 0.0.26.

    .\build.ps1            Windows: check, lint, test and build
    ./build.sh             the same on Mac and Linux
    .\build.ps1 pack       a folder that can be installed; also ./build.sh pack

How it's put together, and what to know before changing it: [docs/WORKING.md](docs/WORKING.md).

## Licence

MIT, see [LICENSE](LICENSE). Fonts and icons have their own licences, which lie beside them: Onest and JetBrains Mono (OFL),
Nerd Fonts symbols (MIT), Lucide, LobeHub, Simple Icons and oh-my-pi. The agents' names and logos belong to their makers.
Gush isn't made or endorsed by any of them.
