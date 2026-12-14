# Welcome to Pie Wiki

This is your wiki's home page. Every page is a plain Markdown file stored under `src/pages/`, so your content is easy to read, back up and keep in git.

## Getting started

1. **Log in** using the link at the top right. Unless you changed it, the login is `admin` / `admin`; set `PIE_ADMIN_USER` and `PIE_ADMIN_PASSWORD` to change it.
2. **Edit this page** with the *Edit* link above, and make it your own.
3. **Add a page** with *New page*. It is saved as `src/pages/main/<PageName>.md` and served at `/main/<PageName>`.

## How pages are organised

Pages live in **spaces**. A space is a folder under `src/pages/`, and the URL of a page is `/<space>/<page>`. This page is `main/Home`, which is where the site's front page points.

To start a new space, open `/<space>/new` (for example `/docs/new`) and create its first page.

## Linking pages

Link to another page with ordinary Markdown:

```markdown
[Another page](/main/AnotherPage)
```

Tables, fenced code blocks, footnotes and the rest of [Python-Markdown's "extra" syntax](https://python-markdown.github.io/extensions/extra/) are supported.
