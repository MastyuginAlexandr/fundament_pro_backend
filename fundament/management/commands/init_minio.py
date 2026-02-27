from django.core.management.base import BaseCommand
from django.conf import settings
from minio import Minio
from minio.error import S3Error
import os


class Command(BaseCommand):
    help = 'Инициализирует MinIO bucket и загружает тестовые изображения'

    def handle(self, *args, **options):
        try:
            client = Minio(
                settings.MINIO_ENDPOINT,
                access_key=settings.MINIO_ACCESS_KEY,
                secret_key=settings.MINIO_SECRET_KEY,
                secure=settings.MINIO_USE_HTTPS
            )

            # Создаём bucket если его нет
            bucket_name = settings.MINIO_BUCKET_NAME
            if not client.bucket_exists(bucket_name):
                client.make_bucket(bucket_name)
                self.stdout.write(
                    self.style.SUCCESS(f'Bucket "{bucket_name}" создан успешно')
                )
            else:
                self.stdout.write(
                    self.style.SUCCESS(f'Bucket "{bucket_name}" уже существует')
                )

            # Список изображений для загрузки (ключи из SOIL_TYPES)
            image_keys = [
                'soft_clay.jpg',
                'hard_clay.jpg',
                'hard_loam.jpg',
                'medium_sand.jpg',
                'dense_sand.jpg',
            ]

            self.stdout.write('Для загрузки изображений используйте MinIO консоль:')
            self.stdout.write(f'http://localhost:9001')
            self.stdout.write('Или используйте mc (MinIO Client) для загрузки файлов.')
            self.stdout.write(f'Ожидаемые ключи изображений: {", ".join(image_keys)}')

        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Ошибка при инициализации MinIO: {e}')
            )



