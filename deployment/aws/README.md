# AWS deployment (Phase 9)

> ⚠️ **COST SAFETY** — nothing in this project creates AWS resources unless
> `AWS_ENABLED=true` **and** real credentials are provided. Always tear down
> resources after a demo (`aws ec2 terminate-instances ...`, delete security
> group rules you added, stop the Auto Scaling group).

## Planned resource map (low-cost development configuration)

| Purpose | Service | Cost note |
|---|---|---|
| API + dashboard host | EC2 `t3.micro` (or ECS on Fargate spot) | ~free-tier eligible |
| Database | RDS PostgreSQL `db.t3.micro` **or** in-EC2 Postgres via Docker | RDS bills hourly — delete after use |
| Metrics | CloudWatch (custom metrics + alarms) | Free tier: 10 custom metrics |
| Scaling | Auto Scaling Group (min 1 / max 2 in dev) | Bounded by `AWS_MAX_SCALING_CAPACITY` |
| Network controls | Security Group rules (rate-limit / block IP) | Free |
| Secrets | IAM user with least-privilege policy + env vars | Free |

## Least-privilege IAM (planned policy sketch)

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "ec2:DescribeInstances", "ec2:DescribeSecurityGroups",
        "ec2:AuthorizeSecurityGroupIngress", "ec2:RevokeSecurityGroupIngress",
        "autoscaling:DescribeAutoScalingGroups",
        "autoscaling:UpdateAutoScalingGroup",
        "cloudwatch:GetMetricStatistics", "cloudwatch:PutMetricData"
      ],
      "Resource": "*"
    }
  ]
}
```

Never grant `*` on `ec2:*` or include IAM user/role mutation. Credentials go
in environment variables only — never in code or images.

Full deployment runbook: `docs/deployment.md` (Phase 13).
