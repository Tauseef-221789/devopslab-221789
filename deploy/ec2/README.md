# Deploying to AWS EC2 (Module 4)

```
push to main ─► integration-e2e.yml
                 ├─ e2e      docker compose up + Playwright (must pass)
                 ├─ publish  GHCR images  :1.0.0  :1.0  :latest  :sha-xxxxxxx   (needs e2e)
                 └─ deploy   waits until http://<EIP>/api/health reports the new build, then smoke-tests (needs publish)
EC2 instance (Docker + Compose) ◄── systemd timer pulls :latest every 5 min ── GHCR
```

## Live deployment

| Item | Value |
| --- | --- |
| Region | `ap-southeast-2` (Sydney) |
| Dashboard | http://16.176.191.210/ |
| API (same-origin via nginx) | http://16.176.191.210/api/health |
| Instance | `i-04022f8a231cfac25`, Ubuntu 24.04 LTS, `t3.micro`, 12 GiB gp3, IMDSv2 required |
| Elastic IP | `16.176.191.210` (survives stop/start) |
| Security group | `sg-085ac3f11571b7843` `flight-delay-web` |

### Least-privilege network rules

| Direction | Port | Source | Why |
| --- | --- | --- | --- |
| Inbound | 80/tcp | `0.0.0.0/0` | The public dashboard. The nginx container also proxies `/api/*` to the PHP container |
| Inbound | — | — | **No SSH (22), no 5000.** The PHP backend is not published on the host at all; it is only reachable over the private Docker bridge network. Administer the host with AWS Systems Manager / EC2 Instance Connect if needed |
| Outbound | all | `0.0.0.0/0` | Pull images from GHCR and OS updates |

The containers add a second layer: the PHP container runs with a read-only filesystem,
all Linux capabilities dropped except `SETUID`/`SETGID`, and `no-new-privileges`.

## How the instance is configured

`user-data.sh` (EC2 *User data*) runs once at first boot:

1. installs Docker Engine and the Compose plugin;
2. adds 1 GiB swap (micro instance safety margin);
3. installs `flight-delay-update.timer`, which every 5 minutes downloads `deploy/ec2/compose.yaml`
   from `main`, runs `docker compose pull` and `up -d --wait`.

No SSH key and no cloud credentials are stored in GitHub: the host *pulls*, nothing *pushes* into it.
The two GHCR packages (`devopslab-221789-backend`, `devopslab-221789-frontend`) must be **public**.

## Reproduce from scratch (AWS CLI)

```bash
REGION=ap-southeast-2
VPC=$(aws ec2 describe-vpcs --filters Name=isDefault,Values=true --query 'Vpcs[0].VpcId' --output text --region $REGION)
AMI=$(aws ssm get-parameter --name /aws/service/canonical/ubuntu/server/24.04/stable/current/amd64/hvm/ebs-gp3/ami-id --query Parameter.Value --output text --region $REGION)

SG=$(aws ec2 create-security-group --group-name flight-delay-web --description "Flight delay app: HTTP only" --vpc-id $VPC --query GroupId --output text --region $REGION)
aws ec2 authorize-security-group-ingress --group-id $SG --protocol tcp --port 80 --cidr 0.0.0.0/0 --region $REGION

aws ec2 run-instances --image-id $AMI --instance-type t3.micro --security-group-ids $SG \
  --user-data file://deploy/ec2/user-data.sh --metadata-options HttpTokens=required,HttpEndpoint=enabled \
  --block-device-mappings 'DeviceName=/dev/sda1,Ebs={VolumeSize=12,VolumeType=gp3}' \
  --tag-specifications 'ResourceType=instance,Tags=[{Key=Name,Value=flight-delay}]' --region $REGION

ALLOC=$(aws ec2 allocate-address --domain vpc --query AllocationId --output text --region $REGION)
aws ec2 associate-address --instance-id <instance-id> --allocation-id $ALLOC --region $REGION
```

## Operations

```bash
# What is running (from the instance, via EC2 Instance Connect / Session Manager)
sudo docker compose -f /opt/flight-delay/compose.yaml ps
sudo journalctl -u flight-delay-update.service -n 50
# Pin a version instead of :latest
echo "TAG=1.0.0" | sudo tee -a /opt/flight-delay/.env
```

## Costs and clean-up

A `t3.micro` is free-tier eligible for new accounts; storage and the public IPv4 address are billed.
Terminate the instance and **release the Elastic IP** when finished
(`aws ec2 terminate-instances …`, `aws ec2 release-address …`).
