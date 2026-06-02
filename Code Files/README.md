# ∅ Dead Neurons — Content Pipeline

Drop a URL. Get a LinkedIn post draft. Approve it. It posts.

---

## Setup

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Set environment variables
```bash
export ANTHROPIC_API_KEY="sk-ant-..."          # Required — powers the AI generation
export LINKEDIN_ACCESS_TOKEN="AQ..."           # Required for publishing (get from LinkedIn Developer App)
export LINKEDIN_ORG_ID="12345678"              # Required — your Dead Neurons page org ID
```

To find your `LINKEDIN_ORG_ID`: go to your Dead Neurons page on LinkedIn → look at the URL → it ends in `/12345678/` — that number is your org ID.

### 3. (Optional) Install Playwright for LinkedIn scraping
```bash
playwright install chromium
```

---

## Usage

### Basic — paste a URL, get a draft, approve or edit
```bash
python pipeline.py https://youtu.be/abc123
python pipeline.py https://arxiv.org/abs/2401.12345
python pipeline.py https://techcrunch.com/2025/...
```

### Dry run — generate and review without publishing
```bash
python pipeline.py https://youtu.be/abc123 --dry-run
```

### Interactive mode — no URL argument needed
```bash
python pipeline.py
# then paste URL when prompted
```

---

## What it does

```
URL input
   ↓
Extract content (yt-dlp / newspaper3k / scraper)
   ↓
Claude analyzes: topic · angle · format selection
   ↓
Generate: post copy + hashtags + visual brief + first comment
   ↓
You review in terminal: approve / edit / reject
   ↓
LinkedIn API posts to Dead Neurons page
First comment with source link auto-added
```

---

## Output files

Every generated draft is saved as JSON in `./output/` regardless of whether you publish.
Useful for building a content backlog or reviewing what was generated.

---

## Source types supported

| Source | Extraction method |
|--------|------------------|
| YouTube / Shorts | yt-dlp + auto-subtitles |
| Instagram Reels | yt-dlp |
| Articles / blogs | newspaper3k + fallback |
| Twitter / X | Nitter fallback (no auth needed) |
| LinkedIn posts | Playwright (needs `playwright install`) |
| arXiv papers | newspaper3k (works well on abstract pages) |

---

## LinkedIn API setup (one-time)

1. Go to [linkedin.com/developers](https://linkedin.com/developers)
2. Create an app linked to your Dead Neurons page
3. Request scopes: `w_member_social`, `r_organization_social`, `rw_organization_admin`
4. After approval, generate an access token (valid for 60 days — set up refresh logic for production)
5. Set `LINKEDIN_ACCESS_TOKEN` and `LINKEDIN_ORG_ID` in your environment

---

## Roadmap

- [ ] Scheduler: auto-post at optimal times (cron / APScheduler)
- [ ] Web UI: browser-based draft review instead of terminal
- [ ] Image upload: attach generated visuals directly to LinkedIn post
- [ ] Post history tracker: avoid duplicate topics
- [ ] Webhook: Slack/email notification when draft is ready for review
