# Welcome to Pie Wiki

This is your wiki's front page. Every page is a folder with an `index.md` file in it, so your content is plain Markdown on disk: easy to read, back up and keep in git.

## Getting started

1. **Log in** with the link at the top right. If there's no account yet, see *Users* below.
2. **Edit this page** with *Edit*, and make it your own.
3. **Add a page** with *New subpage*. A page made here appears at `/<Title>`; a page made under it appears at `/<Title>/<Subtitle>`, and so on, as deep as you like.

Subpages are listed at the bottom of the page they belong to.

## Users

Create the first account when you start the wiki, by setting `PIE_ADMIN_USER` and `PIE_ADMIN_PASSWORD`, or from the command line:

```sh
pie-wiki user add admin -g admin
```

Members of the `admin` group can do anything. By default anyone can read, and anyone logged in can create and edit pages.

## Permissions

To restrict part of the wiki, put a `perms.yaml` file in a page's folder. It applies to that page and everything below it. For example, to make an `HR` section private to the `hr` group:

```yaml
read: ["@hr"]
edit: ["@hr"]
create: ["@hr"]
```

The site-wide defaults are in `config.yaml` in the data directory.

## Writing pages

Pages use Markdown, with tables and fenced code blocks. Link to other pages with ordinary links, such as `[Onboarding](/Engineering/Onboarding)`. Images and other files you put in a page's folder are served alongside it, so `![Diagram](diagram.png)` shows `diagram.png` from the same folder.
