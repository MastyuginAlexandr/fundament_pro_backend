from rest_framework import permissions


class ReadOnlyPermission(permissions.BasePermission):
    """
    Разрешает только GET запросы для неавторизованных пользователей.
    """
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        return request.user and request.user.is_authenticated


class IsCreatorOrReadOnly(permissions.BasePermission):
    """
    Разрешает создателю изменять свои объекты, остальным - только чтение.
    """
    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True
        
        # Проверяем, есть ли у объекта поле creator
        if hasattr(obj, 'creator'):
            return obj.creator == request.user
        
        return False


class IsModeratorOrReadOnly(permissions.BasePermission):
    """
    Разрешает модераторам (is_staff=True) полный доступ, остальным - только чтение.
    """
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        return request.user and request.user.is_authenticated and request.user.is_staff
    
    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True
        return request.user and request.user.is_authenticated and request.user.is_staff


class IsCreatorOrModerator(permissions.BasePermission):
    """
    Разрешает создателю или модератору изменять объект.
    """
    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True
        
        # Модератор может всё
        if request.user and request.user.is_authenticated and request.user.is_staff:
            return True
        
        # Создатель может изменять свои объекты
        if hasattr(obj, 'creator'):
            return obj.creator == request.user
        
        return False


class IsAuthenticatedForFoundations(permissions.BasePermission):
    """
    Требует аутентификации для доступа к списку заявок.
    Неавторизованные пользователи получают 401/403.
    """
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        return True

