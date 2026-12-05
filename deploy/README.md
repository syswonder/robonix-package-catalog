# China mirror

`packages.robonix.ai` remains on GitHub Pages. `packages.robonix.cn` serves the
same Pages artifact on the Nginx host `59.110.140.91`.

After a successful `Package Catalog` main-branch build, `sync-cn.yml` downloads
the latest successful main build's `github-pages` artifact and uploads it over
SSH. It can also be run manually. No rebuild is performed on the China host.
Before publication, the receiver localizes HTML links and examples for the
existing mainland homepage, Hub and package catalog, and adds the same ICP
and public-security filing links as `robonix.cn`. Documentation and CI-report links also use their `.cn` hosts. Catalog JSON is unchanged.

Repository Actions secrets:

- `CATALOG_CN_DEPLOY_KEY`: dedicated Ed25519 private key for `catalog-deploy`.
- `CATALOG_CN_KNOWN_HOSTS`: verified SSH host key for `59.110.140.91`.

The account's authorized key uses `restrict` and the forced command
`/usr/local/bin/receive-robonix-catalog`. It cannot execute arbitrary SSH
commands or forward ports. The root-owned receiver validates archive paths,
rejects links, checks the homepage and JSON APIs, then atomically switches
`/var/www/packages.robonix.cn/current`. Failed uploads leave the current site
untouched. Three successful releases are retained under `releases/`.

The Nginx bootstrap configuration serves HTTP and the existing ACME webroot
`/var/www/acme`. It does not affect the existing homepage or Hub virtual hosts.

## DNS and HTTPS completion

1. Add an A record `packages` in the `robonix.cn` zone pointing to
   `59.110.140.91`. Do not change `packages.robonix.ai`.
2. Wait until public DNS resolves to that IP.
3. On the server, run the preinstalled completion script:

   ```sh
   sudo /usr/local/sbin/enable-robonix-packages-https
   ```

4. The script checks DNS, uses the existing Certbot account to obtain the
   certificate, enables TLS, preserves the HTTP ACME location, and redirects
   other HTTP requests to HTTPS. It checks Nginx syntax before reload and
   installs a certificate-renewal reload hook. It is safe to rerun.
5. Verify the homepage, `/packages/`, `/robots/`, `/api/v1/catalog.json`, and
   an individual package page over HTTPS. Run the sync workflow manually
   and confirm the deployment and verification steps succeed.

Before DNS is ready, verify the bootstrap using:

```sh
curl --resolve packages.robonix.cn:80:59.110.140.91 http://packages.robonix.cn/
```

To roll back, atomically point `current` to one of the retained release
directories; no Nginx reload is needed.

## Other mainland sites

The same host also serves `book.robonix.cn` and `ci-reports.robonix.cn`.
Their forced SSH commands use `receive_static.py`, installed root-owned as
`/usr/local/bin/receive-robonix-static`, with fixed arguments:

- `book-deploy`: `/var/www/book.robonix.cn book`
- `reports-deploy`: `/var/www/ci-reports.robonix.cn reports`

The book repository's `sync-cn.yml` consumes successful main-branch Pages
artifacts after its existing complete documentation build, including Rust and
Python API documentation. The reports repository's `sync-cn.yml` publishes the
static main branch after pushes and checks every 30 minutes, skipping upload
when `source-revision.txt` matches. Raw report JSON remains unchanged. Each
repository has its own restricted deployment key and verified host key secrets.

The static receiver localizes HTML, JavaScript, stylesheets and sitemap URLs;
the book's search JSON is localized too. Filing links are outside the React
root so hydration does not remove them. TLS is configured for both hosts with
the shared Certbot renewal reload hook.

The main website's existing server-side builder at
`~/robonix-cn-sync/build-web.sh` calls `localize-source.py` before compiling
Next.js, so HTML and client-side navigation agree. Hub's host Nginx virtual
host localizes frontend HTML/JavaScript, with a module query version to avoid
reusing cached international links. Hub's existing portal configuration
already supplies the mainland ICP and police filing numbers.

## Filing layout

All five mainland virtual hosts serve `/_robonix/` from
`/var/www/robonix-shared/`. `filing.css` is the shared, scoped layout: equal
20px line boxes, centered 18px icons, and centered whole-link rows below
480px. Docusaurus's filing row continues its existing dark footer background.
The optimized police icon is stored as `police-filing.webp` in that directory;
catalog, book and report receivers use this same-origin asset without lazy loading.

Nginx inserts `/_robonix/filing.css?v=20261205-1` before `</head>` for the
homepage and Hub, and before `<div id="cn-filing"` for the three static mirrors
(some report documents have no explicit head). The static virtual hosts also
translate the old cross-origin icon markup so retained releases get the fix.
The homepage disables `gzip_static` only in its HTML-serving `location /` so
the response filter can insert the stylesheet; dynamic gzip stays enabled.
These host-level rules survive site synchronization. Keep the stylesheet and
icon when reprovisioning the server, and bump the stylesheet query version
when changing its contents.
