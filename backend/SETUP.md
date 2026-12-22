# Switch on saving and uploads

Do this once. It takes a few minutes. Until then the page works, but ticks stay in the browser and there are no uploads.

1. Open the [progress sheet](https://docs.google.com/spreadsheets/d/1e1aH-qq_ESuJkd9uaeWCQbaR0iv05I4WpANnTMfriVQ/edit) as its owner, then **Extensions > Apps Script**.
2. Delete what is there, paste all of `backend/Code.gs`, and save.
3. Next to **Services**, press **+**, choose **Google Drive API**, and press **Add**. Uploads need it.
4. **Deploy > New deployment > Web app**. Execute as: **Me**. Who has access: **Anyone**. Deploy, approve the permissions, and copy the Web app URL.
5. Reload the sheet. A **Step pages** menu appears. Choose **Get Sahasra's private link** and paste the URL when asked.
6. Send the link it shows to Sahasra. She opens it once on each phone or computer.

"Anyone" lets the page reach the script. Every save still needs the key in the private link.

## Check a photo with a Claude session (no key, no setup)

Open the page once with `#live` at the end of its address. In a Claude Code session in this folder, send a photo of the board and say "check my board". Claude reads it and writes one line in **Settings > Board check**. Any page opened with `#live` turns the wrong steps red within about 15 seconds. The photo stays in that session. Anyone can read the line, but it only holds wire positions.

## Let the page check photos by itself (needs a paid key)

"Check my board" sends photos of the build to Claude, which reads where each wire is. The page compares that with the plan and turns the wrong steps red. Do the steps above first.

1. In the [Claude Console](https://platform.claude.com/), add a little credit under **Billing** and set a monthly spend limit. Then create an API key. A claude.ai plan is separate from this.
2. In Apps Script, open **Project Settings** (the gear), then **Script Properties > Add script property**. Name it `CLAUDE_KEY`, paste the key as the value, and save. Never put the key in the sheet, the page or this repo.

It only works from the private link, and stops after 25 checks a day (`LOOKS` in `Code.gs`). Photos go to Anthropic to be read, and the model it uses keeps requests for 30 days. Keep faces out of them. If Claude declines a photo, the request may be passed to another Claude model.

The check can be wrong, so compare its answer with the board.

## What goes where

| Tab | What it holds |
|---|---|
| Steps | One row for each step, with Done and the date. You can also tick here |
| Uploads | One row for each picture or video |
| Progress | When every step is done, the idea is ticked here and moves to Projects |

Photos and videos go to the Drive folder **Sahasra Engineering Uploads**. Only people who can edit the sheet can open it.

## Show a picture on the site

Tick **Show on site** in the Uploads tab. Nothing is public before that. Untick to hide it again; a video closes the next time anyone opens the page. Look at the picture first: is there a face, a name or an address in it? Photos lose their hidden location when they are uploaded. Videos keep theirs, so turn off location in the camera app before filming.

Captions and the two "What did you..." answers are in the sheet, and anyone can read the sheet.

## If the link gets out

**Step pages > Make a new link**. The old one stops working at once.

## Change the script later

Paste the new code, then **Deploy > Manage deployments > pencil > New version > Deploy**. That keeps the same URL.
