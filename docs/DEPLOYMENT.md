# Deployment and submission: the steps only you can do

The project includes a committed dashboard data bundle and a root `app.py` entrypoint. The dashboard runs without the raw competition files. Re-run the local and fresh-clone checks when changing the app; the cloud deployment must also be checked in a private browser window.

## 1. Publish the GitHub repository (public, created after 21 Dec)

The public repository is [anumodit740/zippto-night-owl](https://github.com/anumodit740/zippto-night-owl). Log in with `gh auth login` as `anumodit740` if needed. After the publication checks below, push the existing project history from the project folder:

```bash
cd zippto-night-owl
git push origin main
```

Before pushing, scan files and history for secrets and personal data, and confirm data-sharing permission. Raw CSVs, `.env` and the DuckDB file are git-ignored; the dashboard and Power BI bundles still contain derived row-level records. Check tracked sensitive filenames too:

```bash
git ls-files | grep -E "data/raw/.*\.csv|\.env$|\.duckdb$"   # must print nothing
```

**Commit history:** the form asks for commits across the competition days. Preserve existing history and make later edits as real commits at the actual time; do not backdate commits.

The local commit identity is set for this repo only (`git config user.name/user.email`). Your global git config uses a different email; check `git config user.email` inside the repo before pushing.

## 2. Deploy the dashboard on Streamlit Community Cloud (opens without login)

1. Go to https://share.streamlit.io and sign in with GitHub.
2. Create app → choose `anumodit740/zippto-night-owl`, branch `main`, **main file path `app.py`**. This launcher runs the existing `dashboard/app.py`.
3. Advanced settings → explicitly select **Python 3.11**, matching `.python-version`.
4. Leave Secrets empty for offline mode. Optional LLM mode uses `ANTHROPIC_API_KEY` in Streamlit Secrets, and needs separate live validation. The offline assistant uses a fixed query library.
5. Deploy. The app reads `dashboard/data/` (16 MB, committed) and `requirements.txt` (exact pins).
6. Check that the app is **public**: Settings → Sharing → "This app is public and searchable", or at least unlisted with no login required. Open the URL in a private browser window to confirm.
7. Put the URL in the README table ("Live dashboard").

If the cloud build fails on a dependency, the likely cause is a wheel for an exact pin (for example `duckdb==1.1.3` or `pandas==3.1.2`) not being available for the cloud's Python. Check that Python 3.11 is selected first. The dashboard itself does not import statsmodels, so it can be removed from a cloud-only requirements file if needed. After deploying, open every page once (or compare with `docs/screenshots/`) before submitting the link.

## 3. Public report link (must contain the CFO memo)

Pick one:
- **GitHub (simplest):** after pushing, the PDF is at `https://github.com/anumodit740/zippto-night-owl/blob/main/reports/Zippto_Night_Owl_Final_Report.pdf`. Open the final file and check its memo length before submission. A public repo makes the link public.
- **Google Drive:** upload `reports/Zippto_Night_Owl_Final_Report.pdf` → Share → "Anyone with the link: Viewer".

## 4. "What you built" text for the form (≤ 600 characters)

See [SUBMISSION.md](SUBMISSION.md); the text there is under the 600-character limit.

## 5. Final check before the deadline (Sun 27 Dec, 11:59 PM IST)

- [ ] Repo is public and opens logged-out
- [ ] Dashboard URL opens logged-out, in a private window
- [ ] Report link opens logged-out
- [ ] README links updated, and that change committed on a later day
- [ ] Form submitted
