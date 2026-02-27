from django.conf import settings
from django.contrib.auth.models import User
from minio import Minio
from minio.error import S3Error
import uuid
import os


def get_image_url(image_key):
    if not image_key:
        return ''
    protocol = 'https' if settings.MINIO_USE_HTTPS else 'http'
    endpoint = getattr(settings, 'MINIO_PUBLIC_ENDPOINT', settings.MINIO_ENDPOINT)
    return f"{protocol}://{endpoint}/{settings.MINIO_BUCKET_NAME}/{image_key}"


_FIXED_USER = None


def get_fixed_user():
    global _FIXED_USER
    if _FIXED_USER is None:
        username = 'my_user'
        _FIXED_USER, created = User.objects.get_or_create(
            username=username,
            defaults={
                'email': 'my_user@email.com',
                'first_name': 'my_user',
                'last_name': 'my_user',
            }
        )
        if created:
            _FIXED_USER.set_password('my_user_PASSWORD')
            _FIXED_USER.save()
    return _FIXED_USER


def get_minio_client():
    return Minio(
        settings.MINIO_ENDPOINT,
        access_key=settings.MINIO_ACCESS_KEY,
        secret_key=settings.MINIO_SECRET_KEY,
        secure=settings.MINIO_USE_HTTPS
    )


def generate_image_name(original_filename):
    ext = os.path.splitext(original_filename)[1] if original_filename else '.png'
    return f"{uuid.uuid4().hex}{ext}"


def upload_image_to_minio(image_file, image_key):
    try:
        client = get_minio_client()
        bucket_name = settings.MINIO_BUCKET_NAME
        
        if not client.bucket_exists(bucket_name):
            client.make_bucket(bucket_name)
        
        image_file.seek(0)
        client.put_object(
            bucket_name,
            image_key,
            image_file,
            length=image_file.size,
            content_type='image/png' if image_key.endswith('.png') else 'image/jpeg'
        )
        return True
    except Exception as e:
        return False


def delete_image_from_minio(image_key):
    if not image_key:
        return True
    try:
        client = get_minio_client()
        bucket_name = settings.MINIO_BUCKET_NAME
        client.remove_object(bucket_name, image_key)
        return True
    except S3Error:
        return True
    except Exception:
        return False

