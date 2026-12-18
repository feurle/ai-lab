# x-bookmarks

Exports your own X bookmarks as JSON and Markdown via the official X API v2 (`GET /2/users/{id}/bookmarks`). It's a single-file Python script run via `uv` and uses only the standard library.

## Cost

The X API is pay-per-use with prepaid credits (see [pricing](https://docs.x.com/x-api/getting-started/pricing)). Your own bookmarks count as *Owned Reads*: **$0.001 per bookmark**. `--with-authors` also fetches author profiles, which may be billed as *User: Read* at about $0.01 per author. Set a spend cap in the Developer Console.

## Setup (one-time)

1. In [console.x.com](https://console.x.com), buy credits and set a spend cap.
2. Create an app. Under *User authentication settings*:
   - Permissions: *Read*
   - Type: *Native App* / public client (PKCE, no secret)
   - Callback URI: `http://127.0.0.1:8765/callback`
3. `cp .env.example .env` and set `X_CLIENT_ID` to the app's OAuth 2.0 Client ID.

## Usage

```bash
./x-bookmarks --limit 5          # cheap test run
./x-bookmarks                    # all bookmarks -> data/bookmarks-<timestamp>.json + .md
./x-bookmarks --with-authors     # also include author name/username (costs more)
./x-bookmarks --out data/mine    # writes data/mine.json and data/mine.md
./x-bookmarks --logout           # delete cached token
```

On the first run the script opens your browser for the X login and catches the redirect on `127.0.0.1:8765`. The access and refresh tokens are cached in `${XDG_CONFIG_HOME:-~/.config}/x-bookmarks/token.json` (0600), never in the repo. `.env` and `data/` are git-ignored.

The Markdown file has one section per bookmark (date, text as a quote, link to the post, metrics, resolved links). Shortened `t.co` links are replaced by their real targets.

The X API may return only your most recent bookmarks (reportedly about 800).
