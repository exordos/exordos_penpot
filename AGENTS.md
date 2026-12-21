<!--
Copyright 2026 Exordos marketplace contributors.
Licensed under the Apache License, Version 2.0.
-->

# Agent Guide: Penpot

## Scope

This repository packages the Penpot upstream application as the Exordos
`penpot` element. It contains the Exordos wrapping, not a copy of the
application source. The build fetches the pinned upstream archive.

## Source of truth

- `exordos/elementizer.json` records the pinned element version, upstream
  source, and Elementizer plan.
- `exordos/exordos.yaml` describes the local Exordos build.
- `exordos/manifests/` holds deployment manifests. Build and packaging
  scripts live under `exordos/`.

When changing the upstream version, verify the upstream release and keep the
version, source URL/ref, manifests, and build scripts consistent. Do not
invent upstream behavior or credentials.

## Build and versioning

Run `exordos build` from this repository's root. For a local build:

```sh
exordos build -i ~/.ssh/id_rsa.pub -f
```

The Exordos CLI derives the element version from Git. A release tag on `HEAD`
sets that version; without a tag, it generates a development version. The
current release tag is `2.19.6`. Do not create or move release tags unless
the user asks for one. Keep generated artifacts under `output/` out of source
changes.

## GitHub Actions

`.github/workflows/exordos-element.yml` calls the shared Exordos build
workflow. It uses `PUSH_CFG` to publish, runs for non-`master` branch pushes,
tags, and manual dispatch, and marks tag builds as `latest`. Never commit
credentials or replace the reusable workflow with copied secret-handling
logic.
