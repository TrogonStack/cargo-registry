# Publish a version by hand

Use this to retry a failed publish. The source release must already have exactly one `.crate` attached, attested by the source repository's workflow.

```sh
gh workflow run publish.yml -R TrogonStack/cargo-registry \
  -f repository=TrogonStack/<repository> -f tag=<crate>@v<version>
```

This is the same workflow automation uses, so it runs the same checks. Running it again for a version that is already published does nothing.
