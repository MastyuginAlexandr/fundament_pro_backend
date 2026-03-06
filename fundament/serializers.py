from rest_framework import serializers
from django.contrib.auth.models import User
from .models import Soil, Foundation, FoundationSoil
from .utils import get_image_url


class SoilSerializer(serializers.ModelSerializer):
    image_url = serializers.SerializerMethodField()
    resistance_display = serializers.SerializerMethodField()

    class Meta:
        model = Soil
        fields = ['id', 'name', 'description', 'resistance', 'resistance_display', 
                  'category', 'image_key', 'image_url', 'is_deleted', 'created_at']
        read_only_fields = ['id', 'created_at']

    def get_image_url(self, obj):
        return get_image_url(obj.image_key) if obj.image_key else ''

    def get_resistance_display(self, obj):
        return f'R = {obj.resistance} кПа'


class SoilImageSerializer(serializers.Serializer):
    image = serializers.ImageField()


class FoundationSoilSerializer(serializers.ModelSerializer):
    soil_name = serializers.CharField(source='soil.name', read_only=True)
    soil_resistance = serializers.IntegerField(source='soil.resistance', read_only=True)
    soil_resistance_display = serializers.SerializerMethodField()
    soil_image_url = serializers.SerializerMethodField()

    class Meta:
        model = FoundationSoil
        fields = ['id', 'foundation', 'soil', 'soil_name', 'soil_resistance', 
                  'soil_resistance_display', 'soil_image_url', 'depth']
        extra_kwargs = {
            'foundation': {'write_only': True},
            'soil': {'write_only': True},
        }

    def get_soil_resistance_display(self, obj):
        return f'R = {obj.soil.resistance} кПа'

    def get_soil_image_url(self, obj):
        return get_image_url(obj.soil.image_key) if obj.soil.image_key else ''


class FoundationSerializer(serializers.ModelSerializer):
    creator_username = serializers.CharField(source='creator.username', read_only=True)
    moderator_username = serializers.CharField(source='moderator.username', read_only=True, allow_null=True)
    formed_at_display = serializers.SerializerMethodField()
    created_at_display = serializers.SerializerMethodField()
    completed_at_display = serializers.SerializerMethodField()

    class Meta:
        model = Foundation
        fields = ['id', 'status', 'created_at', 'created_at_display', 'creator', 
                  'creator_username', 'formed_at', 'formed_at_display', 
                  'completed_at', 'completed_at_display', 'moderator', 
                  'moderator_username', 'required_load', 'total_depth', 'piles_count']
        read_only_fields = ['id', 'status', 'created_at', 'creator', 'formed_at', 
                           'completed_at', 'moderator', 'total_depth', 'piles_count']

    def get_formed_at_display(self, obj):
        return obj.formed_at.strftime('%d.%m.%Y') if obj.formed_at else None

    def get_created_at_display(self, obj):
        return obj.created_at.strftime('%d.%m.%Y') if obj.created_at else None

    def get_completed_at_display(self, obj):
        return obj.completed_at.strftime('%d.%m.%Y') if obj.completed_at else None


class FoundationDetailSerializer(FoundationSerializer):
    services = FoundationSoilSerializer(source='foundation_soils', many=True, read_only=True)

    class Meta(FoundationSerializer.Meta):
        fields = FoundationSerializer.Meta.fields + ['services']


class FoundationUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Foundation
        fields = ['required_load']
        read_only_fields = ['id', 'status', 'created_at', 'creator', 'formed_at', 
                           'completed_at', 'moderator', 'total_depth', 'piles_count']


class CartIconSerializer(serializers.Serializer):
    foundation_id = serializers.IntegerField()
    items_count = serializers.IntegerField()


class UserRegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)
    password_confirm = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = ['username', 'email', 'first_name', 'last_name', 'password', 'password_confirm']

    def validate(self, attrs):
        if attrs['password'] != attrs['password_confirm']:
            raise serializers.ValidationError({'password': 'Пароли не совпадают'})
        return attrs

    def create(self, validated_data):
        validated_data.pop('password_confirm')
        password = validated_data.pop('password')
        user = User.objects.create_user(**validated_data)
        user.set_password(password)
        user.save()
        return user


class UserProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'date_joined', 'is_staff']
        read_only_fields = ['id', 'username', 'date_joined', 'is_staff']





