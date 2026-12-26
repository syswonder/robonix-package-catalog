# Robonix Package Catalog

This repository is the index behind **https://packages.robonix.ai/** and **Robonix Hub** (**https://hub.robonix.ai/** / **https://hub.robonix.cn/**).

## Where should I submit my contribution?

Choose **either** the Robonix monorepo (`syswonder/robonix`) **or** this catalog (`catalog.yaml`) — you do **not** need to submit to both:

| What you built | Where to submit | How it appears in Catalog & Hub |
| --- | --- | --- |
| **Shared hardware primitive** (camera, LiDAR, IMU, arm, gripper, hand, chassis) | PR to [`syswonder/robonix`](https://github.com/syswonder/robonix) under `primitives/<category>/<name>/` | Auto-discovered from `sources:` once merged — do **not** add to `catalog.yaml` |
| **Shared service** (mapping, navigation, manipulation, speech, verifier, etc.) | PR to [`syswonder/robonix`](https://github.com/syswonder/robonix) under `services/<name>/` | Auto-discovered from `sources:` once merged — do **not** add to `catalog.yaml` |
| **Core built-in skill** or **reference robot deployment** | PR to [`syswonder/robonix`](https://github.com/syswonder/robonix) under `skills/<name>/` or `robots/<vendor-model>/` | Auto-discovered from `sources:` once merged — do **not** add to `catalog.yaml` |
| **Third-party / community skill, custom application, incentive program entry, or externally maintained primitive / service / robot** | Host in your own GitHub repo and open a PR adding one entry to [`catalog.yaml`](catalog.yaml) | Indexed directly from your repository's manifest and README |

## How `catalog.yaml` works

1. **`sources:` (automatic discovery)**: scans the default branch of `syswonder/robonix` (`primitives/`, `services/`, `skills/`, and `robots/`). Everything maintained in-tree is indexed automatically.
2. **`packages:` and `robots:` (external repositories)**: registers third-party and standalone community packages or whole-robot deployments hosted outside `syswonder/robonix`.

To register an external repository, add a single `name` + `repo` entry to the appropriate section in [`catalog.yaml`](catalog.yaml):

```yaml
packages:
  - name: acme.skill.table_tidy
    repo: https://github.com/your-org/skill-table-tidy-rbnx

robots:
  - name: acme.robot.rover_v1
    repo: https://github.com/your-org/robot-acme-rover
```

If an external repository hosts multiple packages in subdirectories, add an optional `path:` (no leading or trailing slash):

```yaml
packages:
  - name: acme.service.custom_planner
    repo: https://github.com/your-org/acme-robonix-packages
    path: services/custom_planner
```

All package metadata (version, description, license, contracts, README, artwork) is read from the repository's `package_manifest.yaml` or `robonix_manifest.yaml`. Package IDs use dot-separated format `<org>.<layer>.<name...>` where `<layer>` is `primitive`, `service`, `skill`, or `robot`, followed by your own name and optional dot-separated suffixes: external organizations use their own `<org>` prefix (e.g. `acme.primitive.rover.chassis`, `acme.robot.rover`), while official in-tree Robonix packages use `robonix.<layer>.<name...>` (no `com.` prefix).

## Website

- Homepage: https://packages.robonix.ai/
- Package page: https://packages.robonix.ai/packages/
- Robot deployment page: https://packages.robonix.ai/robots/
- Full catalog API: `GET https://packages.robonix.ai/api/v1/catalog.json`
- Package list API: `GET https://packages.robonix.ai/api/v1/packages.json`
- Robot deployment API: `GET https://packages.robonix.ai/api/v1/robots.json`
- Search index API: `GET https://packages.robonix.ai/api/v1/search.json`
- Package detail API: `GET https://packages.robonix.ai/api/v1/package/<package-name>.json`
- Package detail page: `https://packages.robonix.ai/packages/<package-name>/`
- Robot detail page: `https://packages.robonix.ai/robots/<robot-name>/`

The catalog is hosted on GitHub Pages, so these are static JSON resources
with stable API-style paths. Clients should treat the shape below as the v1
contract.

## API Reference

All endpoints are static JSON resources served from GitHub Pages. Use
`GET`; no API key is required. There are no server-side query parameters
because Pages is static. Filter by name, kind, tag, maintainer, or
capability on the client using the returned JSON.

| Method | Path | Parameters | Response |
| --- | --- | --- | --- |
| `GET` | `/api/v1/catalog.json` | none | combined catalog object with both ordinary packages and robot deployments |
| `GET` | `/api/v1/packages.json` | none | ordinary primitive/service/skill packages only |
| `GET` | `/api/v1/robots.json` | none | robot deployment entries only |
| `GET` | `/api/v1/search.json` | none | plain combined catalog array, intended for client-side search/filter indexes |
| `GET` | `/api/v1/package/<package-name>.json` | `package-name`: exact catalog `name`, URL-encoded | one ordinary package or robot deployment object; missing entries return GitHub Pages `404` |

Package object fields:

| Field | Type | Meaning |
| --- | --- | --- |
| `name` | string | canonical package name, e.g. `robonix.service.mapping` |
| `version` | string | package version from `package_manifest.yaml` |
| `description` | string | short package description |
| `license` | string | SPDX license identifier; legacy entries without one are exposed as `NOASSERTION` |
| `tags` | string[] | UI/search tags |
| `maintainers` | string[] | maintainers in `Name <email@domain>` format |
| `repo` | string | GitHub repository URL |
| `path` | string, optional | package directory inside the repository; omitted for packages at the root |
| `repo_name` | string | repository name without owner |
| `default_branch` | string | package repository default branch used for indexing |
| `kind` | string | `primitive`, `service`, `skill`, or `robot` inferred from catalog name |
| `catalog_type` | string | `package` for ordinary packages, `robot` for whole-robot deployments |
| `manifest` | string | source manifest path relative to the package directory, usually `package_manifest.yaml` or `robonix_manifest.yaml` |
| `capabilities` | string[] | declared Robonix contract IDs |
| `transports` | object | each capability's transports from the manifest, e.g. `{"robonix/service/navigation/navigate": ["mcp", "grpc"]}`; a capability that declares none is absent |
| `deploy_dependencies` | object[] | robot deployment dependencies parsed from `robonix_manifest.yaml` |
| `deployment_status` | string | robot dependency health: `ok` or `warning` |
| `deployment_warnings` | object[] | robot manifest or dependency warnings with section, name, source, and reason |
| `readme_url` | string | GitHub README URL for the indexed branch |
| `catalog_status` | string | `ok`, or `warning` when the entry has `catalog_warnings` |
| `catalog_warnings` | object[] | indexing problems of an entry already in the catalog, each with `type` and `reason` |
| `promo_image_urls` | string[] | raw URLs of the promo images in `assets/promo/`, in filename order, at most 10 |
| `icon_url` | string | raw URL of `assets/icon.*`; empty when absent |
| `preview_image_url` | string | the first promo image URL, kept for compatibility; empty when there is none |

### JavaScript

```js
const base = 'https://packages.robonix.ai/api/v1';
const res = await fetch(`${base}/packages.json`);
const catalog = await res.json();
const mapping = catalog.packages.find(p => p.name === 'robonix.service.mapping');

const detail = await fetch(`${base}/package/${encodeURIComponent(mapping.name)}.json`)
  .then(r => r.json());
```

### curl

```bash
curl -s https://packages.robonix.ai/api/v1/packages.json
curl -s https://packages.robonix.ai/api/v1/package/robonix.service.mapping.json
```

### Python

```python
import urllib.request, json

base = 'https://packages.robonix.ai/api/v1'
catalog = json.load(urllib.request.urlopen(f'{base}/packages.json'))
mapping = next(p for p in catalog['packages'] if p['name'] == 'robonix.service.mapping')
detail = json.load(urllib.request.urlopen(f"{base}/package/{mapping['name']}.json"))
```

### API schema

`GET /api/v1/packages.json` returns:

```json
{
  "api_version": "1",
  "generated_at": "2026-07-06T12:00:00+00:00",
  "packages": [
    {
      "name": "robonix.service.mapping",
      "version": "0.4.0",
      "description": "Map and SLAM service package for Robonix.",
      "license": "MulanPSL-2.0",
      "tags": ["service", "mapping", "slam"],
      "maintainers": ["wheatfox <wheatfox17@icloud.com>"],
      "repo": "https://github.com/syswonder/service-map-rbnx",
      "repo_name": "service-map-rbnx",
      "default_branch": "main",
      "kind": "service",
      "capabilities": ["robonix/service/map/save_map"],
      "readme_url": "https://github.com/syswonder/service-map-rbnx/blob/main/README.md"
    }
  ]
}
```

`GET /api/v1/robots.json` returns robot deployments under a top-level `robots[]` field.

`GET /api/v1/search.json` returns the combined catalog entries as a plain array.

`GET /api/v1/package/<package-name>.json` returns one package object.

## Package Manifest

Each package must provide `package_manifest.yaml` at its catalog `path`, or at
the repository root when `path` is omitted.
Each capability in it names its transport (`transport: mcp`, `grpc` or `ros2`, or a list such as `[grpc, ros2]` when the package serves the contract over several), so readers know how to call it without running the package. A new or changed catalog entry whose capabilities do not all declare a valid transport is rejected. An entry already listed that leaves a transport out is kept without a warning; one with an invalid transport is kept with a warning.

The catalog builder reads these fields from that file:

- `package.name`
- `package.version`
- `package.description`
- `package.license`
- `package.tags`
- `package.maintainers`
- `capabilities[].name`

The `package.name` in `package_manifest.yaml` must exactly match the name in
`catalog.yaml`.

Each `capabilities[].name` is a contract id under `robonix/<kind>/`, and the
kind is the package's own: a package provides primitives, services or skills,
at least one and never a mix. The contract is either one of Robonix's (`capabilities/` in
`syswonder/robonix`) or defined in the package by a TOML under `capabilities/`
with a `[contract]` table, whose IDL sits in `capabilities/lib/`. A new or
changed entry that breaks these rules fails CI; an entry already in the
catalog is listed with a warning.

## Robot Deployment Manifest

Robot deployment repositories are indexed from root-level `robonix_manifest.yaml`.
They do not need a separate `package_manifest.yaml`. The catalog metadata lives
under a top-level `catalog:` block with the same fields as package metadata:

```yaml
manifestVersion: 1
name: robonix-ranger-mini-deploy
catalog:
  name: robonix.robot.agilex.ranger_mini_v3
  version: 0.1.0
  description: Robonix deploy manifest for the AgileX Ranger Mini v3 robot.
  license: Apache-2.0
  tags: [robot, deploy, agilex, ranger_mini_v3]
  maintainers:
    - wheatfox <wheatfox17@icloud.com>
```

The builder also parses `primitive:`, `service:`, and `skill:` entries from
`robonix_manifest.yaml` into `deploy_dependencies[]`, linking dependencies
back to cataloged ordinary packages when their repository is known. Each
dependency includes `resolution` (`catalog`, `robonix_source`,
`robonix_deploy`, `robot_repository`, or `unresolved`) and
`resolution_warning`. A source is
portable when it resolves to a cataloged repository, uses the exact
`${ROBONIX_SOURCE_PATH}/...` source-tree root, uses the exact
`${ROBONIX_DEPLOY_DIR}/...` boot-deployment root, or stays inside the
robot repository through a relative path. Unresolved sources produce CI
warnings and a report without failing catalog generation. For local paths,
the builder also checks the corresponding GitHub repository tree: the
resolved directory must exist and contain the selected package manifest
(`package_manifest.yaml` by default, with legacy `robonix_manifest.yaml`
accepted when no override is selected). `${ROBONIX_DEPLOY_DIR}` resolves
to the robot repository root, while `${ROBONIX_SOURCE_PATH}` resolves to
the default branch of `https://github.com/syswonder/robonix`.
Dependencies with `${ROBONIX_SOURCE_PATH}/<dir>` link to the catalog package
with that repository and `path: <dir>`. Dependencies with `url:` match only
catalog packages at the repository root.

## Images

A package or robot repository can give the catalog an icon and up to ten promotional images, the way an app store listing has an icon and screenshots. Robonix Hub reads the same files under the same rules.

```
assets/
├── icon.svg            optional; or icon.png, exactly 512×512
└── promo/              optional
    ├── 01.png          the cover, shown on list cards
    ├── 02.jpg
    └── ...             up to 10.png
```

Images that carry text can come in one set per language instead, with the same numbers in both:

```
assets/promo/
├── zh/01.png … zh/05.png
└── en/01.png … en/05.png
```

| Rule | |
| --- | --- |
| Layout | `promo/01.png` … `promo/10.png`, or `promo/zh/` and `promo/en/` with the same numbers; never both styles in one package |
| Names | two digits from `01` without gaps, at most `10`; lower-case `.png` or `.jpg`; one file per number |
| Size | exactly 1600×1000 pixels |
| Format | PNG or JPEG, matching the extension, in sRGB. A PNG is 8-bit truecolor RGB (colour type 2, bit depth 8): no palette, alpha, grayscale or 16-bit. A JPEG has three 8-bit components: no CMYK or grayscale. Both are read from the file header, not from what a decoder converts them to |
| File size | at most 2 MB |
| Icon | `icon.svg`, or `icon.png` exactly 512×512 (transparency allowed); not both |

Images and icons are optional: a repository without `assets/promo/` or an icon is skipped. What is there must follow every rule. One broken image drops the whole set, and a broken icon is not shown; the catalog never shows part of a set. The sRGB check reads the embedded colour profile: an image with none passes, and one whose profile is not sRGB (Display P3, say) does not.

A pull request that adds or changes a catalog entry fails CI when that package's images break a rule, and the log names each file and rule, for example `assets/promo/en/02.png: 1920×1080, expected 1600×1000`. For entries already in the catalog the scheduled and `main` builds never fail on images: they print the same warnings and leave the set out, so one package cannot break the site.

The site is in English, so it shows the set without text, else `promo/en/`, else `promo/zh/`. The list card crops the cover to 16:10 from the centre, and the package page shows every image in a gallery that links to the full-size file. The builder makes 380 px and 720 px WebP previews from the cover and a 1280 px wide WebP copy of each image.

`assets/robot.jpg` is deprecated. It is read only when a repository has no `assets/promo/`, as that package's single image, and CI prints a warning asking to move it to `assets/promo/01.jpg` at 1600×1000. No package, robots included, is required to have images.

## Building the site

The website is build output. It is generated into `public/`, published
straight to GitHub Pages from the workflow artifact, and never committed —
the deployed site is the only copy. This README is hand-maintained; nothing
in the repository is auto-generated.

```bash
python -m pip install pyyaml markdown bleach pygments pymdown-extensions pillow
GITHUB_TOKEN=$(gh auth token) python scripts/build_catalog.py
python -m http.server -d public 8899
```

The builder reads every package repository through the GitHub API, so a token
is required to stay clear of anonymous rate limits. CI runs the same command
on pushes to `main`, on catalog pull requests, and on a daily schedule.
