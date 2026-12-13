# Troubleshooting

| Symptom | Fix |
|---|---|
| `NoCredentialsError` / `ExpiredToken` | Set `AWS_PROFILE` in the MCP config; run `aws sso login` |
| `AccessDeniedException` | Attach `docs/iam-policy.json` to the role or user |
| `find_prices` returns 0 results | A filter value isn't exact. Check it with `attribute_values` |
| EC2 price looks too high | You matched a SQL/Windows bundle. Keep `preInstalledSw=NA` and the right `operatingSystem` |
| Tool doesn't appear in Claude Desktop | Use the absolute path to `aws-pricing-mcp` in the config; restart the app; check the MCP logs |
