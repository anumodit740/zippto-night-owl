# Deployment and submission: the steps only you can do

Everything is built, committed locally and verified. A fresh `git clone` of this repo is tested by `python scripts/verify_fresh_clone.py`: no raw data, secrets or local paths in the repo; 56 tests pass and 26 are skipped (they need the raw data); all 15 dashboard pages render in AppTest; and the AI copilot evaluation gate passes. Result: `reports/fresh_clone_check.json`. Three things need your accounts: publishing the repo, deploying the dashboard, and the submission form.

## 1. Publish the GitHub repository (public, created after 21 Dec)

Log in once with `gh auth login` as `anumodit740`. Then, from the project folder:

```bash
cd zippto-night-owl
gh repo create zippto-night-owl --public --source . --remote origin --push
```

Before pushing, check that no restricted data is included. Raw CSVs, `.env` and the DuckDB file are git-ignored:

```bash
git ls-files | grep -E "data/raw/.*\.csv|\.env$|\.duckdb$"   # must print nothing
```

**Commit history:** the form asks for commits across the 5 days. Local commits so far are dated 23 Dec and 25 Dec, and none have been backdated. Make your later edits (adding the live links, any extensions) as real commits on 26–27 Dec.

The local commit identity is set for this repo only (`git config user.name/user.email`). Your global git config uses a different email; check `git config user.email` inside the repo before pushing.

## 2. Deploy the dashboard on Streamlit Community Cloud (opens without login)

1. Go to https://share.streamlit.io and sign in with GitHub.
2. Create app → choose the `zippto-night-owl` repo, branch `main`, **main file path `dashboard/app.py`**.
3. Advanced settings → Python 3.11 (the version every result was produced with; also in `.python-version`).
4. Optional: in Secrets, add `ANTHROPIC_API_KEY = "sk-ant-..."` to enable LLM mode. Without it, the assistant runs in OFFLINE mode, which is fully functional for the built-in questions.
5. Deploy. The app reads `dashboard/data/` (16 MB, committed) and `requirements.txt` (exact pins).
6. Check that the app is **public**: Settings → Sharing → "This app is public and searchable", or at least unlisted with no login required. Open the URL in a private browser window to confirm.
7. Put the URL in the README table ("Live dashboard").

If the cloud build fails on a dependency, the likely cause is a wheel for an exact pin (for example `duckdb==1.1.3` or `pandas==3.1.2`) not being available for the cloud's Python. Check that Python 3.11 is selected first. The dashboard itself does not import statsmodels, so it can be removed from a cloud-only requirements file if needed. After deploying, open every page once (or compare with `docs/screenshots/`) before submitting the link.

## 3. Public report link (must contain the CFO memo)

Pick one:
- **GitHub (simplest):** after pushing, the PDF is at `https://github.com/anumodit740/zippto-night-owl/blob/main/reports/Zippto_Night_Owl_Final_Report.pdf`. Its page 2 is the CFO memo. A public repo makes the link public.
- **Google Drive:** upload `reports/Zippto_Night_Owl_Final_Report.pdf` → Share → "Anyone with the link: Viewer".

## 4. "What you built" text for the form (≤ 600 characters)

See [SUBMISSION.md](SUBMISSION.md); the text there is under the 600-character limit.

## 5. Final check before the deadline (Sun 27 Dec, 11:59 PM IST)

- [ ] Repo is public and opens logged-out
- [ ] Dashboard URL opens logged-out, in a private window
- [ ] Report link opens logged-out
- [ ] README links updated, and that change committed on a later day
- [ ] Form submitted
