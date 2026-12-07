# Publish a version by hand

Use this to retry a failed publish, or to publish a release made before automation existed. The source release must already have exactly one `.crate` attached.

```sh
gh workflow run publish.yml -R TrogonStack/cargo-registry \
  -f repository=TrogonStack/<repository> -f tag=<tag>
```

This is the same workflow automation uses, so it runs the same checks. Running it again for a version that is already published does nothing.
