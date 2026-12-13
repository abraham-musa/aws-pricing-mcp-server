# Prompt Cookbook

**Quick compare**
> Compare the monthly on-demand price of m7g.large, m7i.large and m6a.large in us-east-1. Table, cheapest first.

**Commercial vs GovCloud**
> Price 4× m7g.xlarge Linux in us-east-1 and in us-gov-west-1. Show the percentage difference.

**Three-tier web app**
> Build an estimate named "Web app – pilot": 2× t4g.medium web servers, 1× db.r7g.large PostgreSQL Single-AZ with 200 GB gp3, 500 GB S3 Standard, all in us-east-1. Give me the Markdown and CSV.

**Serverless**
> Price 5M Lambda requests a month at 250 ms average and 1,024 MB on arm64 in us-east-1. Use find_prices for the duration and request prices, then add both as line items.

**Bedrock tokens**
> Look up the Bedrock on-demand input and output token prices for an Anthropic Claude model in us-east-1. Estimate 20M input and 4M output tokens a month.

Tip: ask Claude to "show the filters you used". This makes the estimate auditable.
