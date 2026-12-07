# Contributing

## Development

Tasks run through [mise](https://mise.jdx.dev/). Run the tests with:

```sh
mise run test
```

## Layout

- `cargo_registry/` holds the Python that verifies crates and writes index entries, and `tests/` its tests.
- `.config/mise/tasks/github/workflows/` holds every step the workflows run.
- `publishers.json` lists which repository may publish each crate.
- `index/` is the sparse index, and `site/` the landing page. GitHub Pages serves both, merged at the root.

## Publishing

See [Publish from a crate repository](docs/how-tos/publish-from-a-crate-repository.md) and [Publish a version by hand](docs/how-tos/publish-by-hand.md).
