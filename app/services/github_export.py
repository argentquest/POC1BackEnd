"""
GitHub export helper for pushing YAML architecture files.
"""

import logging
from github import Github, GithubException

logger = logging.getLogger("archsync.github_export")


def push_yaml_to_repo(
    repo_url: str,
    token: str,
    branch: str,
    file_path: str,
    yaml_content: str,
    commit_message: str
) -> dict:
    """
    Create or update a YAML file in a GitHub repository.

    Returns a dict with action (created/updated) and path.
    """
    g = Github(token)
    repo = g.get_repo(repo_url)

    try:
        existing = repo.get_contents(file_path, ref=branch)
        repo.update_file(
            file_path,
            commit_message,
            yaml_content,
            existing.sha,
            branch=branch
        )
        return {"action": "updated", "path": file_path}
    except GithubException as exc:
        if exc.status == 404:
            repo.create_file(
                file_path,
                commit_message,
                yaml_content,
                branch=branch
            )
            return {"action": "created", "path": file_path}
        logger.error("GitHub export failed for %s: %s", repo_url, exc)
        raise
