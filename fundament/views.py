from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.exceptions import AuthenticationFailed, PermissionDenied
from django.utils import timezone
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.conf import settings
from decimal import Decimal
from urllib.parse import urljoin
import requests
from drf_spectacular.utils import extend_schema, OpenApiParameter, OpenApiExample

from .models import Soil, Foundation, FoundationSoil
from .serializers import (
    SoilSerializer, SoilImageSerializer,
    FoundationSerializer, FoundationDetailSerializer, FoundationUpdateSerializer,
    FoundationSoilSerializer, CartIconSerializer,
    UserRegistrationSerializer, UserProfileSerializer
)
from .filters import SoilFilter, FoundationFilter
from .permissions import ReadOnlyPermission, IsCreatorOrModerator, IsModeratorOrReadOnly, IsAuthenticatedForFoundations
from .utils import (
    upload_image_to_minio, delete_image_from_minio,
    generate_image_name, get_image_url
)

SERVICE_TIMEOUT_SECONDS = 3


def trigger_foundation_async_calculation(foundation: Foundation) -> bool:
    foundation_soils = foundation.foundation_soils.select_related('soil').all()
    services_payload = [
        {
            'soil_id': fs.soil_id,
            'resistance': fs.soil.resistance,
            'depth': str(fs.depth),
        }
        for fs in foundation_soils
    ]
    payload = {
        'foundation_id': foundation.id,
        'required_load': str(foundation.required_load or ''),
        'services': services_payload,
        'callback_url': '/api/foundations/apply-async-result/',
        'token': settings.ASYNC_RESULT_TOKEN,
    }
    try:
        requests.post(
            urljoin(settings.ASYNC_SERVICE_URL, '/simulate'),
            json=payload,
            timeout=SERVICE_TIMEOUT_SECONDS,
        )
        return True
    except requests.RequestException:
        return False


class SoilViewSet(viewsets.ModelViewSet):
    queryset = Soil.objects.active()
    serializer_class = SoilSerializer
    filterset_class = SoilFilter
    search_fields = ['name']
    ordering_fields = ['name', 'created_at']
    permission_classes = [ReadOnlyPermission]

    def get_queryset(self):
        return Soil.objects.active()

    @extend_schema(
        summary='Добавить грунт в фундамент',
        description='Добавляет грунт в черновик заявки текущего пользователя. Если черновика нет, создаёт новый.',
        responses={200: {'description': 'Грунт успешно добавлен'}}
    )
    @action(detail=True, methods=['post'], url_path='add-to-foundation', permission_classes=[IsAuthenticated])
    def add_to_foundation(self, request, pk=None):
        soil = self.get_object()
        user = request.user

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

    @extend_schema(
        summary='Загрузить изображение грунта',
        description='Загружает изображение для грунта в MinIO',
        request=SoilImageSerializer,
        responses={200: {'description': 'Изображение успешно загружено'}}
    )
    @action(detail=True, methods=['post'], url_path='image', permission_classes=[IsAuthenticated])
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

    @extend_schema(
        summary='Удалить грунт',
        description='Логически удаляет грунт',
        responses={204: {'description': 'Грунт успешно удалён'}}
    )
    def destroy(self, request, *args, **kwargs):
        soil = self.get_object()
        if not request.user.is_authenticated or not request.user.is_staff:
            raise PermissionDenied('Только модератор может удалять грунты')
        if soil.image_key:
            delete_image_from_minio(soil.image_key)
        return super().destroy(request, *args, **kwargs)


