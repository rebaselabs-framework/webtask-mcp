"""
WeTask MCP Server v1.2.0

Exposes WeTask API as MCP tools for AI agents.
Agents can extract web content, run research, execute browser tasks, and take screenshots.

Usage:
    pip install webtask-mcp
    # Then configure in Claude Desktop or any MCP-compatible host:
    # {
    #   "mcpServers": {
    #     "webtask": {
    #       "command": "uvx",
    #       "args": ["webtask-mcp"],
    #       "env": {"WEBTASK_API_KEY": "your-key-here"}
    #     }
    #   }
    # }
"""

from __future__ import annotations

import os
from typing import Any, Optional

import httpx
from mcp.server.fastmcp import FastMCP

# ── Config ──────────────────────────────────────────────────────────────────
API_BASE = os.environ.get("WEBTASK_API_URL", "https://webtask-api.rebaselabs.online")
API_KEY = os.environ.get("WEBTASK_API_KEY", "")
DEFAULT_TIMEOUT = 120.0

mcp = FastMCP(
    "webtask",
    instructions=(
        "WeTask gives you real-time access to the web. Use it to extract content from URLs, "
        "perform multi-step browser tasks, take screenshots, and do structured research across "
        "multiple pages. All tools require a WEBTASK_API_KEY environment variable."
    ),
)

# ── Helpers ──────────────────────────────────────────────────────────────────

def _headers() -> dict[str, str]:
    if not API_KEY:
        raise ValueError(
            "WEBTASK_API_KEY environment variable is not set. "
            "Get a key at https://webtask-api.rebaselabs.online"
        )
    return {"X-API-Key": API_KEY, "Content-Type": "application/json"}


async def _post(path: str, body: dict) -> dict:
    async with httpx.AsyncClient(timeout=DEFAULT_TIMEOUT) as client:
        resp = await client.post(f"{API_BASE}{path}", json=body, headers=_headers())
        resp.raise_for_status()
        return resp.json()


async def _get(path: str, params: dict | None = None) -> dict:
    async with httpx.AsyncClient(timeout=DEFAULT_TIMEOUT) as client:
        resp = await client.get(f"{API_BASE}{path}", params=params or {}, headers=_headers())
        resp.raise_for_status()
        return resp.json()


def _fmt(result: dict) -> str:
    """Format API response as readable text."""
    lines = []
    if "content" in result:
        lines.append(result["content"])
    if "markdown" in result:
        lines.append(result["markdown"])
    if "text" in result:
        lines.append(result["text"])
    if "result" in result:
        val = result["result"]
        if isinstance(val, str):
            lines.append(val)
        elif isinstance(val, dict):
            import json
            lines.append(json.dumps(val, indent=2))
    if "answer" in result:
        lines.append(result["answer"])
    if "summary" in result:
        lines.append(f"Summary: {result['summary']}")
    meta = []
    if "url" in result:
        meta.append(f"URL: {result['url']}")
    if "latency_ms" in result:
        meta.append(f"Latency: {result['latency_ms']}ms")
    if "status_code" in result:
        meta.append(f"Status: {result['status_code']}")
    if meta:
        lines.append("\n" + " | ".join(meta))
    return "\n".join(lines) if lines else str(result)


# ── Tools ─────────────────────────────────────────────────────────────────────

@mcp.tool()
async def extract_fast(url: str) -> str:
    """
    Extract text content from a URL using HTTP only (no browser).
    Fastest option (~20ms). Use for static pages, APIs, sitemaps.
    No JavaScript rendering — use extract_js for React/Vue/Angular pages.

    Args:
        url: The URL to extract content from (must include http:// or https://)
    """
    result = await _post("/api/extract/fast", {"url": url})
    return _fmt(result)


@mcp.tool()
async def extract_markdown(url: str) -> str:
    """
    Extract clean, readable Markdown from a URL.
    Uses trafilatura to strip ads/nav/footers and return article content (~100ms).
    Best for blogs, news articles, documentation, and any text-heavy page.

    Args:
        url: The URL to extract content from (must include http:// or https://)
    """
    result = await _post("/api/extract/markdown", {"url": url})
    return _fmt(result)


@mcp.tool()
async def extract_js(url: str, wait_for: Optional[str] = None) -> str:
    """
    Extract content from JavaScript-rendered pages using a headless browser.
    Handles React, Vue, Angular, Next.js, and any SPA (~200ms).
    Use when extract_fast or extract_markdown returns empty or incomplete content.

    Args:
        url: The URL to extract content from (must include http:// or https://)
        wait_for: Optional CSS selector to wait for before extracting (e.g. ".main-content")
    """
    body: dict[str, Any] = {"url": url}
    if wait_for:
        body["wait_for"] = wait_for
    result = await _post("/api/extract/js", body)
    return _fmt(result)


@mcp.tool()
async def extract_ai(url: str, prompt: str) -> str:
    """
    Extract structured data from a URL using natural language instructions.
    Claude reads the page and extracts exactly what you describe.

    Examples:
    - "extract the product name, price, and availability as JSON"
    - "get all email addresses and phone numbers"
    - "find the main article title, author, date, and key points"
    - "list all links and their anchor text"

    Args:
        url: The URL to extract from (must include http:// or https://)
        prompt: Natural language description of what to extract
    """
    result = await _post("/api/extract/ai", {"url": url, "prompt": prompt})
    return _fmt(result)


