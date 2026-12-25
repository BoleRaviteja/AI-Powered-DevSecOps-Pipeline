# AI-Powered DevSecOps Pipeline

A CI pipeline that tests a Flask app, scans it for secrets and vulnerabilities, blocks unsafe builds, and uses AI to explain the findings in plain language.

## What it does

1. Runs unit tests with pytest.
2. Scans the repo for leaked secrets with Gitleaks.
3. Builds a multi-stage Docker image that runs as a non-root user.
4. Scans the image with Trivy and fails the pipeline on fixable HIGH or CRITICAL vulnerabilities.
5. Sends the Trivy findings to the Google Gemini API, which explains each risk and the fix on the run summary page.

## Tech stack

Python, Flask, Gunicorn, Docker, GitHub Actions, Gitleaks, Trivy, Google Gemini API, AWS EC2.

## How it works

Push to main, then GitHub Actions runs the steps above in order. The AI step uses a repository secret named after the Gemini key, so no key is stored in the code. The Trivy gate runs last, so the AI explanation appears even when the build is blocked.

## Demo: the pipeline catches a vulnerable dependency

I added an old version of the requests package on purpose.

- Trivy found known vulnerabilities and the pipeline failed.
- The AI step explained the risk and said to update the dependency.
- I removed the package and the pipeline passed.

![Failed run](screenshots/pipeline-failed.png)
![AI security review](screenshots/ai-review.png)
![Passing run](screenshots/pipeline-passed.png)

## Run it locally

Create a virtual environment, install requirements.txt, run python -m pytest, then build the image with docker build -t devsecops-app . and run it with docker run -p 5000:5000 devsecops-app. Open /health to check it.

I also ran the container on an AWS EC2 instance and checked /health from my browser.

## Design decisions

- Trivy is pinned to version 0.69.3, because the latest tag was compromised in March 2026.
- The AI step has no stored key in the code; it reads a GitHub Actions secret.
- GitHub Models was retired in July 2026, so the AI step uses the Gemini API free tier.
- The container runs as a non-root user.

## Roadmap

- Deploy to AWS EKS with Terraform.
- Add Prometheus and Grafana monitoring.
- Post the AI review as a pull request comment.