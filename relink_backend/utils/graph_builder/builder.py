from relink_backend.artifacts.models import PullRequest, PullRequestIssueLink

"""
{
    prId: Integer,
    prTitle: Char,
    issueId(s): Integer Array,
    issueTitle(s): Char Array,
}

{
    nodes: [
        {
          id: 1,
          label: "PR125",
          title: "title",
          "color": "#ffc"
        },
        {
          id: 2,
          label: "#12",
          title: "title",
          "color": "#ffc"
        },
        {
          id: 3,
          label: "#13",
          title: "title",
          "color": "#ffc"
        },
        {
          id: 4,
          label: "35fdcd54",
          title: "title",
          "color": "#ffc"
        }
    ],
    edges: [
        { from: 1, to: 3 },
        { from: 1, to: 2 },
        { from: 2, to: 4 },
        { from: 2, to: 3 },
        { from: 3, to: 3 },
    ]
}
"""


class GraphBuilder:
    def __init__(self, repo_id, pr_id):
        self.pr = PullRequest.objects.filter(pr_id=pr_id, repository_id=repo_id).first()
        self.nodes = []
        self.edges = []

    def create_network_graph(self):
        issues = PullRequestIssueLink.objects.filter(pull_request=self.pr).values("issue__key", "issue__summary")
        commits = self.pr.commits.values("commit_id", "comment")
        count = 1

        self.nodes.append(
            {
                "id": count,
                "label": f"PR {self.pr.pr_id}",
                "title": self.pr.title,
                "color": "#99E6FF",
            }
        )
        count += 1

        for issue in issues:
            self.nodes.append(
                {
                    "id": count,
                    "label": issue["issue__key"],
                    "title": issue["issue__summary"],
                    "color": "#FFB299",
                }
            )
            self.edges.append({"from": 1, "to": count})
            count += 1

        for commit in commits:
            self.nodes.append(
                {
                    "id": count,
                    "label": commit["commit_id"][:7],
                    "title": commit["comment"],
                    "color": "#D3FFCE",
                }
            )
            self.edges.append({"from": 1, "to": count})
            count += 1

        return {"nodes": self.nodes, "edges": self.edges}
