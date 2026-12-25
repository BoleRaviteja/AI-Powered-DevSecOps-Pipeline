import json
import os
import urllib.error
import urllib.request

MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.1-flash-lite")
API_URL = (
    "https://generativelanguage.googleapis.com/v1beta/models/"
    + MODEL + ":generateContent"
)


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
    return findings[:10]


def ask_model(findings):
    prompt = (
        "These vulnerabilities were found in a Docker image of a small Flask app. "
        "For each one, explain the risk in one plain sentence and give the exact fix. "
        "Finish with a short priority order.\n\n" + json.dumps(findings, indent=2)
    )
    body = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode()
    req = urllib.request.Request(
        API_URL,
        data=body,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "x-goog-api-key": os.environ["GEMINI_API_KEY"],
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=200) as response:
            status = response.status
            raw = response.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as error:
        status = error.code
        raw = error.read().decode("utf-8", errors="replace")
    print("HTTP status:", status)
    print("Raw reply (first 300 chars):", raw[:300])
    if status != 200:
        return "Gemini returned HTTP " + str(status) + ": " + raw[:300]
    data = json.loads(raw)
    return data["candidates"][0]["content"]["parts"][0]["text"]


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