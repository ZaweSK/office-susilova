# Guide for AI agents: office-susilova.cz

Everything you need to change this website and publish it. **A push to `main`
goes live within minutes**, so get the user's OK first.

## The site

<https://office-susilova.cz> presents a space on Sušilova street in Brno: photos,
a floor plan and a virtual tour, plus layout options and interior ideas for its
renovation. It serves people who want to see the space or follow the renovation
plans. Visible texts are in Slovak; keep that unless the user asks otherwise.

It is a Create React App project (React, TypeScript, React Router) with no
backend, database or CMS. All content is in this repository.

## Working with the user

- Assume they are not technical. Use plain language and run the commands yourself.
- Before publishing, show them the result in the browser and wait for a clear OK.
- Change only what they asked for.
- Tell them when the change is live, or what went wrong.

## What is where

| Address | File | Content |
|---|---|---|
| `/` | `src/pages/Home/index.tsx` | Virtual tour button, floor plan, photo gallery, link to more photos, footer |
| `/remake` ("Dispozícia") | `src/pages/Remake/index.tsx` | Gallery of layout options |
| `/vibe` ("Inšpirácia") | `src/pages/Vibe/index.tsx` | Links to Pinterest boards, one per room |
| `/lucia` ("Lucia") | `src/pages/Lucia/index.tsx` | Gallery of interior renders, and a video |

- **Routes:** `src/App.tsx`. **Menu:** `src/components/Header/Header.tsx`, on every page.
- **Contact details:** `src/components/Footer/Footer.tsx`, shown only on `/`.
- **Gallery:** `src/components/Gallery/Gallery.tsx` displays the photos. Which
  photos, and in what order, is the `images` list at the top of each page file.
- **Floor plan:** `public/floorPlan.png`, shown by `src/components/FloorPlan/FloorPlan.tsx`.
- **Photos and video:** `public/officeImages/` (`/` and `/remake`) and
  `public/luciaImages/` (`/lucia`). `public/x.jpg` is used in code as `/x.jpg`.
- **Browser tab title:** `public/index.html`.
- **Styles:** `src/App.css`, `src/index.css`, a `.css` file next to some
  components, and many inline `style={{…}}` attributes.

Leftovers that are not on the site: `src/pages/Nikola/` (no route), `src/Test.tsx`,
`src/Reconstruction.tsx`, `src/reportWebVitals.ts`, and the components `About` and
`Map` (a Google map; its use on two pages is commented out). Editing them changes
nothing for visitors. Don't delete them unless asked.

## Commands

| Command | Purpose |
|---|---|
| `npm ci` | Install. Run it the first time and when `package-lock.json` changed |
| `npm start` | Preview at <http://localhost:3000>. Keeps running, so start it in the background |
| `npm run build` | The same build as the deploy. Run it before publishing |

Use Node 22, like the deploy. Known and harmless: "defined but never used" lint
warnings, an outdated browserslist notice, and `npm audit` reports. With `CI=true`
the warnings fail the build; set `CI=false` if your environment sets it. There are
no automated tests, so check changes in the preview.

## Common edits

**Change a text:** find it with a search in `src/`, edit it, check the preview.

**Add a photo**
1. Shrink a copy: JPEG, longest side at most 2400 px, ideally under 500 KB. Never
   commit camera originals. This command also turns phone photos upright and removes
   hidden data such as GPS location:
   `npx --yes sharp-cli -i original.jpg -o public/officeImages/new_name.jpg -q 75 rotate -- resize 2400 2400 --fit inside --withoutEnlargement`
   (iPhone HEIC files need converting to JPEG first.)
2. Name it with plain letters, digits, `_` or `-`: no spaces or accents. Upper and
   lower case must match the code exactly, or it works on your computer but not live.
3. Add its path to the `images` list of the page.

**Replace a photo:** add it under a new name and change the path in the list. With
the same name, returning visitors may keep seeing the old one.

**Remove a photo:** delete its line from the list, and the file if nothing else uses
it. The deploy never deletes from the server, so the photo stays reachable at its
direct address, and also in the public Git history. If it must really disappear,
ask Peter.

**Add a page:** create `src/pages/Name/index.tsx` (copy a simple page such as
`Remake`), add a `<Route>` in `src/App.tsx` and, if wanted, a menu link in
`Header.tsx`. The address then works directly too, with no server setup.

## Publish a change

1. **Before editing**, get the latest version: `git switch main`, then
   `git pull --ff-only`. Two people work here.
2. Edit, check with `npm start`, and run `npm run build`.
3. Show the user the preview and get their OK.
4. Review `git status` and `git diff`, then `git add` only the files you meant to
   change and `git commit -m "Short description"`.
5. `git push origin main`. If it is rejected, run `git pull --rebase`, check the
   preview again and push again. Never force-push.
6. Watch the deploy of your commit. It may take a few seconds to appear:
   ```bash
   gh run list --workflow deploy.yml --commit "$(git rev-parse HEAD)"
   gh run watch RUN_ID --exit-status
   ```
7. When the run is green, the deploy has already confirmed that the live site serves
   the new version. Open the changed page to be sure and tell the user. If they still
   see the old one, a hard refresh helps (Cmd+Shift+R, on Windows Ctrl+F5).

**If the run fails:** read `gh run view RUN_ID --log-failed`. If "build" failed,
nothing was uploaded: fix the code and push again. If "deploy" failed because of a
connection problem, try `gh run rerun RUN_ID --failed` once. If that doesn't help, or
the error is about the login, certificate or server, ask Peter.

## Undo a published change

Find the commit with `git log --oneline`, then:

```bash
git pull --ff-only
git revert --no-edit COMMIT
git push origin main
```

This publishes the previous state as a new deploy. Watch it as above.

## Limits

- The repository is **public**. Never commit passwords, keys, `.env` files or
  personal details that are not already on the site.
- Don't change `.github/`, `public/.htaccess` or the GitHub secrets unless asked.
  The deploy does not upload `.htaccess`; changing it on the server is up to Peter.
- Never force-push or rewrite the history of `main`.
