# Scanner Board — website (GitHub Pages)

A login-free copy of the Scanner Board. GitHub rebuilds it every 30 minutes on weekdays (every 6 hours at weekends) from the scan emails in the scanner inbox. Your PC does not need to be on.

**Who can see it:** anyone with the link. The repository holds only this code; your scan results and password are never stored in it (the password lives in GitHub's encrypted "secrets", the results only in the published site).

## One-time setup (about 10 minutes)

1. **GitHub account** — sign up free at https://github.com/signup (skip if you have one).
2. **New repository** — top-right **+ → New repository**. Name: `scanner-board`. Choose **Public** (free GitHub Pages needs public). Don't add a README. **Create repository**.
3. **Upload the files** — on the new repo page click **uploading an existing file**. Unzip `scanner-board.zip` and drag **everything inside the folder** (`build_site.py`, `README.md`, and the `site` and `.github` folders) into the page. Click **Commit changes**.
   - If the `.github` folder doesn't upload (hidden folders sometimes don't), click **Add file → Create new file**, type the name `.github/workflows/build.yml`, paste the contents of that file, and commit.
4. **Gmail app password for the scanner inbox** — sign in to Google as **atharvadpython@gmail.com**, open https://myaccount.google.com/apppasswords, create one named `scanner-board`, copy the 16 letters. (Use a new one just for this, so you can revoke it any time without touching the scanners.)
5. **Add two secrets** — in the repo: **Settings → Secrets and variables → Actions → New repository secret**:
   - Name `GMAIL_USER`, value `atharvadpython@gmail.com`
   - Name `GMAIL_APP_PASSWORD`, value the 16-letter app password
6. **Turn on Pages** — **Settings → Pages → Build and deployment → Source: GitHub Actions**.
7. **First build** — **Actions** tab → **Build Scanner Board** → **Run workflow**. After about a minute the site is at
   `https://<your-github-username>.github.io/scanner-board/` (also shown under Settings → Pages).

## Day to day
- Nothing to do. Open the link on any device; it shows the newest results and re-checks every 5 minutes while open.
- "Updated … ago" at the top shows when GitHub last rebuilt the data.
- To refresh right away: Actions → Build Scanner Board → Run workflow.

## If something goes wrong
- **Actions run is red, "LOGIN failed"** — the app password is wrong or was revoked: create a new one (step 4) and update the `GMAIL_APP_PASSWORD` secret.
- **"No scanner reports found"** — check `GMAIL_USER` is exactly the scanner inbox address.
- **Site not updating** — GitHub pauses schedules in repos with no activity for 60 days; the workflow commits a tiny `.keepalive` file each Sunday to prevent that. If it ever pauses, open Actions and click **Enable workflow**.
- **Stop it** — Settings → Pages → Unpublish, or delete the repository; revoke the app password at https://myaccount.google.com/apppasswords.

## Files
- `site/index.html` — the board page (same design as the Claude Scanner Board; reads `data/` instead of Gmail).
- `build_site.py` — reads the scanner emails over IMAP (read-only) and writes `data/index.json` + one HTML file per report.
- `.github/workflows/build.yml` — the schedule and the publish steps.

Rule-based indicator summary. Not investment advice.
