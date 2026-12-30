# Refreshing the page after a gameweek

Everything needed is in this repo. A run needs: a clone with push access, a web browser that can open fantasy.premierleague.com, Python 3, Node, and curl to raw.githubusercontent.com. Run all commands from the repo root.

Squads come from the FPL API in a browser. Shell requests to fantasy.premierleague.com may be refused; if so, don't try to get round that, use the browser. Each API page shows its JSON as one block of text. Save it exactly as shown.

1. **Is a gameweek ready?** Open `https://fantasy.premierleague.com/api/event-status/` in the browser and save its text to `incoming/event-status.json`. Then run `python3 -I tool/status.py incoming/event-status.json`.
   - `WAIT ...`: stop. Nothing to do today.
   - `READY G` (or `READY G H` if more than one is due): carry on, one gameweek at a time, oldest first.
2. **Squads.** For each of the 17 entry ids in `raw/league.json` (the first number on each line), open `https://fantasy.premierleague.com/api/entry/{id}/event/{G}/picks/` and save its text to `incoming/{id}_picks_{G}.json`. Several helpers can share this; tell them to save the text verbatim and do nothing else on the site.
3. `bash tool/refresh.sh G`. It checks every saved file belongs to the right manager, adds the gameweek, downloads player points, rebuilds every manager's real score from scratch (must match FPL exactly), builds the page and copies it to `index.html`. It ends with `OK index.html now scored through GWG`.
   - `BAD ...` lines: a file is the wrong manager's page or damaged. Open that manager's picks page again, save it, rerun.
   - `STOP player points ... not published yet` or `STOP scores don't match FPL yet`: the player-points data lags FPL by up to a day. Push nothing; try again tomorrow.
   - For a second ready gameweek, repeat steps 2 and 3 with the next G.
4. **Publish.** Set the name and email from [AGENTS.md](AGENTS.md) first. Then `git add -A && git commit -m "Tinkerer Index through GWG" && git push origin main` (`incoming/` is ignored). The message is that one line, with no credit lines. GitHub Pages rebuilds in a minute or two.
5. **Check.** Open https://marcoaurelio.github.io/fpl-tinkerer/ in the browser (add `?v=G` to skip the cache). The top line must say "scored through GWG".

Nothing is pushed unless every check passes, and each run starts from a fresh clone, so a stopped run leaves the live page as it was.

If the league changes (a manager joins or leaves), `raw/league.json` and the picks for every past gameweek need updating by hand; `tool/analyze.py` expects every manager to have every gameweek.

## Files
- `index.html`: the published page (built; don't edit by hand).
- `raw/league.json`: the 17 managers. `raw/{id}.jsonl`: line 1 is the season history, then one line of picks per gameweek.
- `elo/gw{G}.csv`: each player's points and minutes per gameweek, from the FPL-Elo-Insights dataset.
- `tool/status.py`, `tool/ingest.py`, `tool/refresh.sh`: the steps above.
- `tool/engine.py`: FPL scoring (auto-subs, best legal XI, chips). `tool/analyze.py G`: scores every frozen team through G and checks every real weekly score. `tool/template.html` + `tool/build.py`: the page. `tool/smoke.js`: render check without a browser.
