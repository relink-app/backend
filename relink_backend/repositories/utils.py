import requests
from requests.auth import HTTPBasicAuth
from rest_framework import status
from rest_framework.response import Response


def validate_github_pat(data):
    headers = {}
    if data["access_token"]:
        headers = {"Authorization": f"Bearer {data['access_token']}"}

    url = data["url"].split("/")
    response = requests.get(f"https://api.github.com/repos/{url[-2]}/{url[-1]}", headers=headers)
    if response.status_code == 200:
        return Response("Token is valid to access this GitHub repository.", status=status.HTTP_200_OK)
    else:
        return Response("Token is not valid to access this GitHub repository.", status=status.HTTP_400_BAD_REQUEST)


def validate_jira_pat(data):
    auth = None
    if data["access_email"] != "" and data["access_token"] != "":
        auth = HTTPBasicAuth(data["access_email"], data["access_token"])

    url = data["url"].split("/")
    response = requests.get(f"https://{url[2]}/rest/api/2/project/{url[-2]}", auth=auth)

    if response.status_code == 200:
        return Response("Token is valid to access this Jira project.", status=status.HTTP_200_OK)
    else:
        return Response("Token is not valid to access this Jira project.", status=status.HTTP_400_BAD_REQUEST)


def validate_azure_pat(data):
    auth = None
    if data["access_email"] != "" and data["access_token"] != "":
        auth = HTTPBasicAuth(data["access_email"], data["access_token"])

    url = data["url"].split("/")
    response = requests.get(f"https://dev.azure.com/{url[-4]}/{url[-3]}/_apis/git/repositories/{url[-1]}", auth=auth)

    if response.status_code == 200:
        return Response("Token is valid to access this Azure repository.", status=status.HTTP_200_OK)
    else:
        return Response("Token is not valid to access this Azure repository.", status=status.HTTP_400_BAD_REQUEST)


VALIDATE_REPOSITORY_MAPPING = {
    "azure": validate_azure_pat,
    "jira": validate_jira_pat,
    "github": validate_github_pat,
}
