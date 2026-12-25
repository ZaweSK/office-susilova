# office-susilova.cz

The website [office-susilova.cz](https://office-susilova.cz): photos, floor plan,
virtual tour and renovation ideas for a space on Sušilova street in Brno. It is a
small React app.

**Every push to `main` is published automatically.** GitHub builds the site,
uploads it and checks that it is live. This takes a few minutes, and the
[Actions page](https://github.com/ZaweSK/office-susilova/actions) shows the result.

## First-time setup

1. Accept the GitHub invitation to this repository (it comes by e-mail).
2. Install [Git](https://git-scm.com/downloads), [Node.js 22](https://nodejs.org/en/download)
   and the [GitHub CLI](https://cli.github.com) (`gh`).
3. In a terminal, sign in and download the project:

   ```bash
   gh auth login --hostname github.com --git-protocol https --web
   gh auth setup-git
   gh repo clone ZaweSK/office-susilova
   cd office-susilova
   npm ci
   ```

4. Open the `office-susilova` folder in your AI agent and say what you want to
   change. It finds its instructions in [AGENTS.md](AGENTS.md).

No server password is needed.

## Working on the site

`npm start` shows the site at <http://localhost:3000> and refreshes as files change.
What is where, how to publish and how to undo: [AGENTS.md](AGENTS.md).
