import json
import os
import urllib.error
import urllib.request

API_URL = "https://models.github.ai/inference/chat/completions"
MODEL = os.environ.get("MODEL", "openai/gpt-4o-mini")


def load_findings(path="trivy.json"):
    if not os.path.exists(path):
        return None
    with open(path) as f:
        data = json.load(f)
    findings = []
    for result in data.get("Results", []):
        for v in result.get("Vulnerabilities") or []:
            findings.append({
                "id": v.get("VulnerabilityID"),
                "package": v.get("PkgName"),
                "installed": v.get("InstalledVersion"),
                "fixed": v.get("FixedVersion"),
                "severity": v.get("Severity"),
                "title": v.get("Title"),
            })
    return findings[:20]


def ask_model(findings):
    prompt = (
        "These vulnerabilities were found in a Docker image of a small Flask app. "
        "For each one, explain the risk in one plain sentence and give the exact fix. "
        "Finish with a short priority order.\n\n" + json.dumps(findings, indent=2)
    )
    body = json.dumps({
        "model": MODEL,
        "messages": [
            {"role": "system", "content": "You are a helpful DevSecOps assistant."},
            {"role": "user", "content": prompt},
        ],
    }).encode()
    req = urllib.request.Request(
        API_URL,
        data=body,
        headers={
            "Authorization": "Bearer " + os.environ["GITHUB_TOKEN"],
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as response:
            status = response.status
            raw = response.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as error:
        status = error.code
        raw = error.read().decode("utf-8", errors="replace")
    print("HTTP status:", status)
    print("Raw reply (first 500 chars):", raw[:500])
    if status != 200:
        return "GitHub Models returned HTTP " + str(status) + ": " + raw[:300]
    return json.loads(raw)["choices"][0]["message"]["content"]


def main():
    findings = load_findings()
    if findings is None:
        text = "No Trivy report was found, so there is nothing to explain."
    elif not findings:
        text = "Trivy found no fixable HIGH or CRITICAL vulnerabilities."
    else:
        try:
            text = ask_model(findings)
        except Exception as error:
            text = "The AI step could not run: " + str(error)
    print(text)
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a") as f:
            f.write("## AI security review\n\n" + text + "\n")


main()