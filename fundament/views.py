from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from django.utils import timezone
from django.db import transaction
from django.contrib.auth.models import User
from decimal import Decimal

from .models import Soil, Foundation, FoundationSoil
from .serializers import (
    SoilSerializer, SoilImageSerializer,
    FoundationSerializer, FoundationDetailSerializer, FoundationUpdateSerializer,
    FoundationSoilSerializer, CartIconSerializer,
    UserRegistrationSerializer, UserProfileSerializer
)
from .filters import SoilFilter, FoundationFilter
from .utils import (
    get_fixed_user, upload_image_to_minio, delete_image_from_minio,
    generate_image_name, get_image_url
)


class SoilViewSet(viewsets.ModelViewSet):
    queryset = Soil.objects.active()
    serializer_class = SoilSerializer
    filterset_class = SoilFilter
    search_fields = ['name']
    ordering_fields = ['name', 'created_at']
    permission_classes = [AllowAny]

    def get_queryset(self):
        return Soil.objects.active()

    @action(detail=True, methods=['post'], url_path='add-to-foundation')
    def add_to_foundation(self, request, pk=None):
        soil = self.get_object()
        user = get_fixed_user()

        draft_foundation = Foundation.objects.get_draft_for_user(user)

        if not draft_foundation:
            draft_foundation = Foundation.objects.create(
                creator=user,
                status='черновик',
                required_load=Decimal('500.00')
            )

        foundation_soil, created = FoundationSoil.objects.get_or_create(
            foundation=draft_foundation,
            soil=soil,
            defaults={'depth': Decimal('5.0')}
        )

        return Response({
            'foundation_id': draft_foundation.id,
            'created': created
        }, status=status.HTTP_200_OK)

    @action(detail=True, methods=['post'], url_path='image')
    def upload_image(self, request, pk=None):
        soil = self.get_object()
        serializer = SoilImageSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        image_file = serializer.validated_data['image']
        old_image_key = soil.image_key

        new_image_key = generate_image_name(image_file.name)

        if upload_image_to_minio(image_file, new_image_key):
            if old_image_key:
                delete_image_from_minio(old_image_key)
            soil.image_key = new_image_key
            soil.save(update_fields=['image_key'])
            return Response({
                'image_key': new_image_key,
                'image_url': get_image_url(new_image_key)
            }, status=status.HTTP_200_OK)
        else:
            return Response(
                {'error': 'Не удалось загрузить изображение'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def destroy(self, request, *args, **kwargs):
        soil = self.get_object()
        if soil.image_key:
            delete_image_from_minio(soil.image_key)
        return super().destroy(request, *args, **kwargs)


class FoundationViewSet(viewsets.ModelViewSet):
    queryset = Foundation.objects.exclude(status='удалён').exclude(status='черновик')
    serializer_class = FoundationSerializer
    filterset_class = FoundationFilter
    ordering_fields = ['created_at', 'formed_at']
    permission_classes = [AllowAny]

    def get_queryset(self):
        queryset = Foundation.objects.exclude(status='удалён').exclude(status='черновик')
        return queryset.select_related('creator', 'moderator')

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return FoundationDetailSerializer
        elif self.action in ['update', 'partial_update']:
            return FoundationUpdateSerializer
        return FoundationSerializer

    @action(detail=False, methods=['get'], url_path='cart-icon', permission_classes=[AllowAny])
    def cart_icon(self, request):
        user = get_fixed_user()
        draft_foundation = Foundation.objects.filter(creator=user, status='черновик').first()

        if draft_foundation:
            items_count = draft_foundation.foundation_soils.count()
            serializer = CartIconSerializer({
                'foundation_id': draft_foundation.id,
                'items_count': items_count
            })
            return Response(serializer.data)
        else:
            return Response({
                'foundation_id': None,
                'items_count': 0
            })

    @action(detail=True, methods=['put'], url_path='form')
    def form_foundation(self, request, pk=None):
        try:
            foundation = Foundation.objects.get(id=pk)
        except Foundation.DoesNotExist:
            return Response(
                {'error': 'Заявка не найдена'},
                status=status.HTTP_404_NOT_FOUND
            )
        user = get_fixed_user()

        if foundation.creator != user:
            return Response(
                {'error': 'Только создатель может формировать заявку'},
                status=status.HTTP_403_FORBIDDEN
            )

        if foundation.status != 'черновик':
            return Response(
                {'error': 'Можно формировать только черновик'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if not foundation.required_load:
            return Response(
                {'error': 'Требуемая нагрузка обязательна для формирования'},
                status=status.HTTP_400_BAD_REQUEST
            )

        foundation.status = 'сформирован'
        foundation.formed_at = timezone.now()
        foundation.save(update_fields=['status', 'formed_at'])

        serializer = FoundationDetailSerializer(foundation)
        return Response(serializer.data)

    @action(detail=True, methods=['put'], url_path='complete')
    def complete_foundation(self, request, pk=None):
        try:
            foundation = Foundation.objects.get(id=pk)
        except Foundation.DoesNotExist:
            return Response(
                {'error': 'Заявка не найдена'},
                status=status.HTTP_404_NOT_FOUND
            )
        user = get_fixed_user()

        if foundation.status != 'сформирован':
            return Response(
                {'error': 'Можно завершить/отклонить только сформированную заявку'},
                status=status.HTTP_400_BAD_REQUEST
            )

        action_type = request.data.get('action', 'complete')
        
        if action_type == 'complete':
            foundation.status = 'завершён'
            foundation.completed_at = timezone.now()
            foundation.moderator = user
            foundation.calculate_result()
            foundation.save(update_fields=['status', 'completed_at', 'moderator', 'total_depth', 'piles_count'])
        elif action_type == 'reject':
            foundation.status = 'отклонён'
            foundation.completed_at = timezone.now()
            foundation.moderator = user
            foundation.save(update_fields=['status', 'completed_at', 'moderator'])
        else:
            return Response(
                {'error': 'Неверный тип действия. Используйте "complete" или "reject"'},
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer = FoundationDetailSerializer(foundation)
        return Response(serializer.data)

    def destroy(self, request, *args, **kwargs):
        try:
            foundation = Foundation.objects.get(id=kwargs['pk'])
        except Foundation.DoesNotExist:
            return Response(
                {'error': 'Заявка не найдена'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        user = get_fixed_user()

        if foundation.creator != user:
            return Response(
                {'error': 'Только создатель может удалить заявку'},
                status=status.HTTP_403_FORBIDDEN
            )

        if foundation.status != 'черновик':
            return Response(
                {'error': 'Можно удалить только черновик'},
                status=status.HTTP_400_BAD_REQUEST
            )

        foundation.status = 'удалён'
        foundation.save(update_fields=['status'])

        return Response(status=status.HTTP_204_NO_CONTENT)

    def retrieve(self, request, *args, **kwargs):
        try:
            foundation = Foundation.objects.get(id=kwargs['pk'])
        except Foundation.DoesNotExist:
            return Response(
                {'error': 'Заявка не найдена'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        if foundation.status == 'удалён':
            return Response(
                {'error': 'Заявка удалена'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        user = get_fixed_user()
        if foundation.status == 'черновик' and foundation.creator != user:
            return Response(
                {'error': 'Доступ запрещен'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        serializer = self.get_serializer(foundation)
        return Response(serializer.data)

    def update(self, request, *args, **kwargs):
        try:
            foundation = Foundation.objects.get(id=kwargs['pk'])
        except Foundation.DoesNotExist:
            return Response(
                {'error': 'Заявка не найдена'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        user = get_fixed_user()

        if foundation.creator != user:
            return Response(
                {'error': 'Только создатель может изменить заявку'},
                status=status.HTTP_403_FORBIDDEN
            )

        if foundation.status != 'черновик':
            return Response(
                {'error': 'Можно изменить только черновик'},
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer = self.get_serializer(foundation, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class FoundationSoilViewSet(viewsets.ModelViewSet):
    queryset = FoundationSoil.objects.all()
    serializer_class = FoundationSoilSerializer
    permission_classes = [AllowAny]
    http_method_names = ['get', 'post', 'put', 'delete', 'patch']

    def get_object(self):
        foundation_id = self.kwargs.get('foundation_id')
        soil_id = self.kwargs.get('soil_id')
        
        if foundation_id and soil_id:
            try:
                return FoundationSoil.objects.get(
                    foundation_id=foundation_id,
                    soil_id=soil_id
                )
            except FoundationSoil.DoesNotExist:
                from rest_framework.exceptions import NotFound
                raise NotFound('Запись не найдена')
        
        return super().get_object()

    def update(self, request, *args, **kwargs):
        foundation_soil = self.get_object()
        depth = request.data.get('depth')

        if depth is not None:
            foundation_soil.depth = Decimal(str(depth))
            foundation_soil.save(update_fields=['depth'])

        serializer = self.get_serializer(foundation_soil)
        return Response(serializer.data)


class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all()
    serializer_class = UserProfileSerializer
    permission_classes = [IsAuthenticated]

    @action(detail=False, methods=['post'], permission_classes=[AllowAny], url_path='register')
    def register(self, request):
        serializer = UserRegistrationSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            return Response({
                'id': user.id,
                'username': user.username,
                'email': user.email
            }, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['post'], permission_classes=[AllowAny], url_path='login')
    def login(self, request):
        return Response({
            'message': 'Вход выполнен',
            'id': 1,
            'username': 'api_user',
            'email': 'api@example.com'
        }, status=status.HTTP_200_OK)

    @action(detail=False, methods=['post'], permission_classes=[AllowAny], url_path='logout')
    def logout(self, request):
        return Response({'message': 'Выход выполнен'}, status=status.HTTP_200_OK)

    @action(detail=False, methods=['get', 'put'], url_path='profile', permission_classes=[AllowAny])
    def profile(self, request):
        user = get_fixed_user()
        
        if request.method == 'GET':
            serializer = UserProfileSerializer(user)
            return Response(serializer.data)
        elif request.method == 'PUT':
            serializer = UserProfileSerializer(user, data=request.data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response(serializer.data)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
