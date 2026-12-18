# github-email-scraper

A small Python CLI that finds GitHub accounts with a public profile email and saves
those emails to a text file. By default, it searches for accounts with at least
100 followers and stops after collecting 1,000 unique public emails.

Only information that GitHub exposes as public is collected. Users can remove
their public profile email or disable profile discovery at any time.

## Requirements

- Python 3.10+
- A GitHub personal access token

Create a fine-grained or classic token with public repository read access.
Set it in the environment:

```bash
export GITHUB_TOKEN="your_token"
```

## Usage

```bash
python3 src/main.py --target 1000 --output emails.txt
```

Useful options:

```bash
python3 src/main.py \
  --target 1000 \
  --min-followers 100 \
  --query "followers:>=100" \
  --output emails.txt
```

Use `--allow-noreply` to include GitHub noreply addresses. Use `--delay` to control
the delay between API requests.

## Responsible use

Keep the output private, use it only for lawful communication, and provide a clear
way for recipients to opt out. This tool does not discover private emails or bypass
GitHub privacy settings.
