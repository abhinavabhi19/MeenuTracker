from django.db.models import Q


SORT_OPTIONS = {
    "due_asc": ("due_date", "company_name"),
    "due_desc": ("-due_date", "company_name"),
    "amount_desc": ("-amount", "company_name"),
    "amount_asc": ("amount", "company_name"),
    "company": ("company_name",),
}


def filter_schedules(queryset, params):
    search = params.get("q", "").strip()
    if search:
        queryset = queryset.filter(
            Q(company_name__icontains=search) | Q(description__icontains=search)
        )

    for parameter, field in (
        ("due_from", "due_date__gte"),
        ("due_to", "due_date__lte"),
        ("posted_from", "work_posted_date__gte"),
        ("posted_to", "work_posted_date__lte"),
        ("min_amount", "amount__gte"),
        ("max_amount", "amount__lte"),
    ):
        value = params.get(parameter)
        if value is not None and value != "":
            queryset = queryset.filter(**{field: value})

    sort = params.get("sort", "due_asc")
    return queryset.order_by(*SORT_OPTIONS.get(sort, SORT_OPTIONS["due_asc"]))
