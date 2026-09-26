from datetime import datetime, timezone

import httpx

GITHUB_API = "https://api.github.com"


class GitHubProfileError(Exception):
    """Raised when a GitHub username can't be found or the API fails."""


async def fetch_github_stats(username: str, token: str) -> dict:
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"

    async with httpx.AsyncClient(timeout=15.0) as client:
        user_resp = await client.get(f"{GITHUB_API}/users/{username}", headers=headers)
        if user_resp.status_code == 404:
            raise GitHubProfileError(f"GitHub user '{username}' not found")
        if user_resp.status_code == 403:
            raise GitHubProfileError("GitHub API rate limit exceeded, try again later")
        user_resp.raise_for_status()
        user_data = user_resp.json()

        repos: list[dict] = []
        page = 1
        while True:
            repos_resp = await client.get(
                f"{GITHUB_API}/users/{username}/repos",
                headers=headers,
                params={"per_page": 100, "page": page, "type": "owner"},
            )
            repos_resp.raise_for_status()
            batch = repos_resp.json()
            repos.extend(batch)
            if len(batch) < 100:
                break
            page += 1
            if page > 5:  # safety cap: 500 repos is plenty for any candidate
                break

    non_fork_repos = [r for r in repos if not r.get("fork")]

    language_counts: dict[str, int] = {}
    for repo in non_fork_repos:
        lang = repo.get("language")
        if lang:
            language_counts[lang] = language_counts.get(lang, 0) + 1
    top_languages = sorted(language_counts.items(), key=lambda kv: kv[1], reverse=True)

    created_at = datetime.fromisoformat(user_data["created_at"].replace("Z", "+00:00"))
    account_age_days = (datetime.now(timezone.utc) - created_at).days

    return {
        "username": user_data["login"],
        "name": user_data.get("name"),
        "avatar_url": user_data.get("avatar_url"),
        "bio": user_data.get("bio"),
        "public_repos": user_data.get("public_repos", 0),
        "followers": user_data.get("followers", 0),
        "following": user_data.get("following", 0),
        "account_created_at": user_data["created_at"],
        "account_age_days": account_age_days,
        "total_stars": sum(r.get("stargazers_count", 0) for r in non_fork_repos),
        "total_forks_received": sum(r.get("forks_count", 0) for r in non_fork_repos),
        "original_repo_count": len(non_fork_repos),
        "forked_repo_count": len(repos) - len(non_fork_repos),
        "top_languages": [lang for lang, _ in top_languages[:6]],
        "language_breakdown": dict(top_languages),
        "most_starred_repos": sorted(
            (
                {
                    "name": r["name"],
                    "stars": r.get("stargazers_count", 0),
                    "url": r.get("html_url"),
                    "language": r.get("language"),
                }
                for r in non_fork_repos
            ),
            key=lambda r: r["stars"],
            reverse=True,
        )[:5],
    }