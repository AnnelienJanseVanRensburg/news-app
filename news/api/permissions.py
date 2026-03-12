from rest_framework.permissions import BasePermission, SAFE_METHODS


class IsEditor(BasePermission):
    """
    Allows access only to users with role=EDITOR.

    Used on endpoints that only editors should access,
    such as approving articles or newsletters.
    """

    message = "You must be an editor to perform this action."

    def has_permission(self, request, view):
        return (
            request.user.is_authenticated
            and request.user.role == "EDITOR"
        )


class IsJournalist(BasePermission):
    """
    Allows access only to users with role=JOURNALIST.

    Used on endpoints that only journalists should access,
    such as creating or submitting articles and newsletters.
    """

    message = "You must be a journalist to perform this action."

    def has_permission(self, request, view):
        return (
            request.user.is_authenticated
            and request.user.role == "JOURNALIST"
        )


class IsJournalistOrEditor(BasePermission):
    """
    Allows access to journalists and editors.

    Used on endpoints where both roles need write access,
    such as creating articles (journalist) or editing any
    article (editor).
    """

    message = "You must be a journalist or editor to perform this action."

    def has_permission(self, request, view):
        return (
            request.user.is_authenticated
            and request.user.role in ("JOURNALIST", "EDITOR")
        )


class IsOwnerOrEditor(BasePermission):
    """
    Object-level permission — allows access only to the owner
    of the content or an editor.

    has_permission() runs first to check if the user is
    authenticated at all. has_object_permission() runs second
    when a specific object is being accessed (retrieve, update,
    delete) and checks whether the user owns it or is an editor.

    The view must call self.get_object() for has_object_permission
    to be triggered — it is not called for list views.
    """

    message = "You must be the owner or an editor to perform this action."

    def has_permission(self, request, view):
        return request.user.is_authenticated

    def has_object_permission(self, request, view, obj):
        """
        Grants access if:
          - The request is a safe method (GET, HEAD, OPTIONS)
          - The user is the author/owner of the object
          - The user is an editor
        """
        if request.method in SAFE_METHODS:
            return True
        # Support both 'author' (Article, Newsletter) and
        # 'user' as the owner field name
        owner = getattr(obj, "author", None) or getattr(
            obj, "user", None
        )
        return (
            owner == request.user
            or request.user.role == "EDITOR"
        )


class IsEditorOrReadOnly(BasePermission):
    """
    Allows read access to anyone authenticated.
    Allows write access only to editors.

    Used on Category and Tag endpoints — anyone can view
    them, but only editors can create, update, or delete them.

    SAFE_METHODS = ('GET', 'HEAD', 'OPTIONS')
    """

    message = "You must be an editor to modify this resource."

    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        if request.method in SAFE_METHODS:
            return True
        return request.user.role == "EDITOR"
