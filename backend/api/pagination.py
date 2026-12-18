from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response


class TablePagination(PageNumberPagination):
    """Page-number pagination with table metadata used by portal data tables."""

    page_size = 20
    page_size_query_param = "page_size"
    max_page_size = 100

    def get_paginated_response(self, data):
        return Response(
            {
                "count": self.page.paginator.count,
                "page": self.page.number,
                "page_size": self.get_page_size(self.request),
                "total_pages": self.page.paginator.num_pages,
                "results": data,
            }
        )


class LargeTablePagination(TablePagination):
    page_size = 50
    max_page_size = 200
