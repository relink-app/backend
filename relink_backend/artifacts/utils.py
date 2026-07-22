import json

import requests
from requests.auth import HTTPBasicAuth


def validate_confidence_level(confidence_level):
    if confidence_level > 100:
        return 100
    elif confidence_level < 0:
        return 0
    else:
        return confidence_level


def link_pr_with_issues(pull_request, issues):
    if pull_request.repository.platform == "github":
        add_link_github(pull_request, issues)
    else:
        add_link_azure(pull_request, issues)


def add_link_github(pull_request, issues):
    url = pull_request.repository.url.split("/")
    access_token = pull_request.repository.get_access_token()
    owner = url[-2]
    name = url[-1]
    id = pull_request.pr_id

    headers = {"Authorization": f"Bearer {access_token}"}

    data = {
        "query": """
        query QueryPullRequest($owner: String!, $name: String!, $number: Int!){
          repository(owner: $owner, name: $name) {
            pullRequest(number: $number) {
              id
              title
            }
          }
        }
        """,
        "variables": {"owner": owner, "name": name, "number": id},
    }

    # Send the HTTP request and parse the JSON response
    response = requests.post("https://api.github.com/graphql", headers=headers, json=data)
    json_data = json.loads(response.text)

    # Extract the ID from the JSON response
    pr_id = json_data["data"]["repository"]["pullRequest"]["id"]
    old_title = json_data["data"]["repository"]["pullRequest"]["title"]

    keys = [obj.key for obj in issues]
    key_string = ", ".join(keys)
    new_title = key_string + " " + old_title

    data = {
        "query": """
        mutation UpdatePullRequest($id: ID!, $title: String!) {
            updatePullRequest(input: {pullRequestId: $id, title: $title}) {
                pullRequest {
                    id
                    title
                }
            }
        }
        """,
        "variables": {"id": pr_id, "title": new_title},
    }

    # Send the HTTP request and parse the JSON response
    response = requests.post("https://api.github.com/graphql", headers=headers, json=data)
    json_data = json.loads(response.text)

    if "errors" in json_data.keys():
        raise Exception("You have no write permission.")

    # Extract the ID and title from the JSON response
    pr_id = json_data["data"]["updatePullRequest"]["pullRequest"]["id"]
    pr_title = json_data["data"]["updatePullRequest"]["pullRequest"]["title"]

    if pr_title != new_title:
        raise Exception("The link could not be established properly.")

    pull_request.title = pr_title
    pull_request.save()


def add_link_azure(pull_request, issues):
    url = pull_request.repository.url.split("/")
    organization = url[-4]
    project = url[-3]
    repository = url[-1]
    id = pull_request.pr_id

    access_email = pull_request.repository.access_email
    access_token = pull_request.repository.get_access_token()
    auth = None

    if access_email != "" and access_token != "":
        auth = HTTPBasicAuth(access_email, access_token)

    headers = {
        "Accept": "application/json",
    }
    patch_headers = {
        "Content-Type": "application/json-patch+json",
    }
    query = {
        "api-version": "7.0",
    }

    response = requests.get(
        f"https://dev.azure.com/{organization}/{project}/_apis/git/repositories/{repository}/pullrequests/{id}",
        headers=headers,
        auth=auth,
        params=query,
    )
    if response.status_code != 200:
        raise Exception("The PR could not be accessed.")

    json_data = json.loads(response.text)
    artifact_id = json_data["artifactId"]
    wit_ids = []
    keys = [obj.key for obj in issues]

    for key in keys:
        request_body = {"query": f"SELECT [System.Id] FROM WorkItems WHERE [System.Title] = '{key}'"}
        response = requests.post(
            f"https://dev.azure.com/{organization}/{project}/_apis/wit/wiql",
            headers=headers,
            auth=auth,
            params=query,
            json=request_body,
        )
        if response.status_code != 200:
            raise Exception("The WIT could not be accessed.")

        json_data = json.loads(response.text)
        if len(json_data["workItems"]):
            wit_ids.append(json_data["workItems"][0]["id"])
        else:
            raise Exception(f"There is no WIT with the title of {key}")

    for wit_id in wit_ids:
        request_body = [
            {
                "op": "add",
                "path": "/relations/-",
                "value": {"rel": "ArtifactLink", "url": artifact_id, "attributes": {"name": "Pull Request"}},
            }
        ]
        response = requests.patch(
            f"https://dev.azure.com/{organization}/{project}/_apis/wit/workitems/{wit_id}",
            headers=patch_headers,
            auth=auth,
            params=query,
            json=request_body,
        )
        if response.status_code != 200:
            raise Exception("The link could not be established properly.")