class FoundationViewSet(viewsets.ModelViewSet):
    queryset = Foundation.objects.exclude(status='удалён')
    serializer_class = FoundationSerializer
    filterset_class = FoundationFilter
    ordering_fields = ['created_at', 'formed_at']
    permission_classes = [IsAuthenticatedForFoundations]

    @extend_schema(
        summary='Получить список заявок',
        description='Возвращает список заявок. Гости получают 401/403. Создатели видят только свои заявки. Модераторы видят все заявки.',
        responses={200: FoundationSerializer(many=True)}
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    def get_queryset(self):
        queryset = Foundation.objects.exclude(status='удалён')
        
        # Если пользователь - модератор, возвращаем все заявки (кроме удалённых)
        if self.request.user.is_staff:
            return queryset.select_related('creator', 'moderator')
        
        # Если пользователь - создатель, возвращаем только его заявки
        return queryset.filter(creator=self.request.user).select_related('creator', 'moderator')

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return FoundationDetailSerializer
        elif self.action in ['update', 'partial_update']:
            return FoundationUpdateSerializer
        return FoundationSerializer

    @extend_schema(
        summary='Получить иконку корзины',
        description='Возвращает информацию о черновике текущего пользователя',
        responses={200: CartIconSerializer}
    )
    @action(detail=False, methods=['get'], url_path='cart-icon', permission_classes=[AllowAny])
    def cart_icon(self, request):
        if not request.user.is_authenticated:
            return Response({
                'foundation_id': None,
                'items_count': 0
            })
        
        user = request.user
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

    @extend_schema(
        summary='Сформировать заявку',
        description='Переводит черновик в статус "сформирован". Доступно только создателю.',
        responses={200: FoundationDetailSerializer}
    )
    @action(detail=True, methods=['put'], url_path='form', permission_classes=[IsAuthenticated])
    def form_foundation(self, request, pk=None):
        try:
            foundation = Foundation.objects.get(id=pk)
        except Foundation.DoesNotExist:
            return Response(
                {'error': 'Заявка не найдена'},
                status=status.HTTP_404_NOT_FOUND
            )
        user = request.user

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

    @extend_schema(
        summary='Завершить или отклонить заявку',
        description='Завершает или отклоняет сформированную заявку. Доступно только модератору. Создатель получает 403.',
        request={
            'application/json': {
                'example': {'action': 'complete'}
            }
        },
        responses={200: FoundationDetailSerializer}
    )
    @action(detail=True, methods=['put'], url_path='complete', permission_classes=[IsAuthenticated])
    def complete_foundation(self, request, pk=None):
        try:
            foundation = Foundation.objects.get(id=pk)
        except Foundation.DoesNotExist:
            return Response(
                {'error': 'Заявка не найдена'},
                status=status.HTTP_404_NOT_FOUND
            )
        user = request.user

        # Проверка: только модератор может завершать заявки
        if not user.is_staff:
            return Response(
                {'error': 'Только модератор может завершать заявки'},
                status=status.HTTP_403_FORBIDDEN
            )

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
            foundation.piles_count = None
            foundation.save(update_fields=['status', 'completed_at', 'moderator', 'piles_count'])
            async_started = trigger_foundation_async_calculation(foundation)
        elif action_type == 'reject':
            foundation.status = 'отклонён'
            foundation.completed_at = timezone.now()
            foundation.moderator = user
            foundation.save(update_fields=['status', 'completed_at', 'moderator'])
            async_started = False
        else:
            return Response(
                {'error': 'Неверный тип действия. Используйте "complete" или "reject"'},
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer = FoundationDetailSerializer(foundation)
        response_data = serializer.data
        response_data['async_started'] = async_started
        return Response(response_data)

    @extend_schema(
        summary='Запустить асинхронный расчет',
        description='Ручной запуск отложенного расчета для завершенного фундамента.',
        responses={200: {'description': 'Асинхронный расчет запущен'}}
    )
    @action(detail=True, methods=['post'], url_path='start-async', permission_classes=[IsAuthenticated])
    def start_async(self, request, pk=None):
        try:
            foundation = Foundation.objects.get(id=pk)
        except Foundation.DoesNotExist:
            return Response({'error': 'Заявка не найдена'}, status=status.HTTP_404_NOT_FOUND)

        if not request.user.is_staff:
            return Response({'error': 'Только модератор может запускать расчет'}, status=status.HTTP_403_FORBIDDEN)

        if foundation.status not in ['сформирован', 'завершён']:
            return Response(
                {'error': 'Асинхронный расчет доступен только для сформированных или завершенных заявок'},
                status=status.HTTP_400_BAD_REQUEST
            )

        started = trigger_foundation_async_calculation(foundation)
        if not started:
            return Response({'error': 'Не удалось обратиться к асинхронному сервису'}, status=status.HTTP_503_SERVICE_UNAVAILABLE)

        return Response({'started': True, 'foundation_id': foundation.id}, status=status.HTTP_200_OK)

    @extend_schema(
        summary='Применить результат асинхронного расчета',
        description='Принимает результат от async-сервиса по сервисному ключу.',
        responses={200: {'description': 'Результат применен'}}
    )
    @action(detail=False, methods=['post'], url_path='apply-async-result', permission_classes=[AllowAny])
    def apply_async_result(self, request):
        token = request.headers.get('X-Service-Token')
        if token != settings.ASYNC_RESULT_TOKEN:
            return Response({'error': 'Неверный сервисный ключ'}, status=status.HTTP_403_FORBIDDEN)

        foundation_id = request.data.get('foundation_id')
        piles_count = request.data.get('piles_count')
        if foundation_id is None or piles_count is None:
            return Response({'error': 'foundation_id и piles_count обязательны'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            foundation = Foundation.objects.get(id=foundation_id)
        except Foundation.DoesNotExist:
            return Response({'error': 'Заявка не найдена'}, status=status.HTTP_404_NOT_FOUND)

        try:
            foundation.piles_count = int(piles_count)
        except (TypeError, ValueError):
            return Response({'error': 'piles_count должен быть целым числом'}, status=status.HTTP_400_BAD_REQUEST)

        foundation.save(update_fields=['piles_count'])
        return Response({'updated': True, 'foundation_id': foundation.id, 'piles_count': foundation.piles_count})

    @extend_schema(
        summary='Удалить заявку',
        description='Логически удаляет черновик. Доступно только создателю.',
        responses={204: {'description': 'Заявка успешно удалена'}}
    )
    def destroy(self, request, *args, **kwargs):
        try:
            foundation = Foundation.objects.get(id=kwargs['pk'])
        except Foundation.DoesNotExist:
            return Response(
                {'error': 'Заявка не найдена'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        user = request.user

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

    @extend_schema(
        summary='Получить детали заявки',
        description='Возвращает детальную информацию о заявке. Создатель видит только свои заявки, модератор - все.',
        responses={200: FoundationDetailSerializer}
    )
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
        
        user = request.user
        # Модератор может видеть все заявки
        if not user.is_staff and foundation.status == 'черновик' and foundation.creator != user:
            return Response(
                {'error': 'Доступ запрещен'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        serializer = self.get_serializer(foundation)
        return Response(serializer.data)

    @extend_schema(
        summary='Обновить заявку',
        description='Обновляет заявку. Доступно только создателю для черновиков.',
        request=FoundationUpdateSerializer,
        responses={200: FoundationDetailSerializer}
    )
    def update(self, request, *args, **kwargs):
        try:
            foundation = Foundation.objects.get(id=kwargs['pk'])
        except Foundation.DoesNotExist:
            return Response(
                {'error': 'Заявка не найдена'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        user = request.user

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
    permission_classes = [ReadOnlyPermission]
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

    @extend_schema(
        summary='Регистрация пользователя',
        description='Регистрирует нового пользователя в системе',
        request=UserRegistrationSerializer,
        responses={201: {'description': 'Пользователь успешно зарегистрирован'}}
    )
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

    @extend_schema(
        summary='Вход в систему',
        description='Аутентифицирует пользователя и создаёт сессию',
        request={
            'application/json': {
                'example': {'username': 'user', 'password': 'password123'}
            }
        },
        responses={200: {'description': 'Вход выполнен успешно'}}
    )
    @action(detail=False, methods=['post'], permission_classes=[AllowAny], url_path='login')
    def login(self, request):
        username = request.data.get('username')
        password = request.data.get('password')
        
        if not username or not password:
            return Response(
                {'error': 'Необходимо указать username и password'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        user = authenticate(request, username=username, password=password)
        
        if user is None:
            raise AuthenticationFailed('Неверные учётные данные')
        
        login(request, user)
        
        return Response({
            'message': 'Вход выполнен',
            'id': user.id,
            'username': user.username,
            'email': user.email
        }, status=status.HTTP_200_OK)

    @extend_schema(
        summary='Выход из системы',
        description='Завершает сессию пользователя',
        responses={200: {'description': 'Выход выполнен успешно'}}
    )
    @action(detail=False, methods=['post'], permission_classes=[AllowAny], url_path='logout')
    def logout(self, request):
        logout(request)
        return Response({'message': 'Выход выполнен'}, status=status.HTTP_200_OK)

    @extend_schema(
        summary='Получить профиль',
        description='Возвращает профиль текущего авторизованного пользователя',
        responses={200: UserProfileSerializer}
    )
    @action(detail=False, methods=['get', 'put'], url_path='profile', permission_classes=[IsAuthenticated])
    def profile(self, request):
        user = request.user
        
        if request.method == 'GET':
            serializer = UserProfileSerializer(user)
            return Response(serializer.data)
        elif request.method == 'PUT':
            serializer = UserProfileSerializer(user, data=request.data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response(serializer.data)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
