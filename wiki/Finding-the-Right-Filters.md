# Finding the Right Filters

The Price List API uses **exact** string matches, so the workflow is discovery first:

1. `list_services(contains="rds")` → `AmazonRDS`
2. `service_attributes("AmazonRDS")` → `databaseEngine`, `deploymentOption`, `instanceType`, `regionCode`, …
3. `attribute_values("AmazonRDS", "databaseEngine")` → `PostgreSQL`, `MySQL`, …
4. `find_prices("AmazonRDS", {"regionCode": "us-east-1", "instanceType": "db.r7g.large", "databaseEngine": "PostgreSQL", "deploymentOption": "Single-AZ"})`

| Service | Code | Useful filters |
|---|---|---|
| EC2 | `AmazonEC2` | `instanceType`, `regionCode`, `operatingSystem`, `tenancy`, `preInstalledSw=NA`, `capacitystatus=Used` |
| Lambda | `AWSLambda` | `regionCode`, `group` |
| S3 | `AmazonS3` | `regionCode`, `storageClass`, `volumeType` |
| RDS | `AmazonRDS` | `instanceType`, `databaseEngine`, `deploymentOption`, `regionCode` |
| EBS | `AmazonEC2` | `productFamily=Storage`, `volumeApiName=gp3`, `regionCode` |
