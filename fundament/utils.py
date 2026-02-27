from django.conf import settings


def get_image_url(image_key):
    if not image_key:
        return ''
    protocol = 'https' if settings.MINIO_USE_HTTPS else 'http'
    endpoint = getattr(settings, 'MINIO_PUBLIC_ENDPOINT', settings.MINIO_ENDPOINT)
    return f"{protocol}://{endpoint}/{settings.MINIO_BUCKET_NAME}/{image_key}"

