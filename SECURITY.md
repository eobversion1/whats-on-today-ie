# Security and privacy

- Keep the Site and its source owner-private. Administrative write access is enforced by the Sites authentication and audience boundary. The Worker validates JSON, checks origin on browser requests, and uses conditional object writes.
- Browser preferences and bookmarks are stored in the user's browser only. Exports contain preference choices and saved listing identifiers. Treat them as private.
- Store update credentials only in the GitHub Actions secret store or in authenticated Sites service access. Keep tokens out of profiles, listings, URLs, source archives and scheduled task prompts.
- Pin the specific private Site origin in deployment configuration. The writer client rejects redirects before forwarding update headers.
- Channel and subscription selections describe viewing access. App code collects no viewing history or personal identity.
- Use only authorised feeds and comply with each source's restrictions. Software licensing leaves data redistribution governed by the relevant provider. Source links are restricted to HTTPS and external links use an isolated tab.
