from relink_backend.utils.retrieval.azure import AzurePRRetrieval
from relink_backend.utils.retrieval.github import GitHubPRRetrieval
from relink_backend.utils.retrieval.jira import JiraIssueRetrieval

RETRIEVAL_MAPPING = {
    "azure": AzurePRRetrieval,
    "jira": JiraIssueRetrieval,
    "github": GitHubPRRetrieval,
}
