# China mirror

`packages.robonix.ai` remains on GitHub Pages. `packages.robonix.cn` serves the
same Pages artifact on the Nginx host `59.110.140.91`.

After a successful `Package Catalog` main-branch build, `sync-cn.yml` downloads
the latest successful main build's `github-pages` artifact and uploads it over
SSH. It can also be run manually. No rebuild is performed on the China host.
Before publication, the receiver localizes HTML links and examples for the
existing mainland homepage, Hub and package catalog, and adds the same ICP
and public-security filing links as `robonix.cn`. Documentation stays at
`book.robonix.ai` until a mainland docs site exists. Catalog JSON is unchanged.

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
