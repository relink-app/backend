import json

import requests

from relink_backend.artifacts.models import PullRequest


class GitHubPRRetrieval:
    def __init__(self, repository):
        self.repository = repository
        self.pr_request_url = self.__create_request_url(repository.url)
        self.headers = {
            "Accept": "application/json",
            "Authorization": self.__create_authentication(repository.access_email, repository.get_access_token()),
        }
        self.query = {"state": "all", "per_page": 100, "page": 1}

    def fetch(self):
        while True:
            response = requests.request("GET", self.pr_request_url, headers=self.headers, params=self.query)
            data = json.loads(response.text)

            if len(data) == 0:
                break

            for pr in data:
                self.__save_pr_to_db(pr)

            self.query["page"] += 1

    def __create_request_url(self, url):
        url = url.split("/")
        owner = url[-2]
        repo = url[-1]
        return f"https://api.github.com/repos/{owner}/{repo}/pulls"

    def __create_authentication(self, access_email, access_token):
        return f"Bearer {access_token}" if access_token != "" else None

    def __save_pr_to_db(self, pr):
        PullRequest.objects.get_or_create(
            pr_id=pr["number"],
            repository=self.repository,
            title=pr["title"],
            description=pr["body"] if pr["body"] is not None else "",
            created_by=pr["user"]["login"],
            created_at=pr["created_at"],
            closed_by=None,
            closed_at=pr["closed_at"],
            url=pr["html_url"],
            status=pr["state"],
            source_branch=pr["head"]["ref"],
            target_branch=pr["base"]["ref"],
        )
