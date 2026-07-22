from decimal import ROUND_UP, Decimal

from django.db.models import Prefetch

from relink_backend.artifacts.models import PullRequestIssueLink
from relink_backend.projects.models import Project
from relink_backend.repositories.models import Repository


def get_user_projects(user):
    return Project.objects.filter(roles__user=user)


def get_issue_key_pattern(project_id):
    url = Repository.objects.get(project_id=project_id, platform="jira").url
    return url.split("/")[-2]


def get_line_chart_data(dates, labels, datasets=None):
    return {
        "labels": dates,
        "datasets": [
            {
                "label": labels[0],
                "data": datasets[0] if datasets else [],
                "borderColor": "#02dcfa",
                "fill": False,
                "tension": 0.1,
            },
            {
                "label": labels[1],
                "data": datasets[1] if datasets else [],
                "borderColor": "#fcec05",
                "fill": False,
                "tension": 0.1,
            },
        ],
    }


def get_pie_chart_data(labels, datasets=None):
    return {
        "labels": labels,
        "datasets": [
            {
                "label": "Count",
                "data": datasets,
                "backgroundColor": ["#c94802", "#5202c9"],
                "hoverOffset": 4,
                "borderColor": "#000000",
            },
        ],
    }


def get_ml_statistics(pull_requests):
    pr_ids = PullRequestIssueLink.objects.filter(is_relinked=True).values_list("pull_request_id", flat=True)
    pull_request_with_links = (
        pull_requests.filter(links__isnull=False, id__in=pr_ids)
        .distinct()
        .prefetch_related(
            Prefetch(
                "links",
                queryset=PullRequestIssueLink.objects.filter(is_relinked=True, suggested_by_user=True),
                to_attr="links_suggested_by_user",
            ),
            Prefetch(
                "links",
                queryset=PullRequestIssueLink.objects.filter(is_relinked=True, suggested_by_user=False),
                to_attr="links_suggested_by_relink",
            ),
        )
    )

    recalculated_ranks = []
    for pull_request in pull_request_with_links:
        number_of_links_suggested_by_user = len(pull_request.links_suggested_by_user)
        pull_request.links_suggested_by_relink.sort(key=lambda link: link.rank)
        best_rank = pull_request.links_suggested_by_relink[0].rank if pull_request.links_suggested_by_relink else None
        if best_rank:
            recalculated_rank = best_rank - number_of_links_suggested_by_user
            recalculated_ranks.append(recalculated_rank)

    pull_request_with_links_count = pull_request_with_links.count()
    top_one_score = calculate_top_n_score(
        len([rank for rank in recalculated_ranks if rank == 1]), pull_request_with_links_count
    )
    top_three_score = calculate_top_n_score(
        len([rank for rank in recalculated_ranks if rank <= 3]), pull_request_with_links_count
    )
    top_five_score = calculate_top_n_score(
        len([rank for rank in recalculated_ranks if rank <= 5]), pull_request_with_links_count
    )

    return {
        "mrr_score": calculate_mrr_score(recalculated_ranks, pull_request_with_links_count),
        "top_n_scores": {
            "top_one": top_one_score,
            "top_three": top_three_score,
            "top_five": top_five_score,
        },
    }


def calculate_mrr_score(ranks, count):
    recoprical_ranks = [Decimal(1 / rank).quantize(Decimal(".001"), rounding=ROUND_UP) for rank in ranks]
    sum_of_recoprical_ranks = sum(recoprical_ranks)
    return Decimal(sum_of_recoprical_ranks / count).quantize(Decimal(".001"), rounding=ROUND_UP) if count != 0 else None


def calculate_top_n_score(top_n, total_count):
    return Decimal(top_n / total_count).quantize(Decimal(".001"), rounding=ROUND_UP) if total_count != 0 else None
