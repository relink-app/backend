import json

import requests
from requests.auth import HTTPBasicAuth

from relink_backend.artifacts.models import Issue


class JiraIssueRetrieval:
    def __init__(self, repository):
        self.repository = repository
        self.url = self.__create_request_url(repository.url)
        self.auth = self.__create_authentication(repository.access_email, repository.get_access_token())
        self.headers = {"Accept": "application/json"}
        self.query = {
            "jql": f"project = {self.__create_project_name(repository.url)}",
            "startAt": 0,
            "maxResults": 1000,
            "fields": [
                "summary",
                "created",
                "updated",
                "assignee",
                "reporter",
                "resolutiondate",
            ],
        }

    def fetch(self):
        while True:
            response = requests.request("GET", self.url, headers=self.headers, params=self.query, auth=self.auth)
            data = json.loads(response.text)

            if len(data["issues"]) == 0:
                break

            for issue in data["issues"]:
                self.__save_issue_to_db(issue)

            self.query["startAt"] += (
                data["maxResults"] if data["maxResults"] < self.query["maxResults"] else self.query["maxResults"]
            )

    def __create_request_url(self, url):
        url = url.split("/")[2]
        return f"https://{url}/rest/api/2/search"

    def __create_authentication(self, access_email, access_token):
        if access_email != "" and access_token != "":
            return HTTPBasicAuth(access_email, access_token)
        return None

    def __create_project_name(self, url):
        return url.split("/")[-2]

    def __save_issue_to_db(self, issue):
        Issue.objects.get_or_create(
            issue_id=issue["id"],
            repository=self.repository,
            url=f"https://{self.repository.url.split('/')[2]}/browse/{issue['key']}",
            key=issue["key"],
            summary=issue["fields"]["summary"],
            created_at=issue["fields"]["created"],
            updated_at=issue["fields"]["updated"],
            resolved_at=issue["fields"]["resolutiondate"],
            assignee=issue["fields"]["assignee"]["emailAddress"]
            if issue["fields"]["assignee"] is not None and "emailAddress" in issue["fields"]["assignee"].keys()
            else None,
            reporter=issue["fields"]["reporter"]["emailAddress"]
            if issue["fields"]["reporter"] is not None and "emailAddress" in issue["fields"]["reporter"].keys()
            else None,
        )
