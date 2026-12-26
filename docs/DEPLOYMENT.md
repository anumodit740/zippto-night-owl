# Deployment and submission: the steps only you can do

The pipeline outputs and dashboard bundle are committed locally. Re-run the checks below before publishing; previous results in `reports/fresh_clone_check.json` are a historical snapshot, not proof that the current checkout or cloud deployment works. Publishing the repo, deploying the dashboard and submitting the form need your accounts.

## 0. Clear publication checks first

- Scan both the current files and Git history for secrets and personal data. Ignoring a file now does not remove an earlier committed copy.
- Confirm the competition's permission to share data. The supplied brief requires public analysis, but the dataset README does not state redistribution permission. Raw CSVs are excluded from Git; `dashboard/data/orders.parquet`, customer-level bundles and `powerbi/data/` still contain derived row-level records and identifiers. They must be covered by the sharing permission too.
- Review the author email in commit metadata. It becomes public with the history. Do not backdate commits or rewrite history.
- Keep `docs/JUDGE_QA.md`, `docs/RUBRIC_MAPPING.md` and `FINAL_READINESS_REPORT.md`, as requested. Their existing links should remain valid.
- Obtain approval before running the public-repository/push command below. Keep the independent `../JUDGE_REPORT.md` outside this repository.

## 1. Publish the GitHub repository (public, created after 21 Dec)

Run these commands yourself for the account login; no credentials belong in the repository:

```powershell
gh auth login --hostname github.com --web
gh api user --jq .login
```

Check that the reported account is `anumodit740`. From `zippto-night-owl/`, inspect the exact commit and tracked sensitive filenames:

```powershell
git status --short --branch
git log -1 --format=fuller
git ls-files | rg '(^data/raw/.*\.(csv|json)$|(^|/)\.env$|secrets\.toml$|\.(key|pem|duckdb)$)'
```

The last command should print nothing (ripgrep exits 1 when there are no matches). It does not inspect history or the contents of derived bundles, so it does not replace the publication checks above.

Only after those checks and approval, create the public repository and push the existing history:

```powershell
gh repo create anumodit740/zippto-night-owl --public --source . --remote origin --push
gh repo view anumodit740/zippto-night-owl --json nameWithOwner,visibility,url,createdAt
```

If the repository already exists, stop and inspect it before choosing how to connect it; do not overwrite its contents. Make each later change as an honest commit at the actual time. The submission form asks for commits across the competition days; an existing gap cannot be repaired by backdating.

## 2. Deploy the dashboard on Streamlit Community Cloud (opens without login)

1. Go to https://share.streamlit.io and sign in with GitHub.
2. Create app → choose the `zippto-night-owl` repo, branch `main`, **main file path `dashboard/app.py`**.
3. Advanced settings → **Python 3.11**, matching `.python-version`. Select it explicitly before deploying.
4. Leave Secrets empty for the offline demo. Optional LLM mode uses `ANTHROPIC_API_KEY` in Streamlit Secrets, not a committed file; it requires separate live API validation. Offline mode uses a fixed query library and may refuse unsupported questions.
5. Deploy. The app reads `dashboard/data/` (16 MB, committed) and `requirements.txt` (exact pins).
6. Check that the app is **public**: Settings → Sharing → "This app is public and searchable", or at least unlisted with no login required. Open the URL in a private browser window to confirm.
7. Put the URL in the README table ("Live dashboard").

If deployment fails, capture the actual build/runtime error and verify Python 3.11 before changing dependencies. In a private window, open every page, change filters on applicable pages, try the copilot and download both PDFs. Revisit pages during the same session and check the cloud logs for memory errors or restarts; local AppTest results do not establish hosting memory safety. Record failures instead of treating an initial successful load as completion.

## 3. Public report link (must contain the CFO memo)

Pick one:
- **GitHub (simplest):** after pushing, the PDF is at `https://github.com/anumodit740/zippto-night-owl/blob/main/reports/Zippto_Night_Owl_Final_Report.pdf`. Open the final file and verify that its CFO memo occupies one page before submission. A public repo makes the link public.
- **Google Drive:** upload `reports/Zippto_Night_Owl_Final_Report.pdf` → Share → "Anyone with the link: Viewer".

## 4. "What you built" text for the form (≤ 600 characters)

See [SUBMISSION.md](SUBMISSION.md); the text there is under the 600-character limit.

## 5. Final check before the deadline (Sun 27 Dec, 11:59 PM IST)

- [ ] Repo is public and opens logged-out
- [ ] Dashboard URL opens logged-out, in a private window
- [ ] Report link opens logged-out
- [ ] Every dashboard page loads, applicable filters respond and repeated navigation does not crash
- [ ] Final report contains the one-page CFO memo at 11 pt or larger
- [ ] README links updated, and that change committed on a later day
- [ ] Submission text is at most 600 characters and agrees with the final recommendation
- [ ] Final approval received before push/publication or form submission; links lock on submission

Stop feature changes at 18:00 IST on 27 Dec 2026; after that, fix breakages only. Submission closes at 23:59 IST that day.

Command and hosting references: [GitHub CLI repository creation](https://cli.github.com/manual/gh_repo_create), [Streamlit deployment and Python selection](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy), [Streamlit public sharing](https://docs.streamlit.io/deploy/streamlit-community-cloud/share-your-app).
