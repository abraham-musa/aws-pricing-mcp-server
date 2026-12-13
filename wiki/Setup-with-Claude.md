# Setup with Claude

## 1. Install

```bash
pipx install git+https://github.com/abraham-musa/aws-pricing-mcp-server
which aws-pricing-mcp
```

## 2. Credentials

Any profile with the read-only policy in `docs/iam-policy.json`:

```bash
aws sso login --profile sandbox
```

## 3a. Claude Desktop

Settings → Developer → Edit Config. Add:

```json
{ "mcpServers": { "aws-pricing": { "command": "/full/path/to/aws-pricing-mcp", "env": { "AWS_PROFILE": "sandbox" } } } }
```

Restart Claude Desktop. **aws-pricing** should appear in the tools menu.

## 3b. Claude Code

```bash
claude mcp add aws-pricing --env AWS_PROFILE=sandbox -- aws-pricing-mcp
```

## 3c. Any MCP client over HTTP

```bash
aws-pricing-mcp --http --port 8000
# connect to http://127.0.0.1:8000/mcp
```
