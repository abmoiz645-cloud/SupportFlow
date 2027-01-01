from common import ApiError
def unavailable(*args,**kwargs):raise ApiError(501,'This feature arrives in a later Sprint 2 pull request.')
create=update=delete=unavailable
def list_assignments(user):return []
