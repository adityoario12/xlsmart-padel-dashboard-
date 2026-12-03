# Padel dashboard on Google Apps Script: setup guide

The dashboard runs as a Google Apps Script web app inside your participants Google Sheet. All tournament data is saved in that Sheet.

## Files (all in this folder)

| File | What it is |
|---|---|
| `Code.gs` | Server code: reads and saves the tournament in the Sheet, checks the Admin PIN |
| `Index.html` | The dashboard page (same look and features as the current one) |
| `Seed.gs` | Starting data: today's 12 pairs, header, logo, courts, and settings (the copy in the project folder also carries your current Admin PIN; the repo copy does not) |

## Part 1: put the code in your Sheet (about 10 minutes)

1. Open the participants Google Sheet (the one with Sheet1 and Sheet2).
2. Menu **Extensions → Apps Script**. A new tab opens with a project that has one file, `Code.gs`.
3. Rename the project at the top left (for example "Padel Dashboard").
4. **Code.gs**: select everything in the editor, delete it, and paste the full contents of `Code.gs`.
5. Click **+** next to *Files*, choose **HTML**, name it `Index` (the editor adds `.html`). Delete the sample text and paste the full contents of `Index.html`.
6. Click **+** again, choose **Script**, name it `Seed`. Delete the sample text and paste the full contents of `Seed.gs`.
7. Press **Ctrl+S** (Cmd+S on Mac) to save.

## Part 2: load the starting data (2 minutes)

8. In the toolbar's function dropdown, choose **setup**, then click **Run**.
9. Google asks for permission the first time: **Review permissions → choose your account → Advanced → Go to Padel Dashboard (unsafe) → Allow**. ("Unsafe" only means Google hasn't reviewed your own script.)
10. Back in the Sheet you'll see a new tab **Dashboard_State**. Don't edit or sort it.

## Part 3: publish the web app (3 minutes)

11. In Apps Script, click **Deploy → New deployment**.
12. Click the gear next to *Select type* and choose **Web app**.
13. Fill in:
    - Description: `v1`
    - **Execute as: Me**
    - **Who has access: Anyone** (players can open it without a Google login)
14. Click **Deploy**, then copy the **Web app URL** (it ends in `/exec`).

## Part 4: the three links

| Who | Link |
|---|---|
| Players | `<web app URL>` |
| You and Artha (admin) | `<web app URL>?admin=1` |
| Big screen at the venue | `<web app URL>?view=tv` |

15. Open the admin link. If you used the project-folder Seed.gs, click **Admin login** and enter your current PIN. If you used the repo's Seed.gs, there is no PIN yet: go to **Admin → Admin PIN** and set one straight away.
16. Make a test change (for example edit a team name, then change it back). The **Dashboard_Pairs** tab should appear in the Sheet within a few seconds.

## Using the Vercel site instead of the Google link

The Vercel site (`index.html` in the repo) uses this same Apps Script as its backend.

1. Finish parts 1 to 3 above and copy the web app URL ending in `/exec`.
2. On GitHub, open `config.js` in the repo, click the pencil icon, and paste the URL between the quotes: `window.PADEL_API_URL = "https://script.google.com/macros/s/XXXX/exec";`
3. Click **Commit changes**. Vercel redeploys in about a minute.
4. Links: `https://xlsmart-padel-dashboard.vercel.app/` for players, add `?admin=1` for admins and `?view=tv` for the big screen. The Vercel page has no Google banner.

If you redeploy the Apps Script with **New deployment**, the URL changes and `config.js` needs the new one. **Manage deployments → New version** keeps the same URL.

## How it works

- Every admin save goes to **Dashboard_State**. Every open screen checks for changes every 8 seconds and updates by itself, so there is no page reload.
- Three readable tabs are rewritten on every save: **Dashboard_Pairs**, **Dashboard_Matches** (every match, court, time and score) and **Dashboard_Standings**. Use them for reports, but don't type into them, because the next save overwrites them.
- Your other tabs (Sheet1, Sheet2) are never read or changed, and phone numbers never reach the page.
- The Admin PIN is now checked by Google on every save, so someone without the PIN can't change anything even with the admin link. The PIN itself is never sent to players' phones.
- If two admins save at the same moment, the second one sees "Another admin saved first" and redoes the change.

## Changing the code later

If I send a new `Index.html` or `Code.gs`: paste it over the old file, save, then **Deploy → Manage deployments → pencil icon → Version: New version → Deploy**. The URL stays the same.

## If something goes wrong

- **Forgot the PIN:** in Apps Script, choose **clearAdminPin** in the function dropdown and click **Run**, then set a new PIN in the Admin tab straight away.
- **Start completely over** with the original 12 pairs: run **resetFromSeed** (this overwrites the current tournament). The dashboard's own **Reset tournament** button in Admin is usually enough.
- **"Script function not found: doGet"**: the Code.gs paste was incomplete. Paste it again, save, and deploy a new version.
- **Page loads but saves fail:** make sure *Execute as* is **Me**, not "User accessing the web app".

## Limits worth knowing

- Google shows a thin banner on top ("This application was created by a Google Apps Script user"). It can't be removed on a free account.
- A Google account handles about 30 people loading or saving at the exact same instant. With phones checking every 8 seconds, that covers a room of roughly 100 viewers.
- A save takes 1 to 2 seconds, a little slower than the artifact version.
