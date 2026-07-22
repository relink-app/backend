from datetime import date, datetime

import numpy as np

FACTOR_ASSIGNEE_AUTHOR = 0.2
FACTOR_SYNTAX_DESC = 0.1
FACTOR_SYNTAX_BRANCH = 1
FACTOR_JACCARD_INDEX = 0.3
FACTOR_PR_BEFORE_ISSUE = 0.3
ALPHA = 0.001


class HeuristicChecker:
    def date_check(self, pr, issue, interval=120):
        date_format = "%Y-%m-%d"
        score = 0
        pr_creation_date = datetime.strptime(pr["Creation Date"].split("T")[0], date_format).date()
        issue_creation_date = datetime.strptime(issue["Creation Date"].split("T")[0], date_format).date()

        if not isinstance(pr["Closed Date"], str) and np.isnan(pr["Closed Date"]):
            pr_closed_date = None
        else:
            pr_closed_date = datetime.strptime(pr["Closed Date"].split("T")[0], date_format).date()

        if not isinstance(issue["Resolved Date"], str) and np.isnan(issue["Resolved Date"]):
            issue_closed_date = None
        else:
            issue_closed_date = datetime.strptime(issue["Resolved Date"].split("T")[0], date_format).date()

        # if pr_creation_date > issue_creation_date:
        #     delta = pr_creation_date - issue_creation_date
        #     score += (interval - abs(delta.days)) * ALPHA
        # else:
        #     score -= FACTOR_PR_BEFORE_ISSUE

        score += self.__jaccard_index(
            pr_creation_date, pr_closed_date or date.today(), issue_creation_date, issue_closed_date or date.today()
        )

        if pr_closed_date is not None and pr_closed_date < issue_creation_date:
            score -= 1

        if issue_closed_date is not None and issue_closed_date < pr_creation_date:
            score -= 1

        if pr_closed_date is not None and issue_closed_date is None:
            score -= 1

        if pr_closed_date is None and issue_closed_date is not None:
            score -= 1

        return score

    def syntax_check(self, pr, issue):
        score = 0

        # if issue['key'].lower() in pr['Description'].lower():
        #     score += FACTOR_SYNTAX_DESC

        if (
            issue["key"].lower() in pr["Source Branch Name"].lower()
            or issue["key"].lower() in pr["Target Branch Name"].lower()
        ):
            score += FACTOR_SYNTAX_BRANCH

        return score

    def assignee_author_check(self, pr, issue):
        if issue["Assignee"] == pr["Pull Request Closer"] or issue["Assignee"] == pr["Pull Request Creator"]:
            return FACTOR_ASSIGNEE_AUTHOR
        else:
            return 0

    def overall_score(self, pr, issue):
        date_score = self.date_check(pr, issue)
        syntax_score = self.syntax_check(pr, issue)
        assignee_author_score = self.assignee_author_check(pr, issue)

        return date_score + syntax_score + assignee_author_score

    def __jaccard_index(self, pr_start, pr_end, issue_start, issue_end):
        latest_start, earliest_start = max(pr_start, issue_start), min(pr_start, issue_start)
        latest_end, earliest_end = max(pr_end, issue_end), min(pr_end, issue_end)
        intersection = (earliest_end - latest_start).days + 1
        union = (latest_end - earliest_start).days + 1
        return FACTOR_JACCARD_INDEX * max(0, intersection) / union