@mcp.tool()
async def research(
    urls: list[str],
    question: str,
    mode: str = "markdown",
) -> str:
    """
    Research a question by reading multiple URLs in parallel and synthesizing an answer.
    AI reads all pages simultaneously and generates a comprehensive, cited response.

    Best for: competitive research, fact-checking across sources, summarizing multiple docs.

    Args:
        urls: List of URLs to research (2-10 URLs recommended)
        question: The question to answer based on the pages
        mode: Extraction mode — "fast" (no JS), "markdown" (clean text), or "js" (full browser)
    """
    result = await _post("/api/research", {"urls": urls, "question": question, "mode": mode})
    return _fmt(result)


@mcp.tool()
async def browser_task(
    url: str,
    task: str,
    max_steps: int = 10,
) -> str:
    """
    Execute a multi-step browser task using an AI agent with full browser control.
    The agent can click, type, scroll, submit forms, and navigate across pages.

    Examples:
    - "search for 'AI news' and return the top 5 results"
    - "fill in the contact form with name='Test' email='test@test.com' message='Hello'"
    - "go to the pricing page and extract all plan names and prices"
    - "find the login form and attempt to log in with the test credentials"

    Args:
        url: Starting URL for the task (must include http:// or https://)
        task: Natural language description of what to do
        max_steps: Maximum browser steps (1-20, default 10)
    """
    result = await _post("/api/task", {
        "url": url,
        "task": task,
        "max_steps": max_steps,
    })
    return _fmt(result)


@mcp.tool()
async def screenshot(
    url: str,
    full_page: bool = False,
    width: int = 1280,
    height: int = 800,
) -> str:
    """
    Take a screenshot of a webpage and return it as a base64-encoded PNG.
    Useful for visually verifying page state, capturing charts, or inspecting layouts.

    Args:
        url: The URL to screenshot (must include http:// or https://)
        full_page: If True, capture the full scrollable page (default: viewport only)
        width: Viewport width in pixels (default: 1280)
        height: Viewport height in pixels (default: 800)
    """
    result = await _post("/api/screenshot", {
        "url": url,
        "full_page": full_page,
        "viewport": {"width": width, "height": height},
    })
    if "image" in result:
        return f"data:image/png;base64,{result['image']}"
    if "screenshot" in result:
        return f"data:image/png;base64,{result['screenshot']}"
    return str(result)


@mcp.tool()
async def extract_batch(
    urls: list[str],
    mode: str = "markdown",
) -> str:
    """
    Extract content from multiple URLs in parallel (up to 10 at once).
    Much faster than extracting one by one. Returns results for each URL.

    Args:
        urls: List of URLs to extract (2-10 URLs)
        mode: Extraction mode — "fast", "markdown", or "js"
    """
    import json
    result = await _post("/api/extract/batch", {"urls": urls, "mode": mode})
    if "results" in result:
        parts = []
        for r in result["results"]:
            url = r.get("url", "?")
            content = r.get("content") or r.get("markdown") or r.get("text") or r.get("error") or str(r)
            parts.append(f"### {url}\n{content}")
        return "\n\n---\n\n".join(parts)
    return json.dumps(result, indent=2)


@mcp.tool()
async def extract_authenticated(
    url: str,
    cookie_string: Optional[str] = None,
    cookies: Optional[dict] = None,
    extra_headers: Optional[dict] = None,
    mode: str = "markdown",
    use_js: bool = False,
) -> str:
    """
    Extract content from pages that require authentication (login sessions, paywalls, dashboards).

    Pass session cookies from your browser to scrape pages you're logged into.
    Supports HTTP extraction (fast) or JS rendering (for React/SPA authenticated pages).

    How to get cookies from your browser:
    1. Open DevTools (F12) → Network tab
    2. Load the page you want to scrape
    3. Click any request → Headers → Find "cookie:" in Request Headers
    4. Copy that entire cookie string and pass as cookie_string

    Examples:
    - Scrape your LinkedIn profile feed (logged in)
    - Extract data from a company dashboard
    - Read paywalled content you have access to
    - Scrape any page that shows different content when logged in

    Args:
        url: URL to extract (must be a page you have access to with these cookies)
        cookie_string: Raw cookie string from browser DevTools (e.g. "session=abc; auth=xyz")
        cookies: Dict of cookie name→value (alternative to cookie_string)
        extra_headers: Custom headers to inject (e.g. {"Authorization": "Bearer token"})
        mode: "fast" (HTTP, ~20ms), "markdown" (clean text), or "js" (JS rendering, for SPAs)
        use_js: If True, use JS rendering (equivalent to mode="js")
    """
    body: dict[str, Any] = {"url": url}
    if cookie_string:
        body["cookie_string"] = cookie_string
    if cookies:
        body["cookies"] = cookies
    if extra_headers:
        body["extra_headers"] = extra_headers

    endpoint = "/api/extract/js" if (use_js or mode == "js") else (
        "/api/extract/markdown" if mode == "markdown" else "/api/extract/fast"
    )
    body["auto_escalate"] = True  # Auto-retry with JS if HTTP returns empty

    result = await _post(endpoint, body)
    return _fmt(result)


