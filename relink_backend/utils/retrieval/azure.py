import json

import requests
from requests.auth import HTTPBasicAuth

from relink_backend.artifacts.models import Commit, PullRequest


class AzurePRRetrieval:
    def __init__(self, repository):
        self.repository = repository
        self.pr_request_url = self.__create_request_url(repository.url)
        self.auth = self.__create_authentication(repository.access_email, repository.get_access_token())
        self.headers = {
            "Accept": "application/json",
        }
        self.query = {
            "api-version": "7.0",
            "$skip": 0,
            "$top": 1000,
            "searchCriteria.status": "all",
        }

    def fetch(self):
        while True:
            response = requests.request(
                "GET",
                self.pr_request_url,
                headers=self.headers,
                params=self.query,
                auth=self.auth,
            )
            data = json.loads(response.text)

            if data["count"] == 0:
                break

            for pr in data["value"]:
                pr_with_commits = self.__fetch_pr_with_commits(pr["pullRequestId"])
                self.__save_pr_to_db(pr_with_commits)

            self.query["$skip"] += data["count"] if data["count"] < self.query["$top"] else self.query["$top"]

    def __create_request_url(self, url):
        url = url.split("/")
        organization = url[-4]
        project = url[-3]
        repository = url[-1]
        return f"https://dev.azure.com/{organization}/{project}/_apis/git/repositories/{repository}/pullrequests"

    def __create_authentication(self, access_email, access_token):
        if access_email != "" and access_token != "":
            return HTTPBasicAuth(access_email, access_token)
        return None

    def __fetch_pr_with_commits(self, pr_id):
        commit_url = self.pr_request_url + "/" + str(pr_id)
        commit_query = {"api-version": "7.0", "includeCommits": True}
        response = requests.request("GET", commit_url, headers=self.headers, params=commit_query, auth=self.auth)
        data = json.loads(response.text)
        return data

    def __save_pr_to_db(self, pr):
        pr_instance, _ = PullRequest.objects.get_or_create(
            pr_id=pr["pullRequestId"],
            repository=self.repository,
            title=pr["title"],
            description=pr["description"] if "description" in pr.keys() else "",
            created_by=pr["createdBy"]["uniqueName"],
            created_at=pr["creationDate"],
            closed_by=pr["closedBy"]["uniqueName"] if "closedBy" in pr.keys() else None,
            closed_at=pr["closedAt"] if "closedAt" in pr.keys() else None,
            url=self.repository.url + "/pullrequest/" + str(pr["pullRequestId"]),
            status=pr["status"],
            source_branch=pr["sourceRefName"],
            target_branch=pr["targetRefName"],
        )
        for commit in pr["commits"]:
            Commit.objects.get_or_create(
                commit_id=commit["commitId"],
                pull_request=pr_instance,
                author=commit["author"]["email"],
                committer=commit["committer"]["email"],
                comment=commit["comment"],
            )
