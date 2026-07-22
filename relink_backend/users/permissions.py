from rest_framework.permissions import BasePermission

from relink_backend.projects.models import ProjectRole


class IsProjectMember(BasePermission):
    def has_permission(self, request, view):
        if request.user.is_authenticated and ProjectRole.objects.filter(user_id=request.user.id).exists():
            return True
        return False
