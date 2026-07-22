# ReLink Backend

Backend for ReLink, a tool for recovering missing links between pull requests and issues.

Paper: [Evaluating ReLink for Traceability Link Recovery in Practice](https://doi.org/10.1109/SANER64311.2025.00016)

License: MIT

## Requirements

Docker and Docker Compose.

## Setup

Environment files are not committed. Create them from the template:

```bash
cp -r .envs.example .envs
```

Then fill in `.envs/.local/.django` and `.envs/.local/.postgres`. For local development, the values are arbitrary.

Link recovery also requires Google's word2vec vectors. Download `GoogleNews-vectors-negative300.bin.gz` from
[word2vec](https://code.google.com/archive/p/word2vec/) and place it in
`relink_backend/utils/link_recovery/`.

## Running

```bash
docker-compose -f local.yml build
docker-compose -f local.yml up
docker-compose -f local.yml run --rm django python manage.py migrate
docker-compose -f local.yml run --rm django python manage.py createsuperuser
```

The API is served at `http://localhost:8000`. Compose also starts Postgres, Redis,
Celery (worker and beat), Flower, and MailHog.

## Tests

```bash
docker-compose -f local.yml run --rm django pytest
```

## Linting

Install the pre-commit hook:

```bash
pip install pre-commit
pre-commit install
```

## Data

No datasets need to be supplied. ReLink fetches issues and pull requests directly
from GitHub, Jira and Azure DevOps using the credentials registered for each
repository, and generates the CSVs used by link recovery at runtime under `data/`.

The WildFly evaluation uses data from its [GitHub repository](https://github.com/wildfly/wildfly) and [Jira project](https://issues.redhat.com/projects/WFLY) extracted by ReLink.
