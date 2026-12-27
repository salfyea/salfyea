"""Save public GitHub numbers to data/stats.json. Needs GITHUB_TOKEN; standard library only."""
import json
import os
import urllib.request
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "data" / "stats.json"
LOGIN = os.environ.get("PROFILE_LOGIN", "salfyea")
QUERY = """
query($login: String!) {
  user(login: $login) {
    followers { totalCount }
    repositories(ownerAffiliations: OWNER, privacy: PUBLIC, first: 100) {
      totalCount
      nodes { stargazerCount }
    }
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { contributionCount weekday } }
      }
    }
  }
}
"""


def main():
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": LOGIN}}).encode(),
        headers={"Authorization": f"bearer {os.environ['GITHUB_TOKEN']}", "User-Agent": "profile-readme"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        body = json.load(response)
    if body.get("errors"):
        raise SystemExit(body["errors"])  # keep the previous stats.json
    user = body["data"]["user"]
    calendar = user["contributionsCollection"]["contributionCalendar"]
    stats = {
        "followers": user["followers"]["totalCount"],
        "repos": user["repositories"]["totalCount"],
        "stars": sum(r["stargazerCount"] for r in user["repositories"]["nodes"]),
        "contributions": calendar["totalContributions"],
        "weeks": [[[d["weekday"], d["contributionCount"]] for d in w["contributionDays"]] for w in calendar["weeks"]],
    }
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(stats))
    print({k: v for k, v in stats.items() if k != "weeks"})


if __name__ == "__main__":
    main()
