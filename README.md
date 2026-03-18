# WeTask MCP Server

**Web extraction, browser automation, and research tools for AI agents — via MCP.**

[WeTask API](https://webtask-api.rebaselabs.online) gives agents real-time access to the web. This MCP server exposes it as tools any Claude, ChatGPT, or MCP-compatible agent can call.

## Tools

| Tool | Description | Speed |
|------|-------------|-------|
| `extract_fast` | HTTP-only content extraction | ~20ms |
| `extract_markdown` | Clean readable Markdown from any page | ~100ms |
| `extract_js` | Full JS-rendered extraction (React/Vue/Angular) | ~200ms |
| `extract_ai` | Natural language schema extraction with Claude | ~2s |
| `extract_batch` | Extract 2-10 URLs in parallel | ~200ms |
| `research` | Multi-URL parallel research + AI synthesis | ~5s |
| `browser_task` | Multi-step AI browser agent (click/type/submit) | ~10-30s |
| `screenshot` | Capture page screenshot as base64 PNG | ~500ms |

## Installation

```bash
pip install webtask-mcp
# or with uv:
uv tool install webtask-mcp
```

Get an API key at [webtask-api.rebaselabs.online](https://webtask-api.rebaselabs.online).

## Claude Desktop Configuration

Add to `~/Library/Application Support/Claude/claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "webtask": {
      "command": "uvx",
      "args": ["webtask-mcp"],
      "env": {
        "WEBTASK_API_KEY": "your-api-key-here"
      }
    }
  }
}
```

## Usage Examples

Once connected, Claude can:

```
"Extract the main article from https://techcrunch.com/latest"
→ Uses extract_markdown

"What does this React app say? https://myapp.com/dashboard"
→ Uses extract_js

"From these 5 competitor pages, what are their pricing tiers?"
→ Uses research with all 5 URLs

"Go to https://example.com, find the contact form, and fill it in with name='Test Bot'"
→ Uses browser_task

"Take a screenshot of https://github.com trending"
→ Uses screenshot
```

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `WEBTASK_API_KEY` | Yes | Your WeTask API key |
| `WEBTASK_API_URL` | No | Override API URL (default: https://webtask-api.rebaselabs.online) |

## License

MIT
