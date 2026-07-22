from rest_framework.pagination import PageNumberPagination


class PossiblePullRequestsIssueLinkPagination(PageNumberPagination):
    page_size = 10
    max_page_size = 100
    page_size_query_param = "page_size"


class PullRequestIssueLinkPagination(PageNumberPagination):
    page_size = 20
    max_page_size = 100
    page_size_query_param = "page_size"