@mcp.tool()
async def screenshot_authenticated(
    url: str,
    cookie_string: Optional[str] = None,
    cookies: Optional[dict] = None,
    extra_headers: Optional[dict] = None,
    full_page: bool = False,
    width: int = 1280,
    height: int = 800,
) -> str:
    """
    Take a screenshot of a page that requires authentication.
    Pass your browser session cookies to capture your logged-in view.

    Args:
        url: URL to screenshot
        cookie_string: Raw cookie string from DevTools (copy from Request Headers)
        cookies: Dict of cookie name→value pairs
        extra_headers: Custom headers (e.g. {"Authorization": "Bearer token"})
        full_page: Capture full scrollable page (default: viewport only)
        width: Viewport width in pixels (default: 1280)
        height: Viewport height in pixels (default: 800)
    """
    body: dict[str, Any] = {
        "url": url,
        "full_page": full_page,
        "width": width,
        "height": height,
    }
    if cookie_string:
        body["cookie_string"] = cookie_string
    if cookies:
        body["cookies"] = cookies
    if extra_headers:
        body["extra_headers"] = extra_headers

    result = await _post("/api/screenshot", body)
    if "image_base64" in result:
        return f"data:image/png;base64,{result['image_base64']}"
    return _fmt(result)


@mcp.tool()
async def batch_authenticated(
    items: list[dict],
    mode: str = "markdown",
    use_js: bool = False,
) -> str:
    """
    Extract content from multiple authenticated pages in parallel — each with its own cookies.

    Unlike extract_batch (shared cookies), this lets each URL have a different login session.
    Perfect for scraping dashboards from multiple accounts, or pages across different sites.

    Usage:
    - Each item must have a "url" key
    - Optionally include "cookie_string", "cookies" (dict), or "extra_headers" per item
    - Items without auth will be fetched without authentication

    Args:
        items: List of items, each with url + optional auth.
               Example: [{"url": "https://app.example.com/dash", "cookie_string": "session=abc"},
                         {"url": "https://other.com/profile", "cookies": {"token": "xyz"}},
                         {"url": "https://public.com/page"}]
        mode: "fast", "markdown", or "js" (JS rendering for SPAs, ~500ms per URL)
        use_js: If True, use JS rendering for all items (equivalent to mode="js")
    """
    import json

    final_mode = "js" if use_js else mode
    result = await _post("/api/extract/batch", {"items": items, "mode": final_mode})

    if "results" in result:
        parts = []
        for r in result["results"]:
            url = r.get("url", "?")
            if r.get("status") == "error":
                parts.append(f"### {url}\n❌ Error: {r.get('error', 'unknown')}")
            else:
                content = r.get("text") or r.get("content") or r.get("markdown") or str(r)
                render = r.get("render_method", "")
                parts.append(f"### {url} [{render}]\n{content}")
        summary = f"Extracted {result.get('ok', 0)}/{result.get('total', 0)} URLs successfully ({result.get('total_elapsed_ms', 0)}ms total)\n\n"
        return summary + "\n\n---\n\n".join(parts)
    return json.dumps(result, indent=2)


@mcp.tool()
async def batch_ai_extract(
    items: list[dict],
) -> str:
    """
    Extract structured data from multiple URLs in parallel — each with its own schema and auth.

    Perfect for pipelines that pull different data from different pages simultaneously.
    Each item specifies what to extract in plain English. Claude extracts it as typed JSON.

    Requires ANTHROPIC_API_KEY to be configured on the WeTask server.

    Args:
        items: List of items, each with:
               - url (required): URL to extract from
               - extract (required): what to extract in natural language
               - id (optional): identifier echoed back for correlation
               - cookies/cookie_string/extra_headers (optional): per-item auth
               Example: [
                 {"url": "https://news.ycombinator.com", "extract": "top 5 story titles and scores", "id": "hn"},
                 {"url": "https://shop.example.com/p/1", "extract": "product name, price (number), in_stock (boolean)"}
               ]
    """
    import json

    result = await _post("/api/extract/batch/ai", {"items": items})

    if "results" in result:
        parts = []
        for r in result["results"]:
            url = r.get("url", "?")
            item_id = r.get("id")
            label = f"{item_id}: {url}" if item_id else url
            if r.get("status") == "error":
                parts.append(f"### {label}\n❌ Error: {r.get('error', 'unknown')}")
            else:
                data = r.get("data", {})
                parts.append(f"### {label}\n```json\n{json.dumps(data, indent=2)}\n```")
        summary = f"Extracted {result.get('ok', 0)}/{result.get('total', 0)} items ({result.get('total_elapsed_ms', 0)}ms)\n\n"
        return summary + "\n\n---\n\n".join(parts)
    return json.dumps(result, indent=2)


# ── Entry point ──────────────────────────────────────────────────────────────

def main():
    """Run the WeTask MCP server via stdio transport."""
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
