# Switch on saving and uploads

Do this once. It takes a few minutes. Until then the page works, but ticks stay in the browser and there are no uploads.

1. Open the [progress sheet](https://docs.google.com/spreadsheets/d/1e1aH-qq_ESuJkd9uaeWCQbaR0iv05I4WpANnTMfriVQ/edit) as its owner, then **Extensions > Apps Script**.
2. Delete what is there, paste all of `backend/Code.gs`, and save.
3. Next to **Services**, press **+**, choose **Google Drive API**, and press **Add**. Uploads need it.
4. **Deploy > New deployment > Web app**. Execute as: **Me**. Who has access: **Anyone**. Deploy, approve the permissions, and copy the Web app URL.
5. Reload the sheet. A **Step pages** menu appears. Choose **Get Sahasra's private link** and paste the URL when asked.
6. Send the link it shows to Sahasra. She opens it once on each phone or computer.

"Anyone" lets the page reach the script. Every save still needs the key in the private link.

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
