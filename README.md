# XLSMART Mini Tournament: padel dashboard

Live, interactive dashboard for the Mini Men's Open XLSMART Padel tournament (Sat 12 Dec 2026, Social Padel House Setiabudi). It covers the team list, the random draw into pools A to D, the pool schedule across courts, live scores and standings, the knockout bracket (QF, SF, final, bronze) and a big-screen view for the venue.

## Two ways to run it

| Folder / file | Runs on | Data is stored in |
|---|---|---|
| `index.html` + `config.js` | Vercel (or any static host) | The Google Sheet, through the Apps Script web app's JSON API |
| `apps-script/` | Google Apps Script web app bound to the participants Google Sheet | The `Dashboard_State` tab, with readable copies in `Dashboard_Pairs`, `Dashboard_Matches` and `Dashboard_Standings` |
| `artifact-dashboard.html` | A Claude artifact page | JSON inside the page itself |

Setup steps for the Google version are in [apps-script/SETUP-GUIDE.md](apps-script/SETUP-GUIDE.md).

## Vercel site

The Vercel page has no storage of its own. It loads and saves through the Apps Script web app, so set that up first ([apps-script/SETUP-GUIDE.md](apps-script/SETUP-GUIDE.md)), then put its `/exec` URL in `config.js`:

```js
window.PADEL_API_URL = "https://script.google.com/macros/s/XXXX/exec";
```

Commit that change and Vercel redeploys. Links: `https://xlsmart-padel-dashboard.vercel.app/` (players), `...?admin=1` (admins), `...?view=tv` (big screen).

## Links (Apps Script version)

- Players: `<web app URL>`
- Admins: `<web app URL>?admin=1` (log in with the Admin PIN)
- Big screen: `<web app URL>?view=tv`

## Keeping the two versions in sync

`artifact-dashboard.html` is the main source. The other two pages are generated from it:

```
python3 tools/build_apps_script.py artifact-dashboard.html apps-script/Index.html
python3 tools/build_web.py apps-script/Index.html index.html
```

## Privacy

Only pair names and players' first names are stored. Phone numbers, payment proofs and other registration details stay in the Google Sheet and never reach the page. The Admin PIN is not stored in this repository; set it in the Admin tab after setup.
