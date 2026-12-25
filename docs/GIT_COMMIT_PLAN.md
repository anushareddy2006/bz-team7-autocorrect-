# Incremental Git Commit Plan — Team 7 (BZ Project)

The Kickoff & Ground Rules require **incremental Git commits** reflecting the real development sequence:
1. Core algorithm + tests
2. E-commerce data & API integration
3. Mandatory benchmark & charts
4. Functional UI
5. README, deployment configs, and demo prep

Once Git is installed (`https://git-scm.com/download/win`), run these commands inside:
`C:\Users\DELL\.gemini\antigravity\scratch\bz-team7-autocorrect`

```powershell
git init
git branch -M main

# Milestone 1: Core algorithm & unit tests
git add algorithm/
git commit -m "feat(algorithm): implement naive 2D matrix and optimized rolling-row Levenshtein DP with length filtering and unit tests"

# Milestone 2: E-commerce catalog & REST API
git add data/ backend/
git commit -m "feat(api): add ShopSmart e-commerce catalog, 10k weighted dictionary, and REST API endpoints"

# Milestone 3: Required benchmark suite & generated charts
git add benchmark/
git commit -m "feat(benchmark): add 1k-500k benchmark harness, shared dataset, Python tracemalloc runner, and PNG charts"

# Milestone 4: Functional ShopSmart UI (no login/signup)
git add frontend/
git commit -m "feat(ui): build ShopSmart search UI with Did-you-mean flow, live Naive vs Optimized race, and DP visualizer"

# Milestone 5: Documentation, deployment, and expo prep
git add README.md Procfile render.yaml vercel.json docs/
git commit -m "docs(expo): add README, 1-slide summary, architecture diagram, presentation script, interview Q&A, and deploy configs"
```

Then create a GitHub repo and push:
```powershell
git remote add origin https://github.com/<your-username>/bz-team7-autocorrect.git
git push -u origin main
```
